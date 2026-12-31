"""Validation rules and file-handling policy for the upload server (UDM_10).

Owner: TV3 - Server Rules, Log & Validation.
Status: skeleton only; logic is implemented in the following days.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

# TODO: adjust import to match how the repo imports Code/Shared/protocol.py
import protocol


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

    Expected:
      - valid -> ACCEPT with filename = safe filename
      - ProtocolError(code) -> REJECT with error_code = code
    """
    raise NotImplementedError


def resolve_target_path(upload_dir: str, filename: str) -> ValidationResult:
    """Normalize destination and ensure it stays inside upload_dir.

    Expected:
      - safe -> ACCEPT with target_path
      - traversal/outside -> REJECT(protocol.ERROR_FILENAME)
    """
    raise NotImplementedError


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

    Expected:
      - actual_size > max_file_size -> REJECT(protocol.ERROR_FILE_TOO_LARGE)
      - actual_size != declared_size -> REJECT(protocol.ERROR_INVALID_METADATA)
      - otherwise -> ACCEPT
    """
    raise NotImplementedError


def validate_upload(metadata: dict, config: dict) -> ValidationResult:
    """Full pipeline for an UPLOAD_START message:
    validate_metadata -> resolve_target_path -> apply_conflict_policy.
    """
    raise NotImplementedError