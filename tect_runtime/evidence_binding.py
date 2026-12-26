"""Fail-closed binding between a ResearchOS claim, experiment and verified artifact.

This module validates referential consistency. It does not authenticate actors,
prove chain of custody, replay experiments, or establish scientific truth.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import PurePosixPath
from collections.abc import Mapping
from typing import Any

SCHEMA = "researchos.evidence-claim-binding/1.0"
VERIFY_SCHEMA = "researchos.artifact-integrity-result/1.0"
_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")


def _identifier(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip() and len(value) <= 256


def _digest(value: Any) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _canonical_digest(value: Mapping[str, Any]) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return hashlib.sha256((payload + "\n").encode("utf-8")).hexdigest()


def _path_is_confined(value: Any) -> bool:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        return False
    raw_parts = value.split("/")
    if any(part in ("", ".", "..") for part in raw_parts):
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and bool(path.parts)


def bind_evidence_to_claim(
    claim: Mapping[str, Any],
    experiment: Mapping[str, Any],
    artifact: Mapping[str, Any],
    verification: Mapping[str, Any],
) -> dict[str, Any]:
    """Create a deterministic binding record or return explicit blockers.

    Expected minimal inputs:
      claim: {id, version, statement}
      experiment: {id, claim_id, claim_version}
      artifact: {id, experiment_id, relative_path, sha256}
      verification: result returned by verify_artifact()

    A BOUND disposition means identifiers and digest fields are internally
    consistent and the supplied verifier result says VERIFIED. The result is
    not authenticated: callers must obtain it from a trusted execution path.
    No TECT state is mutated and no claim is accepted.
    """
    blockers: list[str] = []
    if not all(isinstance(x, Mapping) for x in (claim, experiment, artifact, verification)):
        return _result(None, ["INPUTS_MUST_BE_MAPPINGS"])

    for key in ("id", "version", "statement"):
        if key not in claim:
            blockers.append("CLAIM_MISSING_" + key.upper())
    for key in ("id", "claim_id", "claim_version"):
        if key not in experiment:
            blockers.append("EXPERIMENT_MISSING_" + key.upper())
    for key in ("id", "experiment_id", "relative_path", "sha256"):
        if key not in artifact:
            blockers.append("ARTIFACT_MISSING_" + key.upper())
    if blockers:
        return _result(None, blockers)

    if not _identifier(claim.get("id")) or not _identifier(claim.get("statement")):
        blockers.append("CLAIM_ID_OR_STATEMENT_INVALID")
    if type(claim.get("version")) is not int or claim["version"] < 1:
        blockers.append("CLAIM_VERSION_INVALID")
    if not _identifier(experiment.get("id")) or experiment.get("claim_id") != claim.get("id"):
        blockers.append("EXPERIMENT_CLAIM_REFERENCE_MISMATCH")
    if experiment.get("claim_version") != claim.get("version"):
        blockers.append("EXPERIMENT_CLAIM_VERSION_MISMATCH")
    if not _identifier(artifact.get("id")) or artifact.get("experiment_id") != experiment.get("id"):
        blockers.append("ARTIFACT_EXPERIMENT_REFERENCE_MISMATCH")
    if not _path_is_confined(artifact.get("relative_path")):
        blockers.append("ARTIFACT_PATH_NOT_CONFINED")
    if not _digest(artifact.get("sha256")):
        blockers.append("ARTIFACT_SHA256_INVALID")

    if verification.get("schema") != VERIFY_SCHEMA:
        blockers.append("VERIFICATION_SCHEMA_MISMATCH")
    if verification.get("status") != "VERIFIED" or verification.get("verified") is not True:
        blockers.append("ARTIFACT_INTEGRITY_NOT_VERIFIED")
    if verification.get("algorithm") != "sha256":
        blockers.append("VERIFICATION_ALGORITHM_MISMATCH")
    expected = verification.get("expected_sha256")
    actual = verification.get("actual_sha256")
    if not _digest(expected) or not _digest(actual):
        blockers.append("VERIFICATION_DIGEST_INVALID")
    if _digest(artifact.get("sha256")) and _digest(expected) and artifact["sha256"].lower() != expected.lower():
        blockers.append("ARTIFACT_EXPECTED_DIGEST_MISMATCH")
    if _digest(expected) and _digest(actual) and expected.lower() != actual.lower():
        blockers.append("VERIFICATION_DIGEST_MISMATCH")
    byte_count = verification.get("bytes_hashed")
    if type(byte_count) is not int or byte_count < 0:
        blockers.append("VERIFICATION_BYTE_COUNT_INVALID")

    if blockers:
        return _result(None, blockers)

    payload = {
        "schema": SCHEMA,
        "claim_id": claim["id"],
        "claim_version": claim["version"],
        "experiment_id": experiment["id"],
        "artifact_id": artifact["id"],
        "artifact_path": artifact["relative_path"],
        "artifact_sha256": artifact["sha256"].lower(),
        "verification_schema": verification["schema"],
        "verification_status": verification["status"],
        "bytes_hashed": byte_count,
    }
    payload["binding_sha256"] = _canonical_digest(payload)
    return {
        **payload,
        "disposition": "BOUND",
        "eligible_for_tect_review": True,
        "scientific_truth_asserted": False,
        "source_authenticated": False,
        "custody_authenticated": False,
        "experiment_replayed": False,
        "epistemic_state_mutated": False,
        "limitations": [
            "Binding validates supplied identifiers and digest consistency only.",
            "The verification result is not cryptographically authenticated by this function.",
            "A matching digest does not establish experiment correctness or scientific truth.",
            "BOUND is not a TECT acceptance or claim-validation decision.",
        ],
    }


def _result(binding: str | None, blockers: list[str]) -> dict[str, Any]:
    return {
        "schema": SCHEMA + "-result",
        "binding_sha256": binding,
        "disposition": "BLOCKED",
        "eligible_for_tect_review": False,
        "blockers": sorted(set(blockers)),
        "scientific_truth_asserted": False,
        "epistemic_state_mutated": False,
    }
