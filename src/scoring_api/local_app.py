"""Serve the API on a laptop with FastAPI.

What it does: translates FastAPI requests for http_rules.py and serves the small web console.
Who calls it: __main__.py, which starts it on http://127.0.0.1:8000.
What it returns: a FastAPI application.

    browser or curl -> FastAPI -> X-API-Key -> client name -> http_rules.respond -> JSON
                          |
                          +-> GET / -> web/index.html
"""

# Path finds the console files next to this module.
from pathlib import Path

# FastAPI gives the server interface and the machine-readable contract.
from fastapi import FastAPI, Request, Response

# The rules are synchronous, so they run in a thread and never block other requests.
from fastapi.concurrency import run_in_threadpool

# Files of the console are sent as they are.
from fastapi.responses import FileResponse

# The shared HTTP rules and the size limit.
from .http_rules import MAX_BODY_BYTES, respond

# Recognises clients by their key.
from .local_keys import Keys

# The model describes its own inputs for the contract.
from .model import Model

# The rules behind the API.
from .service import ScoringService

# The console is part of the package.
WEB = Path(__file__).with_name("web")
# Nothing may come from outside (data: is the empty icon), and no other site may show the console in a frame.
POLICY = "default-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


# The contract is built from the model, so the two cannot disagree.
def _request_schema(model: Model) -> dict[str, object]:
    """Describe the body of POST /scores in OpenAPI terms."""
    # Name, type and range of each input.
    fields = {f.name: {"type": "number", "minimum": f.minimum, "maximum": f.maximum} for f in model.features}
    # All inputs are required and no other is allowed.
    features = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    # The outer object with its single field.
    body = {"type": "object", "properties": {"features": features}, "required": ["features"]}
    # The header that makes a retry safe.
    key = {"name": "idempotency-key", "in": "header", "required": True, "schema": {"type": "string", "format": "uuid"}}
    # OpenAPI wants the schema under the media type.
    return {"requestBody": {"required": True, "content": {"application/json": {"schema": body}}}, "parameters": [key]}


# Reading piece by piece stops a huge upload before it fills the memory.
async def _body(request: Request) -> bytes:
    """Read the body, but never much more than the limit."""
    # The pieces are joined here.
    body = b""
    # The server hands over the body in pieces.
    async for piece in request.stream():
        # Keep what arrived so far.
        body += piece
        # One byte over the limit is enough to know the answer.
        if len(body) > MAX_BODY_BYTES:
            # http_rules turns the size into a 413.
            break
    # Complete, or just over the limit.
    return body


# A factory instead of a global, so each test gets its own application.
def build(service: ScoringService, keys: Keys) -> FastAPI:
    """Connect the rules and the keys to a web application."""
    # The default documentation pages load scripts from a CDN, so they are switched off.
    app = FastAPI(title="Scoring API", version=service.model.version, docs_url=None, redoc_url=None)

    # One function serves all routes, because the rules are in http_rules.
    async def handle(request: Request) -> Response:
        """Translate one request and one reply."""
        # The key says who is calling.
        client = keys.client(request.headers.get("x-api-key"))
        # Read the body with a limit.
        body = await _body(request)
        # The header that identifies a retry.
        key = request.headers.get("idempotency-key")
        # The database call blocks, so it leaves the event loop.
        reply = await run_in_threadpool(respond, service, request.method, request.url.path, client, key, body)
        # Copy the reply into the type that FastAPI sends.
        return Response(reply.text(), reply.status, dict(reply.headers), reply.media_type)

    # The schema goes into /openapi.json, where other teams read it.
    contract = _request_schema(service.model)
    # Create a score.
    app.add_api_route("/scores", handle, methods=["POST"], status_code=201, openapi_extra=contract)
    # Read; an own name keeps the contract free of duplicates.
    app.add_api_route("/scores/{score_id}", handle, methods=["GET"], operation_id="read_score")
    # Erase; 204 has no body.
    app.add_api_route("/scores/{score_id}", handle, methods=["DELETE"], operation_id="erase_score", status_code=204)

    # The console is three fixed files, so no path from outside ever reaches the disk.
    def page(name: str) -> FileResponse:
        """Send one file of the console with strict security headers."""
        # nosniff stops the browser from guessing another type.
        headers = {"content-security-policy": POLICY, "x-content-type-options": "nosniff"}
        # FastAPI picks the media type from the file name.
        return FileResponse(WEB / name, headers=headers)

    # The start page of the console.
    app.add_api_route("/", lambda: page("index.html"), include_in_schema=False)
    # The behaviour of the console.
    app.add_api_route("/console.js", lambda: page("console.js"), include_in_schema=False)
    # The look of the console.
    app.add_api_route("/console.css", lambda: page("console.css"), include_in_schema=False)
    # Ready to be served.
    return app
