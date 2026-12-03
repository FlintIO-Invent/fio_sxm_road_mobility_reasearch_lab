# Performance profile

Audit finding PERF-01. Compare Phase 2B and Phase 2C on macOS 12.7.6 Intel x86-64, Core i5-5257U at 2.70 GHz, four logical CPUs and 8 GiB RAM. Both use CPython 3.12.16 and locked NetworkX 3.6.1, OSMnx 2.0.7, PyArrow 22.0.0, pandas 2.3.3, Shapely 2.1.2, Streamlit 1.53.0 and Plotly 6.5.2. The fixture has 1,961 nodes and 4,419 directed edges. Graph ID `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc` and OD ID `e1581b0565ac74b89f88195142fb2a42174ba9469dd5b38b59932a9cb20220bb` are identical across phases.

The synthetic demand is 25,000 veh/h across 250 rows, 250 distinct pairs and 229 unique origins. The baseline uses BPR alpha 0.15 and beta 4.0 with a 30-iteration cap and 0.01 tolerance. It converges at iteration 29 with gap 0.00948416548, serving every row. Four profiled sensitivities use five fixed iterations each. Capacity, 20% reduction and bypass served each requested cohort completely. The ranked closure left 5,397.745478 veh/h unserved in this short profiling case. See the [end-to-end replay](11-end-to-end-validation.md) for the separate scientific scenario cohort.

### Methods and measurements

Use independent CLI processes for three uninstrumented representative baseline repetitions per phase. Each reads the pinned bundle and publishes once in an isolated output root. macOS `/usr/bin/time -lp` logs wall time, user CPU and process peak RSS. The first process can include cold imports and filesystem effects. No OS cache was cleared between repetitions.

The profiling script measures cached OSM pipeline and attribute normalization, graph serialization/validation/fingerprinting, OD generation/validation, case mutations and assignment, candidate search, artifact discovery and loads, and dataframe/figure preparation. It times most short operations three times in one process. A second graph build and full baseline use cProfile to quantify call counts and inclusive durations. Cumulative profiles contain nested times. Process peak RSS is a high-water mark, so it is not attributed to an individual call. A first-run AppTest and three repeated selection runs cover application script execution without browser or CARTO requests.

| Measurement | Phase 2B | Phase 2C |
|---|---:|---:|
| Baseline CLI wall time, 3 independent processes | 27.78, 20.42, 19.80 s | 24.07, 23.33, 22.79 s |
| Median user CPU time | 19.20 s | 22.18 s |
| Peak RSS range, baseline CLI | 200.2–201.0 MB | 205.4–206.3 MB |
| First in-process cached graph build / bundle write | 6.20 / 3.86 s | 6.68 / 4.19 s |
| Bundle load and validation, median of 3 | 0.97 s | 1.04 s |
| OD generation / validation, median of 3 | 37.8 / 1.2 ms | 36.6 / 1.3 ms |
| Graph copy, median of 3 | 23.6 ms | 24.2 ms |
| Capacity / closure mutation, medians of 3 | 24.8 / 24.0 ms | 35.1 / 26.5 ms |
| Five-iteration solves, one run each (capacity / closure / demand / bypass) | 2.96 / 2.12 / 3.08 / 3.23 s | 3.35 / 2.17 / 2.83 / 2.95 s |
| Bypass candidate search, median of 3 | 0.37 s | 0.37 s |
| Discovery for two baselines and three experiments, median of 3 | 8.02 s | 8.08 s |
| Related experiment lookup, median of 3 | 1.15 s | 0.93 s |
| Graph edge load / result table load, medians of 3 | 1.06 s / 3.4 ms | 1.04 s / 4.0 ms |
| Corridor frame join / map figure preparation, medians of 3 | 3.8 ms / 0.38 s | 3.3 ms / 0.38 s |
| Dashboard cold script / switch to 25k baseline | 6.77 / 5.15 s | 6.47 / 5.13 s |
| Dashboard warm rerun, median of 3 | 5.15 s | 5.17 s |
| Instrumented baseline wall / CPU | 48.93 / 45.41 s | 42.45 / 41.33 s |

The median uninstrumented baseline was 2.91 s higher (14.3%) in these samples. The observed ranges overlap and the batches ran sequentially on one host. The measurements do not establish the cause of the difference. Repeated AppTest reruns stayed near five seconds and retained the selection. Server health and script execution were verified, but these timings exclude browser rendering and basemap delivery.

In the instrumented Phase 2C baseline, 7,500 weighted path searches consumed 36.20 s inclusive and all-or-nothing loading took 37.56 s inclusive. Routing cost updates took 0.53 s and BPR link-time evaluation took 0.075 s for 128,151 calls. Demand reachability took 0.022 s, all 29 relative-gap evaluations took under 0.001 s, and flow-balance verification took 0.010 s. Snapshot capture took 1.54 s. Publication took 1.69 s, including 1.67 s in staged validation. The lifecycle journal and final rename took about 3.1 ms and 0.24 ms. In the instrumented graph write, canonicalization took 2.08 s, cross-format bundle validation 3.05 s, and the two canonical fingerprints about 0.11 s. The cached OSM build included 0.23 s of attribute normalization. These timings are inclusive and nested. The profiled workload process reached 418 MB after repeatedly building, loading and publishing the graph.

[CLI timings](evidence/baseline-cli-timings.json) · [Phase 2B profile](evidence/profile-before.json) · [Phase 2C profile](evidence/profile-after.json) · [Phase 2B dashboard](evidence/dashboard-before.json) · [Phase 2C dashboard](evidence/dashboard-after.json)

### Optimization priorities for a separate phase

1. **Origin-grouped shortest paths.** Test on the same graph, OD and tie rules first. Compare the routing order, projected parallel-edge keys, total and unserved demand, link flows, TSTT, gap and convergence iteration before measuring speed. This reference has 229 origins for 250 pairs, so benchmark wider origin reuse before estimating savings.
2. **Artifact validation reuse and presentation caching.** Measure validation reuse within one request or rerun using exact run/graph digests, then measure prepared geometry and figure caching across stable baseline selections. Preserve dependency on an owner-controlled root, invalidate when any relevant lineage changes and keep malformed or stale artifacts undiscoverable. Benchmark with two and many baselines.
3. **Duplicate OD aggregation.** The reference has zero duplicate OD pairs. Benchmark an explicit duplicate stress fixture, retaining per-row demand accounting and diagnostics. Decide from measured benefit on intended use cases.
4. **Reduce redundant graph copies.** Measure copies and mutated edge sets before changing ownership. Test closure, capacity, connector and demand cases for baseline mutation, retry and isolation across concurrent work. A copy is cheap compared with a solve on this graph.
5. **Bound candidate search.** Measure realistic multi-bottleneck cohorts. Preserve deterministic ordering and connector validity when evaluating path reuse or pruning. Individual candidate search is smaller than the repeated scenario assignments but can accumulate across candidate sets.

The Phase 1 timings used different graph and demand artifacts and overlapped other host activity. They identify the same routing hotspot. Numeric speedups versus Phase 1 cannot be inferred. This profile excludes real tiles, browser frame-rate, live OSM and larger networks. No solver or algorithm optimization was implemented. [Phase 1 performance report](../../audits/repository-health/07-performance-assessment.md)

### Reproduce

Provide an isolated data root with sealed 25,000 and 18,000 veh/h baselines and three matched publications as above. Select the 25,000 veh/h ID. Start with a fresh profiling output path and run from the source checkout after installing the locked full profile.

```bash
export PYTHONPATH="$PWD/src:$PWD/scripts"
uv run --no-sync python docs/implementation/phase-2c/evidence/profile_workload.py "$FIXTURE_ROOT" "$FRESH_PROFILE_ROOT"
uv run --no-sync python docs/implementation/phase-2c/evidence/profile_dashboard.py "$FIXTURE_ROOT" "$BASELINE_25K_ID"
```
