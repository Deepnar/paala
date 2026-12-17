"""The Lambda entry points, wired to a MemoryStore and fake Bot API, Polly and S3."""

import base64
import io
import json

from pipeline_fakes import NIGHT, NOW, fake_get_json, signed_up_farm

from common.grid import map_cells
from common.store import MemoryStore
from common.telegram import SECRET_HEADER
from handlers import aws

COLD = {(29.25, 75.75): -1.0}


class FakeBot:
    def __init__(self, fail_code=None):
        self.calls = []
        self.fail_code = fail_code

    def __call__(self, url, body):
        method = url.rsplit("/", 1)[1]
        self.calls.append((method, body))
        if self.fail_code:
            return {"ok": False, "error_code": self.fail_code, "description": "Forbidden: bot was blocked"}
        return {"ok": True, "result": {"message_id": len(self.calls)}}


class FakeS3:
    def __init__(self):
        self.objects = {}

    def head_object(self, Bucket, Key):
        if Key not in self.objects:
            err = Exception("not found")
            err.response = {"Error": {"Code": "404"}}
            raise err

    def put_object(self, Bucket, Key, Body, ContentType):
        self.objects[Key] = Body

    def get_object(self, Bucket, Key):
        if Key not in self.objects:
            err = Exception("no such key")
            err.response = {"Error": {"Code": "NoSuchKey"}}
            raise err
        return {"Body": io.BytesIO(self.objects[Key])}

    def generate_presigned_url(self, op, Params, ExpiresIn):
        return f"https://bucket.example/{Params['Key']}?sig=x"


class FakePolly:
    def __init__(self):
        self.calls = 0

    def synthesize_speech(self, **kw):
        self.calls += 1
        return {"AudioStream": io.BytesIO(b"ID3 fake mp3")}


class FakeCloudWatch:
    def __init__(self):
        self.data = []

    def put_metric_data(self, Namespace, MetricData):
        self.data.append((Namespace, MetricData))


def deps(store=None, bot=None, **kw):
    return aws.Deps(
        store=store or MemoryStore(),
        bucket="b",
        s3=kw.get("s3", FakeS3()),
        polly=kw.get("polly", FakePolly()),
        cloudwatch=FakeCloudWatch(),
        token=lambda: "TOKEN",
        webhook_secret=lambda: "s3cret",
        post=bot or FakeBot(),
        get_json=fake_get_json(COLD),
        clock=lambda: NOW,
    )


def run_state_machine(d):
    """What statemachine/nightly.asl.json does, step by step."""
    state = aws.planner({"night": NIGHT.isoformat()}, None, d)
    state["fetched"] = [aws.fetch_score({"night": state["night"], "cells": b}, None, d) for b in state["batches"]]
    state["notified"] = [aws.notify({"night": state["night"], "cells": b}, None, d) for b in state["batches"]]
    return state, aws.summarise(state, None, d)


def test_planner_adds_map_cells_and_batches():
    s = MemoryStore()
    s.put_farm(signed_up_farm(1))
    out = aws.planner({"night": NIGHT.isoformat()}, None, deps(s))
    cells = [c for b in out["batches"] for c in b]
    assert "29.25_75.75" in cells and set(map_cells()) <= set(cells)
    assert all(len(b) <= 50 for b in out["batches"])


def test_night_run_sends_text_then_voice_and_records_it():
    s = MemoryStore()
    s.put_farm(signed_up_farm(1))
    bot, s3 = FakeBot(), FakeS3()
    d = deps(s, bot, s3=s3)
    _, report = run_state_machine(d)
    assert [m for m, _ in bot.calls] == ["sendMessage", "sendAudio"]
    assert bot.calls[1][1]["audio"].startswith("https://bucket.example/audio/hi/")
    rec = s.alerts_for(signed_up_farm(1).farm_id)[0]
    assert rec.sent_at == NOW and rec.message_id == 1
    assert report["alerts"] == 1 and report["send_failed"] == 0
    tonight = json.loads(s3.objects["public/tonight.json"])
    assert len(tonight["cells"]) == len(map_cells())
    assert "29.25_75.75" not in {c["cell_id"] for c in tonight["cells"]}  # farm cells stay off the public map
    assert f"runs/{NIGHT.isoformat()}.json" in s3.objects
    assert "TOKEN" not in json.dumps(report)


def test_voice_is_cached_across_farms_with_the_same_message():
    s = MemoryStore()
    s.put_farm(signed_up_farm(1))
    s.put_farm(signed_up_farm(2))
    polly = FakePolly()
    run_state_machine(deps(s, polly=polly))
    assert polly.calls == 1


def test_blocked_bot_deactivates_farm_and_counts_failure():
    s = MemoryStore()
    f = signed_up_farm(1)
    s.put_farm(f)
    _, report = run_state_machine(deps(s, FakeBot(fail_code=403)))
    assert report["send_failed"] == 1
    assert not s.get_farm(f.farm_id).active


def test_webhook_rejects_wrong_secret():
    out = aws.webhook({"headers": {SECRET_HEADER: "nope"}, "body": "{}"}, None, deps())
    assert out["statusCode"] == 401


def test_webhook_answers_start_in_base64_body():
    bot = FakeBot()
    update = {"message": {"chat": {"id": 7, "type": "private"}, "text": "/start", "from": {"language_code": "hi"}}}
    event = {
        "headers": {SECRET_HEADER.lower(): "s3cret"},
        "body": base64.b64encode(json.dumps(update).encode()).decode(),
        "isBase64Encoded": True,
    }
    assert aws.webhook(event, None, deps(bot=bot))["statusCode"] == 200
    assert bot.calls and bot.calls[0][0] == "sendMessage" and bot.calls[0][1]["chat_id"] == 7


def test_webhook_ignores_bad_json():
    event = {"headers": {SECRET_HEADER: "s3cret"}, "body": "not json"}
    assert aws.webhook(event, None, deps())["statusCode"] == 200


def test_morning_asks_after_an_alert_night():
    s = MemoryStore()
    s.put_farm(signed_up_farm(1))
    run_state_machine(deps(s))
    bot = FakeBot()
    out = aws.morning({"night": NIGHT.isoformat()}, None, deps(s, bot))
    assert out == {"night": NIGHT.isoformat(), "sent": 1, "failed": 0}
    assert "inline_keyboard" in bot.calls[0][1]["reply_markup"]


def test_api_serves_published_json_and_404s_otherwise():
    s3 = FakeS3()
    d = deps(s3=s3)
    get = {"rawPath": "/api/tonight", "requestContext": {"http": {"method": "GET"}}}
    assert aws.api(get, None, d)["statusCode"] == 404
    s3.objects["public/tonight.json"] = b'{"cells": []}'
    ok = aws.api(get, None, d)
    assert ok["statusCode"] == 200 and json.loads(ok["body"]) == {"cells": []}
    assert aws.api({**get, "rawPath": "/api/farms/x"}, None, d)["statusCode"] == 404
    post = {"rawPath": "/api/tonight", "requestContext": {"http": {"method": "POST"}}}
    assert aws.api(post, None, d)["statusCode"] == 405


def test_bot_api_error_never_carries_the_token():
    import pytest

    from common.telegram import BotApiError, call, send_message

    with pytest.raises(BotApiError) as e:
        call("123:SECRET", send_message(1, "hi"), FakeBot(fail_code=400))
    assert "SECRET" not in str(e.value) and e.value.code == 400
