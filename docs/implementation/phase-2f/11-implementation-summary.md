# Phase 2F implementation summary

Phase 2F implementation and acceptance verification are complete for owner review. On December 14, 2026, the closure check confirmed that the tested runtime code, tests, fixtures, CI configuration and dependency lock still match the Phase 2F implementation at `f81f864`. It reconciled the reported medians to 26 retained benchmark operations and checked the scientific and engineering results against their recorded evidence.

Duplicate-heavy assignment fell from 15.66 s to 0.73 s, fixed-cost assignment from 3.25 s to 0.60 s, selected baseline loading from 3.32 s to 1.21 s, and paired graph reads from 3.24 s to 1.05 s. The ordinary canonical solve had the same 7,500 weighted searches and overlapping wall ranges. Accepted changes reuse either the same route at the same costs or verified content within one artifact operation. [Performance comparison](09-performance-comparison.md)

Full-source, target-bounded and hybrid grouped routing changed exact distances or a tied path. Combining OD rates would change the numerical order of link-flow additions. Those alternatives stayed in the investigation. Scenario copies preserve isolation. Detour-query memoization and presentation compression remain measured prototypes. [Routing](03-routing-optimization.md) · [Scenario preparation](05-scenario-and-graph-efficiency.md) · [Presentation](06-artifact-and-presentation-efficiency.md)

The offline replay reproduced the 1,961-node, 4,419-edge graph, both baseline OD identities and every matched result across eight case rows. Demand accounting, directed link flows, convergence, KPIs, ranks, lineage and publication visibility passed comparison. Regression coverage includes scenario order isolation, invalid artifact replacement, checksum and symlink rejection, and private failed or interrupted publication stages. The 116-test full suite reached 81.74% coverage on the original targets, with 115 passing fast CI tests, clean static checks and a passing five-page loopback browser check. [Scientific replay](08-scientific-non-regression.md) · [Regression testing](10-regression-testing-results.md)

The prior PyArrow shutdown stall did not reproduce in the new one-case probes. The full default demand case list completed with process-scoped Arrow I/O threads set to one. Full default bypass remains unverified after the 65 s budget. Weighted searches still dominate distinct-pair assignment. The mostly unique 1,000-row workload was slower on this host in both timing series. The alternating catalog control was faster, while the original series was inconsistent and the Streamlit rerun CPU median was similar. [Shutdown investigation](07-pyarrow-shutdown-investigation.md) · [Timing controls](09-performance-comparison.md)

The four runtime changes are in [assignment](../../../src/sxm_mobility/assignment/msa.py), [artifact repository](../../../src/sxm_mobility/experiments/repository.py), [reference loader](../../../src/sxm_mobility/experiments/reference.py) and [bypass runner](../../../src/sxm_mobility/experiments/run_bottleneck_bypass.py). Three contract suites were extended. Documentation updates include the [README](../../../README.md), [workflow guide](../../../doc/how-it-works.md) and [development checkpoint](../../development/STATUS.md). The checked-in lock SHA-256 is `a0282fb43e4bc7052751a6861cd6dbba3c2fcc16c62a6b9206ae03091a127dc3`.

The next action is owner review of the Phase 2F implementation and evidence. The bounded full-bypass outcome, shutdown trigger and distinct-pair performance remain open findings for a separately authorized Gate 2 review. The reported simulations use synthetic demand and support screening.

## Reports

- [Implementation plan](00-implementation-plan.md) · [Starting profile](01-performance-baseline.md) · [Workloads and method](02-benchmark-workloads-and-methodology.md)
- [Routing](03-routing-optimization.md) · [Demand and solver](04-demand-and-solver-optimization.md) · [Scenario and graph](05-scenario-and-graph-efficiency.md)
- [Artifacts and presentation](06-artifact-and-presentation-efficiency.md) · [PyArrow shutdown](07-pyarrow-shutdown-investigation.md) · [Scientific non-regression](08-scientific-non-regression.md)
- [Performance comparison](09-performance-comparison.md) · [Regression testing](10-regression-testing-results.md) · [Evidence directory](evidence/)
