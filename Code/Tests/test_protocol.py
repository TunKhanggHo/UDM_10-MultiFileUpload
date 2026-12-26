import os
import socket
import struct
import sys

import pytest

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
)

from Shared.config_loader import (  # noqa: E402
    ConfigError,
    DEFAULT_CLIENT_CONFIG,
    DEFAULT_SERVER_CONFIG,
    CONFLICT_POLICIES as CONFIG_CONFLICT_POLICIES,
    load_client_config,
    load_json_config,
    load_server_config,
    validate_client_config,
    validate_server_config,
)

from Shared.protocol import (  # noqa: E402
    CHUNK_SIZE,
    CONFLICT_OVERWRITE,
    CONFLICT_POLICIES,
    CONFLICT_RENAME,
    CONFLICT_SKIP,
    ERROR_INVALID_METADATA,
    MAX_FILE_SIZE,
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


def test_load_json_config_merges_defaults(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text(
        '{"host": "192.168.1.10", "port": 6000}',
        encoding="utf-8",
    )

    config = load_json_config(
        config_path,
        {"host": "127.0.0.1", "port": 5000, "timeout": 30},
    )

    assert config == {
        "host": "192.168.1.10",
        "port": 6000,
        "timeout": 30,
    }


def test_load_json_config_rejects_invalid_json(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text("{bad json", encoding="utf-8")

    with pytest.raises(ConfigError, match="Invalid JSON"):
        load_json_config(config_path)


def test_load_json_config_rejects_non_object(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text("[1, 2, 3]", encoding="utf-8")

    with pytest.raises(ConfigError, match="must be a JSON object"):
        load_json_config(config_path)


def test_server_config_validation(tmp_path):
    config_path = tmp_path / "server.json"
    config_path.write_text(
        '{"host": "0.0.0.0", "port": 5001, "upload_dir": "received"}',
        encoding="utf-8",
    )

    config = load_server_config(config_path)

    assert config["host"] == "0.0.0.0"
    assert config["port"] == 5001
    assert config["upload_dir"] == "received"
    assert config["conflict_policy"] == "rename"


def test_server_config_rejects_invalid_port():
    with pytest.raises(ConfigError, match="port"):
        validate_server_config(
            {
                "host": "127.0.0.1",
                "port": True,
                "upload_dir": "uploads",
                "max_file_size": 1024,
                "timeout": 30,
                "chunk_size": 65536,
                "conflict_policy": "rename",
            }
        )


def test_client_config_accepts_uppercase_concurrency_alias():
    config = validate_client_config(
        {
            "host": "127.0.0.1",
            "port": 5000,
            "timeout": 30,
            "chunk_size": 65536,
            "MAX_CONCURRENT_UPLOADS": 3,
        }
    )

    assert config["max_concurrent_uploads"] == 3


def test_missing_config_uses_defaults(tmp_path):
    server = load_server_config(tmp_path / "missing-server.json")
    client = load_client_config(tmp_path / "missing-client.json")

    assert server["port"] == 5000
    assert server["conflict_policy"] == "rename"
    assert client["max_concurrent_uploads"] == 3


def test_json_loader_uses_defaults_for_missing_file(tmp_path):
    config = load_json_config(
        tmp_path / "missing.json",
        {"host": "127.0.0.1", "port": 5000},
    )

    assert config == {"host": "127.0.0.1", "port": 5000}


def test_config_loader_reuses_protocol_constants():
    assert CONFIG_CONFLICT_POLICIES == CONFLICT_POLICIES
    assert DEFAULT_SERVER_CONFIG["chunk_size"] == CHUNK_SIZE
    assert DEFAULT_CLIENT_CONFIG["chunk_size"] == CHUNK_SIZE
    assert DEFAULT_SERVER_CONFIG["max_file_size"] == MAX_FILE_SIZE
