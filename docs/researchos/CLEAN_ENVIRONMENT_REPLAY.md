# Clean-environment replay and reproducibility

ResearchOS now includes a deterministic replay recorder for declared command executions and a CI fixture that runs an exact-arithmetic computation twice on clean GitHub-hosted runners.

## Replay recorder

`tect_runtime.reproducibility.run_replay` accepts a versioned replay specification and:

1. Requires a full 40-character commit SHA, explicit argv, working directory, integer seed, timeout, and dependency-lock digest.
2. Verifies declared input bytes and the dependency lock before execution.
3. Runs the command with `subprocess.run(..., shell=False)`, a declared working directory, and deterministic locale/timezone/hash-seed defaults.
4. Verifies declared output bytes after execution.
5. Records command, commit, seed, environment, Python/platform identity, dependency-lock digest, input/output digests, exit code, and stdout/stderr digests.
6. Computes a canonical SHA-256 over the replay record.

`compare_replay_records` compares outcome-bearing fields, runtime identity, and the explicit environment. A difference in outputs, command, inputs, lock, runtime, or environment means the runs are not classified as reproducible.

## Specification example

```python
from tect_runtime.reproducibility import run_replay

spec = {
    "schema": "researchos.replay-spec/1.0",
    "run_id": "experiment-001",
    "commit_sha": "<full-40-character-commit>",
    "command": ["python", "analysis.py", "--seed", "17"],
    "working_directory": ".",
    "seed": 17,
    "timeout_seconds": 300,
    "environment": {"LC_NUMERIC": "C"},
    "dependency_lock": {
        "relative_path": "requirements-replay.lock",
        "sha256": "<sha256-of-lock-file>"
    },
    "inputs": [
        {"relative_path": "data/input.csv", "sha256": "<sha256-of-input>"}
    ],
    "outputs": [
        {"relative_path": "results/output.json", "sha256": "<expected-output-sha256>"}
    ]
}
result = run_replay(spec, repository_root=".")
```

The lock file must be committed and its bytes must match the declared digest. All declared input and output paths are relative and verified with the artifact-integrity verifier. Commands are argument arrays, not shell command strings.

## CI replay fixture

`examples/replay/deterministic_calculation.py` computes count, sum, and product for a fixed finite integer input using exact integer arithmetic. `examples/replay/run_clean_replay.py` runs the fixture twice, verifies the expected output digest, compares the records, and emits `replay-evidence.json`.

The workflow uses a pinned test/build toolchain in `requirements-replay.lock`, runs the assurance/replay tests, then executes the fixture twice on separate clean GitHub-hosted runner jobs for Python 3.10, 3.12, and 3.13. Each matrix job uploads its replay evidence and result as a workflow artifact.

Run locally:

```sh
python -m pip install --requirement requirements-replay.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pytest -q tests/test_artifact_integrity.py tests/test_mathematical_assurance.py tests/test_reproducibility.py
python examples/replay/run_clean_replay.py
```

## Assurance boundaries

- A replay record is evidence that a declared command was executed with recorded inputs, a lock digest, runtime identity, and output checks.
- Matching runs establish repeatability only for the tested command, inputs, environment, and scope.
- The included fixture is a small finite exact-integer example. It is not evidence of scientific reproducibility across real research workloads.
- A hash does not authenticate the origin of a file or establish chain of custody.
- The runner is **not a sandbox**. It uses `shell=False`, but a declared command can itself invoke a shell or arbitrary executable. Do not execute untrusted commands. Network isolation, filesystem isolation, resource quotas, and container hardening must be supplied by the host environment.
- The replay record explicitly sets `environment_isolated: false`; this implementation does not claim network isolation or hermetic builds.
- The toolchain lock pins the test/build dependencies. Project runtime code in this fixture uses the Python standard library.
- No replay result asserts scientific truth, certifies a theorem, authenticates source/custody, or mutates a TECT epistemic state.

## Next reproducibility gate

The next step is an independent replay by a separately controlled environment/operator, followed by a pre-registered benchmark on representative scientific workloads with input custody, environment capture, and output comparison.
