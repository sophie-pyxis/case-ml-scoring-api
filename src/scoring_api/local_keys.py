"""Create the keys of a laptop on the first run, and recognise clients by their key.

What it does: writes random keys into a private folder outside Git, once.
Who calls it: __main__.py at start; the demo and the tests with a temporary folder.
What it returns: a `Keys` object that signs fingerprints and names clients.

    first run -> random signing key + two client keys -> var/ (owner only)
    next runs -> read the same files -> old scores can still be found
"""

# sha256 stores client keys in a form that cannot be used to log in.
import hashlib

# hmac signs, and compares without showing how many characters were right.
import hmac

# The file is JSON, so a person can look inside.
import json

# O_EXCL and the file mode need the low-level open.
import os

# secrets is the random source for keys; the random module can be predicted.
import secrets

# The result is plain data.
from dataclasses import dataclass, field

# Path accepts Windows and Unix paths.
from pathlib import Path

# Two clients, so the reader can try to open the score of the other one.
CLIENTS = ("shop", "bank-app")


# Frozen, because keys must not change while the service runs.
@dataclass(frozen=True)
class Keys:
    """The keys of one installation."""

    # Signs the fingerprints; repr=False keeps it out of logs and error messages.
    signing: bytes = field(repr=False)
    # Hash of each client key, by client name.
    hashes: dict[str, str] = field(repr=False)

    # The rules receive this method and never the key itself.
    def mac(self, message: bytes) -> bytes:
        """Return the HMAC-SHA-256 of a message."""
        # Without the key nobody can test guesses against a stored fingerprint.
        return hmac.new(self.signing, message, hashlib.sha256).digest()

    # Every request passes here first.
    def client(self, presented: str | None) -> str | None:
        """Return the name of the client that owns this key, or None."""
        # Hash what was sent, because only hashes are stored.
        digest = _hash(presented or "")
        # Compare with every client, so the time does not depend on the name.
        found = [name for name, known in self.hashes.items() if hmac.compare_digest(known, digest)]
        # Zero or one name can match.
        return found[0] if found else None


# A plain hash is enough here: these keys are 256 random bits, not passwords chosen by people.
def _hash(key: str) -> str:
    """Return the stored form of a client key."""
    # The hexadecimal text fits in JSON.
    return hashlib.sha256(key.encode()).hexdigest()


# Keys must never be readable by other users of the computer.
def _write_private(path: Path, text: str) -> None:
    """Create a file that only its owner can read."""
    # A file left by an interrupted run belongs to nobody.
    path.unlink(missing_ok=True)
    # O_EXCL refuses a file that appeared in between; 0o600 means owner only (Windows ignores it).
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    # fdopen closes the handle at the end of the block.
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        # The mode was set before the first byte was written.
        file.write(text)


# The same function serves the first run and all later ones.
def load_or_create(folder: Path) -> Keys:
    """Read the keys of this folder, or create them on the first run."""
    # The service reads this file; it holds hashes of the client keys, not the keys.
    store = folder / "keys.json"
    # The first run has no file.
    if not store.is_file():
        # The folder is listed in .gitignore.
        folder.mkdir(parents=True, exist_ok=True)
        # 32 random bytes per client.
        plain = {name: secrets.token_urlsafe(32) for name in CLIENTS}
        # The client files come first: if the run stops here, the next one starts again.
        for name, key in plain.items():
            # One file per client, so curl can read it with $(cat ...).
            _write_private(folder / f"{name}.key", key)
        # Only hashes of the client keys go into the file of the service.
        hashes = {name: _hash(key) for name, key in plain.items()}
        # The signing key has the size of the hash that it feeds.
        content = {"signing": secrets.token_hex(32), "clients": hashes}
        # Written last: its presence means that everything is ready.
        _write_private(store, json.dumps(content, indent=2) + "\n")
    # Read back even after creating, so both cases use one path.
    raw = json.loads(store.read_text(encoding="utf-8"))
    # Hexadecimal text becomes bytes again.
    return Keys(bytes.fromhex(raw["signing"]), raw["clients"])
