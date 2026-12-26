# ResearchOS 10/10 Acceptance Standard

Status: proposed acceptance standard; **not a certification or claim that ResearchOS currently scores 10/10**.

## Purpose

Define observable, independently reviewable exit criteria for every dimension in the ResearchOS qualitative assessment. A dimension earns 10/10 only when its evidence gate is satisfied. Architecture, documentation, unit-test counts, and a complete dossier are not substitutes for demonstrated scientific validity.

## Rating policy

- Score each dimension independently on a 0–10 scale.
- A score of 10 requires all applicable acceptance criteria below, reproducible evidence, and review by a qualified reviewer who did not author the implementation or evaluation.
- Missing, inaccessible, stale, unverifiable, or self-attested evidence cannot earn full credit.
- Report NOT_EVALUATED separately from FAIL; never convert missing evidence into a pass.
- Publish the tested commit, toolchain versions, environment, commands, raw outputs, artifact digests, limitations, and reviewer identity/role (subject to privacy) with every rating.
- Software correctness, formal proof validity, empirical replication, and scientific truth are distinct claims and must remain separately labeled.
- A passing CI run demonstrates only the checks that actually ran on that exact commit.

## Dimension-specific 10/10 gates

### 1. Architectural originality — 9.3 baseline
- Publish a stable architecture specification with component contracts, data flows, trust boundaries, failure modes, and versioned interfaces.
- Provide a documented comparison against relevant prior systems and explain the specific technical delta without unsupported novelty claims.
- Demonstrate that components can be independently replaced or tested without silently changing claim semantics.
- Obtain an external architecture review and publish its scope, findings, and unresolved objections.

### 2. TGA-Ω integration — 9.2 baseline
- Define a versioned state representation, target-state representation, gap operators, domain assumptions, and uncertainty semantics.
- Specify which gap measures are metrics, pseudometrics, heuristics, or domain-specific scores; prove metric properties where claimed.
- Supply exact, analytic, structural, numerical, and conditional evaluation paths where applicable; label bounded results as bounded.
- Validate gap outputs against independently curated cases with ground truth, calibration, sensitivity analysis, and counterexamples.
- Demonstrate traceability from detected gap to hypothesis, experiment, result, and revised state.

### 3. TECT epistemic governance — 9.3 baseline
- Enforce explicit, versioned state-transition rules and role/permission checks at the authoritative mutation boundary.
- Reject unauthorized, stale, malformed, contradictory, and unsupported transitions.
- Preserve append-only or tamper-evident transition history with concurrency and recovery tests.
- Demonstrate that dossier completeness, model confidence, or CI success cannot independently promote a scientific claim to accepted truth.
- Test policy invariants with adversarial and property-based tests; obtain independent governance review.

### 4. Evidence provenance — 8.2 baseline
- Hash actual artifact bytes using a named cryptographic digest; never mark an artifact verified from digest-string syntax alone.
- Compare computed and declared digests and distinguish VERIFIED, MISMATCH, UNAVAILABLE, UNSUPPORTED, and NOT_CHECKED.
- Bind evidence to stable identifiers, source, acquisition time, version, transformation history, and custody metadata.
- Prevent path traversal and symlink escape; constrain local reads to configured artifact roots.
- Test missing, altered, substituted, truncated, stale, and inaccessible artifacts.
- Verify external evidence through explicit retrieval adapters and immutable version/content identifiers; do not infer authenticity from a URL or ETag alone.
- Publish a reproducible verification report and independently review the threat model.

### 5. Mathematical assurance — 8.5 baseline
- Separate theorem, conjecture, derivation, numerical result, empirical claim, and heuristic claim classes.
- For theorem claims, record formal statement, assumptions, proof artifact, prover version, trusted-kernel identity, and exact verification command.
- For numerical claims, record precision, tolerances, conditioning, algorithm, domain, and error analysis.
- For derivations, retain machine-readable steps and independently checkable obligations where feasible.
- Include counterexample search scope and disclose that failure to find a counterexample is not proof.
- Test malformed and adversarial dossiers; require independent review of formalization boundaries and trusted computing base.

### 6. Adversarial verification — 8.5 baseline
- Maintain a versioned threat model and benchmark suite covering fabricated, incomplete, poisoned, conflicting, tampered, and distribution-shifted evidence.
- Pre-register attack classes, expected behavior, scoring rules, and release thresholds.
- Report attack coverage, false acceptance, false rejection, detection latency, severity-weighted outcomes, and confidence intervals.
- Include held-out attacks and independent red-team execution.
- Preserve failed attacks and regressions as fixtures; do not report only successful defenses.

### 7. Reproducibility — 7.8 baseline
- Pin source revisions, dependencies, toolchains, data identifiers, random seeds, configuration, and execution environment.
- Provide one-command replay from a clean environment and verify output digests.
- Distinguish bitwise reproducibility from statistical/semantic reproducibility.
- Run independent reproductions in a separately provisioned environment by a non-author.
- Report variance, failed replications, environmental dependencies, and deviations.
- Demonstrate that replay detects changed inputs, code, dependencies, or parameters.

### 8. Software engineering maturity — 8.0 baseline
- Maintain supported-version policy, reproducible builds, dependency and license inventory, static analysis, type checks, unit/integration/property tests, and security scanning.
- Define API compatibility, migration, deprecation, backup, recovery, and rollback policies.
- Measure reliability, performance, resource use, and failure recovery on declared workloads.
- Test concurrency, partial failure, corrupted state, permission boundaries, and resource exhaustion.
- Publish release artifacts with provenance and a software bill of materials.
- Require all release-blocking checks to pass on the exact release commit.

### 9. Independent validation — 7.2 baseline
- Publish pre-specified evaluation protocols and representative benchmark datasets with lawful access and provenance.
- Use evaluators independent of system authors and disclose conflicts of interest.
- Include positive, negative, ambiguous, and out-of-distribution cases.
- Compare against meaningful baselines and report uncertainty, failure cases, and statistical limitations.
- Replicate key results in at least one independent environment and, where the scientific domain requires it, through independent domain experts or laboratories.
- Publish enough material for an external party to challenge and reproduce the claims.

### 10. Commercial potential — 9.0 baseline
- Demonstrate a defined buyer, urgent workflow, measurable value, and clear boundary versus general-purpose research assistants and existing assurance products.
- Validate willingness to pay through documented customer discovery, pilots, or paid deployments; do not equate interest with demand.
- Measure deployment time, total cost of ownership, retention, user outcomes, and support burden.
- Establish security, privacy, data governance, IP/licensing, procurement, and service-level requirements for target markets.
- Publish case studies with customer permission and independently auditable outcome metrics.

## Cross-cutting release gates

A release cannot be described as 10/10-ready unless all applicable gates pass:

1. **Evidence integrity:** byte-level verification and tamper tests pass.
2. **Reproduction:** a clean, independent replay reproduces the reported outputs within declared tolerances.
3. **Adversarial robustness:** pre-registered held-out attacks meet published thresholds.
4. **Formal assurance:** proof claims are checked by the declared trusted kernel; software tests are not represented as proofs.
5. **Cross-implementation conformance:** independent implementations agree on shared schemas, canonicalization, state transitions, and test vectors. Language-specific claims apply only to implementations actually present.
6. **Security and operations:** threat model, access controls, recovery, observability, and release controls are independently reviewed.
7. **Scientific validation:** domain experts independently evaluate real tasks and report negative as well as positive results.
8. **Governance:** human review remains required wherever the policy says so; automated completeness checks do not certify truth.

## Required evidence record

Every claimed 10/10 rating must link to:
- Repository URL and exact commit SHA.
- Versioned acceptance protocol and benchmark version.
- Environment and toolchain manifest.
- Commands and machine-readable raw results.
- Artifact digests and verification outcomes.
- Failures, exclusions, deviations, and known limitations.
- Independent reviewer report and conflict disclosure.
- Date and scope of evaluation.

## Current disposition

This document establishes targets only. It does not change any dimension's current rating. The previous qualitative baseline remains 8.6/10 overall until the corresponding evidence gates are implemented, executed, and independently reviewed. No scientific truth, theorem validity, production readiness, or commercial traction is implied by this standard.

## Recommended execution order

1. Byte-level evidence integrity and safe artifact resolution.
2. Clean-environment replay and independent reproducibility.
3. Pre-registered adversarial benchmark and held-out red-team evaluation.
4. Cross-implementation conformance and formal-proof verification.
5. Independent scientific-domain validation.
6. Operational, security, and commercial pilot evidence.