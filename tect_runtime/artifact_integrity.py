"""Byte-level verification for locally available ResearchOS evidence artifacts.

This module verifies content integrity against a caller-supplied SHA-256 digest.
It does not authenticate the source, prove custody, or establish scientific truth.
"""
from __future__ import annotations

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
    """Hash the actual bytes of an artifact beneath *artifact_root*.

    Symlinks are resolved before access and the resolved target must remain
    beneath the resolved root. The final open uses O_NOFOLLOW where supported.
    Absolute paths, traversal, directories, special files, and malformed
    expected digests fail closed.

    Status values:
      VERIFIED      actual bytes match expected SHA-256
      MISMATCH      actual bytes do not match expected SHA-256
      UNAVAILABLE   root or artifact cannot be accessed
      UNSUPPORTED   path/type/digest is not supported by this local verifier
      NOT_CHECKED   reserved for callers that intentionally did not verify
    """
    if not isinstance(expected_sha256, str) or not _SHA256.fullmatch(expected_sha256):
        return _result("UNSUPPORTED", reason="INVALID_EXPECTED_SHA256")

    try:
        supplied = Path(relative_path)
    except (TypeError, ValueError):
        return _result("UNSUPPORTED", reason="INVALID_RELATIVE_PATH")

    if not str(relative_path) or supplied.is_absolute() or any(
        part == ".." for part in supplied.parts
    ):
        return _result("UNSUPPORTED", reason="PATH_MUST_BE_RELATIVE_AND_CONFINED")

    try:
        root = Path(artifact_root).resolve(strict=True)
        candidate = (root / supplied).resolve(strict=True)
    except FileNotFoundError:
        return _result("UNAVAILABLE", reason="ARTIFACT_NOT_FOUND")
    except (OSError, RuntimeError, ValueError):
        return _result("UNAVAILABLE", reason="ARTIFACT_ROOT_OR_PATH_UNAVAILABLE")

    try:
        candidate.relative_to(root)
    except ValueError:
        return _result("UNSUPPORTED", reason="PATH_ESCAPES_ARTIFACT_ROOT")

    try:
        flags = os.O_RDONLY
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(str(candidate), flags)
    except FileNotFoundError:
        return _result("UNAVAILABLE", reason="ARTIFACT_NOT_FOUND")
    except (OSError, ValueError):
        return _result("UNAVAILABLE", reason="ARTIFACT_CANNOT_BE_OPENED")

    try:
        metadata = os.fstat(fd)
        if not stat.S_ISREG(metadata.st_mode):
            return _result("UNSUPPORTED", reason="ARTIFACT_MUST_BE_A_REGULAR_FILE")
        digest = hashlib.sha256()
        while True:
            chunk = os.read(fd, _CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
        actual = digest.hexdigest()
    except OSError:
        return _result("UNAVAILABLE", reason="ARTIFACT_READ_FAILED")
    finally:
        os.close(fd)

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
