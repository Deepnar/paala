"""AWS Lambda entry points. Thin wrappers that wire the tested handlers to DynamoDB, S3, Polly and the Bot API.

Each entry point takes `(event, context)` like any Lambda, plus an optional `deps` that tests pass in. On AWS the
dependencies are built once per container from environment variables set by template.yaml:

  FARMS_TABLE, CELLS_TABLE, ALERTS_TABLE, FEEDBACK_TABLE   DynamoDB table names
  BUCKET                                                   audio cache, run reports, public JSON for the dashboard
  TOKEN_PARAM, SECRET_PARAM                                SSM SecureString names of the bot token and webhook secret

Nightly run (Step Functions, statemachine/nightly.asl.json):
  planner -> Map(fetch_score per batch of cells) -> Map(notify per batch of cells) -> summarise
Logs never contain chat ids, farm ids, tokens or message text.
"""

from __future__ import annotations

import base64
import json
import os
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from functools import cache
from typing import Any

from common import openmeteo
from common.alerts import Kind
from common.farm_risk import current_night
from common.grid import map_cells
from common.openmeteo import GetJson
from common.store import Store
from common.telegram import BotApiError, Outgoing, PostJson, call, http_post_json, parse_update, secret_ok, send_audio
from common.voice import audio_link, speak
from handlers import api as api_routes
from handlers.bot_handler import handle
from handlers.fetch_score import BATCH
from handlers.fetch_score import fetch_score as fetch_score_cells
from handlers.morning import morning_asks
from handlers.notify import notify_farm
from handlers.planner import plan
from handlers.summarise import run_report, tonight_map

BLOCKED = 403  # Telegram: the farmer blocked the bot or deleted the chat


@dataclass
class Deps:
    store: Store
    bucket: str = ""
    s3: Any = None
    polly: Any = None
    cloudwatch: Any = None
    token: Callable[[], str] = lambda: ""
    webhook_secret: Callable[[], str] = lambda: ""
    post: PostJson = http_post_json
    get_json: GetJson = openmeteo.http_get_json
    clock: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))


@cache
def _aws_deps() -> Deps:  # pragma: no cover - needs AWS
    import boto3
    from botocore.config import Config

    from common.dynamo_store import DynamoStore

    env = os.environ
    names = {k: env[f"{k.upper()}_TABLE"] for k in ("farms", "cells", "alerts", "feedback")}
    ssm = boto3.client("ssm")
    # Presigned audio links must use the regional endpoint and SigV4: a link on the global s3.amazonaws.com host
    # answers 400 for a bucket outside us-east-1, so Telegram could not fetch the voice note.
    region = env["AWS_REGION"]
    s3 = boto3.client(
        "s3",
        region_name=region,
        endpoint_url=f"https://s3.{region}.amazonaws.com",
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )

    @cache
    def param(name: str) -> str:
        return ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]

    return Deps(
        store=DynamoStore.from_names(names, boto3.resource("dynamodb")),
        bucket=env["BUCKET"],
        s3=s3,
        polly=boto3.client("polly"),
        cloudwatch=boto3.client("cloudwatch"),
        token=lambda: param(env["TOKEN_PARAM"]),
        webhook_secret=lambda: param(env["SECRET_PARAM"]),
    )


def _log(event: str, **fields: object) -> None:
    print(json.dumps({"event": event, **fields}, default=str))


def _night(event: Mapping, now: datetime) -> date:
    return date.fromisoformat(event["night"]) if event.get("night") else current_night(now)


def _flat(nested: Iterable[Iterable[dict]] | None) -> list[dict]:
    return [x for part in nested or () for x in part]


def _send_all(deps: Deps, outgoing: Iterable[Outgoing]) -> list[Mapping]:
    return [call(deps.token(), o, deps.post) for o in outgoing]


# --- Telegram webhook ------------------------------------------------------------------------------------------


def webhook(event: Mapping, context: object = None, deps: Deps | None = None) -> dict:
    """POST /telegram/webhook. Always 200 to Telegram once the secret matches, so a bad update isn't retried."""
    deps = deps or _aws_deps()
    if not secret_ok(event.get("headers") or {}, deps.webhook_secret()):
        return {"statusCode": 401, "body": ""}
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        update = json.loads(raw)
    except ValueError:
        _log("webhook_bad_json")
        return {"statusCode": 200, "body": ""}
    inc = parse_update(update)
    if inc is None:
        return {"statusCode": 200, "body": ""}
    replies = handle(inc, deps.store, deps.clock())
    failed = 0
    for o in replies:
        try:
            call(deps.token(), o, deps.post)
        except BotApiError as exc:
            failed += 1
            _log("webhook_send_failed", method=o.method, code=exc.code)
    _log("webhook_handled", replies=len(replies), failed=failed)
    return {"statusCode": 200, "body": ""}


# --- Nightly run -------------------------------------------------------------------------------------------------


def planner(event: Mapping, context: object = None, deps: Deps | None = None) -> dict:
    """Cells to fetch tonight: every farm cell plus the fixed public-map cells, in batches for the Map states."""
    deps = deps or _aws_deps()
    night = _night(event, deps.clock())
    cells = sorted({c["cell_id"] for c in plan(deps.store)} | set(map_cells()))
    batches = [cells[i : i + BATCH] for i in range(0, len(cells), BATCH)]
    _log("planned", night=night.isoformat(), cells=len(cells), batches=len(batches))
    return {"night": night.isoformat(), "batches": batches}


def fetch_score(event: Mapping, context: object = None, deps: Deps | None = None) -> list[dict]:
    deps = deps or _aws_deps()
    out = fetch_score_cells(event["cells"], _night(event, deps.clock()), deps.store, deps.clock(), deps.get_json)
    _log("fetched", cells=len(out), failed=sum(1 for r in out if not r.get("ok")))
    return out


def _deliver(deps: Deps, farm, result, night: date, now: datetime) -> dict:
    """Send tonight's text, then the voice note for a frost alert. Records when and what was sent."""
    summary = result.summary()
    try:
        sent = _send_all(deps, result.outgoing)
    except BotApiError as exc:
        _log("notify_send_failed", code=exc.code)
        if exc.code == BLOCKED:
            deps.store.put_farm(replace(farm, active=False))
        return {**summary, "sent": False}
    summary["sent"] = True
    rec = next((a for a in deps.store.alerts_for(farm.farm_id) if a.night_date == night), None)
    if rec is None:
        return summary
    rec = replace(rec, sent_at=now, message_id=sent[0].get("message_id") if sent else None)
    deps.store.put_alert(rec)
    if rec.kind == Kind.ALERT.value and deps.polly is not None and deps.s3 is not None:
        try:
            key, _ = speak(rec.speech, farm.lang, rec.level, deps.polly, deps.s3, deps.bucket)
            call(deps.token(), send_audio(farm.chat_id, audio_link(deps.s3, deps.bucket, key)), deps.post)
            summary["voice"] = True
        except Exception as exc:  # the text alert already went out; a missing voice note must not fail the run
            _log("voice_failed", error=type(exc).__name__)
            summary["voice"] = False
    return summary


def notify(event: Mapping, context: object = None, deps: Deps | None = None) -> list[dict]:
    """Per batch of cells: decide for each farm in them, send, record. Returns summaries with no ids."""
    deps = deps or _aws_deps()
    now = deps.clock()
    night = _night(event, now)
    out = []
    for cid in event["cells"]:
        for farm in deps.store.farms_in_cell(cid):
            result = notify_farm(farm, deps.store, night, now)
            out.append(_deliver(deps, farm, result, night, now) if result.outgoing else result.summary())
    _log("notified", farms=len(out), sent=sum(1 for r in out if r.get("sent")))
    return out


METRICS = ("cells", "cells_failed", "farms", "alerts", "not_sure", "send_failed")


def summarise(event: Mapping, context: object = None, deps: Deps | None = None) -> dict:
    """Run report to logs, S3 and CloudWatch; tonight's public map (fixed map cells only) to S3."""
    deps = deps or _aws_deps()
    now = deps.clock()
    night = _night(event, now)
    report = run_report(night, _flat(event.get("fetched")), _flat(event.get("notified")), now)
    cells = [cn for cid in map_cells() if (cn := deps.store.get_cell_night(cid, night)) is not None]
    public = tonight_map(cells, night, note="Forecast cells of the frost belt; no farm data.")
    if deps.s3 is not None:
        for key, doc in ((f"runs/{night.isoformat()}.json", report), ("public/tonight.json", public)):
            deps.s3.put_object(
                Bucket=deps.bucket, Key=key, Body=json.dumps(doc).encode(), ContentType="application/json"
            )
    if deps.cloudwatch is not None:
        deps.cloudwatch.put_metric_data(
            Namespace="Paala", MetricData=[{"MetricName": m, "Value": report[m], "Unit": "Count"} for m in METRICS]
        )
    _log("run_report", **report)
    return report


# --- Morning follow-up and the dashboard API ---------------------------------------------------------------------


def morning(event: Mapping, context: object = None, deps: Deps | None = None) -> dict:
    """07:30 IST: ask farms that got an alert last night whether they saw frost."""
    deps = deps or _aws_deps()
    night = _night(event, deps.clock())  # before noon, "tonight" is still the night that began yesterday
    sent = failed = 0
    for o in morning_asks(deps.store, night):
        try:
            call(deps.token(), o, deps.post)
            sent += 1
        except BotApiError as exc:
            failed += 1
            _log("morning_send_failed", code=exc.code)
    _log("morning", night=night.isoformat(), sent=sent, failed=failed)
    return {"night": night.isoformat(), "sent": sent, "failed": failed}


def api(event: Mapping, context: object = None, deps: Deps | None = None) -> dict:
    deps = deps or _aws_deps()

    def read(key: str) -> bytes | None:
        try:
            return deps.s3.get_object(Bucket=deps.bucket, Key=key)["Body"].read()
        except Exception as exc:
            if str(getattr(exc, "response", {}).get("Error", {}).get("Code", "")) in ("NoSuchKey", "404"):
                return None
            raise

    return api_routes.route(event, read)
