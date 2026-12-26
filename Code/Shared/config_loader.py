"""Load and validate JSON configuration for the upload client and server."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from .protocol import (
    CHUNK_SIZE,
    CONFLICT_POLICIES as PROTOCOL_CONFLICT_POLICIES,
    CONFLICT_RENAME,
    MAX_FILE_SIZE,
)


class ConfigError(ValueError):
    """Raised when a JSON configuration is missing or invalid."""


DEFAULT_SERVER_CONFIG = {
    "host": "127.0.0.1",
    "port": 5000,
    "upload_dir": "uploads",
    "max_file_size": MAX_FILE_SIZE,
    "timeout": 30,
    "chunk_size": CHUNK_SIZE,
    "conflict_policy": CONFLICT_RENAME,
}

DEFAULT_CLIENT_CONFIG = {
    "host": "127.0.0.1",
    "port": 5000,
    "timeout": 30,
    "chunk_size": CHUNK_SIZE,
    "max_concurrent_uploads": 3,
}

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SERVER_CONFIG_PATH = PROJECT_ROOT / "Code" / "Server" / "config.json"
DEFAULT_CLIENT_CONFIG_PATH = PROJECT_ROOT / "Code" / "Client" / "config.json"

CONFLICT_POLICIES = PROTOCOL_CONFLICT_POLICIES


def _deep_merge(defaults: Mapping[str, Any], values: Mapping[str, Any]) -> dict:
    result = deepcopy(dict(defaults))
    for key, value in values.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, Mapping)
        ):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def load_json_config(
    path: str | Path,
    defaults: Mapping[str, Any] | None = None,
) -> dict:
    """Load a JSON object and merge it with optional defaults."""
    config_path = Path(path)
    try:
        with config_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        if defaults is not None:
            if not isinstance(defaults, Mapping):
                raise ConfigError("defaults must be a dictionary")
            return deepcopy(dict(defaults))
        raise
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"Invalid JSON in {config_path}: line {exc.lineno}, "
            f"column {exc.colno}"
        ) from exc
    except OSError as exc:
        raise ConfigError(f"Cannot read config file {config_path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError(f"Config in {config_path} must be a JSON object")
    if defaults is not None:
        if not isinstance(defaults, Mapping):
            raise ConfigError("defaults must be a dictionary")
        return _deep_merge(defaults, data)
    return deepcopy(data)


def _require_string(config: Mapping[str, Any], key: str) -> str:
    value = config.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{key} must be a non-empty string")
    return value.strip()


def _require_positive_int(config: Mapping[str, Any], key: str) -> int:
    value = config.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ConfigError(f"{key} must be a positive integer")
    return value


def _validate_host_port(config: Mapping[str, Any]) -> dict:
    result = deepcopy(dict(config))

    if "host" not in result and "ip" in result:
        result["host"] = result["ip"]
    _require_string(result, "host")

    port = result.get("port")
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise ConfigError("port must be an integer from 1 to 65535")
    return result


def validate_server_config(config: Mapping[str, Any]) -> dict:
    """Validate and normalize server configuration."""
    if not isinstance(config, Mapping):
        raise ConfigError("server config must be a dictionary")

    result = _validate_host_port(config)
    _require_string(result, "upload_dir")
    _require_positive_int(result, "max_file_size")
    _require_positive_int(result, "timeout")
    _require_positive_int(result, "chunk_size")

    conflict_policy = result.get("conflict_policy", CONFLICT_RENAME)
    if conflict_policy not in CONFLICT_POLICIES:
        raise ConfigError(
            "conflict_policy must be one of: " + ", ".join(CONFLICT_POLICIES)
        )
    result["conflict_policy"] = conflict_policy
    return result


def validate_client_config(config: Mapping[str, Any]) -> dict:
    """Validate and normalize client configuration."""
    if not isinstance(config, Mapping):
        raise ConfigError("client config must be a dictionary")

    result = _validate_host_port(config)
    _require_positive_int(result, "timeout")
    _require_positive_int(result, "chunk_size")

    if "max_concurrent_uploads" not in result:
        if "MAX_CONCURRENT_UPLOADS" in result:
            result["max_concurrent_uploads"] = result["MAX_CONCURRENT_UPLOADS"]
        elif "max_workers" in result:
            result["max_concurrent_uploads"] = result["max_workers"]

    _require_positive_int(
        result,
        "max_concurrent_uploads",
    )
    return result


def validate_config(
    config: Mapping[str, Any],
    config_type: str = "server",
) -> dict:
    """Validate server or client configuration."""
    if config_type not in ("server", "client"):
        raise ConfigError("config_type must be 'server' or 'client'")
    if config_type == "server":
        return validate_server_config(config)
    return validate_client_config(config)


def load_server_config(
    path: str | Path | None = None,
) -> dict:
    """Load server config; use defaults when the config file does not exist."""
    config_path = DEFAULT_SERVER_CONFIG_PATH if path is None else Path(path)
    if not config_path.exists():
        return validate_server_config(DEFAULT_SERVER_CONFIG)
    config = load_json_config(config_path, DEFAULT_SERVER_CONFIG)
    return validate_server_config(config)


def load_client_config(
    path: str | Path | None = None,
) -> dict:
    """Load client config; use defaults when the config file does not exist."""
    config_path = DEFAULT_CLIENT_CONFIG_PATH if path is None else Path(path)
    if not config_path.exists():
        return validate_client_config(DEFAULT_CLIENT_CONFIG)
    config = load_json_config(config_path, DEFAULT_CLIENT_CONFIG)
    return validate_client_config(config)
