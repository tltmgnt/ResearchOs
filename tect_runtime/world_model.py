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


def _metric_blockers(metrics: Any, prefix: str) -> list[str]:
    blockers: list[str] = []
    if not isinstance(metrics, Mapping):
        return [f"{prefix}_NOT_OBJECT"]
    cosine = metrics.get("mean_cosine_similarity")
    if (
        isinstance(cosine, bool)
        or not isinstance(cosine, (int, float))
        or not math.isfinite(cosine)
        or not -1.0 <= cosine <= 1.0
    ):
        blockers.append(f"{prefix}_INVALID_COSINE_SIMILARITY")
    mse = metrics.get("latent_mse")
    if (
        isinstance(mse, bool)
        or not isinstance(mse, (int, float))
        or not math.isfinite(mse)
        or mse < 0
    ):
        blockers.append(f"{prefix}_INVALID_LATENT_MSE")
    if not _positive_integer(metrics.get("sample_count")):
        blockers.append(f"{prefix}_INVALID_SAMPLE_COUNT")
    return blockers


def _assess_model_run(model_run: Any) -> list[str]:
    blockers: list[str] = []
    if not isinstance(model_run, Mapping):
        return ["MODEL_RUN_NOT_OBJECT"]
    if model_run.get("engine_schema") != "imia.jepa-inspired-world-model/1.0":
        blockers.append("UNSUPPORTED_MODEL_ENGINE_SCHEMA")
    for field in ("training_steps", "observation_dim", "action_dim", "latent_dim"):
        if not _positive_integer(model_run.get(field)):
            blockers.append(f"INVALID_MODEL_RUN_{field.upper()}")
    blockers.extend(_metric_blockers(model_run.get("held_out_metrics"), "MODEL_RUN_HELD_OUT"))
    return blockers


def _assess_campaign_run(campaign_run: Any, dossier: Mapping[str, Any]) -> list[str]:
    blockers: list[str] = []
    if not isinstance(campaign_run, Mapping):
        return ["CAMPAIGN_RUN_NOT_OBJECT"]
    campaign_id = campaign_run.get("campaign_id")
    if campaign_id not in {"WMC-01", "WMC-02"} or campaign_id != dossier.get("campaign_id"):
        blockers.append("CAMPAIGN_RUN_ID_MISMATCH")
    if campaign_run.get("execution_status") != "COMPLETED_PREDICTIVE_EXPERIMENT":
        blockers.append("CAMPAIGN_RUN_NOT_COMPLETED")
    if campaign_run.get("acceptance_status") != "NOT_SCIENTIFICALLY_VALIDATED":
        blockers.append("CAMPAIGN_RUN_ACCEPTANCE_STATUS_INVALID")
    if campaign_run.get("researchos_submission_status") != "NOT_SUBMITTED":
        blockers.append("CAMPAIGN_RUN_SUBMISSION_STATUS_INVALID")
    for field in ("protocol_sha256", "dataset_sha256"):
        value = campaign_run.get(field)
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            blockers.append(f"CAMPAIGN_RUN_INVALID_{field.upper()}")
        elif value != dossier.get(field):
            blockers.append(f"CAMPAIGN_RUN_{field.upper()}_MISMATCH")
    counts = campaign_run.get("split_counts")
    if not isinstance(counts, Mapping):
        blockers.append("CAMPAIGN_RUN_SPLIT_COUNTS_NOT_OBJECT")
    else:
        for split in ("train", "validation", "test"):
            if not _positive_integer(counts.get(split)):
                blockers.append(f"CAMPAIGN_RUN_INVALID_{split.upper()}_COUNT")
    seeds = campaign_run.get("seeds")
    if not isinstance(seeds, list) or not seeds:
        blockers.append("CAMPAIGN_RUN_SEEDS_MISSING")
    else:
        seen = set()
        for index, item in enumerate(seeds):
            prefix = f"CAMPAIGN_RUN_SEED_{index}"
            if not isinstance(item, Mapping):
                blockers.append(f"{prefix}_NOT_OBJECT")
                continue
            seed = item.get("seed")
            if isinstance(seed, bool) or not isinstance(seed, int):
                blockers.append(f"{prefix}_INVALID_SEED")
            elif seed in seen:
                blockers.append("CAMPAIGN_RUN_DUPLICATE_SEED")
            else:
                seen.add(seed)
            if not _positive_integer(item.get("training_steps")):
                blockers.append(f"{prefix}_INVALID_TRAINING_STEPS")
            blockers.extend(_metric_blockers(item.get("validation_metrics"), f"{prefix}_VALIDATION"))
            blockers.extend(_metric_blockers(item.get("held_out_test_metrics"), f"{prefix}_TEST"))
            ablation = item.get("action_ablation")
            if not isinstance(ablation, Mapping):
                blockers.append(f"{prefix}_ABLATION_NOT_OBJECT")
            else:
                blockers.extend(_metric_blockers(
                    ablation.get("action_conditioned"), f"{prefix}_ABLATION_CONDITIONED"
                ))
                blockers.extend(_metric_blockers(
                    ablation.get("action_ablated"), f"{prefix}_ABLATION_ABLATED"
                ))
                improvement = ablation.get("latent_mse_improvement")
                if (
                    isinstance(improvement, bool)
                    or not isinstance(improvement, (int, float))
                    or not math.isfinite(improvement)
                ):
                    blockers.append(f"{prefix}_INVALID_ABLATION_IMPROVEMENT")
                elif isinstance(ablation.get("action_conditioning_improves_prediction"), bool):
                    if ablation["action_conditioning_improves_prediction"] != (improvement > 0):
                        blockers.append(f"{prefix}_ABLATION_FLAG_MISMATCH")
                else:
                    blockers.append(f"{prefix}_ABLATION_FLAG_INVALID")
            artifact = item.get("model_artifact")
            digest = artifact.get("sha256") if isinstance(artifact, Mapping) else None
            if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                blockers.append(f"{prefix}_MODEL_ARTIFACT_DIGEST_INVALID")
    summary = campaign_run.get("summary")
    if not isinstance(summary, Mapping):
        blockers.append("CAMPAIGN_RUN_SUMMARY_NOT_OBJECT")
    else:
        for key in (
            "held_out_latent_mse",
            "held_out_mean_cosine_similarity",
            "action_ablation_mse_improvement",
        ):
            value = summary.get(key)
            if not isinstance(value, Mapping):
                blockers.append(f"CAMPAIGN_RUN_SUMMARY_{key.upper()}_NOT_OBJECT")
                continue
            mean = value.get("mean")
            std = value.get("population_std")
            if (
                isinstance(mean, bool) or not isinstance(mean, (int, float))
                or not math.isfinite(mean)
            ):
                blockers.append(f"CAMPAIGN_RUN_SUMMARY_{key.upper()}_INVALID_MEAN")
            if (
                isinstance(std, bool) or not isinstance(std, (int, float))
                or not math.isfinite(std) or std < 0
            ):
                blockers.append(f"CAMPAIGN_RUN_SUMMARY_{key.upper()}_INVALID_STD")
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
    if "campaign_run" in dossier:
        blockers.extend(_assess_campaign_run(dossier["campaign_run"], dossier))
    return {
        "eligible_for_human_review": not blockers,
        "blockers": blockers,
        "tect_mutation_performed": False,
        "claim_state_promoted": False,
        "interpretation": (
            "Eligibility means dossier completeness gates passed; it is not scientific "
            "validation, source authentication, or authorization to act. Reported metrics "
            "are not independently recomputed by this checker."
        ),
    }
