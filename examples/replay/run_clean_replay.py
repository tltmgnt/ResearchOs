"""Run the pinned exact-arithmetic fixture twice and emit replay evidence."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

from tect_runtime.reproducibility import SPEC_SCHEMA, compare_replay_records, run_replay

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = b'{"count":5,"product":240,"sum":19}\n'


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    commit = os.environ.get("GITHUB_SHA", "")
    spec = {
        "schema": SPEC_SCHEMA,
        "run_id": "ci-exact-arithmetic-replay",
        "commit_sha": commit,
        "command": [
            sys.executable, "examples/replay/deterministic_calculation.py",
            "--input", "examples/replay/input.json", "--output", "replay-output.json",
        ],
        "working_directory": ".",
        "seed": 17,
        "timeout_seconds": 30,
        "environment": {"RESEARCHOS_REPLAY_PROFILE": "ci-clean"},
        "dependency_lock": {
            "relative_path": "requirements-replay.lock",
            "sha256": digest(ROOT / "requirements-replay.lock"),
        },
        "inputs": [
            {"relative_path": "examples/replay/input.json",
             "sha256": digest(ROOT / "examples/replay/input.json")},
            {"relative_path": "examples/replay/deterministic_calculation.py",
             "sha256": digest(ROOT / "examples/replay/deterministic_calculation.py")},
        ],
        "outputs": [{"relative_path": "replay-output.json",
                     "sha256": hashlib.sha256(EXPECTED).hexdigest()}],
    }
    first = run_replay(spec, repository_root=ROOT)
    second = run_replay(spec, repository_root=ROOT)
    comparison = compare_replay_records(first.get("record") or {}, second.get("record") or {})
    evidence = {
        "schema": "researchos.clean-replay-evidence/1.0",
        "commit_sha": commit,
        "first_disposition": first["disposition"],
        "second_disposition": second["disposition"],
        "comparison": comparison,
        "first_record": first.get("record"),
        "second_record": second.get("record"),
        "output_sha256": digest(ROOT / "replay-output.json") if (ROOT / "replay-output.json").exists() else None,
        "scientific_truth_asserted": False,
        "environment_isolated": False,
    }
    evidence["evidence_sha256"] = hashlib.sha256(
        json.dumps(evidence, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()
    (ROOT / "replay-evidence.json").write_text(
        json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if first["disposition"] != "REPLAY_RECORDED" or second["disposition"] != "REPLAY_RECORDED":
        print(json.dumps(evidence, indent=2))
        return 1
    if not comparison["reproducible"] or evidence["output_sha256"] != hashlib.sha256(EXPECTED).hexdigest():
        print(json.dumps(evidence, indent=2))
        return 1
    print(json.dumps({"disposition": "REPLAY_REPRODUCED", "evidence_sha256": evidence["evidence_sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
