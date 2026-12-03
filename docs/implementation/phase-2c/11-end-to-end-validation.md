# End-to-end verification

The representative replay used an Intel macOS CPython 3.12.16 environment synchronized from the lock with dev, dashboard, API and geo extras. The commands build graphs and publish into a fresh temporary data root. The pinned cache is verified by content and OSM acquisition is disabled by the reference builder.

```bash
uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api --extra geo
uv pip check --python .venv/bin/python
export SXM_PROJECT_ROOT="$PWD"
export SXM_DATA_DIR="$(mktemp -d)"
uv run --no-sync python scripts/build_graph.py
uv run --no-sync python scripts/run_baseline.py
SXM_OD_TOTAL_DEMAND_VPH=18000 SXM_OD_SEED=79 uv run --no-sync python scripts/run_baseline.py
SXM_BASELINE_RUN="$(uv run --no-sync python -c 'import os; from sxm_mobility.experiments.repository import ArtifactRepository; repo = ArtifactRepository(os.environ["SXM_DATA_DIR"]); print(next(r.run_id for r in repo.published("baseline") if r.manifest.total_demand_vph == 25000))')"
export SXM_BASELINE_RUN
SXM_SCENARIOS_JSON="$(cat docs/implementation/phase-2a/evidence/scenarios.json)" uv run --no-sync python scripts/run_scenarios.py
SXM_DEMAND_REDUCTIONS='[0.1, 0.2, 0.4]' uv run --no-sync python scripts/run_demand_reduction.py
SXM_MAX_TO_TEST=1 uv run --no-sync python scripts/run_bottleneck_bypass.py
uv run --no-sync python docs/implementation/phase-2b/evidence/verify_publication.py "$SXM_DATA_DIR"
uv run --no-sync python docs/implementation/phase-2c/evidence/verify_scientific_reference.py "$SXM_DATA_DIR" docs/implementation/phase-2a/evidence/readback.json
```

| Verified reference | Value |
|---|---|
| Canonical graph | 1,961 nodes, 4,419 directed edges |
| Graph fingerprint | `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc` |
| 25,000 veh/h OD fingerprint | `e1581b0565ac74b89f88195142fb2a42174ba9469dd5b38b59932a9cb20220bb` |
| Demand and balance | 250 of 250 rows served, 25,000 veh/h served, 0 unserved, max node residual 2.54×10⁻¹² veh/h |
| Solver | Converged in 29 of 30 iterations, relative gap 0.00948416548 |
| Travel time and delay | 8,445.430071 and 3,977.222849 veh-h per model hour, with 20.269032 and 9.545335 minute averages per served vehicle |
| Secondary baseline | 18,000 veh/h, seed 79, same graph with independent OD and zero related runs |

The Phase 2B read-back revalidates file inventory and hashes, five sealed publications, both baseline cohorts, parent digests and no cross-baseline matches. It attempts an incomplete publication and an intentionally interrupted child process. Both remain private and are visible in diagnostics. The 22 tracked historical research folders remain classified as legacy. [Publication read-back](evidence/publication.json)

The Phase 2A check found exact baseline demand, solver diagnostics and KPIs. It also compares the capacity, closure, generic connector, 20% demand reduction and bounded bypass cases by outcome, demand balance and numerical values. The invalid capacity case preserves its failure. The 10% and 40% demand cases are validated against the matched graph and OD contract. [Scientific comparison](evidence/scientific-reference.json) · [CLI trace](evidence/end-to-end.txt)

| Cross-checked comparison | Outcome | Unserved veh/h |
|---|---|---:|
| Ranked capacity increase | Comparable | 0 |
| Closure at the specified incoming edge | Non-comparable because trips lost access | 196.484 |
| Directed connector | Comparable | 0 |
| 20% demand reduction | Comparable with changed demand | 0 |
| One bypass candidate | Comparable | 0 |

The direct Phase 2B read-back confirmed exact graph and OD identities and exact analytical metadata for both workloads. Their KPI, bottleneck and per-edge assignment tables matched cell for cell. Generic cases, scenario details, all three demand reductions, the bypass case and its geometry also matched exactly. The new publications have their own run and parent IDs. Both sets of parent IDs matched their respective sealed baselines before comparing analytical fields. This check used the existing five publications from each phase with no model rerun. [Phase 2B table comparison](evidence/phase2b-comparison.json)

```bash
uv run --no-sync python docs/implementation/phase-2c/evidence/compare_phase2b.py "$PHASE_2B_DATA_ROOT" "$SXM_DATA_DIR"
```

Local API and Streamlit health, application execution, artifact selection, and the CI-equivalent suite are recorded separately. CARTO delivery, real-world traffic calibration and public deployment were outside this verification. [Local CI trace](evidence/ci-equivalent.txt)
