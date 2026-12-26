"""Start the API on this computer: `python -m scoring_api`.

What it does: creates keys and database on the first run, then serves on 127.0.0.1.
Who calls it: a person, through `make up`.
What it returns: nothing; it runs until Ctrl+C.

    var/keys.json + var/scores.db -> ScoringService -> FastAPI -> http://127.0.0.1:8000
"""

# argparse gives --help and clear errors for free.
import argparse

# Request lines appear on the screen.
import logging

# The real clock; tests use their own.
import time

# Path accepts Windows and Unix paths.
from pathlib import Path

# uvicorn is the web server that runs FastAPI.
import uvicorn

# Builds the web application.
from .local_app import build

# Names of the clients, and the function that creates or reads their keys.
from .local_keys import CLIENTS, load_or_create

# The weights travel inside the package.
from .model import Model

# The rules behind the API.
from .service import ScoringService

# The local store.
from .store_sqlite import SqliteStore


# A function, so nothing starts when a tool imports this file.
def main() -> None:
    """Read the options and serve until the person stops it."""
    # The description is what --help shows first.
    parser = argparse.ArgumentParser(description="Start the scoring API on this computer.")
    # Another port helps when 8000 is taken.
    parser.add_argument("--port", type=int, default=8000, help="port on 127.0.0.1")
    # The folder is ignored by Git.
    parser.add_argument("--data", type=Path, default=Path("var"), help="folder for keys and scores")
    # Wrong options stop here with a message.
    options = parser.parse_args()
    # Only the message, because each line is already JSON.
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # Created once, then reused.
    keys = load_or_create(options.data)
    # Scores survive a restart.
    store = SqliteStore(options.data / "scores.db")
    # All parts together.
    service = ScoringService(Model.load(), store, keys.mac, time.time)
    # Browsers never send the part after #, so the keys reach the console and no log or server.
    marks = "&".join(f"{name}={(options.data / f'{name}.key').read_text(encoding='utf-8')}" for name in CLIENTS)
    # flush=True shows the line before the server takes over the screen.
    print(f"Open the console: http://127.0.0.1:{options.port}/#{marks}", flush=True)
    # 127.0.0.1 keeps other computers out; the access log would repeat our own line.
    uvicorn.run(build(service, keys), host="127.0.0.1", port=options.port, access_log=False, log_level="warning")


# Runs only with `python -m scoring_api`.
if __name__ == "__main__":
    # Hand over to the function above.
    main()
