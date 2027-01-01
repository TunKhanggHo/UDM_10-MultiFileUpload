"""Unit tests for Code/Server/rules.py (TV3)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_CODE_DIR = Path(__file__).resolve().parents[1]
for _path in (str(_CODE_DIR), str(_CODE_DIR / "Server")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from Shared import protocol  # noqa: E402
import rules  # noqa: E402
from rules import Action  # noqa: E402


def meta(**kw):
    data = {
        "type": protocol.UPLOAD_START,
        "filename": "a.txt",
        "size": 10,
        "sha256": "0" * 64,
        "conflict_policy": protocol.CONFLICT_RENAME,
    }
    data.update(kw)
    return data


def cfg(upload_dir, **kw):
    data = {"upload_dir": str(upload_dir), "max_file_size": 1024, "conflict_policy": protocol.CONFLICT_RENAME}
    data.update(kw)
    return data


@pytest.fixture
def upload_dir(tmp_path):
    d = tmp_path / "uploads"
    d.mkdir()
    return d


def test_validate_metadata_accept():
    r = rules.validate_metadata(meta())
    assert r.action == Action.ACCEPT and r.filename == "a.txt"


@pytest.mark.parametrize("bad", ["not a dict", {}, meta(type="OTHER")])
def test_validate_metadata_reject_invalid_metadata(bad):
    r = rules.validate_metadata(bad)
    assert r.action == Action.REJECT
    assert r.error_code == protocol.ERROR_INVALID_METADATA


@pytest.mark.parametrize("bad_name", ["../evil.txt", "..\\evil.txt", "sub/a.txt", "", ".", "..", "a.txt "])
def test_validate_metadata_reject_bad_filename(bad_name):
    r = rules.validate_metadata(meta(filename=bad_name))
    assert r.action == Action.REJECT
    assert r.error_code == protocol.ERROR_FILENAME


def test_validate_metadata_reject_negative_size():
    r = rules.validate_metadata(meta(size=-1))
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_INVALID_METADATA


def test_validate_metadata_reject_too_large():
    r = rules.validate_metadata(meta(size=protocol.MAX_FILE_SIZE + 1))
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_FILE_TOO_LARGE


def test_validate_metadata_reject_bad_policy():
    r = rules.validate_metadata(meta(conflict_policy="delete"))
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_INVALID_METADATA


def test_resolve_target_path_accept(upload_dir):
    r = rules.resolve_target_path(str(upload_dir), "a.txt")
    assert r.action == Action.ACCEPT
    assert r.target_path == str((upload_dir / "a.txt").resolve())


@pytest.mark.parametrize("bad_name", ["../evil.txt", "..\\evil.txt", "sub/a.txt", ".", "..", "", "   "])
def test_resolve_target_path_reject(upload_dir, bad_name):
    r = rules.resolve_target_path(str(upload_dir), bad_name)
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_FILENAME


def test_conflict_accept_when_missing(upload_dir):
    r = rules.apply_conflict_policy(str(upload_dir), "a.txt", protocol.CONFLICT_RENAME)
    assert r.action == Action.ACCEPT and r.filename == "a.txt"


def test_conflict_skip(upload_dir):
    (upload_dir / "a.txt").write_text("x")
    r = rules.apply_conflict_policy(str(upload_dir), "a.txt", protocol.CONFLICT_SKIP)
    assert r.action == Action.SKIP


def test_conflict_overwrite(upload_dir):
    (upload_dir / "a.txt").write_text("x")
    r = rules.apply_conflict_policy(str(upload_dir), "a.txt", protocol.CONFLICT_OVERWRITE)
    assert r.action == Action.OVERWRITE


def test_conflict_rename(upload_dir):
    (upload_dir / "a.txt").write_text("x")
    r = rules.apply_conflict_policy(str(upload_dir), "a.txt", protocol.CONFLICT_RENAME)
    assert r.action == Action.RENAME
    assert r.filename == "a (1).txt"
    assert not (upload_dir / r.filename).exists()


def test_conflict_rename_twice(upload_dir):
    (upload_dir / "a.txt").write_text("x")
    (upload_dir / "a (1).txt").write_text("x")
    r = rules.apply_conflict_policy(str(upload_dir), "a.txt", protocol.CONFLICT_RENAME)
    assert r.action == Action.RENAME and r.filename == "a (2).txt"


def test_conflict_bad_policy(upload_dir):
    (upload_dir / "a.txt").write_text("x")
    r = rules.apply_conflict_policy(str(upload_dir), "a.txt", "delete")
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_INVALID_METADATA


def test_conflict_bad_filename(upload_dir):
    r = rules.apply_conflict_policy(str(upload_dir), "../evil.txt", protocol.CONFLICT_RENAME)
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_FILENAME


def test_size_ok():
    assert rules.check_actual_size(10, 10, 100).action == Action.ACCEPT


def test_size_mismatch():
    r = rules.check_actual_size(10, 20, 100)
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_INVALID_METADATA


def test_size_too_large():
    r = rules.check_actual_size(10, 200, 100)
    assert r.action == Action.REJECT and r.error_code == protocol.ERROR_FILE_TOO_LARGE