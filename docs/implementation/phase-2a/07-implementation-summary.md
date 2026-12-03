# Phase 2A implementation summary

Phase 2A establishes a reproducible synthetic reference and validates graph, OD, solver and comparison contracts in the normal command-line workflow. Two independent July cache builds produced four byte-identical graph artifacts and matching baselines. The initial nine tests and 43 additional regression cases passed. The required end-to-end baseline and bounded comparisons were read back and checked independently. [Regression results](05-regression-testing-results.md) · [End-to-end results](06-end-to-end-validation.md)

| Work package | Status |
| --- | --- |
| 1. Reference behavior | Existing tests and static analysis captured before implementation. Phase 1 analytical values retained for valid serial and parallel flows. |
| 2. Graph construction | July snapshot pinned and replayed offline. One typed, cross-validated graph bundle and reproducible link IDs. |
| 3. Demand accounting | Graph-bound OD and explicit row/rate accounting. Missing endpoints invalidate input and unreachable scenario demand remains visible. |
| 4. BPR/MSA solver | Validated inputs, deterministic routing, closed-link handling, conservative initialization, relative gap, stop status and node conservation. |
| 5. KPIs | Correct units and served denominators, persisted directional edge measures, null averages for no demand. |
| 6. Matched scenarios | Reference graph/OD/solver compatibility gate, persisted case parameters and warnings, structured disconnection and failure outcomes. |
| 7. Regression tests | 52 passing tests, 67% statement coverage on the same package and presentation targets. |
| 8. End to end | Two isolated builds and baselines plus bounded generic, demand and bypass runs. |
| 9. Documentation | Eight phase reports, updated developer entry instructions and reproducible evidence. |

## Findings and boundaries

- **Resolved for Phase 2A**. DATA-01 for new graph/OD combinations, DATA-03 for graph and analysis lineage, DATA-04 for deterministic tag/CRS/unit contracts, MOD-01 for demand conservation and routing failures, MOD-02 for solver validation and diagnostics, MOD-03 for demand-factor and KPI semantics, MOD-04 for explicit scenario configuration and empty handling, and TEST-01 for the requested regression coverage. The historical snapshot cohort remains separate.
- **Partially resolved**. ARCH-01 now records minimum lineage, scenario compatibility and higher-resolution run IDs, with the manifest written at completion. A complete atomic run catalog and dashboard selection are deferred. SEC-01 now has a typed runtime graph read within the canonical workflow. The pickle export and historical loading utilities remain for compatibility. Static-analysis debt and supported-platform CI remain open.
- **Outstanding**. DATA-02 empirical OD, traffic calibration, turn and junction validation, MOD-05 physical connector screening, UI-01/02/03 dashboard reliability and map experience, SEC-02 advisory remediation and the broader repository hygiene work. Current assumptions and comparisons remain exploratory.

## Implementation decisions

The CLI reserves a fresh data root and retains existing folder and table names where useful. GraphML is the normal typed analytical input and the pickle is verified at generation. The reference uses a 1% convergence tolerance with a default cap of 30, and exposes fixed-iteration sensitivity runs separately. Generic default scenarios now use ranked bottlenecks; explicit connectors replace arbitrary endpoint pairs. Analysis outputs retain legacy KPI column aliases, with non-comparable comparison metrics null. These choices keep earlier read-only assets and package structure in place without attempting broader migration in this phase.

The changed surfaces are the graph build CLI, graph IO contract and attribute policies, OD contract and sampling, BPR/MSA and metrics, four experiment entry points and their reference metadata, the scenario catalog and shared runner, three regression files, and the developer documentation. Phase 1 evidence, historical data, caches, the lockfile, the Streamlit sources and local branch history were preserved.

## Recommended Phase 2B scope

Make validated bundles and run publication atomic and discoverable with explicit lifecycle states. Add a shared dashboard reader, selection and matched-reference provenance, and test compatibility and failure handling on versioned fixtures. Restore a supported attributed basemap and triage deployment dependencies in a separate approved change. Preserve the synthetic research label while empirical validation and bypass feasibility remain separate work. Phase 2B has not started.
