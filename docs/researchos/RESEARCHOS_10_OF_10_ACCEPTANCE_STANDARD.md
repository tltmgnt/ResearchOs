# ResearchOS 10/10 Acceptance Standard

**Status:** Proposed acceptance criteria only. This document does not certify ResearchOS or change its current qualitative rating.

## Rating rules

Each dimension is scored independently from 0–10. A 10 requires all applicable gates below, reproducible evidence tied to an exact commit, and review by a qualified evaluator independent of the implementation and evaluation authors. Missing evidence is NOT_EVALUATED, not PASS. CI success, dossier completeness, and model confidence do not establish scientific truth.

Keep these claims distinct: software correctness, formal proof validity, empirical replication, and scientific validity.

## Ten dimension gates

1. **Architectural originality (9.3 baseline):** stable component contracts, versioned interfaces, trust boundaries, failure analysis, prior-art comparison, and external architecture review.
2. **TGA-Ω integration (9.2):** explicit state/target models, defined gap operators and assumptions, mathematically justified metric properties where claimed, calibrated evaluation against independently curated cases, counterexamples, and traceability from gap to experiment and revised state.
3. **TECT governance (9.3):** authoritative transition enforcement, role/permission checks, stale-write rejection, tamper-evident history, concurrency/recovery tests, adversarial invariant tests, and independent governance review. Completeness must never auto-certify truth.
4. **Evidence provenance (8.2):** hash actual artifact bytes; compare computed and declared digests; distinguish VERIFIED, MISMATCH, UNAVAILABLE, UNSUPPORTED, and NOT_CHECKED; bind source/version/time/transformation metadata; prevent path traversal and symlink escape; test missing, altered, substituted, truncated, stale, and inaccessible evidence.
5. **Mathematical assurance (8.5):** distinguish theorem, conjecture, derivation, numerical, empirical, and heuristic claims; record theorem assumptions, proof artifact, prover and trusted-kernel identity; provide numerical error analysis; disclose counterexample-search limits; independently review formalization boundaries.
6. **Adversarial verification (8.5):** versioned threat model, pre-registered attack classes and thresholds, poisoned/conflicting/tampered/out-of-distribution evidence tests, held-out attacks, independent red-team execution, false-acceptance/false-rejection metrics, confidence intervals, and retained regression fixtures.
7. **Reproducibility (7.8):** pin source, dependencies, toolchain, data identifiers, seeds, parameters, and environment; provide clean one-command replay; verify output digests; distinguish bitwise from statistical reproducibility; obtain non-author replication and report failures/deviations.
8. **Software engineering maturity (8.0):** reproducible builds, dependency/license inventory, static/type/security checks, unit/integration/property tests, compatibility and migration policy, recovery/rollback, performance/reliability measurements, software bill of materials, and release checks on the exact release commit.
9. **Independent validation (7.2):** pre-specified protocols, representative lawful datasets, independent evaluators with conflict disclosure, positive/negative/ambiguous/OOD cases, meaningful baselines, uncertainty and failure reporting, and external replication/domain-expert review.
10. **Commercial potential (9.0):** identified buyer and high-value workflow, measurable outcomes, documented willingness-to-pay evidence or paid pilots, deployment/TCO/retention/support metrics, security/privacy/IP/procurement readiness, and permissioned auditable case studies.

## Cross-cutting release gates

- **Artifact integrity:** byte-level verification, safe resolution, and tamper tests.
- **Independent replay:** clean-environment reproduction within declared tolerances.
- **Adversarial robustness:** held-out, pre-registered attack suite meets published thresholds.
- **Formal assurance:** proof claims checked by the declared trusted kernel; tests are not represented as proofs.
- **Cross-implementation conformance:** independent implementations agree on schemas, canonicalization, transitions, and shared test vectors. Only claim languages and implementations actually present in the repository.
- **Security and operations:** access controls, threat model, observability, recovery, and release controls independently reviewed.
- **Scientific validation:** domain experts independently evaluate real tasks and report negative as well as positive results.
- **Governance:** human review remains mandatory wherever policy requires it.

## Required evidence record

Every 10/10 claim must publish the repository and exact commit SHA, protocol/benchmark version, environment/toolchain manifest, commands and machine-readable raw results, artifact digests, failures/exclusions/deviations, limitations, independent reviewer report/conflict disclosure, and evaluation date/scope.

## Current disposition

This is a target standard, not an implementation. The previous qualitative baseline remains **8.6/10 overall** until the gates are implemented, executed, and independently reviewed. It does not imply theorem validity, scientific truth, production readiness, or commercial traction.

## Execution order

1. Byte-level artifact verification and safe evidence resolution.
2. Clean-environment replay and independent reproducibility.
3. Pre-registered adversarial benchmark and held-out red team.
4. Cross-implementation conformance and formal-proof verification.
5. Independent scientific-domain validation.
6. Security, operational reliability, and commercial pilot evidence.
