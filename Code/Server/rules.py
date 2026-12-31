"""Validation rules and file-handling policy for the upload server (UDM_10).

Owner: TV3 - Server Rules, Log & Validation.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

# Cho phép import Code/Shared khi chạy từ Code/ hoặc từ thư mục gốc repo
_CODE_DIR = Path(__file__).resolve().parent.parent
if str(_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(_CODE_DIR))

from Shared import protocol


class Action(str, Enum):
    ACCEPT = "accept"
    REJECT = "reject"
    RENAME = "rename"
    OVERWRITE = "overwrite"
    SKIP = "skip"


@dataclass(frozen=True)
class ValidationResult:
    action: Action
    error_code: str | None = None
    message: str = ""
    filename: str | None = None
    target_path: str | None = None


def validate_metadata(metadata: dict) -> ValidationResult:
    """Validate upload-start metadata via protocol.validate_upload_metadata.

    Valid metadata -> ACCEPT with filename = safe filename.
    protocol.ProtocolError(code) -> REJECT with error_code = code.
    """
    try:
        filename = protocol.validate_upload_metadata(metadata)
    except protocol.ProtocolError as exc:
        code = str(exc) or protocol.ERROR_INVALID_METADATA
        return ValidationResult(
            action=Action.REJECT,
            error_code=code,
            message=f"Invalid upload metadata: {code}",
        )
    return ValidationResult(
        action=Action.ACCEPT,
        filename=filename,
        message="Metadata is valid",
    )


def resolve_target_path(upload_dir: str, filename: str) -> ValidationResult:
    """Normalize destination and ensure it stays inside upload_dir.

    Safe -> ACCEPT with target_path (absolute, normalized).
    Unsafe name or path escaping upload_dir -> REJECT(protocol.ERROR_FILENAME).
    """
    if not protocol.is_safe_filename(filename):
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_FILENAME,
            message="Unsafe filename",
        )

    base_dir = Path(upload_dir).resolve()
    target = (base_dir / filename).resolve()

    try:
        target.relative_to(base_dir)
    except ValueError:
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_FILENAME,
            message="Target path escapes upload directory",
        )

    if target == base_dir:
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_FILENAME,
            message="Target path is the upload directory itself",
        )

    return ValidationResult(
        action=Action.ACCEPT,
        filename=filename,
        target_path=str(target),
        message="Target path is safe",
    )


def apply_conflict_policy(upload_dir: str, filename: str, policy: str) -> ValidationResult:
    """Apply rename / overwrite / skip when destination already exists.

    Expected:
      - not exists -> ACCEPT
      - rename     -> RENAME with new unique filename
      - overwrite  -> OVERWRITE
      - skip       -> SKIP
      - invalid    -> REJECT(protocol.ERROR_INVALID_METADATA)
    """
    raise NotImplementedError


def check_actual_size(declared_size: int, actual_size: int, max_file_size: int) -> ValidationResult:
    """Compare real received size with declared size and configured limit.

    actual_size > max_file_size -> REJECT(protocol.ERROR_FILE_TOO_LARGE)
    actual_size != declared_size -> REJECT(protocol.ERROR_INVALID_METADATA)
    otherwise -> ACCEPT
    """
    if not isinstance(declared_size, int) or not isinstance(actual_size, int):
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_INVALID_METADATA,
            message="File size must be an integer",
        )
    if declared_size < 0 or actual_size < 0:
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_INVALID_METADATA,
            message="File size must be non-negative",
        )
    if actual_size > max_file_size:
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_FILE_TOO_LARGE,
            message=f"File exceeds limit of {max_file_size} bytes",
        )
    if actual_size != declared_size:
        return ValidationResult(
            action=Action.REJECT,
            error_code=protocol.ERROR_INVALID_METADATA,
            message=f"Declared size {declared_size} does not match actual size {actual_size}",
        )
    return ValidationResult(
        action=Action.ACCEPT,
        message="File size is valid",
    )


def validate_upload(metadata: dict, config: dict) -> ValidationResult:
    """Full pipeline for an UPLOAD_START message:
    validate_metadata -> resolve_target_path -> apply_conflict_policy.
    """
    raise NotImplementedError