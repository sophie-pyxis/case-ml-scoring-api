"""Measure every number that the README and the page show, and write docs/results.json.

What it does: measures the model, attacks the stored data, and replays retries on both stores.
Who calls it: a person, through `make demo`; tests compare its answer with the committed file.
What it returns: a dictionary with only repeatable numbers, so no durations.

    model   -> AUC, Brier, limit of the data
    privacy -> how many incomes fit what is stored?
    retries -> same key: two clients, 32 threads, after 90 days, after an erase
"""

# sha256 plays the part of the unsafe fingerprint of version 1.
import hashlib

# The results are plain JSON.
import json

# The log of the emulator is switched off by its name.
import logging

# The emulator reads fake credentials from the environment.
import os

# The demo leaves nothing behind.
import tempfile

# Callable is the type of the function that opens a store.
from collections.abc import Callable, Iterator

# Threads imitate many retries at the same moment.
from concurrent.futures import ThreadPoolExecutor

# contextmanager turns the emulator into a `with` block.
from contextlib import contextmanager

# Path accepts Windows and Unix paths.
from pathlib import Path

# A UUID per decision, as a real client would create.
from uuid import UUID

# NumPy rounds and compares whole columns.
import numpy as np

# The same two measures as in training.
from sklearn.metrics import brier_score_loss, roc_auc_score

# The failure that an erased score must give.
from scoring_api.errors import ScoreErased

# A signing key for this run only.
from scoring_api.local_keys import load_or_create

# The model exactly as it is served.
from scoring_api.model import Model

# The rules under test and their constants.
from scoring_api.service import RETENTION_SECONDS, SCORE_DECIMALS, ScoreStore, ScoringService

# The cloud store, used here with an emulator.
from scoring_api.store_dynamo import DynamoStore

# The local store.
from scoring_api.store_sqlite import SqliteStore

# The data and the training code, to compare the exported model with the original.
from train import INPUTS, fit, split

# The file that figures, page and README tests read.
RESULTS = Path(__file__).resolve().parents[1] / "docs" / "results.json"
# One made-up customer; the attack tries to find the income.
CUSTOMER = {"income_monthly": 4321, "debt_ratio": 0.3, "months_as_customer": 24, "late_payments_12m": 1}
# The attacker tries every whole income up to this one.
LARGEST_INCOME = 60_000
# A fixed key makes the demo repeatable.
KEY = UUID("7f1c1e4e-5a0b-4c53-9f0e-2f6f0a5d9c11")


# The model is measured as it is served: rounded to two decimals.
def measure_model(model: Model) -> dict[str, float | int]:
    """Compare the served model with chance, with the original and with the best possible one."""
    # The part that training never saw.
    x_train, x_test, y_train, y_test, truth = split()
    # Score each customer through the code of the service.
    exact = np.array([model.score(dict(zip(INPUTS, row, strict=True))) for row in x_test])
    # What a client receives.
    served = exact.round(SCORE_DECIMALS)
    # The original scikit-learn model, to prove that the export changed nothing.
    scaler, original = fit(x_train, y_train)
    # Its probabilities for the same customers.
    expected = original.predict_proba(scaler.transform(x_test))[:, 1]
    # The largest difference; the tiny floor keeps the logarithm defined when all are equal.
    gap = max(float(np.abs(exact - expected).max()), 1e-15)
    # Share of late payers; always answering this is the simplest rival.
    base = float(y_test.mean())
    # All values are rounded, so every computer writes the same file.
    return {
        # Size of the part used for checking.
        "customers_checked": len(y_test),
        # Order of the customers with the served score.
        "auc_served": round(float(roc_auc_score(y_test, served)), 4),
        # The same without rounding: the price of privacy is the difference.
        "auc_exact": round(float(roc_auc_score(y_test, exact)), 4),
        # The true probabilities give the best result this data allows.
        "auc_best_possible": round(float(roc_auc_score(y_test, truth)), 4),
        # Error of the served probability.
        "brier_served": round(float(brier_score_loss(y_test, served)), 4),
        # Error of always answering the average.
        "brier_always_average": round(base * (1 - base), 4),
        # The average itself.
        "base_rate": round(base, 4),
        # Decimals on which the JSON model and scikit-learn agree for every customer.
        "matching_decimals": int(np.floor(-np.log10(gap))),
    }


# The attacker knows the other three inputs and the public model file.
def attack(model: Model) -> dict[str, int]:
    """Count the incomes that fit what a store reveals."""

    # The unsafe fingerprint of version 1: a hash without a key.
    def plain(income: int) -> str:
        """Hash the inputs as version 1 did."""
        # The same text as in version 1.
        text = json.dumps({**CUSTOMER, "income_monthly": income}, sort_keys=True)
        # Anybody can compute this.
        return hashlib.sha256(text.encode()).hexdigest()

    # Every whole income that the attacker can try.
    incomes = range(LARGEST_INCOME + 1)
    # What version 1 stored for this customer.
    stolen = plain(CUSTOMER["income_monthly"])  # type: ignore[arg-type]
    # The number of tries until the income is found.
    tries = next(count for count, income in enumerate(incomes, start=1) if plain(income) == stolen)
    # The score is a second leak, because the weights are public.
    scores = np.array([model.score({**CUSTOMER, "income_monthly": income}) for income in incomes])
    # The value of the real customer.
    real = model.score(CUSTOMER)
    # Collect the counts.
    result = {"tries_to_break_plain_hash": tries}
    # Six decimals were stored by version 1, two are stored now.
    for decimals in (6, 3, 2):
        # Incomes that give the same rounded score.
        fitting = int((scores.round(decimals) == round(real, decimals)).sum())
        # One candidate means that the income is known.
        result[f"incomes_that_fit_{decimals}_decimals"] = fitting
    # All counts together.
    return result


# A clock that the demo can move by 90 days.
class Clock:
    """A clock that stands still until it is moved."""

    # Any fixed moment works.
    now = 1_800_000_000.0

    # The service calls the clock like a function.
    def __call__(self) -> float:
        """Return the current moment of the demo."""
        # Changed from outside by the replay.
        return self.now


# The same story runs on both databases, and the answers must be equal.
def replay(store: ScoreStore, folder: Path) -> dict[str, int]:
    """Send difficult retries to a store and count what happened."""
    # A clock under our control.
    clock = Clock()
    # Real rules, real model, temporary key.
    service = ScoringService(Model.load(), store, load_or_create(folder).mac, clock)

    # One retry of the same decision.
    def send(client: str = "shop") -> tuple[str, bool]:
        """Create a score and return its id and whether it was a repeat."""
        # The same key and inputs every time.
        record, repeated = service.create(client, KEY, CUSTOMER)
        # The id shows whether two answers are the same score.
        return record.id, repeated

    # 32 retries, 8 at the same moment.
    with ThreadPoolExecutor(max_workers=8) as pool:
        # The list waits until all have finished.
        answers = list(pool.map(lambda _: send(), range(32)))
    # Another client uses the same key by accident.
    other, _ = send("bank-app")
    # Move past the 90 days.
    clock.now += RETENTION_SECONDS + 1
    # The old score is dead, so this must be a new one that can be read.
    late_id, late_repeat = send()
    # Reading proves that the new score is visible.
    readable = service.read("shop", late_id).id == late_id
    # Now the client wants it gone.
    service.erase("shop", late_id)
    # A delayed retry arrives after the erase.
    try:
        # It must not bring the data back.
        send()
        # Reaching this line would be a privacy fault.
        blocked = 0
    # The expected answer.
    except ScoreErased:
        # Counted as one blocked retry.
        blocked = 1
    # Counts, so the figure can show them.
    return {
        # How many times the client asked.
        "requests_with_one_key": len(answers),
        # How many different scores were created.
        "scores_created": len({score_id for score_id, _ in answers}),
        # How many requests were told that they came first.
        "first_answers": sum(not repeated for _, repeated in answers),
        # Two clients with one key must have two scores.
        "clients_mixed_up": int(other in {score_id for score_id, _ in answers}),
        # After 90 days the retry gives a score that can be read.
        "readable_after_90_days": int(readable and not late_repeat),
        # The erased score did not come back.
        "blocked_after_erase": blocked,
    }


# The real cloud must be out of reach, whatever is configured on this computer.
@contextmanager
def emulated_table() -> Iterator[object]:
    """Open a DynamoDB table in an emulator on 127.0.0.1."""
    # Fake keys win over any profile, so no real account can be reached.
    fake = {"AWS_ACCESS_KEY_ID": "testing", "AWS_SECRET_ACCESS_KEY": "testing", "AWS_CONFIG_FILE": os.devnull}
    # The profile file is hidden as well.
    os.environ.update(fake | {"AWS_SHARED_CREDENTIALS_FILE": os.devnull})
    # A profile name would ask for the hidden file.
    os.environ.pop("AWS_PROFILE", None)
    # Imported after the change, so the libraries see only the fake values.
    import boto3

    # moto is a small server that answers like AWS.
    from moto.server import ThreadedMotoServer

    # The emulator logs every request, which would hide the results on the screen.
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    # Port 0 lets the system choose a free one.
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
    # The server runs in a thread of this process.
    server.start()
    # The chosen port is known only now.
    host, port = server.get_host_and_port()
    # The server must stop, also after an error.
    try:
        # The explicit local address is the second wall between the demo and a real account.
        database = boto3.resource("dynamodb", region_name="us-east-1", endpoint_url=f"http://{host}:{port}")
        # The same key as in infra/main.tf.
        yield database.create_table(
            # The name exists only in the emulator.
            TableName="scores",
            # No capacity to plan.
            BillingMode="PAY_PER_REQUEST",
            # One key that holds client and id.
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            # DynamoDB wants the type of key fields only.
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
        )
    # Runs in every case.
    finally:
        # Free the port and end the thread.
        server.stop()


# Kept apart from main, so a test can compare it with the committed file.
def results() -> dict[str, object]:
    """Run everything and return the numbers."""
    # The weights that are in the package.
    model = Model.load()
    # A type for the small helper below.
    run: Callable[[ScoreStore, Path], dict[str, int]] = replay
    # Both folders disappear at the end.
    with tempfile.TemporaryDirectory() as name, emulated_table() as table:
        # pathlib is easier to extend than text.
        folder = Path(name)
        # A real database file.
        sqlite = run(SqliteStore(folder / "scores.db"), folder / "a")
        # The emulated cloud table.
        dynamo = run(DynamoStore(table), folder / "b")
    # Everything that the documents quote.
    return {"model": measure_model(model), "privacy": attack(model), "sqlite": sqlite, "dynamodb": dynamo}


# Writes the file and shows it.
def main() -> None:
    """Write docs/results.json."""
    # Sorted by hand above, so the file reads like a story.
    text = json.dumps(results(), indent=2) + "\n"
    # The same line ends on every system.
    RESULTS.write_text(text, encoding="utf-8", newline="\n")
    # The person sees what was measured.
    print(text)


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Hand over to the function above.
    main()
