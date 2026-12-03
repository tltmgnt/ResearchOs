"""Unit tests for the integration contract, not upstream science."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from examples import palace_assurance as pilot


class PalaceAssuranceTests(unittest.TestCase):
    def test_blob_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture"
            path.write_bytes(b"hello")
            self.assertEqual(pilot.blob_id(path),
                             hashlib.sha1(b"blob 5\0hello").hexdigest())

    def test_missing_checkouts_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = pilot.run(root / "sources", root / "envs", root / "output")
            self.assertEqual(report["software_status"], "blocked")
            self.assertEqual(report["scientific_status"], "UNASSURED")
            self.assertEqual(report["authorization"], "NONE")
            self.assertEqual(len(report["components"]), 8)
            for row in report["components"].values():
                self.assertEqual(row["status"], "blocked")
                self.assertEqual(row["steps"], [])
            for gates in report["external_gates"].values():
                self.assertTrue(all(g["status"] == "not_evaluated" for g in gates))
            self.assertTrue(pilot.verify(root / "output"))
            (root / "output" / "report.json").write_text("{}")
            with self.assertRaises(ValueError):
                pilot.verify(root / "output")

    def test_manifest_detects_added_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a").write_text("original")
            (root / "manifest.json").write_text(json.dumps(pilot.inventory(root)))
            self.assertTrue(pilot.verify(root))
            (root / "added").write_text("unexpected")
            with self.assertRaises(ValueError):
                pilot.verify(root)

    def test_output_cannot_modify_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                pilot.run(root / "sources", root / "envs", root / "sources" / "out")

    def test_registry_has_fixed_commands_and_observed_blobs(self):
        for repo, fixtures, commands in pilot.SPECS.values():
            self.assertTrue(repo)
            self.assertTrue(fixtures)
            self.assertTrue(all(len(sha) == 40 for sha in fixtures.values()))
            self.assertEqual(len(commands), 2)
            self.assertTrue(all(cmd[0] == "-m" for cmd in commands))


if __name__ == "__main__":
    unittest.main()
