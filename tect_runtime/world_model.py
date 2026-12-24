"""Fail-closed dossier checks for world-model evidence.

This module assesses dossier completeness for human review. It deliberately does
not mutate TECT claims or promote any epistemic state.
"""
from __future__ import annotations
import re
from collections.abc import Mapping
from typing import Any

_SHA256 = re.compile(r"^[0-9a-f]{64}$")

def assess_world_model_dossier(dossier: Mapping[str, Any]) -> dict[str, Any]:
    required = {"schema", "campaign_id", "protocol_sha256", "model_sha256",
                "dataset_sha256", "held_out_test_trials", "failure_cases",
                "limitations", "independent_reproduction"}
    blockers: list[str] = []
    if not isinstance(dossier, Mapping):
        return {"eligible_for_human_review": False, "blockers": ["DOSSIER_NOT_OBJECT"]}
    missing = sorted(required - set(dossier))
    blockers.extend(f"MISSING_{key.upper()}" for key in missing)
    if missing:
        return {"eligible_for_human_review": False, "blockers": blockers}
    if dossier["schema"] != "researchos.world-model-dossier/1.0":
        blockers.append("UNSUPPORTED_SCHEMA")
    if dossier["campaign_id"] not in {f"WMC-0{i}" for i in range(1, 7)}:
        blockers.append("UNKNOWN_CAMPAIGN")
    for key in ("protocol_sha256", "model_sha256", "dataset_sha256"):
        value = dossier[key]
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            blockers.append(f"INVALID_{key.upper()}")
    trials = dossier["held_out_test_trials"]
    if not isinstance(trials, list) or not trials:
        blockers.append("NO_HELD_OUT_TEST_TRIALS")
    elif any(not isinstance(item, Mapping) or not item.get("trial_id") for item in trials):
        blockers.append("MALFORMED_HELD_OUT_TRIAL")
    if not isinstance(dossier["failure_cases"], list):
        blockers.append("FAILURE_CASES_MUST_BE_RECORDED_AS_LIST")
    limitations = dossier["limitations"]
    if not isinstance(limitations, list) or not limitations or any(
        not isinstance(item, str) or not item.strip() for item in limitations
    ):
        blockers.append("LIMITATIONS_MUST_BE_EXPLICIT")
    reproduction = dossier["independent_reproduction"]
    if not isinstance(reproduction, Mapping):
        blockers.append("INDEPENDENT_REPRODUCTION_MISSING")
    else:
        if reproduction.get("status") != "REPRODUCED":
            blockers.append("INDEPENDENT_REPRODUCTION_NOT_PASSED")
        if not isinstance(reproduction.get("reviewer"), str) or not reproduction["reviewer"].strip():
            blockers.append("INDEPENDENT_REVIEWER_MISSING")
        digest = reproduction.get("artifact_sha256")
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            blockers.append("REPRODUCTION_ARTIFACT_DIGEST_INVALID")
    return {
        "eligible_for_human_review": not blockers,
        "blockers": blockers,
        "tect_mutation_performed": False,
        "claim_state_promoted": False,
        "interpretation": "Eligibility means dossier completeness gates passed; it is not scientific validation, source authentication, or authorization to act.",
    }
