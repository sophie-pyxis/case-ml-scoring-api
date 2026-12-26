"""The rules of the service, with no web framework, no database and no cloud.

What it does: scores a request once, answers its retries, hides other clients' scores, erases.
Who calls it: http_rules.py, which serves both the laptop and AWS Lambda.
What it returns: a `Record` with the score, or one of the named errors from errors.py.

    create(client, key, features)
        validate -> score -> store.put_if_free --- free ----> new record
                                   |
                                   +--- taken: same inputs? -> first record again
                                   |           other inputs? -> KeyReused
                                   +--- erased ------------> ScoreErased
"""

# compare_digest compares two texts without revealing where they differ.
import hmac

# JSON gives one exact text for a set of values.
import json

# Callable describes the clock, which tests replace.
from collections.abc import Callable, Mapping

# Records are plain data that any store can save.
from dataclasses import dataclass

# Protocol describes the store by its methods, not by a parent class.
from typing import Protocol

# UUID is the standard format for ids that must never repeat.
from uuid import UUID

# The named failures of this service.
from .errors import KeyReused, ScoreErased, ScoreNotFound

# The model is passed in, so a test can use a tiny one.
from .model import Model

# Ninety days: long enough for a complaint, short enough to limit a leak.
RETENTION_SECONDS = 90 * 24 * 3600
# Two decimals: with six, the score alone gives the income back (docs/adr/0007).
SCORE_DECIMALS = 2


# This is everything the service remembers about a request; no input value is in it.
@dataclass(frozen=True)
class Record:
    """A stored score. After an erase only the ids and the dates are left."""

    # The owner; part of the storage key, so another client cannot even look it up.
    client: str
    # Public id of the score.
    id: str
    # When it was created, in seconds since 1970.
    created_at: int
    # When it stops being visible.
    expires_at: int
    # Proof that a retry carries the same inputs; empty after an erase.
    fingerprint: str = ""
    # Rounded probability; None means erased.
    score: float | None = None
    # The weights that produced the score.
    model_version: str = ""
    # Names of the factors that raised the risk, strongest first.
    reasons: tuple[str, ...] = ()


# An HMAC is a hash with a key. The rules only call it, so the key can live in a file or inside AWS KMS.
type Mac = Callable[[bytes], bytes]


# A port is the shape the rules need; an adapter is the code that fits it.
class ScoreStore(Protocol):
    """What the rules ask from any database."""

    # One atomic step: "look, then write" would let two retries both write.
    def put_if_free(self, record: Record, now: int) -> Record | None:
        """Save and return None, or return the live record that already has this id."""
        # A protocol has no body; the adapters have it.
        ...

    # The client is part of the question, so ownership cannot be forgotten.
    def get(self, client: str, score_id: str) -> Record | None:
        """Return the record of this client, even when it has expired."""
        # A protocol has no body; the adapters have it.
        ...

    # Erasing keeps an empty record, so a late retry finds it.
    def erase(self, client: str, score_id: str) -> None:
        """Remove score, fingerprint and reasons; do nothing when there is no record."""
        # A protocol has no body; the adapters have it.
        ...


# The class holds what stays the same between requests.
class ScoringService:
    """Create, read and erase scores for authenticated clients."""

    # Everything from outside comes in here, so tests need no patches.
    def __init__(self, model: Model, store: ScoreStore, mac: Mac, clock: Callable[[], float]) -> None:
        """Keep the parts that stay the same between requests."""
        # The weights and the input rules.
        self.model = model
        # Private, because only the rules may talk to the store.
        self._store = store
        # The keyed hash; the rules never see its key.
        self._mac = mac
        # The clock is a function, so a test can jump 90 days.
        self._clock = clock

    # One keyed hash serves two purposes, kept apart by the first item of the list.
    def _sign(self, *parts: object) -> bytes:
        """Return a keyed hash of a list of parts."""
        # A JSON list keeps the borders between parts: ["ab","c"] differs from ["a","bc"].
        text = json.dumps(parts, sort_keys=True, separators=(",", ":"))
        # The same parts always give the same 32 bytes.
        return self._mac(text.encode())

    # The main use case.
    def create(self, client: str, key: UUID, inputs: object) -> tuple[Record, bool]:
        """Score once per client and key; the flag says whether this was a retry."""
        # Bad inputs stop here, before anything is stored.
        values = self.model.validate(inputs)
        # The client is inside the hash, so two clients with one key get two ids.
        score_id = str(UUID(bytes=self._sign("id", client, str(key))[:16], version=4))
        # One reading of the clock, so both dates agree.
        now = int(self._clock())
        # The record is complete before the store sees it.
        fresh = Record(
            # The owner of the score.
            client=client,
            # The same key gives the same id, which is how a retry is noticed.
            id=score_id,
            # The start of the 90 days.
            created_at=now,
            # The end of the 90 days.
            expires_at=now + RETENTION_SECONDS,
            # The inputs themselves are never stored, only this keyed hash.
            fingerprint=self._sign("inputs", client, values).hex(),
            # Rounded before storing, so the exact value exists nowhere.
            score=round(self.model.score(values), SCORE_DECIMALS),
            # Needed to explain the score after the next release.
            model_version=self.model.version,
            # Names only, for the same reason as the rounding.
            reasons=self.model.reasons(values),
        )
        # The store decides in one step whether this id is free.
        existing = self._store.put_if_free(fresh, now)
        # Nothing was there: this is the first request.
        if existing is None:
            # False means "not a retry".
            return fresh, False
        # An erased score stays erased, even when a delayed retry arrives.
        if existing.score is None:
            # The client gets a clear answer instead of a new score.
            raise ScoreErased("this score was erased; use a new key for a new score")
        # compare_digest takes the same time for any difference, so timing reveals nothing.
        if not hmac.compare_digest(existing.fingerprint, fresh.fingerprint):
            # The first score is kept; the client must fix its key.
            raise KeyReused("this idempotency-key was already used with other features")
        # True means "you have seen this answer before".
        return existing, True

    # Reading never changes anything.
    def read(self, client: str, score_id: str) -> Record:
        """Return a visible score of this client, or raise ScoreNotFound."""
        # The store answers only for this client.
        record = self._store.get(client, score_id)
        # Databases delete expired rows late (DynamoDB can take days), so the date is checked here.
        if record is None or record.score is None or record.expires_at <= self._clock():
            # One message for missing, expired, erased and "belongs to somebody else".
            raise ScoreNotFound("score not found")
        # Visible and owned by the caller.
        return record

    # Erasing twice is fine: the wish of the client is already true.
    def erase(self, client: str, score_id: str) -> None:
        """Erase a score of this client; other clients' scores are never touched."""
        # The client is part of the key, so a foreign id matches nothing.
        self._store.erase(client, score_id)

    # The response is built in one place, so both adapters answer the same.
    def public(self, record: Record) -> Mapping[str, object]:
        """Return the fields that a client may see."""
        # The fingerprint and the client name stay inside.
        return {
            # Needed to read or erase the score later.
            "id": record.id,
            # Probability of late payment, two decimals.
            "score": record.score,
            # Sentences that a person can read.
            "reasons": self.model.explain(record.reasons),
            # Which weights were used.
            "model_version": record.model_version,
            # Dates let the client plan its own storage.
            "created_at": record.created_at,
            # After this moment the id answers 404.
            "expires_at": record.expires_at,
        }
