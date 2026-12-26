"""Deterministic, auditable command replay records for ResearchOS.

This runner is an evidence recorder, not a sandbox. Do not execute untrusted
commands with it. Network and operating-system isolation must be supplied by
the execution environment (for example, a disposable CI runner/container).
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping

from .artifact_integrity import verify_artifact

SPEC_SCHEMA = "researchos.replay-spec/1.0"
RECORD_SCHEMA = "researchos.replay-record/1.0"
_SHA = re.compile(r"^[0-9a-fA-F]{64}$")
_COMMIT = re.compile(r"^[0-9a-fA-F]{40}$")


def sha256_file(root: str | os.PathLike[str], relative_path: str) -> str:
    """Return digest only after confined artifact verification infrastructure opens it."""
    path = Path(root) / relative_path
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json_digest(value: Any) -> str:
    """Hash JSON-compatible data using a stable UTF-8 canonical encoding."""
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _safe_relative(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = Path(value)
    return not path.is_absolute() and all(part not in {"..", "."} for part in path.parts)


def _verify_records(root: Path, records: Any, label: str) -> tuple[list[str], list[dict[str, Any]]]:
    blockers: list[str] = []
    results: list[dict[str, Any]] = []
    if not isinstance(records, list):
        return [f"{label}_MUST_BE_LIST"], results
    seen: set[str] = set()
    for item in records:
        if not isinstance(item, Mapping):
            blockers.append(f"{label}_ENTRY_MALFORMED")
            continue
        path, digest = item.get("relative_path"), item.get("sha256")
        if not _safe_relative(path) or path in seen:
            blockers.append(f"{label}_PATH_INVALID_OR_DUPLICATED")
            continue
        seen.add(path)
        if not isinstance(digest, str) or not _SHA.fullmatch(digest):
            blockers.append(f"{label}_DIGEST_INVALID:{path}")
            continue
        result = verify_artifact(root, path, digest)
        results.append({"relative_path": path, "expected_sha256": digest.lower(),
                        "actual_sha256": result["actual_sha256"], "status": result["status"],
                        "bytes_hashed": result["bytes_hashed"]})
        if result["status"] != "VERIFIED":
            blockers.append(f"{label}_{result['status']}:{path}")
    return blockers, results


def run_replay(spec: Mapping[str, Any], *, repository_root: str | os.PathLike[str],
               timeout_seconds: int = 900) -> dict[str, Any]:
    """Execute a declared argv without a shell and return a content-addressable record.

    Inputs and the dependency lock are hashed before execution; declared outputs
    are hashed after. The command runs with deterministic locale/timezone/hash
    seed defaults plus explicit non-secret environment values in the spec.
    """
    if not isinstance(spec, Mapping):
        return _blocked(["SPEC_NOT_MAPPING"])
    blockers: list[str] = []
    if spec.get("schema") != SPEC_SCHEMA:
        blockers.append("SPEC_SCHEMA_MISMATCH")
    run_id, commit = spec.get("run_id"), spec.get("commit_sha")
    if not isinstance(run_id, str) or not run_id.strip():
        blockers.append("RUN_ID_REQUIRED")
    if not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
        blockers.append("FULL_COMMIT_SHA_REQUIRED")
    command = spec.get("command")
    if not isinstance(command, list) or not command or any(not isinstance(x, str) or not x for x in command):
        blockers.append("COMMAND_MUST_BE_NONEMPTY_ARGV")
    seed = spec.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        blockers.append("NONNEGATIVE_INTEGER_SEED_REQUIRED")
    timeout = spec.get("timeout_seconds", timeout_seconds)
    if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout < 1:
        blockers.append("POSITIVE_TIMEOUT_REQUIRED")
    cwd = spec.get("working_directory", ".")
    if not _safe_relative(cwd) and cwd != ".":
        blockers.append("WORKING_DIRECTORY_MUST_BE_RELATIVE")
    environment = spec.get("environment", {})
    if not isinstance(environment, Mapping) or any(
        not isinstance(k, str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", k)
        or not isinstance(v, str) for k, v in environment.items()
    ):
        blockers.append("ENVIRONMENT_MUST_BE_STRING_MAPPING_WITH_UPPERCASE_KEYS")
    if blockers:
        return _blocked(blockers)

    root = Path(repository_root).resolve()
    workdir = (root / cwd).resolve()
    if workdir != root and root not in workdir.parents:
        return _blocked(["WORKING_DIRECTORY_ESCAPES_REPOSITORY_ROOT"])
    if not workdir.is_dir():
        return _blocked(["WORKING_DIRECTORY_UNAVAILABLE"])

    input_blockers, input_results = _verify_records(root, spec.get("inputs", []), "INPUT")
    blockers.extend(input_blockers)
    lock = spec.get("dependency_lock")
    lock_result = None
    if not isinstance(lock, Mapping) or not _safe_relative(lock.get("relative_path")) or not isinstance(lock.get("sha256"), str) or not _SHA.fullmatch(lock.get("sha256", "")):
        blockers.append("DEPENDENCY_LOCK_REQUIRED")
    else:
        lock_result = verify_artifact(root, lock["relative_path"], lock["sha256"])
        if lock_result["status"] != "VERIFIED":
            blockers.append(f"DEPENDENCY_LOCK_{lock_result['status']}")
    if blockers:
        return _blocked(blockers, input_results)

    env = {"PATH": os.environ.get("PATH", ""), "PYTHONHASHSEED": str(seed),
           "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "TZ": "UTC"}
    env.update(dict(environment))
    try:
        completed = subprocess.run(command, cwd=workdir, env=env, shell=False,
                                   capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return _blocked(["COMMAND_TIMEOUT"], input_results)
    except OSError as exc:
        return _blocked([f"COMMAND_LAUNCH_FAILED:{type(exc).__name__}"], input_results)

    output_blockers, output_results = _verify_records(root, spec.get("outputs", []), "OUTPUT")
    record = {
        "schema": RECORD_SCHEMA,
        "run_id": run_id,
        "commit_sha": commit.lower(),
        "command": list(command),
        "working_directory": cwd,
        "seed": seed,
        "timeout_seconds": timeout,
        "environment": dict(sorted(env.items())),
        "runtime": {"python_implementation": platform.python_implementation(),
                    "python_version": platform.python_version(),
                    "platform": platform.platform()},
        "dependency_lock": {"relative_path": lock["relative_path"],
                            "sha256": lock["sha256"].lower(),
                            "status": lock_result["status"]},
        "inputs": input_results,
        "outputs": output_results,
        "exit_code": completed.returncode,
        "stdout_sha256": hashlib.sha256(completed.stdout).hexdigest(),
        "stderr_sha256": hashlib.sha256(completed.stderr).hexdigest(),
        "scientific_truth_asserted": False,
        "environment_isolated": False,
    }
    record["record_sha256"] = canonical_json_digest(record)
    return {"disposition": "REPLAY_RECORDED" if completed.returncode == 0 and not output_blockers else "REPLAY_FAILED",
            "blockers": sorted(set(output_blockers + (["COMMAND_EXIT_NONZERO"] if completed.returncode else []))),
            "record": record,
            "stdout": completed.stdout.decode("utf-8", errors="replace"),
            "stderr": completed.stderr.decode("utf-8", errors="replace")}


def compare_replay_records(first: Mapping[str, Any], second: Mapping[str, Any]) -> dict[str, Any]:
    """Compare outcome-bearing fields while reporting environment drift separately."""
    fields = ("commit_sha", "command", "working_directory", "seed", "dependency_lock",
              "inputs", "outputs", "exit_code", "stdout_sha256", "stderr_sha256")
    differences = [key for key in fields if first.get(key) != second.get(key)]
    runtime_equal = first.get("runtime") == second.get("runtime")
    environment_equal = first.get("environment") == second.get("environment")
    return {"schema": "researchos.replay-comparison/1.0",
            "reproducible": not differences and runtime_equal and environment_equal,
            "outcome_differences": differences,
            "runtime_equal": runtime_equal,
            "environment_equal": environment_equal,
            "scientific_truth_asserted": False}


def _blocked(blockers: list[str], inputs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"disposition": "BLOCKED", "blockers": sorted(set(blockers)),
            "record": None, "input_checks": inputs or [],
            "scientific_truth_asserted": False}
