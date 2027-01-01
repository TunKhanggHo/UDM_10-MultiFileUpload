"""Unit tests for Code/Server/logger.py (TV3)."""
from __future__ import annotations

import sys
from pathlib import Path

_CODE_DIR = Path(__file__).resolve().parents[1]
for _path in (str(_CODE_DIR), str(_CODE_DIR / "Server")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import logger as server_logger  # noqa: E402


def read_lines(log_file):
    return log_file.read_text(encoding="utf-8").splitlines()


def test_setup_logger_writes_info_line(tmp_path):
    log_file = tmp_path / "server.log"
    log = server_logger.setup_logger(str(log_file))
    server_logger.log_upload(log, "127.0.0.1", "a.txt", 10, "rename", "accept", "success")
    lines = read_lines(log_file)
    assert len(lines) == 1
    assert "INFO" in lines[0]
    assert "client=127.0.0.1" in lines[0]
    assert "file=a.txt" in lines[0]
    assert "size=10" in lines[0]
    assert "mode=rename" in lines[0]
    assert "action=accept" in lines[0]
    assert "result=success" in lines[0]


def test_log_upload_warning_for_reject(tmp_path):
    log_file = tmp_path / "server.log"
    log = server_logger.setup_logger(str(log_file))
    server_logger.log_upload(log, "127.0.0.1", "a.txt", 10, "rename", "reject", "rejected", "INVALID_FILENAME")
    line = read_lines(log_file)[-1]
    assert "WARNING" in line
    assert "error=INVALID_FILENAME" in line


def test_log_upload_warning_for_skip(tmp_path):
    log_file = tmp_path / "server.log"
    log = server_logger.setup_logger(str(log_file))
    server_logger.log_upload(log, "127.0.0.1", "a.txt", 10, "skip", "skip", "skipped")
    line = read_lines(log_file)[-1]
    assert "WARNING" in line


def test_log_upload_error_for_failure(tmp_path):
    log_file = tmp_path / "server.log"
    log = server_logger.setup_logger(str(log_file))
    server_logger.log_upload(log, "127.0.0.1", "a.txt", 10, "rename", "error", "error", "NETWORK_ERROR")
    line = read_lines(log_file)[-1]
    assert "ERROR" in line
    assert "error=NETWORK_ERROR" in line


def test_setup_logger_does_not_duplicate_handlers(tmp_path):
    log_file = tmp_path / "server.log"
    log = server_logger.setup_logger(str(log_file))
    count = len(log.handlers)
    server_logger.setup_logger(str(log_file))
    assert len(log.handlers) == count


def test_log_upload_never_raises_with_broken_logger():
    server_logger.log_upload(None, "127.0.0.1", "a.txt", 10, "rename", "accept", "success")


def test_log_upload_sanitizes_newlines(tmp_path):
    log_file = tmp_path / "server.log"
    log = server_logger.setup_logger(str(log_file))
    server_logger.log_upload(log, "127.0.0.1", "bad\nname.txt", 10, "rename", "reject", "rejected", "INVALID_FILENAME")
    lines = read_lines(log_file)
    assert len(lines) == 1
    assert "bad name.txt" in lines[0]