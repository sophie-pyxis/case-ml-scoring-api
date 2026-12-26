"""Shared parts of the tests, and the wall between the tests and any real cloud account.

What it does: hides real AWS credentials, starts one local emulator, builds a service per test.
Who calls it: pytest, before the first test and for each fixture that a test names.
What it returns: fixtures: `clock`, `store` (both databases), `service`.

    start -> fake credentials -> emulator on 127.0.0.1 -> store[sqlite], store[dynamodb] -> test
"""

# The environment is changed before any AWS library is loaded.
import os

# Fixtures that clean up after themselves are iterators.
from collections.abc import Iterator

# Path accepts Windows and Unix paths.
from pathlib import Path

# A new table name for each test keeps tests apart.
from uuid import uuid4

# pytest finds the fixtures by their names.
import pytest

# Keys for this test run only.
from scoring_api.local_keys import load_or_create

# The model exactly as it is served.
from scoring_api.model import Model

# The port and the rules under test.
from scoring_api.service import ScoreStore, ScoringService

# The first adapter.
from scoring_api.store_sqlite import SqliteStore

# Profiles of the person who runs the tests must not be found.
for name in ("AWS_PROFILE", "AWS_DEFAULT_PROFILE", "AWS_SESSION_TOKEN"):
    # A missing name is fine.
    os.environ.pop(name, None)
# These values win over everything else on the computer.
os.environ.update(
    # A plain table of names and values.
    {
        # Not a key: the emulator accepts any text.
        "AWS_ACCESS_KEY_ID": "testing",
        # Not a secret, for the same reason.
        "AWS_SECRET_ACCESS_KEY": "testing",
        # The library needs some region name.
        "AWS_DEFAULT_REGION": "us-east-1",
        # An empty file instead of the real configuration.
        "AWS_CONFIG_FILE": os.devnull,
        # An empty file instead of the real credentials.
        "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
        # Never ask a cloud machine who it is.
        "AWS_EC2_METADATA_DISABLED": "true",
        # Port 9 refuses every call, so a forgotten address fails at once.
        "AWS_ENDPOINT_URL": "http://127.0.0.1:9",
    }
)

# A valid request, used by most tests.
GOOD = {"income_monthly": 5000, "debt_ratio": 0.3, "months_as_customer": 24, "late_payments_12m": 1}


# Time is an input like any other, so tests can move it.
class Clock:
    """A clock that stands still until a test moves it."""

    # Any fixed moment works.
    now = 1_800_000_000.0

    # The service calls the clock like a function.
    def __call__(self) -> float:
        """Return the current moment of the test."""
        # Tests change this value.
        return self.now


# One clock per test, shared by the test and the service.
@pytest.fixture
def clock() -> Clock:
    """Return a clock under the control of the test."""
    # A new object, so one test cannot move the time of another.
    return Clock()


# One emulator serves the whole run, because starting it takes about a second.
@pytest.fixture(scope="session")
def aws_url() -> Iterator[str]:
    """Start the AWS emulator and return its address."""
    # Imported here, so tests without AWS start faster.
    from moto.server import ThreadedMotoServer

    # Port 0 lets the system choose a free one.
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
    # The server runs in a thread of this process.
    server.start()
    # The chosen port is known only now.
    host, port = server.get_host_and_port()
    # Tests run here.
    yield f"http://{host}:{port}"
    # Free the port at the end.
    server.stop()


# Every test that uses this fixture runs twice, once per database.
@pytest.fixture(params=["sqlite", "dynamodb"])
def store(request: pytest.FixtureRequest, tmp_path: Path) -> ScoreStore:
    """Return an empty store; the rules must not notice which one it is."""
    # The local database needs only a file name.
    if request.param == "sqlite":
        # tmp_path is a new folder per test.
        return SqliteStore(tmp_path / "scores.db")
    # Loaded after the wall above is up.
    import boto3

    # The second adapter.
    from scoring_api.store_dynamo import DynamoStore

    # getfixturevalue starts the emulator only when it is needed.
    database = boto3.resource("dynamodb", endpoint_url=request.getfixturevalue("aws_url"))
    # The same key as in infra/main.tf.
    table = database.create_table(
        # A new name, so tests do not see each other's scores.
        TableName=f"scores-{uuid4()}",
        # No capacity to plan.
        BillingMode="PAY_PER_REQUEST",
        # One key that holds client and id.
        KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
        # DynamoDB wants the type of key fields only.
        AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
    )
    # The adapter around the emulated table.
    return DynamoStore(table)


# Rules, real model, one of the two stores, and a clock.
@pytest.fixture
def service(store: ScoreStore, clock: Clock, tmp_path: Path) -> ScoringService:
    """Return a complete service."""
    # Real keys in a temporary folder.
    keys = load_or_create(tmp_path / "keys")
    # The same construction as in production.
    return ScoringService(Model.load(), store, keys.mac, clock)
