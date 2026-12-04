# Phase 2D implementation summary

Phase 2D stabilizes the existing five-page Streamlit brief. A validated selected baseline stays consistent on every page, including when its matched experiments are missing or a research artifact fails validation. Both spatial pages show the exact road snapshot and compatible overlays with attributed local geometry. Statement coverage rose from 80.98% to 81.56% on the original targets. The substantive local acceptance checks are complete. A live attributed external background remains blocked pending an owner-approved provider. [Final engineering verification](evidence/final-checks.txt)

| Work packages | Status |
|---|---|
| 1. Inventory and baseline | Verified with a fresh engineering baseline, original-source browser matrix and page inventory. |
| 2–4. Provider, geometry and fallback | SVG and tile-independent MapLibre verified. External tile service approval and live verification are blocked. |
| 5–6. Research integrity and failures | Verified with clearer sample scope, units, served denominators, explicit scenario statuses and local diagnostics. |
| 7. Responsive accessibility | Three widths, a native keyboard interaction and tabular equivalents verified. Broader browser, screen-reader and redesign work remains. |
| 8. Performance | Read, preparation, figure and rerun timings recorded. Exact-WKT parsing cache is downstream of validation. |
| 9–10. Regression and browser | 111 tests passed, local CI smoke passed, and browser and map evidence recorded. |
| 11–12. Scientific and engineering | All prior scientific results and sealed metadata match retained Phase 2C fixtures. Source engine and lock are preserved. Static checks and original coverage targets passed. |
| 13. Documentation | All 12 reports, evidence, setup instructions and owner gates are present. |

## Audit disposition

- **UI-01:** Resolved for the local validated reference workflow. Related comparisons remain explicitly matched and invalid inputs have controlled outcomes.
- **UI-02:** Improved through readable labels, explicit outcome text, map controls, keyboard focus, page width checks and supporting tables. A broader accessibility review and layout redesign remain separate.
- **UI-03:** Legacy Mapbox rendering and the anonymous CARTO request were removed. The local renderer and its no-WebGL fallback passed. An external background provider requires owner approval.
- **ARCH-02:** Shared geometry, corridor and diagnostic boundaries are in place. Repeated validation remains necessary for the current filesystem trust model.

## Scientific non-regression

The engine and sealed publication code have no Phase 2D changes. A validated read-back checked the two Phase 2C baselines, exact graph and OD fingerprints, metadata and per-edge results, and the three matched experiment batches. All eight original case rows and geometry tables matched. The disposable reference root is byte-identical to the retained Phase 2C root. The fresh bounded bypass verification generated separate artifacts and the locked smoke exercised a new small baseline and matched case. Historical data and evidence remain preserved. [Exact scientific read-back](evidence/scientific-readback.json) · [Preservation trace](evidence/preservation.txt)

## Changed files

- Shared presentation in `scripts/apps/components.py`, `corridors.py`, `executive.py` and `research.py`, plus all five page modules.
- Presentation regression tests in `tests/test_map_presentation.py` and additions to `tests/test_artifact_repository.py`.
- Local map startup and use in `README.md` and `doc/how-it-works.md`, plus this phase's reports, browser/profile harnesses and verification evidence.

The approved work remains loopback-only under the dependency restrictions carried forward from Phase 2C. The next owner decision is whether external contextual tiles are required. If so, confirm the provider, license tier, allowed credential use, attribution, operating limits and a browser validation scope. Use the verified local maps while that decision is pending. Dependency remediation, optimization of the research engine and wider redesign require separate approval.
