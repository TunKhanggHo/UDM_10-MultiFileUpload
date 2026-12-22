"""Shared TCP upload protocol helpers."""

from __future__ import annotations

import hashlib
import json
import socket
import struct
from pathlib import PureWindowsPath
from typing import BinaryIO


CHUNK_SIZE = 64 * 1024
HEADER_SIZE = 4
MAX_JSON_SIZE = 1024 * 1024
MAX_FILE_SIZE = 1024 * 1024 * 1024

UPLOAD_START = "UPLOAD_START"
UPLOAD_DATA = "UPLOAD_DATA"
UPLOAD_END = "UPLOAD_END"
UPLOAD_OK = "UPLOAD_OK"
UPLOAD_ERROR = "UPLOAD_ERROR"

CONFLICT_RENAME = "rename"
CONFLICT_OVERWRITE = "overwrite"
CONFLICT_SKIP = "skip"
CONFLICT_POLICIES = (
    CONFLICT_RENAME,
    CONFLICT_OVERWRITE,
    CONFLICT_SKIP,
)

ERROR_INVALID_METADATA = "INVALID_METADATA"
ERROR_FILE_TOO_LARGE = "FILE_TOO_LARGE"
ERROR_FILENAME = "INVALID_FILENAME"
ERROR_FILE_EXISTS = "FILE_EXISTS"
ERROR_CHECKSUM = "CHECKSUM_MISMATCH"
ERROR_NETWORK = "NETWORK_ERROR"


class ProtocolError(Exception):
    """Raised when an invalid or incomplete protocol message is received."""


def recv_exact(sock: socket.socket, size: int) -> bytes:
    """Receive exactly size bytes or raise ProtocolError on a closed connection."""
    if size < 0:
        raise ValueError("size must be non-negative")

    chunks = bytearray()
    while len(chunks) < size:
        packet = sock.recv(size - len(chunks))
        if not packet:
            raise ProtocolError(
                f"Connection closed after {len(chunks)} of {size} bytes"
            )
        chunks.extend(packet)
    return bytes(chunks)


def send_json(sock: socket.socket, message: dict) -> None:
    """Send a JSON object as a 4-byte length header followed by JSON bytes."""
    if not isinstance(message, dict):
        raise TypeError("message must be a dictionary")

    payload = json.dumps(
        message,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    if len(payload) > MAX_JSON_SIZE:
        raise ProtocolError(
            f"JSON payload exceeds the {MAX_JSON_SIZE} byte limit"
        )

    sock.sendall(struct.pack("!I", len(payload)))
    sock.sendall(payload)


def recv_json(sock: socket.socket) -> dict:
    """Receive and validate a length-framed JSON object."""
    header = recv_exact(sock, HEADER_SIZE)
    length = struct.unpack("!I", header)[0]

    if length <= 0 or length > MAX_JSON_SIZE:
        raise ProtocolError(
            f"JSON payload size {length} must be between 1 "
            f"and {MAX_JSON_SIZE} bytes"
        )

    payload = recv_exact(sock, length)
    try:
        message = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError("Invalid UTF-8 JSON payload") from exc

    if not isinstance(message, dict):
        raise ProtocolError("JSON message must be an object")
    return message


def calculate_sha256(file_path: str) -> str:
    """Calculate SHA-256 for a file."""
    digest = hashlib.sha256()
    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def calculate_stream_sha256(stream: BinaryIO) -> str:
    """Calculate SHA-256 for an already-open binary stream."""
    digest = hashlib.sha256()
    while True:
        chunk = stream.read(CHUNK_SIZE)
        if not chunk:
            break
        digest.update(chunk)
    return digest.hexdigest()


def is_safe_filename(filename: str) -> bool:
    """Return whether filename is safe for use as a server upload basename."""
    if not isinstance(filename, str):
        return False
    if not filename or filename in (".", ".."):
        return False
    if "\x00" in filename:
        return False
    if any(ord(char) < 32 for char in filename):
        return False
    if ":" in filename:
        return False
    if "/" in filename or "\\" in filename:
        return False
    if PureWindowsPath(filename).is_absolute():
        return False
    if filename.rstrip(". ") != filename:
        return False

    stem = filename.split(".", 1)[0].rstrip(" .").upper()
    reserved_names = {
        "CON", "PRN", "AUX", "NUL",
        "COM1", "COM2", "COM3", "COM4", "COM5",
        "COM6", "COM7", "COM8", "COM9",
        "LPT1", "LPT2", "LPT3", "LPT4", "LPT5",
        "LPT6", "LPT7", "LPT8", "LPT9",
    }
    return stem not in reserved_names


def validate_upload_metadata(metadata: dict) -> str:
    """Validate upload-start metadata and return its safe filename."""
    if not isinstance(metadata, dict):
        raise ProtocolError(ERROR_INVALID_METADATA)
    if metadata.get("type") != UPLOAD_START:
        raise ProtocolError(ERROR_INVALID_METADATA)

    filename = metadata.get("filename")
    size = metadata.get("size")
    sha256 = metadata.get("sha256")
    get_conflict_policy(metadata)

    if not is_safe_filename(filename):
        raise ProtocolError(ERROR_FILENAME)
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        raise ProtocolError(ERROR_INVALID_METADATA)
    if size > MAX_FILE_SIZE:
        raise ProtocolError(ERROR_FILE_TOO_LARGE)
    if not isinstance(sha256, str) or len(sha256) != 64:
        raise ProtocolError(ERROR_INVALID_METADATA)

    try:
        int(sha256, 16)
    except ValueError as exc:
        raise ProtocolError(ERROR_INVALID_METADATA) from exc

    return filename


def get_conflict_policy(metadata: dict) -> str:
    """Return and validate the conflict policy from upload metadata."""
    policy = metadata.get("conflict_policy", CONFLICT_RENAME)
    if policy not in CONFLICT_POLICIES:
        raise ProtocolError(ERROR_INVALID_METADATA)
    return policy


# Compatibility aliases for callers that prefer shorter names.
recv_all = recv_exact
send_message = send_json
recv_message = recv_json
sha256_file = calculate_sha256