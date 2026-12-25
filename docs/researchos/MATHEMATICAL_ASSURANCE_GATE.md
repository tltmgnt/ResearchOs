# ResearchOS Mathematical Assurance Gate (MAG) v1.0

## Role boundary

IMIA authors a mathematical claim dossier and performs the primary derivation, execution, and checks. ResearchOS independently validates the dossier contract and re-evaluates whether the recorded evidence meets the declared claim-class policy. ResearchOS does not infer truth from completeness, mutate TECT claim state, or promote a claim.

The contract is versioned at `schemas/mathematical_claim.schema.json`. The executable assessor is `tect_runtime.mathematical_assurance.assess_mathematical_claim`.

## Fail-closed policy

A claim is eligible for human review only when all required fields are present, the claim class is known, assumptions/domain/provenance are explicit, derivation artifacts are fingerprinted, proof obligations are discharged or explicitly not applicable, counterexample search is documented and reports no counterexample within its stated scope, mathematical review passes, and an independent check passes (or a documented exception is supplied).

A `FORMAL_THEOREM` additionally requires `KERNEL_VERIFIED`, prover name/version, and trusted-kernel identification. A computational observation or conjecture is never promoted to theorem status by this gate. An observed counterexample blocks eligibility.

## Independent verification scope

ResearchOS independently parses and checks the dossier's structural and policy requirements. It is not an independent mathematical derivation merely because it runs in another repository. A truly independent mathematical check must identify a separate reviewer or implementation, method, and evidence artifact. ResearchOS does not authenticate identities, prove reviewer independence, verify arbitrary digests against source custody, or run Lean/Coq on behalf of IMIA unless a separately configured proof-verification job does so.

## State and governance

The result is limited to `ELIGIBLE_FOR_HUMAN_REVIEW` or `BLOCKED`. It always reports:
- `scientific_truth_asserted=false`;
- `theorem_certified=false`;
- `epistemic_state_mutated=false`.

A downstream human-review and TECT governance process remains mandatory. No CI pass is a mathematical proof or scientific validation.

## Validation

Run `pytest tests/test_mathematical_assurance.py`. CI runs the dedicated tests and the existing host test suite.
