# ResearchOS artifact integrity verifier

ResearchOS verifies evidence artifact bytes before a mathematical claim dossier can become eligible for human review.

## Standalone verifier

`tect_runtime.artifact_integrity.verify_artifact` computes SHA-256 over the **actual bytes** of a local evidence artifact and compares that digest with the declared value.

```python
from tect_runtime.artifact_integrity import verify_artifact

result = verify_artifact(
    artifact_root="research_artifacts",
    relative_path="experiment-17/results.json",
    expected_sha256="0123456789abcdef" * 4,
)
if result["status"] != "VERIFIED":
    raise RuntimeError(f"Evidence integrity gate did not pass: {result}")
```

## Claim dossier integration

`assess_mathematical_claim` now requires a versioned `artifact_manifest` and an explicit local `artifact_root`. Each digest-bearing claim field (for example, `derivation.artifact_sha256`, `independent_check.artifact_sha256`, `provenance[0].sha256`, and computational protocol/input/output digests) must have exactly one required manifest entry.

Manifest shape:

```json
{
  "schema": "researchos.claim-artifact-manifest/1.0",
  "artifacts": [
    {
      "artifact_id": "derivation-001",
      "relative_path": "claim-001/derivation.txt",
      "sha256": "<64-character SHA-256>",
      "claim_field": "derivation.artifact_sha256",
      "required": true
    }
  ]
}
```

The `claim_field` value is a dotted path (list elements use `[index]`) identifying the exact digest field in the claim. The manifest digest must equal the claim's declared digest. Duplicate artifact IDs or paths, unknown fields, missing bindings, duplicate bindings, malformed entries, and non-required bindings for claim evidence block review eligibility. Every required artifact is hashed from disk; `MISMATCH`, `UNAVAILABLE`, and `UNSUPPORTED` block the claim. Optional unbound artifacts may be recorded with `required: false`; they do not satisfy any required claim digest field.

Example call:

```python
from tect_runtime.mathematical_assurance import assess_mathematical_claim

result = assess_mathematical_claim(
    claim_dossier,
    artifact_root="research_artifacts",
)
if result["disposition"] != "ELIGIBLE_FOR_HUMAN_REVIEW":
    raise RuntimeError(f"Claim dossier blocked: {result['blockers']}")
```

The result includes per-artifact checks and remains strictly a review-readiness disposition. It does not change epistemic state.

## Dispositions

| Status | Meaning |
|---|---|
| VERIFIED | The computed digest of the bytes read matches the expected SHA-256. |
| MISMATCH | The bytes were read, but their digest differs. |
| UNAVAILABLE | The root, path, or artifact could not be accessed or read. |
| UNSUPPORTED | The digest, path, file type, symlink, or platform safe-open capability is unsupported. |
| NOT_CHECKED | Reserved for orchestration layers that intentionally skip verification; the verifier does not emit it. |

## Security behavior

- Only relative paths beneath the configured artifact root are accepted.
- Parent traversal and absolute paths are rejected.
- Symlinks are rejected at every component, including links that point back inside the root.
- Descriptor-relative opens with no-follow flags avoid a resolve-then-open symlink swap for path components.
- Only regular files are hashed.
- The file is streamed in 1 MiB chunks; it is not loaded fully into memory.
- Platforms without descriptor-relative no-follow opens fail closed with UNSUPPORTED.

## Assurance boundary

`VERIFIED` means only that the bytes read match the supplied digest. It does **not** authenticate who created the artifact, establish chain of custody, prove the artifact is the correct experiment output, validate the experiment, or establish mathematical or scientific truth. The expected digest itself must come from a separately governed and trusted record. This local verifier does not retrieve remote URLs or infer immutable identity from an ETag.

An eligible dossier is only eligible for human review. Artifact verification does not establish reviewer independence, experimental validity, proof correctness, or scientific truth. No TECT epistemic state is mutated.

## Tests

```sh
python -m pytest tests/test_artifact_integrity.py tests/test_mathematical_assurance.py -q
```

The tests cover byte matching, tampering, missing files, path traversal, absolute paths, symlink rejection, directories, malformed digests, missing or duplicated manifest bindings, missing roots, and claim-level fail-closed behavior.
