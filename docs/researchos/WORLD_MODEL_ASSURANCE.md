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

An optional `model_run` object records the IMIA JEPA-inspired engine schema, positive training-step count, observation/action/latent dimensions, and held-out cosine similarity, latent MSE, and sample count. This gives reviewers a typed record of the reported training run and metrics. The checker validates structure and numeric ranges only; it does not recompute metrics, inspect checkpoint bytes, authenticate the model/dataset/protocol digests, prove data partition isolation, or assess reviewer independence.

## Fail-closed review eligibility

The executable tect_runtime.world_model.assess_world_model_dossier function returns blockers and an eligibility flag. It never promotes a claim. The existing TECT controller remains the sole authority for its own declared claim-state transitions.

## Required external validation before a 10/10 scientific claim

1. Frozen preregistration and leakage-resistant data partitioning.
2. Baselines, ablations and representative negative controls.
3. Appropriate causal identification for intervention claims.
4. Uncertainty calibration and domain-shift evaluation.
5. Independent reproduction by a genuinely independent team.
6. Authenticated provenance and trusted reviewer identity.
7. Real-world domain validation and separate safety authorization where applicable.

The code and documentation can make the process more rigorous; they cannot manufacture those empirical results.

## IMIA model-run interoperability

IMIA's `LinearJEPAWorldModel.assurance_record(held_out_metrics)` emits the `model_run` object accepted by the optional ResearchOS dossier field. The caller should use metrics from `evaluate()` on a frozen held-out split and place the model's `model_sha256()` at the dossier's top-level `model_sha256` field. The adapter packages reported metrics; it does not prove the split was held out or independently recompute model results.

The current engine is a small linear EMA-target baseline. It is not LeCun's JEPA implementation, a production world model, or evidence of physical understanding.
