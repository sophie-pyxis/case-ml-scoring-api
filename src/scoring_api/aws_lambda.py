"""Serve the same API from AWS Lambda, optional.

What it does: translates events of API Gateway for http_rules.py.
Who calls it: AWS Lambda, through `lambda_handler`; the tests against a local emulator.
What it returns: the dictionary that API Gateway turns into an HTTP response.

    API Gateway (IAM login) -> event -> client id, body -> http_rules.respond -> response
                                                              |
                                              KMS signs, DynamoDB stores
"""

# API Gateway sends some bodies as base64 text.
import base64

# binascii.Error is what a broken base64 text raises.
import binascii

# Lambda drops INFO lines unless the level is set.
import logging

# The environment names the table and the signing key.
import os

# The real clock of the container.
import time

# cache builds the parts once per container.
from functools import cache

# Events are nested dictionaries without types.
from typing import Any

# The shared HTTP rules.
from .http_rules import respond

# The weights travel inside the package.
from .model import Model

# The rules behind the API, and the shape of the signing function.
from .service import Mac, ScoringService

# The cloud store.
from .store_dynamo import DynamoStore


# The identity must stay the same between two calls of one client, or a retry would not match.
def client_of(event: dict[str, Any]) -> str | None:
    """Return a stable name for the IAM caller, or None."""
    # API Gateway fills this part only after it has checked the signature.
    iam = event.get("requestContext", {}).get("authorizer", {}).get("iam") or {}
    # An assumed role arrives as "ROLEID:session", and the session can change on every login.
    caller = str(iam.get("userId") or "").split(":")[0]
    # Account and caller together are unique.
    return f"{iam.get('accountId')}/{caller}" if caller else None


# KMS signs inside its own hardware, so the key never reaches this code.
def kms_mac(client: Any, key_id: str) -> Mac:
    """Return a signing function that calls AWS KMS."""

    # The rules see only this small function.
    def sign(message: bytes) -> bytes:
        """Return the HMAC-SHA-256 of a message."""
        # One network call per signature: the price of never holding the key.
        answer = client.generate_mac(KeyId=key_id, Message=message, MacAlgorithm="HMAC_SHA_256")
        # The type is spelled out because the library has none.
        mac: bytes = answer["Mac"]
        # 32 bytes, as from the local version.
        return mac

    # The function remembers client and key.
    return sign


# Kept apart from the handler, so tests can pass their own service.
def answer(service: ScoringService, event: dict[str, Any]) -> dict[str, object]:
    """Translate one event and one reply."""
    # A request without a body has no "body" field.
    raw = event.get("body") or ""
    # The flag says whether the text is base64.
    try:
        # validate=True refuses foreign characters instead of skipping them.
        body = base64.b64decode(raw, validate=True) if event.get("isBase64Encoded") else raw.encode(errors="replace")
    # Broken base64 is a client error, not a server error.
    except binascii.Error:
        # An empty body gets the normal 400 for bad JSON.
        body = b""
    # API Gateway sends header names in lower case.
    key = (event.get("headers") or {}).get("idempotency-key")
    # The verb is in the HTTP part of payload format 2.0.
    method = event["requestContext"]["http"]["method"]
    # The same rules as on the laptop.
    reply = respond(service, method, event["rawPath"], client_of(event), key, body)
    # Our headers and the content type travel together.
    headers = {"content-type": reply.media_type, **reply.headers}
    # The shape that API Gateway expects.
    return {"statusCode": reply.status, "headers": headers, "body": reply.text()}


# A container serves many requests; building once keeps them fast.
@cache
def _service() -> ScoringService:
    """Connect model, table and signing key; runs on the first request of a container."""
    # Imported here, so a laptop without boto3 can still import this module.
    import boto3

    # Without this line the request log would be empty.
    logging.getLogger().setLevel(logging.INFO)
    # The table name comes from the infrastructure code.
    store = DynamoStore(boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"]))
    # Only the id of the key is known here, never the key.
    mac = kms_mac(boto3.client("kms"), os.environ["MAC_KEY_ID"])
    # All parts together.
    return ScoringService(Model.load(), store, mac, time.time)


# The name in the Lambda configuration points here.
def lambda_handler(event: dict[str, Any], _context: object) -> dict[str, object]:
    """Answer one event."""
    # The first call builds the service; later calls reuse it.
    return answer(_service(), event)
