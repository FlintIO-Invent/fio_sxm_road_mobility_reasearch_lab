# Regression testing results

TEST-01 identified five test modules, nine tests, and 21% statement coverage on the Phase 1 targets. Phase 2A adds three targeted modules and exercises the graph builder, OD/solver contracts, and persisted comparison paths.

## Before and after

| Check | Before on archived `5209fd1` | After Phase 2A |
| --- | --- | --- |
| Pytest | 9 passed in 3.66 s | 52 passed in 26.03 s, including the pinned OSM replay with geo dependencies |
| Coverage on `sxm_mobility` and `scripts/apps` | 184/872 statements, 21% | 1,201/1,783 statements, 67% |
| Ruff | 49 diagnostics | 15 diagnostics. Remaining issues are in inherited wrappers, dashboard code, helpers, tests and the legacy connector search. |
| Black check | 20 files would reformat, 27 unchanged | 14 files would reformat, 39 unchanged. Changes were limited to the working scope. |
| Whole-repo mypy | 33 errors in 23 files using the geo-enabled environment | 45 errors in 26 files before deeper checking, including repeated missing-stub diagnostics on newly covered module imports and the existing duplicate dashboard module name. |

A focused mypy check of the 22 analytical modules passed with `--ignore-missing-imports --follow-imports=silent`. The earlier Phase 1 mypy run used a profile without geo and reported 35 diagnostics. The comparison above uses the same locked geo-enabled interpreter before and after. Timings reflect this macOS Intel host, including concurrent cached build and scenario checks. [Before pytest](evidence/before-pytest.txt) · [After pytest](evidence/after-pytest.txt) · [Ruff before](evidence/before-ruff.txt) · [Ruff after](evidence/after-ruff.txt)

## New and changed analytical modules

| Module | Statement coverage | Module | Statement coverage |
| --- | ---: | --- | ---: |
| `network.bundle` | 91% | `network.build_graph` | 90% |
| `network.attributes` | 67% | `demand.contract` | 94% |
| `demand.od_generation` | 74% | `assignment.bpr` | 88% |
| `assignment.msa` | 97% | `assignment.metrics` | 97% |
| `experiments.reference` | 92% | `experiments.run_baseline` | 94% |
| `experiments.run_manager` | 99% | `experiments.run_scenarios` | 77% |
| `experiments.run_demand_reduction` | 95% | `experiments.run_bottleneck_bypass` | 87% |
| `scenarios.runner` | 94% | `scenarios.catalog` | 32% |

Coverage of the scenario catalog includes unchanged geospatial selection and alternate connector heuristics. The focused additions cover graph mutations, scenario dispatch and outcomes. The repository suite leaves some input classifications and uncommon economic/geospatial edge cases for future tests. The cached OSM integration test skips when the optional geo packages are absent.

## Assertions

- Graph replay and serialization preserve directed identities, CRS and typed modeled attributes. The tests check an incompatible file with and without a modified checksum, invalid link values, deterministic mixed tags, and exact mph conversion. [Graph regressions](../../../tests/test_graph_bundle.py)
- The Phase 1 serial fixture still produces 69-second link times under 100 veh/h and 100 veh/h capacity, 3.833333 veh-h/h TSTT and 0.5 veh-h/h delay. At 30 fixed iterations the parallel fixture still produces a 0.618856% gap. Additional tests cover equilibrium stopping, iteration-limit and fixed statuses, deterministic ties, demand accounting and validation, zero-demand and unroutable cases, closures, and flow conservation. [Assignment regressions](../../../tests/test_assignment_contract.py)
- Experiment fixtures cover matched capacity and connector changes, rejected graph and solver combinations, invalid case isolation, empty configuration, bypass KPI/geometry linkage, exact demand factors and suppression of unqualified deltas. [Experiment regressions](../../../tests/test_matched_experiments.py)

The commands were `python -m pytest --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing -o addopts=`, `ruff check --statistics src scripts tests`, `black --check src scripts tests`, and `mypy src scripts tests`, run with the existing isolated locked Python environment. Cache and coverage files used temporary directories. [Black before](evidence/before-black.txt) · [Black after](evidence/after-black.txt) · [Mypy before](evidence/before-mypy.txt) · [Mypy after](evidence/after-mypy.txt) · [Focused mypy](evidence/after-mypy-analytical.txt)
