import os
import socket
import struct
import sys

import pytest


sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
)

from Shared.protocol import (  # noqa: E402
    CONFLICT_OVERWRITE,
    CONFLICT_POLICIES,
    CONFLICT_RENAME,
    CONFLICT_SKIP,
    ERROR_INVALID_METADATA,
    UPLOAD_START,
    ProtocolError,
    calculate_sha256,
    get_conflict_policy,
    is_safe_filename,
    recv_json,
    send_json,
    validate_upload_metadata,
)


def test_json_framing_round_trip():
    server, client = socket.socketpair()
    try:
        message = {"type": UPLOAD_START, "filename": "sample.txt", "size": 12}
        send_json(server, message)
        assert recv_json(client) == message
    finally:
        server.close()
        client.close()


def test_recv_json_rejects_zero_length_payload():
    server, client = socket.socketpair()
    try:
        server.sendall(struct.pack("!I", 0))
        with pytest.raises(ProtocolError, match="JSON payload size 0"):
            recv_json(client)
    finally:
        server.close()
        client.close()


def test_calculate_sha256(tmp_path):
    file_path = tmp_path / "hello.txt"
    file_path.write_bytes(b"hello")

    assert calculate_sha256(str(file_path)) == (
        "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e730"
        "43362938b9824"
    )


def test_is_safe_filename_rejects_paths():
    assert is_safe_filename("report.pdf")
    assert not is_safe_filename("../report.pdf")
    assert not is_safe_filename("C:\\report.pdf")
    assert not is_safe_filename("C:report.pdf")
    assert not is_safe_filename("report\x00.pdf")
    assert not is_safe_filename("report\n.pdf")
    assert not is_safe_filename("CON.txt")
    assert not is_safe_filename("LPT1 .txt")
    assert not is_safe_filename("")
    assert not is_safe_filename("CON")


def test_conflict_policy_defaults_to_rename():
    metadata = {
        "type": UPLOAD_START,
        "filename": "report.pdf",
        "size": 12,
        "sha256": "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",
    }

    assert get_conflict_policy(metadata) == CONFLICT_RENAME
    assert validate_upload_metadata(metadata) == "report.pdf"


@pytest.mark.parametrize(
    "policy",
    [CONFLICT_RENAME, CONFLICT_OVERWRITE, CONFLICT_SKIP],
)
def test_conflict_policy_accepts_supported_values(policy):
    assert policy in CONFLICT_POLICIES
    assert get_conflict_policy({"conflict_policy": policy}) == policy


def test_conflict_policy_rejects_unknown_value():
    with pytest.raises(ProtocolError) as exc:
        get_conflict_policy({"conflict_policy": "replace"})

    assert str(exc.value) == ERROR_INVALID_METADATA
