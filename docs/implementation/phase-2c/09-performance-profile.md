# Performance profile

Audit finding PERF-01. Compare Phase 2B and Phase 2C on macOS 12.7.6 Intel x86-64, Core i5-5257U at 2.70 GHz, four logical CPUs and 8 GiB RAM. Both use CPython 3.12.16 and locked NetworkX 3.6.1, OSMnx 2.0.7, PyArrow 22.0.0, pandas 2.3.3, Shapely 2.1.2, Streamlit 1.53.0 and Plotly 6.5.2. The fixture has 1,961 nodes and 4,419 directed edges. Graph ID `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc` and OD ID `e1581b0565ac74b89f88195142fb2a42174ba9469dd5b38b59932a9cb20220bb` are identical across phases.

The synthetic demand is 25,000 veh/h across 250 rows, 250 distinct pairs and 229 unique origins. The baseline uses BPR alpha 0.15 and beta 4.0 with a 30-iteration cap and 0.01 tolerance. It converges at iteration 29 with gap 0.00948416548, serving every row. Four profiled sensitivities use five fixed iterations each. Capacity, 20% reduction and bypass served each requested cohort completely. The ranked closure left 5,397.745478 veh/h unserved in this short profiling case. See the [end-to-end replay](11-end-to-end-validation.md) for the separate scientific scenario cohort.

### Methods and measurements

Use independent CLI processes for three uninstrumented representative baseline repetitions per phase. Each reads the pinned bundle and publishes once in an isolated output root. macOS `/usr/bin/time -lp` logs wall time, user CPU and process peak RSS. The first process can include cold imports and filesystem effects. No OS cache was cleared between repetitions.

The profiling script measures cached OSM pipeline and attribute normalization, graph serialization/validation/fingerprinting, OD generation/validation, case mutations and assignment, candidate search, artifact discovery and loads, and dataframe/figure preparation. It times most short operations three times in one process. A second graph build and full baseline use cProfile to quantify call counts and inclusive durations. Cumulative profiles contain nested times. Process peak RSS is a high-water mark, so it is not attributed to an individual call. A first-run AppTest and three repeated selection runs cover application script execution without browser or CARTO requests.

<!-- measurements -->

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
