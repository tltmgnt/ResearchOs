import unittest
from tect_runtime.world_model import assess_world_model_dossier

class WorldModelAssuranceTests(unittest.TestCase):
    def test_complete_dossier_only_eligible_for_human_review(self):
        result = assess_world_model_dossier(self.dossier())
        self.assertTrue(result["eligible_for_human_review"])
        self.assertFalse(result["tect_mutation_performed"])
        self.assertFalse(result["claim_state_promoted"])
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
    def dossier():
        digest = "a" * 64
        return {"schema": "researchos.world-model-dossier/1.0", "campaign_id": "WMC-02",
                "protocol_sha256": digest, "model_sha256": digest, "dataset_sha256": digest,
                "held_out_test_trials": [{"trial_id": "test-001"}], "failure_cases": [],
                "limitations": ["Synthetic fixture; not independent scientific validation."],
                "independent_reproduction": {"status": "REPRODUCED", "reviewer": "reviewer-id",
                                             "artifact_sha256": digest}}

if __name__ == "__main__":
    unittest.main()
