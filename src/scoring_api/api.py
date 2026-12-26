"""HTTP behaviour, free of AWS: takes an API Gateway v2 event and returns a response."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import time
import uuid

from .model import InvalidInput, Model
from .store import ScoreStore

log = logging.getLogger("scoring")
RETENTION_SECONDS = 90 * 24 * 3600


class ScoringApi:
    def __init__(self, model: Model, store: ScoreStore, clock=time.time) -> None:
        self.model, self.store, self.clock = model, store, clock
        self.routes = {
            "POST /scores": self.create,
            "GET /scores/{id}": self.read,
            "DELETE /scores/{id}": self.remove,
        }

    def handle(self, event: dict) -> dict:
        started = time.perf_counter()
        route = event.get("routeKey", "")
        try:
            action = self.routes.get(route)
            status, body = action(event) if action else (404, {"error": "route not found"})
        except InvalidInput as error:
            status, body = 400, {"error": str(error)}
        except Exception:
            log.exception("unhandled error")
            status, body = 500, {"error": "internal error"}
        elapsed = round((time.perf_counter() - started) * 1000, 1)
        # No feature values here: logs outlive the 90-day retention of the table.
        log.info(
            json.dumps(
                {"route": route, "status": status, "ms": elapsed, "model": self.model.version}
            )
        )
        response = {"statusCode": status, "headers": {"content-type": "application/json"}}
        return response if body is None else response | {"body": json.dumps(body)}

    def create(self, event: dict) -> tuple[int, dict]:
        raw = event.get("body") or ""
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8", "replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as error:
            raise InvalidInput("the body is not valid JSON") from error
        if not isinstance(payload, dict):
            raise InvalidInput("the body must be an object")
        values = self.model.validate(payload.get("features"))
        request_hash = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
        retry_key = (event.get("headers") or {}).get("idempotency-key")
        score_id = uuid.uuid5(uuid.NAMESPACE_URL, retry_key) if retry_key else uuid.uuid4()
        now = int(self.clock())
        stored = self.store.add(
            {
                "id": str(score_id),
                "score": round(self.model.score(values), 6),
                "model_version": self.model.version,
                "request_hash": request_hash,
                "created_at": now,
                "expires_at": now + RETENTION_SECONDS,
            }
        )
        if stored["request_hash"] != request_hash:
            return 409, {"error": "this idempotency-key was used with other features"}
        return 201, self._public(stored)

    def read(self, event: dict) -> tuple[int, dict]:
        item = self.store.get(event["pathParameters"]["id"])
        # DynamoDB can take days to remove expired items, so the API checks as well.
        if item is None or item["expires_at"] <= self.clock():
            return 404, {"error": "score not found"}
        return 200, self._public(item)

    def remove(self, event: dict) -> tuple[int, None]:
        self.store.delete(event["pathParameters"]["id"])
        return 204, None

    @staticmethod
    def _public(item: dict) -> dict:
        return {name: item[name] for name in ("id", "score", "model_version", "created_at")}
