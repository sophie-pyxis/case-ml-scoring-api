"""Prove that the first run is safe and that no test can reach a real account.

What it does: checks keys, files, isolation from the cloud, and the installed package.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    first run -> keys.json + *.key -> second run -> same keys
"""

# The file mode is different on Windows.
import os

# The mode bits of a file.
import stat

# Path accepts Windows and Unix paths.
from pathlib import Path

# pytest skips one check on Windows.
import pytest

# The function of the first run.
from scoring_api.local_keys import CLIENTS, load_or_create


# New keys on every start would orphan all old scores.
def test_keys_are_created_once(tmp_path: Path) -> None:
    """The second start reads the keys of the first."""
    # The first call creates, the second reads.
    assert load_or_create(tmp_path) == load_or_create(tmp_path)


# Each client must be recognised by its own key only.
def test_a_key_names_its_client(tmp_path: Path) -> None:
    """Right key, right name; anything else, no name."""
    # Create the files.
    keys = load_or_create(tmp_path)
    # Read each key as a person would.
    names = [keys.client((tmp_path / f"{name}.key").read_text()) for name in CLIENTS]
    # Both are recognised.
    assert names == list(CLIENTS)
    # An empty and a wrong key are nobody.
    assert keys.client(None) is None and keys.client("wrong") is None


# The file of the service is copied into backups, so it must not open any door.
def test_the_service_file_holds_no_client_key(tmp_path: Path) -> None:
    """Only hashes of the client keys are in keys.json."""
    # Create the files.
    load_or_create(tmp_path)
    # What the service reads.
    stored = (tmp_path / "keys.json").read_text()
    # No client key is in it.
    assert not any((tmp_path / f"{name}.key").read_text() in stored for name in CLIENTS)


# Windows has no owner-only mode bits, so the check makes sense only elsewhere.
@pytest.mark.skipif(os.name == "nt", reason="Windows controls access with lists, not with mode bits")
def test_key_files_belong_to_the_owner_only(tmp_path: Path) -> None:
    """Other users of the computer cannot read any key."""
    # Create the files.
    load_or_create(tmp_path)
    # The last bits of the mode are group and others.
    modes = {stat.S_IMODE(path.stat().st_mode) for path in tmp_path.iterdir()}
    # Read and write for the owner, nothing else.
    assert modes == {0o600}


# Error reports are often pasted into chats.
def test_keys_do_not_appear_in_error_messages(tmp_path: Path) -> None:
    """The text form of the object shows no key."""
    # repr is what a stack trace or a debugger prints.
    assert repr(load_or_create(tmp_path)) == "Keys()"


# This computer may hold real credentials; the tests must be unable to use them.
def test_the_tests_cannot_reach_a_real_account() -> None:
    """Without an explicit local address every AWS call fails at once."""
    # Loaded after the wall in conftest.py is up.
    import boto3

    # The library must see the fake key.
    session = boto3.Session()
    # Not None, or the next line would fail with a confusing message.
    credentials = session.get_credentials()
    # The fake name wins over any profile.
    assert credentials is not None and credentials.access_key == "testing"
    # The default address refuses connections on this computer.
    assert session.client("dynamodb").meta.endpoint_url == "http://127.0.0.1:9"
