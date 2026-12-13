# Development status

## Active phase

Phase 2F · Evidence-Based Simulation and Research Workflow Optimization. Implementation and verification are complete for owner review. The starting source was `ce42635`.

## Completed and verified

- Retained exact repeated-pair lookup reuse, fixed-cost loading reuse when BPR alpha is zero, and operation-scoped reuse of validated artifact inputs. Duplicate-heavy assignment improved from 15.66 s to 0.73 s, selected baseline loading from 3.32 s to 1.21 s and paired graph reads from 3.24 s to 1.05 s. The alternating recheck supported lower catalog validation cost and identified a mostly-unique scaling slowdown on this host. [Performance evidence](../implementation/phase-2f/09-performance-comparison.md)
- The offline graph replay reproduced 1,961 nodes and 4,419 directed edges. Both baselines and all eight matched case rows agreed with Phase 2E.1. Every replay command exited successfully. Atomic publication read-back, private failed and interrupted stages, and legacy classifications passed. [Scientific evidence](../implementation/phase-2f/evidence/scientific.json) · [CLI replay](../implementation/phase-2f/evidence/cli-replay.json) · [Publication evidence](../implementation/phase-2f/evidence/publication.json)
- The starting suite passed 111 tests. The candidate passed 63 focused tests, 116 full tests with 81.74% original-target statement coverage, and 115 fast CI tests. Ruff, expanded mypy, the offline lock check, both installed dependency profiles, and CLI, publication, FastAPI and Streamlit smoke checks passed. Desktop Chromium verified all five pages, baseline selection, local SVG and tile-free MapLibre. [Engineering evidence](../implementation/phase-2f/10-regression-testing-results.md)
- The lock SHA-256 remains `a0282fb43e4bc7052751a6861cd6dbba3c2fcc16c62a6b9206ae03091a127dc3`. Prior tracked evidence and dependencies are preserved. The final diff is available in the working tree.

## Changed files

- Runtime code under `src/sxm_mobility` includes `assignment/msa.py`, `experiments/reference.py`, `experiments/repository.py` and `experiments/run_bottleneck_bypass.py`.
- Regression changes are in `tests/test_assignment_contract.py`, `tests/test_artifact_repository.py` and `tests/test_matched_experiments.py`.
- User documentation includes `README.md` and `doc/how-it-works.md`. The [report index and implementation summary](../implementation/phase-2f/11-implementation-summary.md) and the [reusable evidence directory](../implementation/phase-2f/evidence/) contain the verification handoff.

## Rejected or deferred candidates

Grouped full-source, target-bounded and hybrid routing altered exact distances or tied paths. Combining OD rates would alter accumulation order. Scenario copies retain mutation isolation. Static bypass detour memoization and lossless figure compression remain measured prototypes. The global Arrow I/O setting was declined.

## Remaining work and outstanding limitations

The full default demand workload published eight cases and exited with a process-local Arrow I/O setting. The original shutdown stall did not recur in the new small probes. Its host dependence and trigger remain unresolved. The default bypass exceeded its 65 s budget and left an unpublished stage. The bounded bypass completed. [Shutdown and workload evidence](../implementation/phase-2f/07-pyarrow-shutdown-investigation.md)

No outstanding implementation or verification task blocks Phase 2F owner review. The ordinary baseline timing is variable, and mostly-unique scaling and full bypass capacity remain open performance concerns.

## Exact next action

Review the Phase 2F working-tree diff alongside the [consolidated report](../implementation/phase-2f/11-implementation-summary.md). Keep Gate 2 pending separate owner authorization.
