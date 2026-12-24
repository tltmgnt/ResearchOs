# World-model evidence assurance contract

## Purpose

This contract connects the IMIA LeCun World Model Challenge (WMC) to ResearchOS/TECT. LeCun's published position emphasizes abstract predictive representations, action-conditioned consequences and objective-driven planning. This document translates those ideas into evidence and governance requirements; it does not imply endorsement by Yann LeCun or implementation of JEPA.

References:
- https://doi.org/10.1002/aaai.70110
- https://www.amacad.org/publication/daedalus/learning-abstractions-conversation-yann-lecun
- https://ai.meta.com/blog/yann-lecun-advances-in-ai-research/

## Responsibility boundary

- IMIA owns benchmark protocols, model execution, prediction/outcome records and descriptive metrics.
- ResearchOS owns dossier completeness checks, provenance requirements, review gates and auditable disposition.
- TECT claim state remains governed by the existing controller and policy. This module does not write claims, evidence, relations, or state transitions.
- A completed software test or complete dossier is not scientific truth, source authentication, safety approval, or deployment authorization.

## Required dossier

The machine-readable schema is schemas/world_model_dossier.schema.json. The dossier binds campaign ID and frozen protocol SHA-256; model artifact SHA-256 and dataset SHA-256; held-out test trial identifiers and records; explicit failure-case list, including an empty list when none were observed; limitations; and independent reproduction status, reviewer identifier and reproduction artifact digest.

An optional `model_run` object records the IMIA JEPA-inspired engine schema, positive training-step count, observation/action/latent dimensions, and held-out cosine similarity, latent MSE, and sample count.

An optional `campaign_run` object matches the IMIA WMC orchestrator record: campaign ID and execution/acceptance states; protocol and dataset digests; train/validation/test split counts; per-seed training steps, validation and held-out metrics, action-ablation results and checkpoint digest; plus across-seed summary statistics. The checker validates field presence, finite numeric ranges, seed uniqueness, digest formats and consistency with the top-level campaign/protocol/dataset fields.

The checker does not recompute metrics, inspect checkpoint bytes, authenticate the model/dataset/protocol digests, prove data partition isolation, assess reviewer independence, or establish scientific validity. Digests are integrity fingerprints, not signatures.

## Fail-closed review eligibility

The executable tect_runtime.world_model.assess_world_model_dossier function returns blockers and an eligibility flag. It never promotes a claim. The existing TECT controller remains the sole authority for its own declared claim-state transitions. A dossier without independent reproduction remains blocked even when its campaign-run fields are complete.

## Required external validation before a 10/10 scientific claim

1. Frozen preregistration and leakage-resistant data partitioning.
2. Baselines, ablations and representative negative controls.
3. Appropriate causal identification for intervention claims.
4. Uncertainty calibration and domain-shift evaluation.
5. Independent reproduction by a genuinely independent team.
6. Authenticated provenance and trusted reviewer identity.
7. Real-world domain validation and separate safety authorization where applicable.

The code and documentation can make the process more rigorous; they cannot manufacture those empirical results.


## WMC-03 causal-trial dossier extension

For `campaign_id: WMC-03`, the dossier schema requires a `causal_run`
object matching IMIA's `imia.wmc03-causal-trial-evaluation/1.0` output.
ResearchOS checks the declared randomized/observational design, non-empty
assumption list, sample and treatment-arm counts, estimator/design consistency,
diagnostic flags, finite reported estimates, and the explicit
`scientific_claim=false` / `researchos_submission_status=NOT_SUBMITTED`
boundary. Counterfactual prediction scores are rejected unless a synthetic
potential-outcome oracle is included.

These checks establish structural completeness only. They do not authenticate
randomization or propensity values, verify exchangeability, prove positivity in
the target population, recompute an estimate, validate a negative control, or
establish a causal mechanism. The dossier remains subject to independent
reproduction and human review; no TECT state is promoted.


## Independent WMC-03 randomized-trial recomputation

For randomized WMC-03 dossiers, the contract now requires unit-level records
(`unit_id`, assignment, observed outcome, and assignment probability) plus the
IMIA uncertainty record. The ResearchOS checker independently recalculates the
Horvitz–Thompson estimate, design-based variance, standard error, approximate
Wald interval, and Fisher sharp-null randomization p-value from those raw records.
For small samples it enumerates the independent Bernoulli assignment space; for
larger samples it replays the declared seeded Monte Carlo procedure.

This is an independent implementation-level recomputation across the IMIA and
ResearchOS codebases, not an independent experimental replication or independent
reviewer. It verifies internal arithmetic consistency, not the truth of the
randomization declaration, the supplied propensities, trial custody, or the
identification assumptions. The interval remains approximate; the Fisher test
addresses the sharp null. ResearchOS still requires external reproduction and
human review before scientific acceptance.


The WMC-03 interval uses an estimator of a conservative design-variance upper
bound, not an unbiased estimator of the exact unobservable HT variance. The
ResearchOS checker recomputes that same bound from unit records before accepting
the reported approximate Wald interval.
