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

    def test_invalid_model_run_metrics_fail_closed(self):
        dossier = self.dossier()
        dossier["model_run"] = self.model_run()
        dossier["model_run"]["held_out_metrics"]["latent_mse"] = -0.1
        result = assess_world_model_dossier(dossier)
        self.assertFalse(result["eligible_for_human_review"])
        self.assertIn("INVALID_HELD_OUT_LATENT_MSE", result["blockers"])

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
