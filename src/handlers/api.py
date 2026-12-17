"""Read-only HTTP API for the dashboard: GET /api/tonight and GET /api/backtest (PAALA_PLAN.md §2).

Both serve JSON the nightly run or the backtest already wrote to S3; nothing about any farm is served. `read`
returns an object's bytes or None when it is missing, so this stays testable without AWS.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping

ROUTES: dict[str, tuple[str, int]] = {  # path -> (S3 key, browser cache seconds)
    "/api/tonight": ("public/tonight.json", 300),
    "/api/backtest": ("public/backtest.json", 3600),
}

Read = Callable[[str], bytes | None]


def _response(status: int, body: bytes, cache_s: int = 0) -> dict:
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if cache_s:
        headers["Cache-Control"] = f"public, max-age={cache_s}"
    return {"statusCode": status, "headers": headers, "body": body.decode("utf-8")}


def _error(status: int, message: str) -> dict:
    return _response(status, json.dumps({"error": message}).encode())


def route(event: Mapping, read: Read) -> dict:
    """Answer an API Gateway HTTP API (payload 2.0) event."""
    method = (event.get("requestContext") or {}).get("http", {}).get("method", "GET")
    path = event.get("rawPath") or "/"
    if path not in ROUTES:
        return _error(404, "not found")
    if method != "GET":
        return _error(405, "method not allowed")
    key, cache_s = ROUTES[path]
    body = read(key)
    if body is None:
        return _error(404, "not published yet")
    return _response(200, body, cache_s)
