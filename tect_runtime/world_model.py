"""Fail-closed dossier checks for world-model evidence.

This module assesses dossier completeness for human review. It deliberately does
not mutate TECT claims or promote any epistemic state.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _positive_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _assess_model_run(model_run: Any) -> list[str]:
    blockers: list[str] = []
    if not isinstance(model_run, Mapping):
        return ["MODEL_RUN_NOT_OBJECT"]
    if model_run.get("engine_schema") != "imia.jepa-inspired-world-model/1.0":
        blockers.append("UNSUPPORTED_MODEL_ENGINE_SCHEMA")
    for field in ("training_steps", "observation_dim", "action_dim", "latent_dim"):
        if not _positive_integer(model_run.get(field)):
            blockers.append(f"INVALID_MODEL_RUN_{field.upper()}")
    metrics = model_run.get("held_out_metrics")
    if not isinstance(metrics, Mapping):
        blockers.append("HELD_OUT_METRICS_NOT_OBJECT")
        return blockers
    cosine = metrics.get("mean_cosine_similarity")
    if (
        isinstance(cosine, bool)
        or not isinstance(cosine, (int, float))
        or not math.isfinite(cosine)
        or not -1.0 <= cosine <= 1.0
    ):
        blockers.append("INVALID_HELD_OUT_COSINE_SIMILARITY")
    mse = metrics.get("latent_mse")
    if (
        isinstance(mse, bool)
        or not isinstance(mse, (int, float))
        or not math.isfinite(mse)
        or mse < 0
    ):
        blockers.append("INVALID_HELD_OUT_LATENT_MSE")
    if not _positive_integer(metrics.get("sample_count")):
        blockers.append("INVALID_HELD_OUT_SAMPLE_COUNT")
    return blockers


def assess_world_model_dossier(dossier: Mapping[str, Any]) -> dict[str, Any]:
    required = {
        "schema", "campaign_id", "protocol_sha256", "model_sha256",
        "dataset_sha256", "held_out_test_trials", "failure_cases",
        "limitations", "independent_reproduction",
    }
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
    if "model_run" in dossier:
        blockers.extend(_assess_model_run(dossier["model_run"]))
    return {
        "eligible_for_human_review": not blockers,
        "blockers": blockers,
        "tect_mutation_performed": False,
        "claim_state_promoted": False,
        "interpretation": (
            "Eligibility means dossier completeness gates passed; it is not scientific "
            "validation, source authentication, or authorization to act. Model metrics "
            "are reported values and are not independently recomputed by this checker."
        ),
    }
