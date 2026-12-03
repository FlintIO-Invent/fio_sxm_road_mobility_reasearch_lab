# Phase 2B implementation summary

Phase 2B replaces direct publication with a staged, validated local filesystem transaction and makes the five existing dashboard pages consume one selected research reference. It preserves the Phase 2A modeling approach, source snapshots, historical results and recorded evidence.

| Work package | Completion evidence |
| --- | --- |
| 1. Versioned contracts | Typed run envelope, Arrow results, v1 graph and OD compatibility, table and lineage checks |
| 2. Run identity and lifecycle | UTC and UUID IDs, private lifecycle journal, same-second and concurrent-process tests |
| 3. Atomic publication | Four runners, validation and rename, visibility test across the publication boundary, interrupted and failed run records |
| 4. Research lineage | Exact graph snapshots, OD fingerprints, shared solver settings, per-case definitions, parent digest, checksums and code/runtime metadata |
| 5. Shared reader | Validated load and discovery, graph and result access, parent filtering, explicit errors and safe paths |
| 6. Historical artifacts | Explicit legacy status, unchanged historical files and verified trusted legacy GraphML export |
| 7. Dashboard | Five existing pages, shared selection, graph/demand provenance, solver state, empty/corrupt states and browser screenshots |
| 8. Boundaries | Explicit data-root repository at delivery boundaries, graph/OD and solver modules stay independent of Streamlit |
| 9. Regression | 72 passing tests using the existing coverage targets |
| 10. End to end | Five validated publications including two baselines, related batch verification, invalid and interrupted publication diagnostics |
| 11. Documentation | Ten Phase 2B reports, updated usage instructions, lifecycle and architecture diagrams and reproducible evidence |

## Findings

- **Resolved for the local filesystem and current publication contract**. ARCH-01 atomic discovery and compatible reference selection, DATA-03 provenance, UI-01 current-run selection, and TEST-01 coverage of the new contracts.
- **Partially addressed**. ARCH-02 shared reader and orchestration boundaries are in place, with the existing analytical and dashboard components deliberately retained. CODE-01 now has explicit data-root and verified effective settings at publication boundaries. SEC-01 routine run loading uses typed GraphML; the existing pickle companion and explicit audited conversion remain. DATA-04 preserves the prior canonical graph/OD contract and does not recalibrate geospatial modeling.
- **Outstanding**. Static tool and optional-dependency maintenance, broader deployment and storage guarantees, CARTO and Plotly map stabilization, empirical calibration, and physical connector feasibility. Legacy artifacts remain labelled without retroactive lineage.

## Changed surfaces

- Experiment publication and reading in `artifact_schema.py`, `artifact_validation.py`, `publication.py`, `repository.py`, `reference.py`, `run_manager.py` and the four experiment runners.
- Data-root defaults in `config.py` and an isolated legacy converter in `network/legacy.py` and `scripts/migrate_legacy_graph.py`.
- Shared selection in `scripts/apps/research.py` and the Streamlit router, plus data-loading changes on all five pages. Sidebar selector contrast uses the existing theme CSS.
- Repository and dashboard regressions in `tests/test_artifact_repository.py`, developer instructions in README and `doc/how-it-works.md`, and Phase 2B reports and evidence.

## Next phase

Recommended Phase 2C scope is to benchmark validated runs, establish CI checks for the publication and reader contracts, and profile assignment and artifact access before changing performance-sensitive code. Keep published numerical results and lineage as regression references. Basemap stabilization remains separately scoped to Phase 2D. Phase 2B ends at review.
