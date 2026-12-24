import unittest

from tect_runtime.world_model import assess_world_model_dossier


class WorldModelAssuranceTests(unittest.TestCase):
    def test_complete_dossier_only_eligible_for_human_review(self):
        result = assess_world_model_dossier(self.dossier())
        self.assertTrue(result["eligible_for_human_review"])
        self.assertFalse(result["tect_mutation_performed"])
        self.assertFalse(result["claim_state_promoted"])

    def test_complete_jepa_model_run_is_accepted_as_structured_evidence(self):
        dossier = self.dossier()
        dossier["model_run"] = self.model_run()
        result = assess_world_model_dossier(dossier)
        self.assertTrue(result["eligible_for_human_review"])
        self.assertFalse(result["claim_state_promoted"])

    def test_campaign_run_interoperates_with_imia_orchestrator_shape(self):
        dossier = self.dossier()
        dossier["campaign_run"] = self.campaign_run()
        result = assess_world_model_dossier(dossier)
        self.assertTrue(result["eligible_for_human_review"], result["blockers"])
        self.assertFalse(result["claim_state_promoted"])

    def test_campaign_run_rejects_digest_mismatch_and_flag_mismatch(self):
        dossier = self.dossier()
        dossier["campaign_run"] = self.campaign_run()
        dossier["campaign_run"]["dataset_sha256"] = "b" * 64
        dossier["campaign_run"]["seeds"][0]["action_ablation"][
            "action_conditioning_improves_prediction"
        ] = False
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("CAMPAIGN_RUN_DATASET_SHA256_MISMATCH", result["blockers"])
        self.assertIn("CAMPAIGN_RUN_SEED_0_ABLATION_FLAG_MISMATCH", result["blockers"])

    def test_duplicate_seeds_fail_closed(self):
        dossier = self.dossier()
        run = self.campaign_run()
        run["seeds"].append(dict(run["seeds"][0]))
        dossier["campaign_run"] = run
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("CAMPAIGN_RUN_DUPLICATE_SEED", result["blockers"])

    def test_invalid_model_run_metrics_fail_closed(self):
        dossier = self.dossier()
        dossier["model_run"] = self.model_run()
        dossier["model_run"]["held_out_metrics"]["latent_mse"] = -0.1
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("MODEL_RUN_HELD_OUT_INVALID_LATENT_MSE", result["blockers"])

    def test_invalid_model_dimensions_fail_closed(self):
        dossier = self.dossier()
        dossier["model_run"] = self.model_run()
        dossier["model_run"]["action_dim"] = True
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("INVALID_MODEL_RUN_ACTION_DIM", result["blockers"])

    def test_missing_reproduction_fails_closed(self):
        dossier = self.dossier()
        dossier["independent_reproduction"]["status"] = "NOT_RUN"
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("INDEPENDENT_REPRODUCTION_NOT_PASSED", result["blockers"])

    def test_missing_failure_field_fails_closed(self):
        dossier = self.dossier()
        del dossier["failure_cases"]
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("MISSING_FAILURE_CASES", result["blockers"])

    def test_wmc03_causal_run_is_eligible_only_as_conditional_evidence(self):
        dossier = self.dossier()
        dossier["campaign_id"] = "WMC-03"
        dossier["causal_run"] = self.causal_run()
        result = assess_world_model_dossier(dossier)
        self.assertTrue(result["eligible_for_human_review"], result["blockers"])
        self.assertFalse(result["claim_state_promoted"])

    def test_wmc03_requires_causal_run_and_rejects_overclaim(self):
        dossier = self.dossier()
        dossier["campaign_id"] = "WMC-03"
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("WMC03_CAUSAL_RUN_REQUIRED", result["blockers"])
        dossier["causal_run"] = self.causal_run()
        dossier["causal_run"]["scientific_claim"] = True
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("CAUSAL_RUN_MUST_NOT_ASSERT_SCIENTIFIC_CLAIM", result["blockers"])

    def test_wmc03_rejects_group_count_and_estimator_mismatch(self):
        dossier = self.dossier()
        dossier["campaign_id"] = "WMC-03"
        dossier["causal_run"] = self.causal_run()
        dossier["causal_run"]["treatment_counts"]["treated"] = 9
        dossier["causal_run"]["primary_ate_estimator"] = "STRATIFIED_STANDARDIZATION"
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("CAUSAL_RUN_GROUP_COUNTS_SUM_MISMATCH", result["blockers"])
        self.assertIn("CAUSAL_RUN_ESTIMATOR_DESIGN_MISMATCH", result["blockers"])

    @staticmethod
    def causal_run():
        return {
            "schema": "imia.wmc03-causal-trial-evaluation/1.0",
            "assignment_design": "randomized",
            "sample_count": 4,
            "treatment_counts": {"control": 2, "treated": 2},
            "naive_difference_in_means": 2.0,
            "identification_status": "ASSUMPTION_CONDITIONAL_ESTIMATE",
            "assumptions": [
                "Consistency",
                "No interference",
                "Positivity",
                "Random assignment with correct probabilities",
            ],
            "diagnostics": {
                "unique_unit_ids": True,
                "both_treatment_arms_present": True,
                "finite_observed_outcomes": True,
            },
            "scientific_claim": False,
            "researchos_submission_status": "NOT_SUBMITTED",
            "primary_ate_estimator": "HORVITZ_THOMPSON",
            "ate_estimate": 2.0,
            "propensity_diagnostics": {"minimum": 0.5, "maximum": 0.5},
            "unit_records": [
                {"unit_id": "u1", "treatment": 0, "outcome": 1.0, "assignment_probability": 0.5},
                {"unit_id": "u2", "treatment": 1, "outcome": 3.0, "assignment_probability": 0.5},
                {"unit_id": "u3", "treatment": 0, "outcome": 2.0, "assignment_probability": 0.5},
                {"unit_id": "u4", "treatment": 1, "outcome": 4.0, "assignment_probability": 0.5},
            ],
            "uncertainty": {
                "schema": "imia.wmc03-causal-uncertainty/1.0",
                "estimand": "FINITE_SAMPLE_ATE",
                "estimator": "HORVITZ_THOMPSON",
                "variance_estimator": "UNBIASED_ESTIMATOR_OF_CONSERVATIVE_DESIGN_VARIANCE_BOUND",
                "estimate_recomputed": 2.0,
                "estimated_variance": 7.5,
                "standard_error": 2.7386127875258306,
                "standard_error_interpretation": "CONSERVATIVE_BOUND_UNDER_DECLARED_BERNOULLI_DESIGN",
                "confidence_interval": {
                    "level": 0.95,
                    "method": "NORMAL_WALD_APPROXIMATION",
                    "lower": -3.3675824311514715,
                    "upper": 7.3675824311514715,
                },
                "randomization_inference": {
                    "null": "FISHER_SHARP_NULL_OF_ZERO_EFFECT_FOR_EVERY_UNIT",
                    "method": "EXACT_FISHER_SHARP_NULL_INDEPENDENT_BERNOULLI",
                    "two_sided_p_value": 0.625,
                    "assignments_evaluated": 16,
                    "monte_carlo_seed": None,
                    "monte_carlo_draws": None,
                },
                "assignment_model": "INDEPENDENT_BERNOULLI_WITH_KNOWN_UNIT_PROBABILITIES",
                "n_units": 4,
                "exact_enumeration_limit": 18,
                "interpretation": "DESIGN_CONDITIONAL; WALD_INTERVAL_IS_APPROXIMATE",
                "scientific_claim": False,
                "independent_reproduction_status": "NOT_PERFORMED",
            },
        }

    def test_researchos_recomputes_wmc03_estimate_and_uncertainty(self):
        dossier = self.dossier()
        dossier["campaign_id"] = "WMC-03"
        dossier["causal_run"] = self.causal_run()
        result = assess_world_model_dossier(dossier)
        self.assertTrue(result["eligible_for_human_review"], result["blockers"])
        self.assertFalse(result["claim_state_promoted"])

    def test_researchos_rejects_forged_ate_and_randomization_p_value(self):
        dossier = self.dossier()
        dossier["campaign_id"] = "WMC-03"
        dossier["causal_run"] = self.causal_run()
        dossier["causal_run"]["ate_estimate"] = 99.0
        dossier["causal_run"]["uncertainty"]["randomization_inference"]["two_sided_p_value"] = 0.01
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("CAUSAL_RUN_HT_ESTIMATE_RECOMPUTATION_MISMATCH", result["blockers"])
        self.assertIn("CAUSAL_RUN_RANDOMIZATION_P_VALUE_MISMATCH", result["blockers"])

    def test_researchos_rejects_duplicate_raw_trial_units(self):
        dossier = self.dossier()
        dossier["campaign_id"] = "WMC-03"
        dossier["causal_run"] = self.causal_run()
        dossier["causal_run"]["unit_records"][1]["unit_id"] = "u1"
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("CAUSAL_RUN_UNIT_IDS_INVALID", result["blockers"])

    def test_bad_digest_fails_closed(self):
        dossier = self.dossier()
        dossier["model_sha256"] = "bad"
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("INVALID_MODEL_SHA256", result["blockers"])

    def test_failure_cases_must_be_list(self):
        dossier = self.dossier()
        dossier["failure_cases"] = None
        self.assertFalse(assess_world_model_dossier(dossier)["eligible_for_human_review"])

    @staticmethod
    def model_run():
        return {
            "engine_schema": "imia.jepa-inspired-world-model/1.0",
            "training_steps": 10,
            "observation_dim": 4,
            "action_dim": 2,
            "latent_dim": 3,
            "held_out_metrics": {
                "mean_cosine_similarity": 0.75,
                "latent_mse": 0.12,
                "sample_count": 20,
            },
        }

    @staticmethod
    def campaign_run():
        digest = "a" * 64
        metrics = {
            "mean_cosine_similarity": 0.75,
            "latent_mse": 0.12,
            "sample_count": 10,
            "training_steps": 10,
        }
        seed = {
            "seed": 11,
            "training_steps": 10,
            "validation_metrics": dict(metrics),
            "held_out_test_metrics": dict(metrics),
            "action_ablation": {
                "action_conditioned": dict(metrics),
                "action_ablated": {**metrics, "latent_mse": 0.2},
                "latent_mse_improvement": 0.08,
                "action_conditioning_improves_prediction": True,
            },
            "model_artifact": {"path": "seed-11/model.pt", "sha256": digest},
        }
        return {
            "campaign_id": "WMC-02",
            "execution_status": "COMPLETED_PREDICTIVE_EXPERIMENT",
            "acceptance_status": "NOT_SCIENTIFICALLY_VALIDATED",
            "protocol_sha256": digest,
            "dataset_sha256": digest,
            "split_counts": {"train": 20, "validation": 10, "test": 10},
            "seeds": [seed],
            "summary": {
                "held_out_latent_mse": {"mean": 0.12, "population_std": 0.0},
                "held_out_mean_cosine_similarity": {"mean": 0.75, "population_std": 0.0},
                "action_ablation_mse_improvement": {"mean": 0.08, "population_std": 0.0},
            },
            "researchos_submission_status": "NOT_SUBMITTED",
        }

    @staticmethod
    def dossier():
        digest = "a" * 64
        return {
            "schema": "researchos.world-model-dossier/1.0",
            "campaign_id": "WMC-02",
            "protocol_sha256": digest,
            "model_sha256": digest,
            "dataset_sha256": digest,
            "held_out_test_trials": [{"trial_id": "test-001"}],
            "failure_cases": [],
            "limitations": ["Synthetic fixture; not independent scientific validation."],
            "independent_reproduction": {
                "status": "REPRODUCED",
                "reviewer": "reviewer-id",
                "artifact_sha256": digest,
            },
        }


if __name__ == "__main__":
    unittest.main()
