"""Prove the promises of the service on both databases.

What it does: sends difficult requests to the rules; most tests here failed on version 1.
Who calls it: pytest; the `service` fixture runs each test with SQLite and with DynamoDB.
What it returns: nothing; a failed assertion stops the CI.

    test -> ScoringService -> SQLite file or DynamoDB emulator -> assertion
"""

# Threads imitate retries at the same moment.
from concurrent.futures import ThreadPoolExecutor

# A UUID per decision, as a real client would create.
from uuid import UUID, uuid4

# pytest checks expected errors and runs one test with many inputs.
import pytest

# Shared parts of the tests.
from conftest import GOOD, Clock

# The named failures that clients rely on.
from scoring_api.errors import KeyReused, ScoreErased, ScoreNotFound

# The public model file, which an attacker also has.
from scoring_api.model import Model

# The rules under test.
from scoring_api.service import RETENTION_SECONDS, Record, ScoringService


# Shortens the tests: one decision by one client.
def _create(service: ScoringService, client: str = "a", key: UUID | None = None) -> Record:
    """Create a score with valid inputs."""
    # A new key means a new decision.
    return service.create(client, key or uuid4(), GOOD)[0]


# The basic promise comes first.
def test_a_score_can_be_created_and_read(service: ScoringService) -> None:
    """What was created is what is read."""
    # Create one score.
    record = _create(service)
    # Both databases must give back every field unchanged.
    assert service.read("a", record.id) == record


# Failed on version 1 for no case, and must never start to fail.
def test_a_retry_returns_the_first_score(service: ScoringService) -> None:
    """The same key and inputs give the same record, marked as a repeat."""
    # One decision has one key.
    key = uuid4()
    # The first request.
    first, repeated = service.create("a", key, GOOD)
    # It must be known as the first.
    assert not repeated
    # The network failed and the client asks again.
    assert service.create("a", key, GOOD) == (first, True)


# DEFECT of version 1: both clients got the same record.
def test_two_clients_may_use_the_same_key(service: ScoringService) -> None:
    """Keys belong to a client, not to the world."""
    # Two clients choose the same key by accident.
    key = uuid4()
    # Different ids mean different records.
    assert _create(service, "a", key).id != _create(service, "b", key).id


# DEFECT of version 1: the retry returned 201 with a dead score, and reading it gave 404.
def test_a_retry_after_90_days_gives_a_score_that_can_be_read(service: ScoringService, clock: Clock) -> None:
    """A dead record does not block its key."""
    # The same key now and in 90 days.
    key = uuid4()
    # The first decision.
    _create(service, key=key)
    # Move to the first second after the end.
    clock.now += RETENTION_SECONDS
    # Ask again with the old key.
    fresh, repeated = service.create("a", key, GOOD)
    # It counts as a new decision.
    assert not repeated
    # And it is visible, which failed before.
    assert service.read("a", fresh.id) == fresh


# DynamoDB may keep expired rows for days, so the service has to check the date.
def test_an_expired_score_is_hidden(service: ScoringService, clock: Clock) -> None:
    """A score is visible until its last second and not after."""
    # Its life of 90 days starts now.
    record = _create(service)
    # One second before the end.
    clock.now = record.expires_at - 1
    # The client can still read it.
    assert service.read("a", record.id) == record
    # The end itself.
    clock.now = record.expires_at
    # The same error as for an unknown id.
    with pytest.raises(ScoreNotFound):
        # The row may still be in the database.
        service.read("a", record.id)


# Hiding a wrong reuse would lose a request without any sign.
def test_a_key_with_other_inputs_is_refused(service: ScoringService) -> None:
    """One key cannot stand for two different requests."""
    # The key of the first decision.
    key = uuid4()
    # The first decision.
    _create(service, key=key)
    # The same key with another debt ratio.
    with pytest.raises(KeyReused):
        # The client has a bug and must hear about it.
        service.create("a", key, GOOD | {"debt_ratio": 0.9})


# DEFECT of version 1: any client could read any score.
def test_a_client_cannot_read_the_score_of_another(service: ScoringService) -> None:
    """A foreign id looks like an unknown id."""
    # Client a owns the score.
    record = _create(service, "a")
    # Client b knows the id, for example from a log.
    with pytest.raises(ScoreNotFound):
        # The answer must not say that the score exists.
        service.read("b", record.id)


# DEFECT of version 1: any client could delete any score.
def test_a_client_cannot_erase_the_score_of_another(service: ScoringService) -> None:
    """Erasing a foreign id changes nothing."""
    # Client a owns the score.
    record = _create(service, "a")
    # Client b tries to erase it.
    service.erase("b", record.id)
    # Client a still has it.
    assert service.read("a", record.id) == record


# DEFECT of version 1: a delayed retry stored the erased person again.
def test_a_late_retry_does_not_bring_back_an_erased_score(service: ScoringService) -> None:
    """Erased means erased, also for a retry that was still on its way."""
    # The key of the decision.
    key = uuid4()
    # The decision itself.
    record = _create(service, key=key)
    # The person asks to be forgotten.
    service.erase("a", record.id)
    # It is gone for readers.
    with pytest.raises(ScoreNotFound):
        # The empty record must not be visible.
        service.read("a", record.id)
    # And a retry does not create it again.
    with pytest.raises(ScoreErased):
        # The client gets a clear reason.
        _create(service, key=key)


# An erase must leave nothing about the person in the database.
def test_an_erased_record_holds_only_ids_and_dates(service: ScoringService) -> None:
    """Score, fingerprint and reasons are removed from the row itself."""
    # Create and erase.
    record = _create(service)
    # The row stays, to stop late retries.
    service.erase("a", record.id)
    # Look under the rules, into the store.
    kept = service._store.get("a", record.id)
    # The row must exist, or the test would prove nothing.
    assert kept is not None
    # Everything that says something about the person is empty.
    assert (kept.score, kept.fingerprint, kept.reasons) == (None, "", ())


# A client that sends an erase twice did nothing wrong.
def test_erasing_an_unknown_score_is_not_an_error(service: ScoringService) -> None:
    """The wish of the client is already true."""
    # Nobody ever created this id.
    unknown = str(uuid4())
    # No exception is the expected result.
    service.erase("a", unknown)
    # And no empty record appears in the database.
    assert service._store.get("a", unknown) is None


# Both requests see "nothing there" unless the check and the write are one step.
def test_simultaneous_retries_create_one_score(service: ScoringService) -> None:
    """Of many requests at the same moment, exactly one is the first."""
    # All threads use this key.
    key = uuid4()
    # Eight threads, sixteen requests.
    with ThreadPoolExecutor(max_workers=8) as pool:
        # The list waits for all of them.
        answers = list(pool.map(lambda _: service.create("a", key, GOOD), range(16)))
    # One request was the first.
    assert sum(not repeated for _, repeated in answers) == 1
    # And everybody got the same record.
    assert len({record for record, _ in answers}) == 1


# The dangerous moment, forced: another request writes between our check and our write.
def test_the_loser_of_a_race_gets_the_record_of_the_winner(service: ScoringService) -> None:
    """The store itself refuses the second write, whatever the rules saw before."""
    # The winner is already stored.
    winner = _create(service)
    # The loser prepared its own record, one second later.
    loser = Record("a", winner.id, winner.created_at + 1, winner.expires_at + 1, "other", 0.99, "x")
    # The store answers with the winner.
    assert service._store.put_if_free(loser, winner.created_at + 1) == winner


# DEFECT of version 1: the stored hash gave the income back in thousands of tries.
def test_the_fingerprint_changes_with_the_signing_key(service: ScoringService) -> None:
    """Without the key, the fingerprint of a guess never matches the stored one."""
    # A stored fingerprint.
    stored = _create(service).fingerprint
    # The attacker knows inputs, client and format, but has to invent a key.
    attacker = ScoringService(service.model, service._store, lambda message: message[:32].ljust(32), Clock())
    # The right inputs still give another fingerprint.
    assert attacker._sign("inputs", "a", service.model.validate(GOOD)).hex() != stored


# DEFECT of version 1: six decimals of the score gave the income back exactly.
def test_the_stored_score_does_not_reveal_the_income(service: ScoringService) -> None:
    """Hundreds of incomes fit the stored score, so it does not name one."""
    # What a thief would find.
    stored = _create(service).score
    # The model file is public.
    model = Model.load()
    # Incomes around the real one, in steps of one.
    guesses = [income for income in range(20_000) if round(model.score(GOOD | {"income_monthly": income}), 2) == stored]
    # One candidate would mean that the income is known.
    assert len(guesses) > 500


# Reasons with numbers would be another way to compute the inputs.
def test_no_input_value_is_stored(service: ScoringService) -> None:
    """No field of the record holds an input."""
    # A value that is easy to find in text.
    record, _ = service.create("a", uuid4(), GOOD | {"income_monthly": 4321.5})
    # Search the whole record.
    assert "4321" not in repr(record)
