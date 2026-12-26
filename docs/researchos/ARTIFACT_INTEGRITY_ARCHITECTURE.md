# ResearchOS artifact-integrity improvement: architectural rationale

## Executive summary

The artifact-integrity milestone moves ResearchOS beyond describing evidence-governance records by adding a concrete mechanism that hashes the bytes of a locally available evidence artifact and compares the result with a caller-supplied SHA-256 digest.

This is a foundational integrity control. It can detect whether the bytes currently read match the declared digest. It does not, by itself, authenticate the artifact's creator, establish chain of custody, prove that the artifact is the correct output of an experiment, validate an experiment, or establish scientific truth.

## 1. What the implementation adds

### Before: evidence governance representation

A research dossier can represent:

- a research claim;
- an evidence reference; and
- a verification or governance record.

Those structures support an auditable process, but a reference alone does not necessarily check the contents of the referenced file.

### After: local evidence-byte integrity check

The new runtime capability adds an executable check:

`Research Claim \rightarrow Evidence\ Artifact \rightarrow SHA\text{-}256 \rightarrow Digest\ Comparison \rightarrow Disposition`

The verifier reads the actual local file bytes, computes SHA-256, and compares the computed digest with the expected digest supplied by the caller.

- **VERIFIED**: the computed digest matches the supplied expected digest.
- **MISMATCH**: the file was read, but its digest differs.
- **UNAVAILABLE**: the root, path, or artifact could not be accessed or read.
- **UNSUPPORTED**: the digest, path, file type, symlink, or required safe-open capability is unsupported.
- **NOT_CHECKED**: reserved for orchestration that intentionally skips verification; the current verifier does not emit it.

The implementation confines paths beneath a configured artifact root, rejects absolute paths and traversal, rejects symlinks, accepts only regular files, streams content in chunks, and fails closed when the platform lacks the required descriptor-relative no-follow primitives.

## 2. Six concrete repository improvements

| Area | Improvement | Current boundary |
|---|---|---|
| Evidence integrity | Detects changes to bytes relative to a declared digest | Expected digest trust is external |
| File-access security | Rejects traversal, absolute paths, symlinks, and non-regular files | Local filesystem verifier only |
| Reproducibility foundation | Identifies the exact byte sequence read by its digest | Does not independently replay an experiment |
| Mathematical assurance | Adds an integrity result that can be included in a claim dossier | Does not prove a theorem or validate a derivation |
| Auditability | Returns a structured result with status, digests, byte count, and explicit assurance flags | No signed audit trail yet |
| Engineering quality | Adds focused regression tests and a dedicated CI workflow | CI success is software evidence, not scientific validation |

**Critical distinction:** SHA-256 establishes byte equality against a supplied digest. It does not establish who produced the file, whether the digest is trustworthy, whether the artifact is correctly bound to a claim or experiment, or whether a scientific conclusion is correct.

## 3. Relationship to TGA-Ω, artifact integrity, and TECT

### TGA-Ω — structural analysis

TGA-Ω identifies missing structures and relationships: absent evidence, disconnected claims, missing dependencies, incomplete experiment-to-result paths, and gaps between a current research state and a target assurance state.

### Artifact Integrity Ω — byte-level check

The current implementation checks whether the actual local artifact bytes match the expected SHA-256 digest. It supplies one concrete verification signal for an evidence record.

### TECT — epistemic governance

TECT governs what may be inferred or accepted from the available evidence and which claim-state transitions are permitted. A matching digest is an integrity input, not an automatic acceptance decision. The current verifier does not mutate TECT state and does not automatically accept claims.

Together, these components support a layered assurance design: identify structural gaps, check artifact integrity, then govern the epistemic meaning of the resulting evidence.

## 4. Next implementation priorities

The following are proposed follow-on milestones, not capabilities claimed as complete by this PR.

1. **Evidence-to-claim binding:** connect stable claim IDs to experiment IDs, evidence artifact IDs, artifact paths, expected digests, verifier results, and governed decisions. Reject orphaned or ambiguous references and inconsistent states.
2. **Signed provenance manifests:** add canonical manifests and digital signatures so artifact metadata and digest declarations can be authenticated against governed signing identities and key-rotation/revocation policy.
3. **Independent experiment replay:** provide an isolated replay protocol that records environment, dependencies, parameters, inputs, outputs, and reproduction differences.
4. **Adversarial evidence testing:** test tampering, substitution, stale artifacts, malformed manifests, path attacks, conflicting evidence, and misleading but internally consistent records.
5. **Rust verification runtime:** implement performance- and security-critical verification components in Rust where appropriate, with cross-language conformance tests against the existing Python interface.
6. **Lean formal assurance:** formalize selected properties and invariants in Lean. Keep theorem/proof evidence distinct from Rust/Python test evidence; tests do not substitute for formal proofs.

## 5. Target evidence-to-claim pipeline

The next critical integration is:

`Claim \rightarrow Experiment \rightarrow Evidence\ Artifact \rightarrow SHA\text{-}256 \rightarrow Verification\ Result \rightarrow TECT\ Decision`

The binding layer should preserve identifiers and provenance across every edge. It should ensure that a verification result refers to the exact artifact and digest declared by the relevant experiment and claim dossier. A successful byte check should be necessary only where policy requires it; it must not be treated as sufficient evidence of scientific validity.

## 6. ResearchOS maturity and the 10/10 objective

The prior **8.6/10** overall assessment is a qualitative engineering assessment, not a benchmark-derived score or independently validated measurement. This implementation is meaningful progress in artifact integrity and file-access hardening, but it does not by itself justify increasing the overall score.

| Dimension | What this milestone contributes | What remains to demonstrate |
|---|---|---|
| Evidence integrity | Executable digest comparison over actual local bytes | Trusted digest creation and signed manifests |
| Security | Constrained paths, symlink rejection, fail-closed safe opens | Broader threat-model review and adversarial testing |
| Reproducibility | Stable byte identity signal | Independent experiment replay |
| Scientific validity | No direct scientific-validity claim | Results on real research problems and independent review |
| Formal assurance | Structured verification disposition | Formalized properties and proof artifacts |

A credible 10/10 objective must be treated as an acceptance program, not a score that can be reached by adding features. It requires independently reviewable requirements, repeatable benchmarks, adversarial evaluation, real scientific demonstrations, documented failure cases, and evidence that each assurance claim is supported by the appropriate kind of verification.

## 7. Validation and limitations for this milestone

The implementation PR includes a focused test suite for matching bytes, tampering, missing artifacts, traversal, absolute paths, symlink rejection, directory rejection, and malformed digests. The PR's CI results must be checked on the exact head commit before describing the change as passing.

The verifier is local-only. It does not retrieve remote artifacts, authenticate identities, sign manifests, establish custody, bind artifacts to claims, replay experiments, prove mathematical propositions, or determine scientific truth. Those are separate work packages.

## Conclusion

Artifact integrity makes one important part of ResearchOS executable: the repository can check whether a local evidence file's bytes match a declared digest. The next architectural step is not simply more agents; it is a complete, traceable evidence-to-claim path with authenticated provenance, independent replay, adversarial evaluation, and governed claim transitions.
