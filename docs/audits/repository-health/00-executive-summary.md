# Mobility Map repository health audit

**Audited December 3, 2026 · `main` at `5209fd1` · Overall technical health 1.8/5**

The checkout contains a functioning exploratory traffic model and results dashboard. It can produce a synthetic baseline and run several families of what-if comparisons. Its road network artifacts disagree, scenario outputs lack sufficient lineage, and no empirical calibration or independent validation was found. Treat published percentages and corridor or bypass rankings as hypotheses for further study.

## What exists and runs

- Batch Python builds and reads a directed OSMnx/NetworkX road graph, generates road-weighted OD, applies BPR and fixed-iteration MSA, and writes Parquet and JSON. Streamlit reads saved outputs across five pages. The FastAPI application exposes a health route. [Architecture and data flow](02-architecture-and-data-flow.md)
- Both tracked OSM caches rebuilt into separate, internally consistent graph bundles. The default 30-iteration baseline completed with a fresh 250-pair, 25,000 veh/h synthetic matrix. The generic scenario runner produced seven cases with a fresh matched five-iteration reference. Demand reduction generated eight cases, and a three-row bypass smoke test produced paired KPI and geometry results. All nine repository tests passed, with 21% statement coverage over the selected package and presentation helpers. All five dashboard pages rendered locally, and a connector selection updated the display. [Testing results](06-testing-and-functional-health.md)
- The local branch matched its `origin/main` tracking ref and was clean before the audit. The latest `main` commit is from August 17, 2026. A separate `origin/develop` ref contains an additional research notebook and exported evidence. [Repository inventory](01-repository-inventory.md)

## Findings that determine next steps

1. **Inconsistent base artifacts and dropped demand.** Compute uses a 1,961-node / 4,419-edge pickle. GraphML and Parquet carry 1,965 nodes / 4,423 edges. Two historical OD rows totaling 108.501 veh/h are skipped on the compute graph, but their demand remains in runner denominators. A fresh baseline produced 19.79 minutes of travel time per vehicle, compared with 18.22 in the stored dashboard baseline. They use different networks and OD profiles. The February cache replay matched the dashboard graph keys, and the July replay matched the simulation graph keys. [Geospatial audit](04-geospatial-and-data-quality.md)
2. **The solver works for well-formed, routable inputs but omits convergence and feasibility checks.** Synthetic networks confirmed BPR, link-flow balance and KPI units. Closures can terminate a batch, and ordinary comparisons can rely on mismatched run inputs. The 30-iteration assignment on historical OD and the current graph gave a 0.889% relative gap among served trips. This is a localized numerical result and provides no field validation. [Model validation](05-mathematical-model-validation.md) · [Performance](07-performance-assessment.md)
3. **Current deployment has avoidable operational risks.** Both rendered maps had CARTO API-key watermarks, runners trust native pickle, and an all-extra scan flagged 158 advisory records across 20 package versions. Run folders can be visible before complete, and corrupt data can fail pages before a friendly error appears. [UI audit](08-application-and-ui-ux-audit.md) · [Security audit](09-security-and-repository-hygiene.md)

## Next phase

Start with graph/OD integrity, run lineage and publication, explicit unserved-demand accounting, solver diagnostics, and regression fixtures. Restore the existing basemap and triage runtime dependencies before external serving. Introduce empirical calibration and holdout validation before using the model for policy or infrastructure decisions. Schedule interface redesign and additional workflows after the analytical contract is tested. [Prioritized roadmap](11-prioritized-improvement-roadmap.md) · [Detailed scorecard](10-technical-health-scorecard.md)

## Scope limits

Tests used an isolated copy with Python 3.12 and locked dependencies on macOS Intel. Scenario execution used fewer iterations and a capped bypass workload. Browser checks used one desktop engine and one mobile-sized layout. Current live OSM acquisition, other operating systems, production hosting and observed-data validation were outside runtime verification. Findings and recommendations are audit output. No existing application code, data, lockfiles or deployment were changed.
