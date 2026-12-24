# ResearchOS / TECT

<!-- research-workbench:start -->
## Research workbench

[Open this repository's private workbench](https://tltmgnt-researchos.troturn31.chatgpt.site) · [All repository workbenches](https://tltmgnt-research-workbenches.troturn31.chatgpt.site)

The hosted interface requires ChatGPT sign-in and access to the private Site. It supports browser-local research records, evidence fingerprints and workspace export. It is a prototype: no live AI model or repository backend is connected, and it does not establish external validation.
<!-- research-workbench:end -->


Research prototype for controlled, revisable acceptance of claims. Software checks and declared policy acceptance do not establish scientific truth or production authorization.

## Install and check

```sh
python -m pip install .
python -m unittest discover -s . -p 'test_*.py'
python -m unittest discover -s tests
```

`researchos` preserves the original small controller API. `tect_runtime` is the authoritative v0.1 source for the richer domain controllers; these APIs are distinct and are not silently substituted. `core_release.json` fingerprints its six shared modules. Domain repositories retain explicit, pinned snapshots plus their own domain adapters. See [interoperability](docs/INTEROPERABILITY.md), [portfolio](docs/portfolio/INDEX.md), and [new repository opportunities](docs/portfolio/NEW_REPOSITORIES.md).

`tect_interop` adds dependency-direction conversion, declared-source lineage, an optimistic-concurrency SQLite event store, descriptive matched-study scoring, and an actual installed cross-repository demonstration. It does not authenticate source identities or perform independent research evaluations.

The canonical pilot checks only declared source-lineage software. Select a domain repository for a scientific-domain adapter. `tect-runtime evaluate INPUT --output DIRECTORY` evaluates a supplied scenario; `tect-runtime verify DIRECTORY` replays it. A completed report can contain blocked gates and return a nonzero acceptance exit code.

## Cross-repository demonstration

Install the exact Spatial, Formal and TruthAi revisions in `integration-lock.json` into a separate virtual environment, then install this repository. Run:

```sh
python -m tect_interop.demo --output report.json --ledger events.sqlite
```

The test calls the real spatial and finite-state analyzers on one synthetic undirected graph. Removing an edge changes the finite verification result and reopens the TruthAi review and TECT dependent claim. Formal labels are computed by the spatial analyzer, so this is correlated software evidence, not independent reproduction. The ledger survives restart and rejects stale concurrent writes; its hashes do not prevent an owner rewriting the database.

[Legacy overview](README%202.md) records the original prototype. [TECT scope](docs/INTEROPERABILITY.md) explains mathematical and operational limits. No schedules, paid providers, broker execution or external messages are enabled by this change.

**∞**

## Topology compatibility and curriculum

See the [repository-specific v2 curriculum](docs/portfolio/TOPOLOGY_CURRICULUM_V2.md) for topology choices, worked explanations, a graded laboratory and adoption boundaries. Run the offline answer key from this repository root:\n\n```sh\npython curriculum/lab.py --verify\n```\n\n[Expected answers](curriculum/expected.json) · [Recorded local validation](curriculum/VALIDATION.json). The guide states any existing dependency needed for the lab.

<!-- pea-assurance:start -->
## Psychometric Epistemic Assurance (experimental)

[PEA measurement tools](pea_assurance/README.md) · [Research specification](docs/researchos/PEA_RESEARCH.md)

Proposed Psychometrician × ResearchOS × TECT integration: offline calibration,
agreement and scoped advisory decisions. Includes synthetic tests and a proposed
blinded pilot; independent empirical validation and live controller integration
remain outstanding.
<!-- pea-assurance:end -->

## World-model evidence assurance

The additive [world-model assurance contract](docs/researchos/WORLD_MODEL_ASSURANCE.md) defines a fail-closed dossier completeness gate for the IMIA WMC campaigns. The checker only determines eligibility for human review; it does not mutate TECT claims or promote claim states. Run [tests/test_world_model_assurance.py](tests/test_world_model_assurance.py).


### WMC-03 causal-trial assurance

The world-model dossier schema and fail-closed checker also support IMIA WMC-03
causal-trial records. The checker requires explicit design assumptions,
treatment-arm counts, estimator/design consistency, diagnostics, and a
non-claiming / not-submitted status. Completeness does not authenticate the
experimental design or establish causality.


For randomized WMC-03 records, ResearchOS also independently recomputes the
Horvitz–Thompson estimate, design-based variance, approximate confidence
interval, and Fisher sharp-null randomization p-value from the raw unit-level
trial data. This is cross-repository arithmetic reproduction, not independent
experimental replication or proof that the declared design assumptions hold.
