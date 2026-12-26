import hashlib

from tect_runtime.evidence_binding import bind_evidence_to_claim, SCHEMA, VERIFY_SCHEMA


def digest(data):
    return hashlib.sha256(data).hexdigest()


def records():
    payload = b"experiment output"
    return (
        {"id": "claim-1", "version": 2, "statement": "A measured result",},
        {"id": "experiment-1", "claim_id": "claim-1", "claim_version": 2},
        {"id": "artifact-1", "experiment_id": "experiment-1",
         "relative_path": "run-1/result.bin", "sha256": digest(payload)},
        {"schema": VERIFY_SCHEMA, "status": "VERIFIED", "verified": True,
         "algorithm": "sha256", "expected_sha256": digest(payload),
         "actual_sha256": digest(payload), "bytes_hashed": len(payload)},
    )


def test_binds_claim_experiment_artifact_and_verified_bytes():
    claim, experiment, artifact, verification = records()
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert result["schema"] == SCHEMA
    assert result["disposition"] == "BOUND"
    assert result["eligible_for_tect_review"] is True
    assert len(result["binding_sha256"]) == 64
    assert result["scientific_truth_asserted"] is False
    assert result["epistemic_state_mutated"] is False


def test_rejects_orphan_experiment_claim_reference():
    claim, experiment, artifact, verification = records()
    experiment["claim_id"] = "other-claim"
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert result["disposition"] == "BLOCKED"
    assert "EXPERIMENT_CLAIM_REFERENCE_MISMATCH" in result["blockers"]


def test_rejects_stale_claim_version():
    claim, experiment, artifact, verification = records()
    experiment["claim_version"] = 1
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert "EXPERIMENT_CLAIM_VERSION_MISMATCH" in result["blockers"]


def test_rejects_artifact_attached_to_wrong_experiment():
    claim, experiment, artifact, verification = records()
    artifact["experiment_id"] = "other-experiment"
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert "ARTIFACT_EXPERIMENT_REFERENCE_MISMATCH" in result["blockers"]


def test_rejects_path_traversal():
    claim, experiment, artifact, verification = records()
    artifact["relative_path"] = "../outside.bin"
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert "ARTIFACT_PATH_NOT_CONFINED" in result["blockers"]


def test_rejects_digest_disagreement():
    claim, experiment, artifact, verification = records()
    verification["actual_sha256"] = "0" * 64
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert "VERIFICATION_DIGEST_MISMATCH" in result["blockers"]


def test_rejects_unverified_artifact():
    claim, experiment, artifact, verification = records()
    verification["status"] = "MISMATCH"
    verification["verified"] = False
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert "ARTIFACT_INTEGRITY_NOT_VERIFIED" in result["blockers"]


def test_rejects_malformed_and_missing_records():
    result = bind_evidence_to_claim({}, {}, {}, {})
    assert result["disposition"] == "BLOCKED"
    assert result["eligible_for_tect_review"] is False


def test_end_to_end_with_actual_artifact_verifier(tmp_path):
    from tect_runtime.artifact_integrity import verify_artifact

    claim, experiment, artifact, _ = records()
    payload = b"experiment output"
    root = tmp_path / "evidence"
    root.mkdir()
    target = root / artifact["relative_path"]
    target.parent.mkdir()
    target.write_bytes(payload)
    verification = verify_artifact(root, artifact["relative_path"], artifact["sha256"])
    result = bind_evidence_to_claim(claim, experiment, artifact, verification)
    assert result["disposition"] == "BOUND"
    assert result["bytes_hashed"] == len(payload)


def test_rejects_dot_and_empty_path_components():
    claim, experiment, artifact, verification = records()
    for path in (".", "run-1/./result.bin", "run-1//result.bin"):
        artifact["relative_path"] = path
        result = bind_evidence_to_claim(claim, experiment, artifact, verification)
        assert "ARTIFACT_PATH_NOT_CONFINED" in result["blockers"]
