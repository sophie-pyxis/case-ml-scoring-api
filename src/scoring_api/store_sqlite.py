"""Keep scores in one SQLite file: the store for a laptop.

What it does: fits the `ScoreStore` port of service.py with the database that comes with Python.
Who calls it: local_app.py at start, and the store tests.
What it returns: `Record` objects, or None when there is nothing.

    put_if_free -> INSERT ... ON CONFLICT -> free or expired? -> written
                                          -> taken?           -> existing record
"""

# Reasons are a short list, stored as JSON text.
import json

# The driver is part of Python, so nothing has to be installed.
import sqlite3

# A context manager closes the connection even when a query fails.
from collections.abc import Iterator

# contextmanager turns the function below into a `with` block.
from contextlib import contextmanager

# Path accepts Windows and Unix paths.
from pathlib import Path

# The record that travels between rules and stores.
from .service import Record

# The table is created on first use, so there is no separate setup step.
SCHEMA = """
-- One row per score; no column holds an input value of a customer.
CREATE TABLE IF NOT EXISTS scores (
    client TEXT NOT NULL,          -- owner, first part of the key
    id TEXT NOT NULL,              -- score id, second part of the key
    created_at INTEGER NOT NULL,   -- seconds since 1970
    expires_at INTEGER NOT NULL,   -- the row is dead from this second on
    fingerprint TEXT NOT NULL,     -- keyed hash of the inputs, empty after an erase
    score REAL,                    -- NULL means erased
    model_version TEXT NOT NULL,   -- weights that produced the score
    reasons TEXT NOT NULL,         -- JSON list of names
    PRIMARY KEY (client, id)       -- ownership is part of the key
) STRICT;
-- Finds dead rows without reading the whole table.
CREATE INDEX IF NOT EXISTS scores_by_expiry ON scores (expires_at);
"""
# One statement decides and writes, so two retries cannot both win.
INSERT = """
-- Try to add the row.
INSERT INTO scores VALUES (:client, :id, :created_at, :expires_at, :fingerprint, :score, :model_version, :reasons)
-- The id is taken: replace the row only when it is already dead.
ON CONFLICT (client, id) DO UPDATE SET
    created_at = excluded.created_at, expires_at = excluded.expires_at, fingerprint = excluded.fingerprint,
    score = excluded.score, model_version = excluded.model_version, reasons = excluded.reasons
WHERE scores.expires_at <= :now
"""


# The class name says which database is behind the port.
class SqliteStore:
    """A `ScoreStore` in a local file."""

    # The file may be in a folder that does not exist yet.
    def __init__(self, path: Path) -> None:
        """Create the file and the table when they are missing."""
        # Remember the path; connections are opened per operation.
        self._path = path
        # The first run has no data folder.
        path.parent.mkdir(parents=True, exist_ok=True)
        # Create the table inside a normal connection.
        with self._connect() as connection:
            # WAL lets readers continue while one request writes.
            connection.execute("PRAGMA journal_mode = WAL")
            # Several statements at once need executescript.
            connection.executescript(SCHEMA)

    # A connection per operation is simple and safe with threads; SQLite opens in microseconds.
    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, commit on success, roll back on error, always close."""
        # Ten seconds of patience when another request is writing.
        connection = sqlite3.connect(self._path, timeout=10)
        # Rows with names keep the code independent of column order.
        connection.row_factory = sqlite3.Row
        # finally runs even when the query fails.
        try:
            # The connection as a context manages the transaction, not the closing.
            with connection:
                # The caller runs its statements here.
                yield connection
        # Without this, Windows could not delete the file later.
        finally:
            # Give the file handle back.
            connection.close()

    # The heart of safe retries.
    def put_if_free(self, record: Record, now: int) -> Record | None:
        """Save and return None, or return the live record that already has this id."""
        # Named values keep SQL and data apart, which also stops SQL injection.
        values = {**vars(record), "reasons": json.dumps(record.reasons), "now": now}
        # Both statements share one transaction.
        with self._connect() as connection:
            # Take the write lock first, so nothing changes between the two statements.
            connection.execute("BEGIN IMMEDIATE")
            # One changed row means that this request won.
            if connection.execute(INSERT, values).rowcount == 1:
                # SQLite has no automatic expiry, so each new score sweeps out the dead ones.
                connection.execute("DELETE FROM scores WHERE expires_at <= ?", (now,))
                # None is the sign for "it was free".
                return None
            # Somebody was first; read that row under the same lock.
            return self._read(connection, record.client, record.id)

    # Shared by put_if_free and get.
    @staticmethod
    def _read(connection: sqlite3.Connection, client: str, score_id: str) -> Record | None:
        """Read one row as a Record."""
        # Both parts of the key are required, so ownership cannot be skipped.
        query = "SELECT * FROM scores WHERE client = ? AND id = ?"
        # At most one row can match a primary key.
        row = connection.execute(query, (client, score_id)).fetchone()
        # No row, no record.
        if row is None:
            # The rules decide what a missing record means.
            return None
        # The list comes back from JSON as a tuple, like in a new record.
        return Record(**{**dict(row), "reasons": tuple(json.loads(row["reasons"]))})

    # A plain read needs no write lock.
    def get(self, client: str, score_id: str) -> Record | None:
        """Return the record of this client, even when it has expired."""
        # The connection closes at the end of the block.
        with self._connect() as connection:
            # The same reader as above.
            return self._read(connection, client, score_id)

    # The row stays, without anything about the person.
    def erase(self, client: str, score_id: str) -> None:
        """Remove score, fingerprint and reasons; do nothing when there is no record."""
        # Empty values, because the columns are NOT NULL.
        query = "UPDATE scores SET score = NULL, fingerprint = '', reasons = '[]' WHERE client = ? AND id = ?"
        # A foreign or unknown id changes zero rows, and that is fine.
        with self._connect() as connection:
            # The values are parameters, never part of the SQL text.
            connection.execute(query, (client, score_id))
