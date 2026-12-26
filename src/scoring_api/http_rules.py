"""One set of HTTP rules for the laptop and for the cloud.

What it does: reads method, path, headers and body, calls the rules, and picks the status code.
Who calls it: local_app.py (FastAPI) and aws_lambda.py; neither has rules of its own.
What it returns: a `Reply` with status, headers and a body ready for JSON.

    request -> client known? -> route -> service -> Reply 201 / 200 / 204
                   no -> 401     |          |
                                 404        +-- named error -> STATUS -> 400 / 404 / 409 / 410
"""

# JSON is the format of requests and responses.
import json

# Logs go to the standard output, where a laptop and Lambda both collect them.
import logging

# perf_counter measures durations and never jumps with the wall clock.
import time

# Mapping promises that the headers are only read.
from collections.abc import Mapping

# A reply is plain data, so each adapter can translate it.
from dataclasses import dataclass, field

# HTTPStatus gives the official name of each code.
from http import HTTPStatus

# UUID also checks the format of keys and ids.
from uuid import UUID

# The named failures and what the client must do about them.
from .errors import InvalidInput, KeyReused, ScoreErased, ScoreNotFound, ScoringError

# The rules behind the routes.
from .service import ScoringService

# One logger with a fixed name, so an operator can filter it.
log = logging.getLogger("scoring")
# A valid request has fewer than 200 bytes; 8 KiB stops a flood of data early.
MAX_BODY_BYTES = 8 * 1024
# The only place where failures become numbers.
STATUS: dict[type[ScoringError], int] = {
    # The client can repair the request.
    InvalidInput: 400,
    # Missing, expired or owned by somebody else.
    ScoreNotFound: 404,
    # The key already has another meaning.
    KeyReused: 409,
    # It existed and will not come back.
    ScoreErased: 410,
}


# Frozen, because a reply must not change after it was logged.
@dataclass(frozen=True)
class Reply:
    """An HTTP answer that no framework has touched yet."""

    # The status code tells the client what to do next.
    status: int
    # Content for the client; None means an empty body.
    body: Mapping[str, object] | None = None
    # Extra headers beside the content type.
    headers: Mapping[str, str] = field(default_factory=dict)

    # The media type depends on the kind of answer.
    @property
    def media_type(self) -> str:
        """Return the content type of the body."""
        # RFC 9457 defines one format for errors in all HTTP APIs.
        return "application/problem+json" if self.status >= 400 else "application/json"

    # Both adapters need the same text.
    def text(self) -> str:
        """Return the body as JSON text."""
        # An empty body is an empty text, not the word "null".
        return "" if self.body is None else json.dumps(self.body, separators=(",", ":"))


# Errors have one shape, so a client needs one piece of code to read them.
def _problem(status: int, detail: str) -> Reply:
    """Build an error answer in the format of RFC 9457."""
    # The title is the standard phrase; the detail is ours.
    return Reply(status, {"title": HTTPStatus(status).phrase, "status": status, "detail": detail})


# json.loads would keep the last of two equal names and drop the first in silence.
def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Refuse an object that holds one name twice."""
    # Later pairs overwrite earlier ones here.
    result = dict(pairs)
    # A shorter result means that something was overwritten.
    if len(result) != len(pairs):
        # Two values for one input: nobody can know which one was meant.
        raise InvalidInput("a name appears twice in the body")
    # Every name was unique.
    return result


# The body is text from a stranger until this function has read it.
def _features(body: bytes) -> object:
    """Return the `features` field of a JSON body."""
    # Several different failures can come out of one line of parsing.
    try:
        # The hook sees every object, also nested ones.
        payload = json.loads(body, object_pairs_hook=_unique)
    # ValueError covers bad JSON, bad UTF-8 and numbers with thousands of digits.
    except (ValueError, RecursionError) as error:
        # The original error stays attached for the log.
        raise InvalidInput("the body is not valid JSON") from error
    # A list or a number is valid JSON but not a request.
    if not isinstance(payload, dict):
        # The message names the shape that was expected.
        raise InvalidInput("the body must be an object")
    # A missing field becomes None, which the model refuses with a clear message.
    return payload.get("features")


# The key comes from the client, so its format is checked here.
def _key(text: str | None) -> UUID:
    """Read the retry key, or explain what a good key looks like."""
    # A missing value and a bad value need the same repair.
    try:
        # UUID() accepts 32 hexadecimal digits, with or without dashes.
        return UUID(text or "")
    # The library raises ValueError for any other text.
    except ValueError as error:
        # A counter such as "1" repeats sooner or later; a random UUID does not.
        raise InvalidInput("the idempotency-key header must be a UUID, new for each decision") from error


# The routes: three verbs on one kind of thing.
def _route(service: ScoringService, method: str, path: str, client: str, key: str | None, body: bytes) -> Reply:
    """Call the use case that belongs to the method and the path."""
    # "/scores/abc" becomes ["scores", "abc"].
    parts = path.strip("/").split("/")
    # Create a score.
    if (method, parts) == ("POST", ["scores"]):
        # The key is required: without it a retry would create a second decision.
        record, repeated = service.create(client, _key(key), _features(body))
        # The header lets the client see that this was a repeat; the body is the same.
        return Reply(201, service.public(record), {"idempotency-replayed": str(repeated).lower()})
    # The other two routes need an id.
    if len(parts) == 2 and parts[0] == "scores" and method in ("GET", "DELETE"):
        # An id in another format cannot exist, so it is simply not found.
        try:
            # str() gives the one spelling used in the store.
            score_id = str(UUID(parts[1]))
        # The text was not a UUID.
        except ValueError as error:
            # The same answer as for an unknown id.
            raise ScoreNotFound("score not found") from error
        # Read one score.
        if method == "GET":
            # The service checks owner and expiry.
            return Reply(200, service.public(service.read(client, score_id)))
        # Erase one score.
        service.erase(client, score_id)
        # 204 has no body; it is the same for a known and an unknown id.
        return Reply(204)
    # There is no route that lists scores, on purpose (docs/adr/0004).
    return _problem(404, "route not found")


# The only function that the adapters call.
def respond(
    # The rules, already connected to a store.
    service: ScoringService,
    # The HTTP verb in capitals.
    method: str,
    # The path without the query part.
    path: str,
    # The authenticated caller, or None when nobody was recognised.
    client: str | None,
    # The value of the idempotency-key header, or None.
    key: str | None,
    # The raw bytes of the request body.
    body: bytes,
) -> Reply:
    """Answer one request and write one log line."""
    # Measure the whole request.
    started = time.perf_counter()
    # Every failure must end as a reply, never as a broken connection.
    try:
        # Unknown callers learn nothing else.
        if client is None:
            # The adapter could not prove who is calling.
            reply = _problem(401, "send a valid client key")
        # Size is checked before parsing, because parsing is what costs.
        elif len(body) > MAX_BODY_BYTES:
            # The limit is part of the message.
            reply = _problem(413, f"the body may have at most {MAX_BODY_BYTES} bytes")
        # The normal case.
        else:
            # Find the route and run it.
            reply = _route(service, method, path, client, key, body)
    # Expected failures have a status in the table.
    except ScoringError as error:
        # Our own messages hold names and limits, never input values.
        reply = _problem(STATUS[type(error)], str(error))
    # Anything else is our fault; the wide net is right only at this outer border.
    except Exception:
        # The stack trace is for us, not for the client.
        log.exception("unhandled error")
        # No detail leaves the service.
        reply = _problem(500, "internal error")
    # Milliseconds with one decimal are enough to see a slow request.
    elapsed = round((time.perf_counter() - started) * 1000, 1)
    # The path would hold the score id, so only its first part is logged.
    known = path.strip("/").split("/")[0] == "scores"
    # An unknown path is text from a stranger, so it is not repeated either.
    route = f"{method} /scores" if known else "other"
    # One JSON line per request; inputs and scores never appear in it.
    line = {"route": route, "status": reply.status, "ms": elapsed, "model": service.model.version}
    # Log tools read JSON without extra rules.
    log.info(json.dumps(line))
    # Hand the answer to the adapter.
    return reply
