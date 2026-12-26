import hashlib
import os

import pytest

from tect_runtime.artifact_integrity import verify_artifact


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_verifies_actual_file_bytes(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    payload = b"reproducible evidence\x00with binary bytes"
    (root / "result.bin").write_bytes(payload)

    result = verify_artifact(root, "result.bin", sha256(payload))

    assert result["status"] == "VERIFIED"
    assert result["verified"] is True
    assert result["actual_sha256"] == sha256(payload)
    assert result["bytes_hashed"] == len(payload)
    assert result["source_authenticated"] is False
    assert result["scientific_truth_asserted"] is False


def test_detects_byte_tampering(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "result.txt").write_bytes(b"original")
    expected = sha256(b"original")
    (root / "result.txt").write_bytes(b"modified")

    result = verify_artifact(root, "result.txt", expected)

    assert result["status"] == "MISMATCH"
    assert result["verified"] is False
    assert result["actual_sha256"] == sha256(b"modified")
    assert result["reason"] == "SHA256_MISMATCH"


def test_missing_artifact_is_unavailable(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()

    result = verify_artifact(root, "missing.bin", "a" * 64)

    assert result["status"] == "UNAVAILABLE"
    assert result["verified"] is False


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/passwd"])
def test_rejects_traversal_and_absolute_paths(tmp_path, path):
    root = tmp_path / "evidence"
    root.mkdir()

    result = verify_artifact(root, path, "a" * 64)

    assert result["status"] == "UNSUPPORTED"
    assert result["reason"] == "PATH_MUST_BE_RELATIVE_AND_CONFINED"


def test_rejects_symlink_escape(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("not inside evidence root", encoding="utf-8")
    try:
        (root / "external.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is not available on this platform")

    result = verify_artifact(root, "external.txt", sha256(outside.read_bytes()))

    assert result["status"] == "UNSUPPORTED"
    assert result["reason"] == "SYMLINK_ARTIFACT_NOT_ALLOWED"


def test_rejects_directories_and_special_file_types(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "folder").mkdir()

    result = verify_artifact(root, "folder", "a" * 64)

    assert result["status"] == "UNSUPPORTED"
    assert result["reason"] == "ARTIFACT_MUST_BE_A_REGULAR_FILE"


def test_invalid_digest_is_not_checked(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "result.txt").write_text("data", encoding="utf-8")

    result = verify_artifact(root, "result.txt", "not-a-digest")

    assert result["status"] == "UNSUPPORTED"
    assert result["reason"] == "INVALID_EXPECTED_SHA256"


def test_rejects_symlink_to_file_inside_root(tmp_path):
    root = tmp_path / "evidence"
    root.mkdir()
    payload = b"internal artifact"
    (root / "original.bin").write_bytes(payload)
    try:
        (root / "alias.bin").symlink_to(root / "original.bin")
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is not available on this platform")

    result = verify_artifact(root, "alias.bin", sha256(payload))

    assert result["status"] == "UNSUPPORTED"
    assert result["reason"] == "SYMLINK_ARTIFACT_NOT_ALLOWED"
