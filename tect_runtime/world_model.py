"""Fail-closed dossier checks for world-model evidence.

This module assesses dossier completeness for human review. It deliberately does
not mutate TECT claims or promote any epistemic state.
"""
from __future__ import annotations

import itertools
import math
import random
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





def _assess_randomized_uncertainty(causal_run: Mapping[str, Any]) -> list[str]:
    """Independently recompute randomized WMC-03 estimates and diagnostics."""
    blockers: list[str] = []
    records = causal_run.get("unit_records")
    if not isinstance(records, list) or len(records) < 2:
        return ["CAUSAL_RUN_UNIT_RECORDS_MISSING"]
    ids: set[str] = set()
    assignments: list[int] = []
    outcomes: list[float] = []
    propensities: list[float] = []
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            blockers.append(f"CAUSAL_RUN_UNIT_RECORD_{index}_INVALID")
            continue
        unit_id = record.get("unit_id")
        treatment = record.get("treatment")
        outcome = record.get("outcome")
        propensity = record.get("assignment_probability")
        if not isinstance(unit_id, str) or not unit_id.strip() or unit_id in ids:
            blockers.append("CAUSAL_RUN_UNIT_IDS_INVALID")
        else:
            ids.add(unit_id)
        if isinstance(treatment, bool) or not isinstance(treatment, int) or treatment not in (0, 1):
            blockers.append("CAUSAL_RUN_UNIT_TREATMENT_INVALID")
        if (
            isinstance(outcome, bool) or not isinstance(outcome, (int, float))
            or not math.isfinite(outcome)
        ):
            blockers.append("CAUSAL_RUN_UNIT_OUTCOME_INVALID")
        if (
            isinstance(propensity, bool) or not isinstance(propensity, (int, float))
            or not math.isfinite(propensity) or not 0 < propensity < 1
        ):
            blockers.append("CAUSAL_RUN_UNIT_PROPENSITY_INVALID")
        if (
            isinstance(treatment, int) and not isinstance(treatment, bool)
            and treatment in (0, 1)
            and isinstance(outcome, (int, float)) and not isinstance(outcome, bool)
            and math.isfinite(outcome)
            and isinstance(propensity, (int, float)) and not isinstance(propensity, bool)
            and math.isfinite(propensity) and 0 < propensity < 1
        ):
            assignments.append(treatment)
            outcomes.append(float(outcome))
            propensities.append(float(propensity))
    if blockers:
        return blockers
    n = len(records)
    if len(assignments) != n or not {0, 1}.issubset(set(assignments)):
        return ["CAUSAL_RUN_UNIT_ARMS_INVALID"]
    estimate = sum(
        z * y / p - (1 - z) * y / (1 - p)
        for z, y, p in zip(assignments, outcomes, propensities)
    ) / n
    variance = sum(
        z * (y / p) ** 2 + (1 - z) * (y / (1 - p)) ** 2
        for z, y, p in zip(assignments, outcomes, propensities)
    ) / (n * n)
    standard_error = math.sqrt(max(variance, 0.0))
    lower = estimate - 1.959963984540054 * standard_error
    upper = estimate + 1.959963984540054 * standard_error
    treated = [y for z, y in zip(assignments, outcomes) if z == 1]
    control = [y for z, y in zip(assignments, outcomes) if z == 0]
    naive = sum(treated) / len(treated) - sum(control) / len(control)
    uncertainty = causal_run.get("uncertainty")
    if not isinstance(uncertainty, Mapping):
        return ["CAUSAL_RUN_UNCERTAINTY_MISSING"]
    exact_limit = uncertainty.get("exact_enumeration_limit")
    if (
        isinstance(exact_limit, bool) or not isinstance(exact_limit, int)
        or not 1 <= exact_limit <= 18
    ):
        return ["CAUSAL_RUN_EXACT_ENUMERATION_LIMIT_INVALID"]

    def close(actual: Any, expected: float) -> bool:
        return (
            isinstance(actual, (int, float)) and not isinstance(actual, bool)
            and math.isfinite(actual)
            and math.isclose(float(actual), expected, rel_tol=1e-10, abs_tol=1e-10)
        )

    if not close(causal_run.get("ate_estimate"), estimate):
        blockers.append("CAUSAL_RUN_HT_ESTIMATE_RECOMPUTATION_MISMATCH")
    if not close(causal_run.get("naive_difference_in_means"), naive):
        blockers.append("CAUSAL_RUN_NAIVE_ESTIMATE_RECOMPUTATION_MISMATCH")
    if not close(uncertainty.get("estimate_recomputed"), estimate):
        blockers.append("CAUSAL_RUN_UNCERTAINTY_ESTIMATE_MISMATCH")
    if not close(uncertainty.get("estimated_variance"), variance):
        blockers.append("CAUSAL_RUN_VARIANCE_RECOMPUTATION_MISMATCH")
    if not close(uncertainty.get("standard_error"), standard_error):
        blockers.append("CAUSAL_RUN_STANDARD_ERROR_MISMATCH")
    if uncertainty.get("n_units") != n:
        blockers.append("CAUSAL_RUN_UNCERTAINTY_SAMPLE_COUNT_MISMATCH")
    interval = uncertainty.get("confidence_interval")
    if not isinstance(interval, Mapping) or not (
        close(interval.get("lower"), lower) and close(interval.get("upper"), upper)
    ):
        blockers.append("CAUSAL_RUN_CONFIDENCE_INTERVAL_MISMATCH")
    propensity_summary = causal_run.get("propensity_diagnostics")
    if isinstance(propensity_summary, Mapping) and not (
        close(propensity_summary.get("minimum"), min(propensities))
        and close(propensity_summary.get("maximum"), max(propensities))
    ):
        blockers.append("CAUSAL_RUN_PROPENSITY_SUMMARY_MISMATCH")

    inference = uncertainty.get("randomization_inference")
    if not isinstance(inference, Mapping):
        blockers.append("CAUSAL_RUN_RANDOMIZATION_INFERENCE_MISSING")
        return blockers
    if (
        uncertainty.get("schema") != "imia.wmc03-causal-uncertainty/1.0"
        or uncertainty.get("estimand") != "FINITE_SAMPLE_ATE"
        or uncertainty.get("estimator") != "HORVITZ_THOMPSON"
        or uncertainty.get("variance_estimator") != "UNBIASED_ESTIMATOR_OF_CONSERVATIVE_DESIGN_VARIANCE_BOUND"
        or uncertainty.get("standard_error_interpretation") != "CONSERVATIVE_BOUND_UNDER_DECLARED_BERNOULLI_DESIGN"
        or uncertainty.get("assignment_model")
        != "INDEPENDENT_BERNOULLI_WITH_KNOWN_UNIT_PROBABILITIES"
        or uncertainty.get("scientific_claim") is not False
        or uncertainty.get("independent_reproduction_status") != "NOT_PERFORMED"
        or inference.get("null") != "FISHER_SHARP_NULL_OF_ZERO_EFFECT_FOR_EVERY_UNIT"
    ):
        blockers.append("CAUSAL_RUN_UNCERTAINTY_CONTRACT_INVALID")
    observed_abs = abs(estimate)
    tolerance = 1e-12
    if n <= exact_limit:
        extreme_probability = 0.0
        total_probability = 0.0
        for candidate in itertools.product((0, 1), repeat=n):
            probability = math.prod(
                p if z else 1.0 - p for z, p in zip(candidate, propensities)
            )
            statistic = sum(
                z * y / p - (1 - z) * y / (1 - p)
                for z, y, p in zip(candidate, outcomes, propensities)
            ) / n
            total_probability += probability
            if abs(statistic) + tolerance >= observed_abs:
                extreme_probability += probability
        p_value = min(1.0, extreme_probability / total_probability)
        if inference.get("method") != "EXACT_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI":
            blockers.append("CAUSAL_RUN_RANDOMIZATION_METHOD_MISMATCH")
        if inference.get("assignments_evaluated") != 2 ** n:
            blockers.append("CAUSAL_RUN_RANDOMIZATION_ENUMERATION_COUNT_MISMATCH")
        if inference.get("monte_carlo_seed") is not None or inference.get("monte_carlo_draws") is not None:
            blockers.append("CAUSAL_RUN_EXACT_TEST_HAS_MONTE_CARLO_FIELDS")
    else:
        draws = inference.get("monte_carlo_draws")
        seed = inference.get("monte_carlo_seed")
        if (
            inference.get("method") != "MONTE_CARLO_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI"
            or not _positive_integer(draws)
            or isinstance(seed, bool) or not isinstance(seed, int)
        ):
            blockers.append("CAUSAL_RUN_MONTE_CARLO_CONFIGURATION_INVALID")
            return blockers
        rng = random.Random(seed)
        extreme_count = 0
        for _ in range(draws):
            candidate = [1 if rng.random() < p else 0 for p in propensities]
            statistic = sum(
                z * y / p - (1 - z) * y / (1 - p)
                for z, y, p in zip(candidate, outcomes, propensities)
            ) / n
            if abs(statistic) + tolerance >= observed_abs:
                extreme_count += 1
        p_value = (extreme_count + 1) / (draws + 1)
        if inference.get("assignments_evaluated") != draws:
            blockers.append("CAUSAL_RUN_MONTE_CARLO_DRAW_COUNT_MISMATCH")
    if not close(inference.get("two_sided_p_value"), p_value):
        blockers.append("CAUSAL_RUN_RANDOMIZATION_P_VALUE_MISMATCH")
    return blockers


def _assess_causal_run(causal_run: Any, dossier: Mapping[str, Any]) -> list[str]:
    blockers: list[str] = []
    if not isinstance(causal_run, Mapping):
        return ["CAUSAL_RUN_NOT_OBJECT"]
    if dossier.get("campaign_id") != "WMC-03":
        blockers.append("CAUSAL_RUN_CAMPAIGN_ID_MISMATCH")
    if causal_run.get("schema") != "imia.wmc03-causal-trial-evaluation/1.0":
        blockers.append("UNSUPPORTED_CAUSAL_RUN_SCHEMA")
    design = causal_run.get("assignment_design")
    if not isinstance(design, str) or design not in {"randomized", "observational"}:
        blockers.append("CAUSAL_RUN_ASSIGNMENT_DESIGN_INVALID")
    if causal_run.get("identification_status") != "ASSUMPTION_CONDITIONAL_ESTIMATE":
        blockers.append("CAUSAL_RUN_IDENTIFICATION_STATUS_INVALID")
    if causal_run.get("scientific_claim") is not False:
        blockers.append("CAUSAL_RUN_MUST_NOT_ASSERT_SCIENTIFIC_CLAIM")
    if causal_run.get("researchos_submission_status") != "NOT_SUBMITTED":
        blockers.append("CAUSAL_RUN_SUBMISSION_STATUS_INVALID")
    sample_count = causal_run.get("sample_count")
    if not _positive_integer(sample_count):
        blockers.append("CAUSAL_RUN_SAMPLE_COUNT_INVALID")
    counts = causal_run.get("treatment_counts")
    if not isinstance(counts, Mapping):
        blockers.append("CAUSAL_RUN_TREATMENT_COUNTS_INVALID")
    else:
        control = counts.get("control")
        treated = counts.get("treated")
        if not _positive_integer(control) or not _positive_integer(treated):
            blockers.append("CAUSAL_RUN_GROUP_COUNTS_INVALID")
        elif _positive_integer(sample_count) and control + treated != sample_count:
            blockers.append("CAUSAL_RUN_GROUP_COUNTS_SUM_MISMATCH")
    estimate = causal_run.get("naive_difference_in_means")
    if (
        isinstance(estimate, bool) or not isinstance(estimate, (int, float))
        or not math.isfinite(estimate)
    ):
        blockers.append("CAUSAL_RUN_NAIVE_ESTIMATE_INVALID")
    assumptions = causal_run.get("assumptions")
    if not isinstance(assumptions, list) or not assumptions or any(
        not isinstance(item, str) or not item.strip() for item in assumptions
    ):
        blockers.append("CAUSAL_RUN_ASSUMPTIONS_MISSING")
    diagnostics = causal_run.get("diagnostics")
    required_diagnostics = (
        "unique_unit_ids", "both_treatment_arms_present", "finite_observed_outcomes"
    )
    if not isinstance(diagnostics, Mapping) or any(
        diagnostics.get(key) is not True for key in required_diagnostics
    ):
        blockers.append("CAUSAL_RUN_DIAGNOSTICS_INCOMPLETE")
    estimator = causal_run.get("primary_ate_estimator")
    if estimator is not None:
        expected = (
            "HORVITZ_THOMPSON" if design == "randomized"
            else "STRATIFIED_STANDARDIZATION"
        )
        if estimator != expected:
            blockers.append("CAUSAL_RUN_ESTIMATOR_DESIGN_MISMATCH")
    else:
        blockers.append("CAUSAL_RUN_ESTIMATOR_MISSING")
    if design == "randomized":
        blockers.extend(_assess_randomized_uncertainty(causal_run))
        propensity = causal_run.get("propensity_diagnostics")
        if not isinstance(propensity, Mapping):
            blockers.append("CAUSAL_RUN_PROPENSITY_DIAGNOSTICS_MISSING")
        else:
            minimum = propensity.get("minimum")
            maximum = propensity.get("maximum")
            if (
                isinstance(minimum, bool) or not isinstance(minimum, (int, float))
                or not math.isfinite(minimum) or not 0 < minimum < 1
                or isinstance(maximum, bool) or not isinstance(maximum, (int, float))
                or not math.isfinite(maximum) or not 0 < maximum < 1
                or minimum > maximum
            ):
                blockers.append("CAUSAL_RUN_PROPENSITY_DIAGNOSTICS_INVALID")
    if design == "observational" and not isinstance(
        causal_run.get("stratified_adjustment"), Mapping
    ):
        blockers.append("CAUSAL_RUN_STRATIFIED_ADJUSTMENT_MISSING")
    ate = causal_run.get("ate_estimate")
    if ate is not None and (
        isinstance(ate, bool) or not isinstance(ate, (int, float)) or not math.isfinite(ate)
    ):
        blockers.append("CAUSAL_RUN_ATE_ESTIMATE_INVALID")
    if "counterfactual_prediction" in causal_run and "simulation_oracle" not in causal_run:
        blockers.append("CAUSAL_RUN_COUNTERFACTUAL_SCORE_WITHOUT_ORACLE")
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
    if dossier.get("campaign_id") == "WMC-03" and "causal_run" not in dossier:
        blockers.append("WMC03_CAUSAL_RUN_REQUIRED")
    if "causal_run" in dossier:
        blockers.extend(_assess_causal_run(dossier["causal_run"], dossier))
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
