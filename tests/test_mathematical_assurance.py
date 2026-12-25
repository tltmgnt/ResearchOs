from tect_runtime.mathematical_assurance import assess_mathematical_claim

D = "b" * 64


def dossier(kind="COMPUTATIONAL_OBSERVATION"):
    return {
        "schema": "imia.mathematical-claim/1.0", "claim_id": "math-01",
        "claim_type": kind, "statement": "f(x)=g(x) for x in the declared domain",
        "domain": "x in {0,1}", "assumptions": ["Domain is finite and complete."],
        "derivation": {"method": "separate symbolic derivation", "artifact_sha256": D},
        "proof_obligations": [{"id": "PO-1", "description": "Verify both points", "status": "DISCHARGED"}],
        "counterexample_search": {"method": "exhaustive", "scope": "both domain points", "status": "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"},
        "independent_check": {"method": "independent reference implementation", "status": "PASSED", "artifact_sha256": D},
        "validation": {"software_tests": "PASSED", "mathematical_review": "PASSED", "formal_proof": "NOT_APPLICABLE"},
        "provenance": [{"kind": "source", "reference": "fixture://domain", "sha256": D}],
        "limitations": ["Only the stated finite domain is covered."],
    }


def test_complete_dossier_only_eligible_for_human_review():
    result = assess_mathematical_claim(dossier())
    assert result["eligible_for_review"]
    assert result["disposition"] == "ELIGIBLE_FOR_HUMAN_REVIEW"
    assert result["scientific_truth_asserted"] is False
    assert result["theorem_certified"] is False
    assert result["epistemic_state_mutated"] is False


def test_open_obligation_blocks_even_when_tests_pass():
    item = dossier()
    item["proof_obligations"][0]["status"] = "OPEN"
    assert not assess_mathematical_claim(item)["eligible_for_review"]


def test_counterexample_blocks_claim():
    item = dossier()
    item["counterexample_search"]["status"] = "COUNTEREXAMPLE_FOUND"
    assert "COUNTEREXAMPLE_FOUND" in assess_mathematical_claim(item)["blockers"]


def test_theorem_requires_kernel_verification_and_prover_identity():
    item = dossier("FORMAL_THEOREM")
    result = assess_mathematical_claim(item)
    assert not result["eligible_for_review"]
    item["validation"].update({"formal_proof": "KERNEL_VERIFIED", "prover": "Lean", "prover_version": "4.x", "trusted_kernel": "Lean kernel"})
    assert assess_mathematical_claim(item)["eligible_for_review"]


def test_independent_check_cannot_be_omitted():
    item = dossier()
    item["independent_check"]["status"] = "NOT_PERFORMED"
    assert not assess_mathematical_claim(item)["eligible_for_review"]


def test_duplicate_obligation_identifiers_block():
    item = dossier()
    item["proof_obligations"].append(item["proof_obligations"][0].copy())
    assert "DUPLICATE_PROOF_OBLIGATION_ID" in assess_mathematical_claim(item)["blockers"]
