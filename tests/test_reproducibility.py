import hashlib
import shutil
import sys
from pathlib import Path

from tect_runtime.reproducibility import (
    SPEC_SCHEMA,
    compare_replay_records,
    run_replay,
)

COMMIT = "a" * 40


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_spec(root, *, command=None, output=b"stable-result", input_bytes=b"fixed-input"):
    (root / "requirements-replay.lock").write_text("# empty runtime dependency lock for stdlib-only replay tests\n")
    (root / "input.bin").write_bytes(input_bytes)
    return {
        "schema": SPEC_SCHEMA,
        "run_id": "replay-test-001",
        "commit_sha": COMMIT,
        "command": command or [
            sys.executable, "-c",
            "from pathlib import Path; Path('result.bin').write_bytes(b'stable-result')",
        ],
        "working_directory": ".",
        "seed": 17,
        "timeout_seconds": 30,
        "environment": {"RESEARCHOS_TEST_MODE": "1"},
        "dependency_lock": {
            "relative_path": "requirements-replay.lock",
            "sha256": digest((root / "requirements-replay.lock").read_bytes()),
        },
        "inputs": [{"relative_path": "input.bin", "sha256": digest(input_bytes)}],
        "outputs": [{"relative_path": "result.bin", "sha256": digest(output)}],
    }


def test_clean_replay_records_inputs_outputs_and_environment(tmp_path):
    spec = make_spec(tmp_path)
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "REPLAY_RECORDED"
    record = result["record"]
    assert record["commit_sha"] == COMMIT
    assert record["inputs"][0]["status"] == "VERIFIED"
    assert record["outputs"][0]["status"] == "VERIFIED"
    assert record["dependency_lock"]["status"] == "VERIFIED"
    assert record["environment"]["PYTHONHASHSEED"] == "17"
    assert record["scientific_truth_asserted"] is False
    assert record["environment_isolated"] is False
    assert len(record["record_sha256"]) == 64


def test_input_tampering_blocks_before_execution(tmp_path):
    spec = make_spec(tmp_path)
    (tmp_path / "input.bin").write_bytes(b"tampered")
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert any(x.startswith("INPUT_MISMATCH:") for x in result["blockers"])
    assert not (tmp_path / "result.bin").exists()


def test_output_mismatch_fails_replay(tmp_path):
    spec = make_spec(tmp_path)
    spec["outputs"][0]["sha256"] = "0" * 64
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "REPLAY_FAILED"
    assert any(x.startswith("OUTPUT_MISMATCH:") for x in result["blockers"])


def test_nonzero_exit_is_recorded_as_failed(tmp_path):
    spec = make_spec(tmp_path, command=[sys.executable, "-c", "raise SystemExit(9)"])
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "REPLAY_FAILED"
    assert result["record"]["exit_code"] == 9
    assert "COMMAND_EXIT_NONZERO" in result["blockers"]


def test_missing_dependency_lock_fails_closed(tmp_path):
    spec = make_spec(tmp_path)
    spec["dependency_lock"]["sha256"] = "0" * 64
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert "DEPENDENCY_LOCK_MISMATCH" in result["blockers"]


def test_invalid_command_and_commit_are_rejected(tmp_path):
    spec = make_spec(tmp_path)
    spec["command"] = "python -c pass"
    spec["commit_sha"] = "main"
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert "COMMAND_MUST_BE_NONEMPTY_ARGV" in result["blockers"]
    assert "FULL_COMMIT_SHA_REQUIRED" in result["blockers"]


def test_shell_metacharacters_are_passed_as_literal_arguments(tmp_path):
    marker = tmp_path / "shell-marker"
    literal = f"$(touch {marker})"
    spec = make_spec(tmp_path, command=[
        sys.executable, "-c", "import sys; print(sys.argv[1])", literal,
    ])
    spec["outputs"] = []
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "REPLAY_RECORDED"
    assert literal in result["stdout"]
    assert not marker.exists()


def test_replay_comparison_detects_output_drift():
    first = {"commit_sha": COMMIT, "command": ["python", "-V"],
             "working_directory": ".", "seed": 1, "dependency_lock": {"sha256": "x"},
             "inputs": [], "outputs": [], "exit_code": 0, "stdout_sha256": "a",
             "stderr_sha256": "b", "runtime": {"python_version": "3.12"},
             "environment": {"TZ": "UTC"}}
    second = dict(first, stdout_sha256="different")
    result = compare_replay_records(first, second)
    assert result["reproducible"] is False
    assert "stdout_sha256" in result["outcome_differences"]


def test_identical_replay_records_compare_equal():
    record = {"commit_sha": COMMIT, "command": ["python", "-V"],
              "working_directory": ".", "seed": 1, "dependency_lock": {"sha256": "x"},
              "inputs": [], "outputs": [], "exit_code": 0, "stdout_sha256": "a",
              "stderr_sha256": "b", "runtime": {"python_version": "3.12"},
              "environment": {"TZ": "UTC"}}
    assert compare_replay_records(record, dict(record))["reproducible"] is True


def test_replay_timeout_is_reported(tmp_path):
    spec = make_spec(tmp_path, command=[sys.executable, "-c", "import time; time.sleep(2)"])
    spec["timeout_seconds"] = 1
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert "COMMAND_TIMEOUT" in result["blockers"]

def test_exact_arithmetic_fixture_replays_identically_twice(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    clean_root = tmp_path / "clean-checkout"
    clean_root.mkdir()
    shutil.copytree(repo_root / "examples", clean_root / "examples")
    shutil.copy2(repo_root / "requirements-replay.lock", clean_root / "requirements-replay.lock")
    output = "replay-output.json"
    expected = b'{"count":5,"product":240,"sum":19}\\n'
    spec = {
        "schema": SPEC_SCHEMA,
        "run_id": "exact-arithmetic-replay",
        "commit_sha": COMMIT,
        "command": [
            sys.executable, "examples/replay/deterministic_calculation.py",
            "--input", "examples/replay/input.json", "--output", output,
        ],
        "working_directory": ".",
        "seed": 17,
        "timeout_seconds": 30,
        "environment": {},
        "dependency_lock": {
            "relative_path": "requirements-replay.lock",
            "sha256": digest((clean_root / "requirements-replay.lock").read_bytes()),
        },
        "inputs": [
            {"relative_path": "examples/replay/input.json",
             "sha256": digest((clean_root / "examples/replay/input.json").read_bytes())},
            {"relative_path": "examples/replay/deterministic_calculation.py",
             "sha256": digest((clean_root / "examples/replay/deterministic_calculation.py").read_bytes())},
        ],
        "outputs": [{"relative_path": output, "sha256": digest(expected)}],
    }
    first = run_replay(spec, repository_root=clean_root)
    second = run_replay(spec, repository_root=clean_root)
    assert first["disposition"] == second["disposition"] == "REPLAY_RECORDED"
    assert (clean_root / output).read_bytes() == expected
    comparison = compare_replay_records(first["record"], second["record"])
    assert comparison["reproducible"] is True

def test_reserved_deterministic_environment_cannot_be_overridden(tmp_path):
    spec = make_spec(tmp_path)
    spec["environment"]["PYTHONHASHSEED"] = "random"
    result = run_replay(spec, repository_root=tmp_path)
    assert result["disposition"] == "BLOCKED"
    assert "ENVIRONMENT_OVERRIDES_DETERMINISTIC_DEFAULTS" in result["blockers"]
