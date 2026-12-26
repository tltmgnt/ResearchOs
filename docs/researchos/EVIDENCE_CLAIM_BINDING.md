# Evidence-to-Claim Binding Ω

## Purpose

This milestone binds four separately supplied records into one deterministic assurance record:

`Claim \rightarrow Experiment \rightarrow Evidence Artifact \rightarrow SHA-256 Verification`

It closes a referential-integrity gap: an artifact hash alone does not show which claim or experiment the artifact is intended to support.

## API

`tect_runtime.evidence_binding.bind_evidence_to_claim(claim, experiment, artifact, verification)`

Minimal input contracts:

- Claim: `id`, positive integer `version`, and nonempty `statement`.
- Experiment: `id`, `claim_id`, and matching `claim_version`.
- Artifact: `id`, matching `experiment_id`, confined relative `relative_path`, and SHA-256 `sha256`.
- Verification: the `researchos.artifact-integrity-result/1.0` record returned by `verify_artifact`.

## Outcomes

- `BOUND`: all identifiers, versions, paths, and digest fields are internally consistent, and the supplied verifier record reports `VERIFIED`.
- `BLOCKED`: one or more references, versions, paths, or verification fields are missing or inconsistent. The result includes explicit blocker codes.

A BOUND record includes a deterministic SHA-256 fingerprint over its canonical binding fields. It is a content fingerprint, not a digital signature.

## TECT boundary

The result sets `eligible_for_tect_review=true`; it does not change TECT state, authorize a transition, or accept the claim. A matching digest does not establish scientific validity. The verification record is supplied input and is not authenticated by this binding function. A future signed provenance-manifest milestone must establish trusted issuer identity, signature validation, key status, and custody policy.

## Limitations

This first binding layer checks record consistency only. It does not execute or replay an experiment, authenticate the author or verifier, independently reproduce results, adjudicate conflicting evidence, or prove mathematical propositions. It deliberately keeps software integrity, experiment reproducibility, formal proof, and scientific validity as distinct assurance classes.

## Tests

`python -m pytest tests/test_evidence_binding.py -q`

The tests cover valid binding, orphan references, stale claim versions, artifact-to-experiment mismatch, path traversal, digest disagreement, unverified artifacts, and malformed records.
