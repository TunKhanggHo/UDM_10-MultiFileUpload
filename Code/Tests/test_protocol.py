import os
import socket
import sys


sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
)

from Shared.protocol import (  # noqa: E402
    UPLOAD_START,
    calculate_sha256,
    is_safe_filename,
    recv_json,
    send_json,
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
    assert not is_safe_filename("")
    assert not is_safe_filename("CON")
