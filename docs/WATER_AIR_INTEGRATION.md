# Water-air research integration (proposed domain adapter)

Domain implementation: [Industrial Engineering draft PR #5](https://github.com/tltmgnt/ResearchOS-TECT-Industrial-Engineering/pull/5).

## Ownership and dependency direction

Industrial Engineering owns the physical-observation adapter and its unit tests. The canonical ResearchOS repository owns shared claim governance and release policy. The domain adapter presently uses its existing local Store API; this is not an installed cross-repository interoperability demonstration and no shared runtime snapshot is modified. Keep each distribution in its own virtual environment.

## Evidence gates

| Claim class | Evidence needed | Initial status |
|---|---|---|
| Equilibrium acoustic stiffness | State-matched quantities, units and uncertainty | Synthetic identity test only |
| Mechanical fragmentation | Independently reviewed physical observations | Missing |
| Cavitation | Independently reviewed phase evidence | Missing |
| Chemical alteration | Independently reviewed analytical observations and controls | Missing |

Mechanical breakup, intermolecular rearrangement and covalent dissociation are different claims. A Mach number or a bulk kinetic-energy value does not establish a chemical reaction. A consistency check, provenance fingerprint, or source-group declaration does not establish empirical validity or independent reproduction.

## Integration acceptance

1. Review and execute the domain tests in the domain repository.
2. Record the reviewed domain revision and dependencies before adopting it into the canonical integration lock. Do not pin an unmerged draft as a released dependency.
3. Retain missing empirical and reproduction gates until evidence is independently assessed.
4. Do not promote synthetic examples into physical predictions or deployment authorization.

The initial module is passive and does not include high-energy flow, shock, reactive chemistry, molecular dynamics or equipment simulation. No solver capability or chemical yield is claimed. The existing molecular topology and materials topology repositories have separate, bounded models and should not be represented as reactive chemistry or fluid solvers.
