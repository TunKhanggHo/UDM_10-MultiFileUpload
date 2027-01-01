"""Logging helpers for the upload server (UDM_10).

Owner: TV3 - Server Rules, Log & Validation.

Logs go to both the console and a log file. Never log file contents or
other sensitive data: only client IP, sanitized file name, size, mode,
action and result.
"""
from __future__ import annotations

import logging
from pathlib import Path

DEFAULT_LOG_FILE = "logs/server.log"
DEFAULT_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_LOGGER_NAME = "udm10.server"


def _clean(value) -> str:
    """Make a value safe for single-line logging."""
    text = "" if value is None else str(value)
    return text.replace("\r", " ").replace("\n", " ").replace("\t", " ")


def _pick_level(action, result) -> int:
    """INFO for normal activity, WARNING for rejected/skipped, ERROR for failures."""
    action_l = str(action or "").lower()
    result_l = str(result or "").lower()
    if "error" in result_l or result_l in ("failed", "failure", "exception"):
        return logging.ERROR
    if action_l in ("reject", "skip") or result_l in ("reject", "rejected", "skip", "skipped"):
        return logging.WARNING
    return logging.INFO


def setup_logger(log_file: str | None = DEFAULT_LOG_FILE, level: str = DEFAULT_LEVEL) -> logging.Logger:
    """Create (or return) the server logger writing to console and a log file."""
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(getattr(logging, str(level).upper(), logging.INFO))
    logger.propagate = False

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    if not any(isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
               for h in logger.handlers):
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        logger.addHandler(console)

    if log_file:
        try:
            path = Path(log_file)
            path.parent.mkdir(parents=True, exist_ok=True)
            target = str(path.resolve())
            has_file = any(
                isinstance(h, logging.FileHandler) and getattr(h, "baseFilename", None) == target
                for h in logger.handlers
            )
            if not has_file:
                file_handler = logging.FileHandler(target, encoding="utf-8")
                file_handler.setFormatter(formatter)
                logger.addHandler(file_handler)
        except OSError:
            # Logging setup must never break the upload flow.
            pass

    return logger


def log_upload(logger, client_ip, filename, size, mode, action, result, error_code=None) -> None:
    """Log one upload event at the level matching its outcome."""
    try:
        level = _pick_level(action, result)
        parts = [
            f"client={_clean(client_ip) or '-'}",
            f"file={_clean(filename) or '-'}",
            f"size={_clean(size)}",
            f"mode={_clean(mode) or '-'}",
            f"action={_clean(action) or '-'}",
            f"result={_clean(result) or '-'}",
        ]
        if error_code:
            parts.append(f"error={_clean(error_code)}")
        logger.log(level, "upload " + " ".join(parts))
    except Exception:
        # Logging must never crash the upload flow.
        pass