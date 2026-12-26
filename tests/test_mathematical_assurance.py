import hashlib
from pathlib import Path

from tect_runtime.mathematical_assurance import (
    ARTIFACT_MANIFEST_SCHEMA,
    assess_mathematical_claim,
)

ARTIFACT_BYTES = b"researchos deterministic test artifact"
D = hashlib.sha256(ARTIFACT_BYTES).hexdigest()


def dossier(kind="COMPUTATIONAL_OBSERVATION"):
    evidence = {
        "protocol_sha256": D, "input_sha256": D, "output_sha256": D,
        "execution_reproducible": True,
    }
    if kind == "EMPIRICAL_RESULT":
        evidence = {"estimand": "ATE", "design": "randomized", "uncertainty": "95% interval",
                    "controls": "negative control", "sensitivity_analysis": "bounded",
                    "independent_reproduction_status": "PLAN_RECORDED"}
    elif kind == "SYMBOLIC_IDENTITY":
        evidence = {"exact_expression": "f(x)=g(x)", "domain_checks": ["x in R"],
                    "singularity_checks": "denominators nonzero", "independent_cas_or_hand_derivation": "hand derivation"}
    elif kind == "FORMAL_THEOREM":
        evidence = {"proof_artifact_sha256": D}
    elif kind == "CONJECTURE":
        evidence = {"supporting_evidence": "finite computational evidence", "disposition": "CONJECTURE"}
    return {
        "schema": "imia.mathematical-claim/1.0", "claim_id": "claim-001",
        "claim_type": kind, "statement": "For all x in the declared domain, f(x) = g(x).",
        "domain": "x in {0, 1, 2}", "assumptions": ["The input domain is exactly the declared finite set."],
        "derivation": {"method": "independent hand derivation", "artifact_sha256": D},
        "proof_obligations": [{"id": "PO-1", "description": "Check all domain elements", "status": "DISCHARGED"}],
        "counterexample_search": {"method": "exhaustive enumeration", "scope": "all three domain elements", "status": "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"},
        "independent_check": {"method": "separate reference implementation", "status": "PASSED", "artifact_sha256": D},
        "validation": {"software_tests": "PASSED", "mathematical_review": "PASSED", "formal_proof": "NOT_APPLICABLE"},
        "provenance": [{"kind": "input", "reference": "fixture://finite-domain", "sha256": D}],
        "limitations": ["Only the finite declared domain is covered."],
        "class_evidence": evidence,
    }


def with_artifact_manifest(claim, root: Path):
    """Write one local artifact for every digest-bearing claim field."""
    entries = []
    def visit(value, prefix=""):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "artifact_manifest":
                    continue
                field = f"{prefix}.{key}" if prefix else key
                if (key.endswith("_sha256") or key == "sha256") and isinstance(child, str):
                    entries.append((field, child))
                else:
                    visit(child, field)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                visit(child, f"{prefix}[{index}]")
    visit(claim)
    manifest_entries = []
    for index, (field, digest) in enumerate(entries):
        relative_path = f"evidence/artifact-{index}.bin"
        path = root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(ARTIFACT_BYTES)
        manifest_entries.append({
            "artifact_id": f"artifact-{index}",
            "relative_path": relative_path,
            "sha256": digest,
            "claim_field": field,
            "required": True,
        })
    claim["artifact_manifest"] = {
        "schema": ARTIFACT_MANIFEST_SCHEMA,
        "artifacts": manifest_entries,
    }
    return claim


def assess(claim, root):
    return assess_mathematical_claim(claim, artifact_root=str(root))


def test_complete_claim_requires_verified_bytes_and_is_only_eligible_for_review(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    result = assess(item, tmp_path)
    assert result["eligible_for_review"] is True
    assert result["disposition"] == "ELIGIBLE_FOR_HUMAN_REVIEW"
    assert result["artifact_checks"]
    assert all(x["status"] == "VERIFIED" for x in result["artifact_checks"])
    assert result["scientific_truth_asserted"] is False
    assert result["theorem_certified"] is False
    assert result["epistemic_state_mutated"] is False


def test_open_obligation_blocks(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["proof_obligations"][0]["status"] = "OPEN"
    assert not assess(item, tmp_path)["eligible_for_review"]


def test_counterexample_blocks(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["counterexample_search"]["status"] = "COUNTEREXAMPLE_FOUND"
    assert not assess(item, tmp_path)["eligible_for_review"]


def test_formal_theorem_requires_kernel_verified_proof_metadata(tmp_path):
    item = with_artifact_manifest(dossier("FORMAL_THEOREM"), tmp_path)
    assert not assess(item, tmp_path)["eligible_for_review"]
    item["validation"].update({"formal_proof": "KERNEL_VERIFIED", "prover": "Lean",
                               "prover_version": "4.x", "trusted_kernel": "Lean kernel"})
    assert assess(item, tmp_path)["eligible_for_review"]


def test_empirical_claim_requires_design_uncertainty_and_sensitivity(tmp_path):
    item = with_artifact_manifest(dossier("EMPIRICAL_RESULT"), tmp_path)
    assert assess(item, tmp_path)["eligible_for_review"]
    del item["class_evidence"]["uncertainty"]
    assert "EMPIRICAL_EVIDENCE_MISSING_UNCERTAINTY" in assess(item, tmp_path)["blockers"]


def test_conjecture_is_never_promoted_to_theorem(tmp_path):
    item = with_artifact_manifest(dossier("CONJECTURE"), tmp_path)
    result = assess(item, tmp_path)
    assert result["eligible_for_review"]
    assert result["theorem_certified"] is False


def test_not_applicable_obligation_requires_rationale(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["proof_obligations"][0]["status"] = "NOT_APPLICABLE"
    assert not assess(item, tmp_path)["eligible_for_review"]
    item["proof_obligations"][0]["rationale"] = "No proof obligation applies to this descriptive check."
    assert assess(item, tmp_path)["eligible_for_review"]


def test_missing_independent_artifact_digest_blocks(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["independent_check"].pop("artifact_sha256")
    assert not assess(item, tmp_path)["eligible_for_review"]


def test_malformed_search_fails_closed_without_crashing(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["counterexample_search"] = None
    assert not assess(item, tmp_path)["eligible_for_review"]


def test_unhashable_enum_values_fail_closed_without_crashing(tmp_path):
    candidates = []
    item = with_artifact_manifest(dossier(), tmp_path / "one")
    item["proof_obligations"][0]["status"] = ["DISCHARGED"]
    candidates.append((item, tmp_path / "one"))

    item = with_artifact_manifest(dossier(), tmp_path / "two")
    item["validation"]["software_tests"] = {"PASSED": True}
    candidates.append((item, tmp_path / "two"))

    item = with_artifact_manifest(dossier("EMPIRICAL_RESULT"), tmp_path / "three")
    item["class_evidence"]["independent_reproduction_status"] = ["REPRODUCED"]
    candidates.append((item, tmp_path / "three"))

    for candidate, root in candidates:
        result = assess(candidate, root)
        assert result["disposition"] == "BLOCKED"
        assert result["eligible_for_review"] is False


def test_missing_manifest_blocks_even_when_digest_strings_look_valid(tmp_path):
    result = assess_mathematical_claim(dossier(), artifact_root=str(tmp_path))
    assert result["disposition"] == "BLOCKED"
    assert "MISSING_ARTIFACT_MANIFEST" in result["blockers"]


def test_missing_artifact_root_blocks(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    result = assess_mathematical_claim(item)
    assert "ARTIFACT_ROOT_REQUIRED" in result["blockers"]


def test_tampered_artifact_blocks_claim(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    artifact = item["artifact_manifest"]["artifacts"][0]
    (tmp_path / artifact["relative_path"]).write_bytes(b"tampered")
    result = assess(item, tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert any(x.startswith("REQUIRED_ARTIFACT_MISMATCH:") for x in result["blockers"])


def test_missing_artifact_blocks_claim(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    artifact = item["artifact_manifest"]["artifacts"][0]
    (tmp_path / artifact["relative_path"]).unlink()
    result = assess(item, tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert any(x.startswith("REQUIRED_ARTIFACT_UNAVAILABLE:") for x in result["blockers"])


def test_manifest_digest_must_match_claim_field(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["artifact_manifest"]["artifacts"][0]["sha256"] = "0" * 64
    result = assess(item, tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert any(x.startswith("ARTIFACT_DIGEST_BINDING_MISMATCH:") for x in result["blockers"])


def test_each_claim_digest_requires_exactly_one_manifest_binding(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["artifact_manifest"]["artifacts"].pop()
    result = assess(item, tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert any(x.startswith("CLAIM_ARTIFACT_BINDING_COUNT_INVALID:") for x in result["blockers"])


def test_artifact_manifest_rejects_duplicate_paths(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    item["artifact_manifest"]["artifacts"][1]["relative_path"] = item["artifact_manifest"]["artifacts"][0]["relative_path"]
    result = assess(item, tmp_path)
    assert "ARTIFACT_PATH_MISSING_OR_DUPLICATED" in result["blockers"]


def test_symlink_artifact_is_not_accepted(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    artifact = item["artifact_manifest"]["artifacts"][0]
    path = tmp_path / artifact["relative_path"]
    target = tmp_path / "target.bin"
    target.write_bytes(ARTIFACT_BYTES)
    path.unlink()
    path.symlink_to(target)
    result = assess(item, tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert any(x.startswith("REQUIRED_ARTIFACT_UNSUPPORTED:") for x in result["blockers"])


def test_result_does_not_authenticate_source_or_custody(tmp_path):
    item = with_artifact_manifest(dossier(), tmp_path)
    result = assess(item, tmp_path)
    assert all(x["source_authenticated"] is False for x in result["artifact_checks"])
    assert all(x["custody_authenticated"] is False for x in result["artifact_checks"])
    assert result["scientific_truth_asserted"] is False
