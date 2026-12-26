"""Prove that the laptop and the cloud adapter give the same answers.

What it does: sends the same requests through FastAPI and through the Lambda handler.
Who calls it: pytest; the `send` fixture runs each test once per adapter.
What it returns: nothing; a failed assertion stops the CI.

    test -> send -> FastAPI (key in X-API-Key) --+
                 -> Lambda event (IAM caller) ---+-> http_rules -> same status, same body
"""

# Lambda events may carry base64 text.
import base64

# Bodies are JSON text.
import json

# Callable is the type of the function that sends a request.
from collections.abc import Callable

# Path accepts Windows and Unix paths.
from pathlib import Path

# Any is the honest type for parsed JSON.
from typing import Any

# A UUID per decision.
from uuid import uuid4

# pytest finds the fixtures by their names.
import pytest

# A browser-like client that needs no open port.
from fastapi.testclient import TestClient

# Shared parts of the tests.
from conftest import GOOD, Clock

# The cloud adapter.
from scoring_api.aws_lambda import answer, client_of, kms_mac

# The limit that both adapters share.
from scoring_api.http_rules import MAX_BODY_BYTES

# The laptop adapter.
from scoring_api.local_app import build

# Real keys in a temporary folder.
from scoring_api.local_keys import load_or_create

# The model exactly as it is served.
from scoring_api.model import Model

# The rules behind both adapters.
from scoring_api.service import ScoringService

# One store is enough here; test_service.py covers both.
from scoring_api.store_sqlite import SqliteStore

# (status, headers, parsed body)
type Answer = tuple[int, dict[str, str], Any]
# method, path, client, key, raw body -> answer
type Send = Callable[..., Answer]


# An event as API Gateway sends it, reduced to the fields that are read.
def event(method: str, path: str, user: str | None, key: str | None, body: str) -> dict[str, Any]:
    """Build an API Gateway event, payload format 2.0."""
    # The session after the colon changes on every login.
    iam = {"accountId": "000000000000", "userId": f"{user}:{uuid4()}"} if user else None
    # Without IAM login there is no authorizer part.
    context: dict[str, Any] = {"http": {"method": method}} | ({"authorizer": {"iam": iam}} if iam else {})
    # Header names arrive in lower case.
    headers = {"idempotency-key": key} if key else {}
    # The fields that the handler reads.
    return {"rawPath": path, "requestContext": context, "headers": headers, "body": body}


# Every test that uses this fixture runs twice, once per adapter.
@pytest.fixture(params=["laptop", "lambda"])
def send(request: pytest.FixtureRequest, tmp_path: Path) -> Send:
    """Return a function that sends one request through one adapter."""
    # Keys of this test only.
    keys = load_or_create(tmp_path / "keys")
    # The same rules behind both adapters.
    service = ScoringService(Model.load(), SqliteStore(tmp_path / "s.db"), keys.mac, Clock())
    # The web application of the laptop.
    browser = TestClient(build(service, keys))

    # The laptop version of `send`.
    def laptop(method: str, path: str, client: str | None = "shop", key: str | None = None, body: str = "") -> Answer:
        """Send through FastAPI."""
        # The client key is in a file, as for a person with curl.
        headers = {"x-api-key": (tmp_path / "keys" / f"{client}.key").read_text()} if client else {}
        # The retry key is optional here, so the test can leave it out.
        headers |= {"idempotency-key": key} if key else {}
        # The test client calls the application directly.
        answered = browser.request(method, path, headers=headers, content=body)
        # An empty body becomes None.
        return answered.status_code, dict(answered.headers), answered.json() if answered.content else None

    # The cloud version of `send`.
    def cloud(method: str, path: str, client: str | None = "shop", key: str | None = None, body: str = "") -> Answer:
        """Send through the Lambda handler."""
        # The handler is a plain function.
        result: dict[str, Any] = answer(service, event(method, path, client, key, body))
        # An empty body becomes None.
        return result["statusCode"], result["headers"], json.loads(result["body"]) if result["body"] else None

    # The parameter chooses the adapter.
    return laptop if request.param == "laptop" else cloud


# A valid body as text.
BODY = json.dumps({"features": GOOD})


# One story through all routes.
def test_create_repeat_read_and_erase(send: Send) -> None:
    """The four things a client does, in order."""
    # One decision has one key.
    key = str(uuid4())
    # The first request.
    status, headers, created = send("POST", "/scores", key=key, body=BODY)
    # Created, and marked as the first.
    assert (status, headers["idempotency-replayed"]) == (201, "false")
    # A person can read why the risk went up.
    assert created["reasons"][0]["reason"].startswith("Shorter history")
    # The network failed, so the client repeats the request.
    status, headers, repeated = send("POST", "/scores", key=key, body=BODY)
    # Same status and body, only the header differs.
    assert (status, headers["idempotency-replayed"], repeated) == (201, "true", created)
    # Reading gives the same content.
    assert send("GET", f"/scores/{created['id']}")[::2] == (200, created)
    # Another client sees nothing.
    assert send("GET", f"/scores/{created['id']}", client="bank-app")[0] == 404
    # The owner erases the score.
    assert send("DELETE", f"/scores/{created['id']}")[::2] == (204, None)
    # It is gone.
    assert send("GET", f"/scores/{created['id']}")[0] == 404
    # And a late retry does not bring it back.
    assert send("POST", "/scores", key=key, body=BODY)[0] == 410


# Without a login there is no owner, so nothing else may happen.
def test_an_unknown_caller_gets_a_401(send: Send) -> None:
    """The answer says how to repair the request."""
    # No key and no IAM identity.
    status, headers, body = send("POST", "/scores", client=None, key=str(uuid4()), body=BODY)
    # RFC 9457 names the media type of errors.
    assert (status, headers["content-type"]) == (401, "application/problem+json")
    # The detail is for a person.
    assert "client key" in body["detail"]


# DEFECT of version 1: a counter such as "1" was accepted and soon used twice.
@pytest.mark.parametrize("key", [None, "1", "order-1"])
def test_the_retry_key_must_be_a_uuid(send: Send, key: str | None) -> None:
    """A missing or weak key is refused before anything is stored."""
    # The rest of the request is fine.
    status, _, body = send("POST", "/scores", key=key, body=BODY)
    # The message names the header.
    assert status == 400 and "idempotency-key" in body["detail"]


# Each case is a body that a program can really send.
@pytest.mark.parametrize(
    # The raw text of the body.
    "body",
    # One wrong body per line.
    [
        # Nothing at all.
        "",
        # Text that is not JSON.
        "not json",
        # JSON, but not an object.
        "[]",
        # The field is missing.
        "{}",
        # Very deep nesting tries to exhaust the parser.
        "[" * 8000,
        # DEFECT of version 1: 5,000 digits gave a 500.
        '{"features": {"income_monthly": ' + "9" * 5000 + "}}",
        # DEFECT of version 1: the second debt_ratio won in silence.
        BODY.replace('"debt_ratio"', '"debt_ratio": 9, "debt_ratio"'),
    ],
    # Short names, because the bodies are long.
    ids=["empty", "text", "list", "no-field", "deep", "huge-number", "same-name-twice"],
)
# One test runs for each body above.
def test_a_bad_body_is_a_400(send: Send, body: str) -> None:
    """A mistake of the client is never a server error."""
    # The rest of the request is fine.
    assert send("POST", "/scores", key=str(uuid4()), body=body)[0] == 400


# Parsing costs time, so size is checked first.
def test_a_large_body_is_a_413(send: Send) -> None:
    """One byte over the limit is refused."""
    # Spaces are valid JSON, so only the size is wrong.
    body = BODY.ljust(MAX_BODY_BYTES + 1)
    # The limit itself would be accepted.
    assert send("POST", "/scores", key=str(uuid4()), body=body)[0] == 413


# A list of all scores would be the best target of the service.
def test_there_is_no_list_of_scores(send: Send) -> None:
    """The route does not exist, and neither does an id in another format."""
    # FastAPI answers 405 for a known path with another verb; both mean "no".
    assert send("GET", "/scores")[0] in (404, 405)
    # Not a UUID, so it cannot exist.
    assert send("GET", "/scores/1")[0] == 404


# Logs are copied and kept longer than the database.
def test_the_log_holds_no_personal_data(send: Send, caplog: pytest.LogCaptureFixture) -> None:
    """Neither inputs nor score nor id are written."""
    # Collect the normal lines too.
    caplog.set_level("INFO", logger="scoring")
    # A value that is easy to find in text.
    body = json.dumps({"features": GOOD | {"income_monthly": 4321.5}})
    # One good request.
    _, _, created = send("POST", "/scores", key=str(uuid4()), body=body)
    # And one that puts the id into the path.
    send("GET", f"/scores/{created['id']}")
    # The line exists, or the test would prove nothing.
    assert '"status": 201' in caplog.text
    # None of the three is in it.
    assert "4321" not in caplog.text and created["id"] not in caplog.text and str(created["score"]) not in caplog.text


# A fault of ours must not show its inside to the client.
def test_an_internal_error_reveals_nothing(tmp_path: Path) -> None:
    """The client gets a 500 with no detail."""
    # Keys of this test only.
    keys = load_or_create(tmp_path)

    # A signing function that fails, as when KMS cannot be reached.
    def broken(_: bytes) -> bytes:
        """Fail in the middle of a request."""
        # The text must not reach the client.
        raise ConnectionError("key service at 10.0.0.1 is down")

    # Everything else is real.
    service = ScoringService(Model.load(), SqliteStore(tmp_path / "s.db"), broken, Clock())
    # The adapter does not matter here.
    result = answer(service, event("POST", "/scores", "a", str(uuid4()), BODY))
    # Our fault, and nothing about it.
    assert result["statusCode"] == 500 and "10.0.0.1" not in str(result["body"])
    # The keys object is used, so the folder was really set up.
    assert keys.client(None) is None


# DEFECT of version 1: broken base64 gave a 500.
@pytest.mark.parametrize(("body", "status"), [(base64.b64encode(BODY.encode()).decode(), 201), ("abc", 400)])
def test_lambda_reads_base64(body: str, status: int, service: ScoringService) -> None:
    """API Gateway may encode the body; a broken one is a client error."""
    # Mark the body as encoded.
    encoded = event("POST", "/scores", "a", str(uuid4()), body) | {"isBase64Encoded": True}
    # The good one is created, the broken one refused.
    assert answer(service, encoded)["statusCode"] == status


# A role gets a new session name on each login; the client is still the same.
def test_an_aws_caller_keeps_its_name_between_sessions() -> None:
    """Without this, a retry after a new login would create a second score."""
    # Two logins of one role.
    first, second = event("GET", "/", "ROLE", None, ""), event("GET", "/", "ROLE", None, "")
    # Same name both times.
    assert client_of(first) == client_of(second) == "000000000000/ROLE"


# In the cloud the signing key stays inside KMS.
def test_kms_signs_the_same_message_the_same_way(aws_url: str) -> None:
    """The cloud signature is stable and has 32 bytes, like the local one."""
    # Loaded after the wall in conftest.py is up.
    import boto3

    # The emulator plays KMS.
    kms = boto3.client("kms", endpoint_url=aws_url)
    # The same kind of key as in infra/main.tf.
    created = kms.create_key(KeyUsage="GENERATE_VERIFY_MAC", KeySpec="HMAC_256")
    # The function that the rules receive.
    mac = kms_mac(kms, created["KeyMetadata"]["KeyId"])
    # Stable, or no retry would ever match.
    assert mac(b"a") == mac(b"a") != mac(b"b")
    # The size that the id is cut from.
    assert len(mac(b"a")) == 32


# The contract is what other teams build on.
def test_the_contract_names_every_input(tmp_path: Path) -> None:
    """The OpenAPI document and the console come from the same application."""
    # Keys of this test only.
    keys = load_or_create(tmp_path)
    # The store is not used by these routes.
    app = build(ScoringService(Model.load(), SqliteStore(tmp_path / "s.db"), keys.mac, Clock()), keys)
    # A client without any key.
    browser = TestClient(app)
    # The contract is public.
    schema = browser.get("/openapi.json").json()["paths"]["/scores"]["post"]["requestBody"]
    # Every input of the model is required.
    assert set(GOOD) == set(schema["content"]["application/json"]["schema"]["properties"]["features"]["required"])
    # The console loads and may use only its own files.
    assert "default-src 'self'" in browser.get("/").headers["content-security-policy"]
    # Both parts of the console exist in the package.
    assert browser.get("/console.js").status_code == browser.get("/console.css").status_code == 200
