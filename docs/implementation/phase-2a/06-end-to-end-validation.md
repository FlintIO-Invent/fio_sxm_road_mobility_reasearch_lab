# End-to-end validation

Two fresh data roots used the pinned July cache and the same locked CPython 3.12.16, OSMnx 2.0.7 and NetworkX 3.6.1 environment on Intel macOS 12.7.6. The two processes used `PYTHONHASHSEED=17` and `PYTHONHASHSEED=71`. Live OSM requests were blocked. The builds and runs wrote to isolated directories. A third build and baseline with hash seed 101 also matched in a final cross-check. [Third-build cross-check](evidence/repeat-crosscheck.json)

## Reference and repeatability

Both builds produced 1,961 nodes, 4,419 directed edges and a single strong component. Node and directed edge identities, CRS and model fields matched across GraphML, the compute pickle and both Parquet tables. All four file SHA-256 digests were identical between the two builds. The baseline OD fingerprints, requested and served rates, solver diagnostics and KPI values were identical under those locked versions. [Readback evidence](evidence/readback.json)

| Item | Result |
| --- | --- |
| Graph SHA-256 identity | `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc` |
| OD SHA-256 identity | `e1581b0565ac74b89f88195142fb2a42174ba9469dd5b38b59932a9cb20220bb` |
| Synthetic demand | Seed 42, 250 requested and served rows, 25,000 requested and served veh/h, zero unserved |
| Assignment | Converged in 29 of 30 allowed iterations. Gap 0.94841655% against tolerance 1%. |
| Largest node flow residual | 2.54e-12 veh/h against tolerance 2.5e-6 veh/h |
| TSTT and congestion delay | 8,445.4301 and 3,977.2228 veh-h per modeled hour |
| Average travel time and delay | 20.2690 and 9.5453 min per served vehicle |

The independent readback recomputed node balances and both aggregate KPI formulas from persisted run outputs in the temporary roots. It checked link delay and v/c, demand fingerprints and reconciliation, and reconstructed the relative gap from the two persisted cost totals. Formula checks used a relative tolerance of `1e-12`. Identical output was observed with two seeds on this host. Exact file-byte reproduction across different software versions and platforms was outside verification.

## Bounded comparisons

| Case | Requested / served / unserved veh/h | Status | Final gap | TSTT and delay deltas in veh-h/h |
| --- | --- | --- | --- | --- |
| Capacity increase of 25% on first-ranked link | 25,000 / 25,000 / 0 | Comparable | 0.98327% | −299.40 / −299.40 |
| Closure of a destination's only incoming link | 25,000 / 24,803.5164 / 196.4836 | Non-comparable, one unreachable OD row | 0.95302% for served OD | Suppressed |
| Explicit synthetic directed connector | 25,000 / 25,000 / 0 | Comparable | 0.98147% | +7.24 / +6.44 |
| Demand reduction of 20% | 20,000 / 20,000 / 0 | Comparable with demand-change warning | 0.95331% | −3,440.83 / −2,472.51 |
| Demand reduction of 27% from custom factor 0.73 | 18,250 / 18,250 / 0 | Comparable with demand-change warning | 0.92763% | −4,243.20 / −2,944.97 |
| Demand reduction of 100% | 0 / 0 / 0 | Non-comparable, no served demand | 0 by convention | Suppressed, with null averages |
| One near-edge bypass from the ranked list | 25,000 / 25,000 / 0 | Comparable, with paired geometry | 0.99542% | −67.65 / −66.28 |
| Negative capacity-increase fraction | Invalid case | Failed with a reason. The next three network cases completed. | — | — |
| Empty scenario list | Zero cases | `empty_configuration` with readable empty table | — | — |

Demand-change totals are conditional on serving a different requested trip population. The candidate changes are synthetic examples of the new comparison contract. The full default eight-case demand sweep and full 50-link bypass search were outside this end-to-end workload.

## Reproduction

Connect the locked environment to the checkout, then run the following from the repository root. On the audit host, `phase_python` referred to `/tmp/mobility-audit.gLlyv4/.venv/bin/python` and the native PROJ and Matplotlib caches were configured in the temporary audit directory. The shell variables `first` and `second` below must point to fresh directories.

```bash
export PYTHONPATH=src:.
export PYTHONDONTWRITEBYTECODE=1
phase_python=python
first=$(mktemp -d "${TMPDIR:-/tmp}/mobility-2a.XXXXXX")
second=$(mktemp -d "${TMPDIR:-/tmp}/mobility-2a.XXXXXX")
PYTHONHASHSEED=17 SXM_DATA_DIR="$first" "$phase_python" scripts/build_graph.py
PYTHONHASHSEED=71 SXM_DATA_DIR="$second" "$phase_python" scripts/build_graph.py
PYTHONHASHSEED=17 SXM_DATA_DIR="$first" "$phase_python" scripts/run_baseline.py
PYTHONHASHSEED=71 SXM_DATA_DIR="$second" "$phase_python" scripts/run_baseline.py

specs=docs/implementation/phase-2a/evidence/scenarios.json
SXM_DATA_DIR="$first" SXM_SCENARIOS_JSON="$(cat "$specs")" "$phase_python" scripts/run_scenarios.py
SXM_DATA_DIR="$first" SXM_SCENARIOS_JSON='[]' "$phase_python" scripts/run_scenarios.py
SXM_DATA_DIR="$first" SXM_DEMAND_REDUCTIONS='[0.2,1.0]' SXM_OD_FACTOR=0.73 "$phase_python" scripts/run_demand_reduction.py
SXM_DATA_DIR="$first" SXM_MAX_TO_TEST=1 "$phase_python" scripts/run_bottleneck_bypass.py
"$phase_python" docs/implementation/phase-2a/evidence/verify_reference.py "$first" "$second"
```

The case selector derives the observed fixture IDs using the matching baseline files. The readback also verifies rejection of a different graph ID and a different solver iteration cap. OD identity and checksum mismatches have additional fixtures in the repository tests. [Case selector](evidence/select_specs.py) · [Case definitions](evidence/scenarios.json) · [Readback code](evidence/verify_reference.py)
