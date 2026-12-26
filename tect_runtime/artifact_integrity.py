"""Byte-level verification for locally available ResearchOS evidence artifacts.

This module verifies content integrity against a caller-supplied SHA-256 digest.
It does not authenticate the source, prove custody, or establish scientific truth.
"""
from __future__ import annotations

import errno
import hashlib
import os
import re
import stat
from pathlib import Path
from typing import Any

_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
_CHUNK_SIZE = 1024 * 1024


def verify_artifact(
    artifact_root: str | os.PathLike[str],
    relative_path: str | os.PathLike[str],
    expected_sha256: str,
) -> dict[str, Any]:
    """Hash actual bytes beneath *artifact_root* using descriptor-relative access.

    Symlinks are rejected at every path component. Descriptor-relative opens
    with O_NOFOLLOW prevent path traversal and avoid resolving a path and then
    reopening it through a replaceable symlink. Platforms without the required
    safe-open primitives return UNSUPPORTED rather than weakening confinement.

    Status values: VERIFIED, MISMATCH, UNAVAILABLE, UNSUPPORTED, NOT_CHECKED.
    NOT_CHECKED is reserved for callers that intentionally skip verification.
    """
    if not isinstance(expected_sha256, str) or not _SHA256.fullmatch(expected_sha256):
        return _result("UNSUPPORTED", reason="INVALID_EXPECTED_SHA256")

    try:
        supplied = Path(relative_path)
    except (TypeError, ValueError):
        return _result("UNSUPPORTED", reason="INVALID_RELATIVE_PATH")

    if not str(relative_path) or supplied.is_absolute() or any(
        part in {"..", ""} for part in supplied.parts
    ):
        return _result("UNSUPPORTED", reason="PATH_MUST_BE_RELATIVE_AND_CONFINED")
    parts = supplied.parts
    if not parts or any(part == "." for part in parts):
        return _result("UNSUPPORTED", reason="INVALID_RELATIVE_PATH")

    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY") or os.open not in os.supports_dir_fd:
        return _result("UNSUPPORTED", reason="SAFE_DESCRIPTOR_RELATIVE_OPEN_UNSUPPORTED")

    try:
        root = Path(artifact_root).resolve(strict=True)
        root_fd = os.open(str(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return _result("UNAVAILABLE", reason="ARTIFACT_ROOT_NOT_FOUND")
    except (OSError, RuntimeError, TypeError, ValueError):
        return _result("UNAVAILABLE", reason="ARTIFACT_ROOT_UNAVAILABLE")

    current_fd = root_fd
    owned_directory_fd = False
    artifact_fd: int | None = None
    try:
        for component in parts[:-1]:
            try:
                next_fd = os.open(
                    component,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=current_fd,
                )
            except OSError as exc:
                if exc.errno == errno.ELOOP:
                    return _result("UNSUPPORTED", reason="SYMLINK_COMPONENT_NOT_ALLOWED")
                if exc.errno in {errno.ENOENT, errno.ENOTDIR}:
                    return _result("UNAVAILABLE", reason="ARTIFACT_PATH_UNAVAILABLE")
                return _result("UNAVAILABLE", reason="ARTIFACT_PATH_CANNOT_BE_OPENED")
            if owned_directory_fd:
                os.close(current_fd)
            current_fd = next_fd
            owned_directory_fd = True

        try:
            artifact_fd = os.open(
                parts[-1],
                os.O_RDONLY | os.O_NOFOLLOW,
                dir_fd=current_fd,
            )
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                return _result("UNSUPPORTED", reason="SYMLINK_ARTIFACT_NOT_ALLOWED")
            if exc.errno in {errno.ENOENT, errno.ENOTDIR}:
                return _result("UNAVAILABLE", reason="ARTIFACT_NOT_FOUND")
            return _result("UNAVAILABLE", reason="ARTIFACT_CANNOT_BE_OPENED")

        metadata = os.fstat(artifact_fd)
        if not stat.S_ISREG(metadata.st_mode):
            return _result("UNSUPPORTED", reason="ARTIFACT_MUST_BE_A_REGULAR_FILE")

        digest = hashlib.sha256()
        while True:
            chunk = os.read(artifact_fd, _CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
        actual = digest.hexdigest()
    except OSError:
        return _result("UNAVAILABLE", reason="ARTIFACT_READ_FAILED")
    finally:
        if artifact_fd is not None:
            os.close(artifact_fd)
        if owned_directory_fd:
            os.close(current_fd)
        os.close(root_fd)

    expected = expected_sha256.lower()
    status = "VERIFIED" if actual == expected else "MISMATCH"
    return _result(
        status,
        expected_sha256=expected,
        actual_sha256=actual,
        bytes_hashed=metadata.st_size,
        reason=None if status == "VERIFIED" else "SHA256_MISMATCH",
    )


def _result(
    status: str,
    *,
    expected_sha256: str | None = None,
    actual_sha256: str | None = None,
    bytes_hashed: int | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    return {
        "schema": "researchos.artifact-integrity-result/1.0",
        "status": status,
        "verified": status == "VERIFIED",
        "algorithm": "sha256" if status in {"VERIFIED", "MISMATCH"} else None,
        "expected_sha256": expected_sha256,
        "actual_sha256": actual_sha256,
        "bytes_hashed": bytes_hashed,
        "reason": reason,
        "source_authenticated": False,
        "custody_authenticated": False,
        "scientific_truth_asserted": False,
    }
