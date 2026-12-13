# Performance comparison

The same locked CPython 3.12.16 environment and canonical artifacts served both source revisions. The table reports uninstrumented median seconds, wall minimum and maximum, and process CPU time. A positive reduction means lower elapsed time. Each row used the same number of repetitions before and after. Search counts include initial loading and the cost refreshes needed for the diagnostics.

| Workload | Runs per side | Median wall s | Wall range s, before / after | Median CPU s | Speed ratio | Wall reduction | Weighted searches | Iterations per solve |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Canonical solve | 5 | 24.804 → 17.677 | 16.027–39.583 / 17.488–18.206 | 19.329 → 16.965 | 1.40× | +28.7% | 7,500 → 7,500 | 29 |
| Fixed-cost solve | 5 | 3.250 → 0.598 | 3.216–4.365 / 0.590–0.777 | 3.150 → 0.584 | 5.43× | +81.6% | 1,750 → 250 | 6 |
| Mostly unique, 500 rows | 2 | 3.090 → 3.272 | 3.003–3.177 / 3.224–3.321 | 3.001 → 3.206 | 0.94× | -5.9% | 1,500 → 1,500 | 2 |
| Mostly unique, 1,000 rows | 2 | 5.863 → 6.406 | 5.778–5.948 / 6.284–6.527 | 5.739 → 6.139 | 0.92× | -9.3% | 3,000 → 3,000 | 2 |
| Mostly unique, 2,500 rows | 2 | 15.602 → 16.125 | 14.963–16.241 / 15.458–16.792 | 14.736 → 15.425 | 0.97× | -3.4% | 7,500 → 7,500 | 2 |
| Eight origins, 2,500 rows | 2 | 16.728 → 14.295 | 15.790–17.666 / 14.196–14.393 | 14.677 → 13.992 | 1.17× | +14.5% | 7,500 → 6,927 | 2 |
| 25 pairs, 2,500 rows | 2 | 15.657 → 0.728 | 14.945–16.368 / 0.691–0.765 | 13.260 → 0.713 | 21.50× | +95.3% | 7,500 → 75 | 2 |
| Selected baseline reference | 5 | 3.317 → 1.209 | 3.002–3.398 / 0.981–1.335 | 2.297 → 1.195 | 2.74× | +63.6% | — | — |
| Paired graph frames | 5 | 3.240 → 1.050 | 2.836–3.458 / 0.997–1.103 | 2.284 → 1.036 | 3.09× | +67.6% | — | — |
| Five-publication discovery | 5 | 11.778 → 13.834 | 11.254–12.130 / 11.276–35.570 | 9.035 → 9.082 | 0.85× | -17.5% | — | — |
| Related demand lookup | 5 | 1.260 → 3.583 | 1.105–1.774 / 1.162–8.357 | 1.059 → 1.937 | 0.35× | -184.3% | — | — |
| Warm baseline command | 2 | 22.051 → 20.710 | 20.325–23.778 / 19.861–21.560 | 18.989 → 19.415 | 1.06× | +6.1% | 7,500 → 7,500 | 29 |


The duplicate and fixed-cost effects are visible in search counts, wall time and CPU time. In the ordinary canonical solve the search count is constant and the two wall ranges overlap. The warm command's CPU time rose slightly in two samples. These samples do not establish an ordinary baseline speedup. The first workflow series also shows small slowdowns for all three mostly-unique matrix sizes. Both source versions serve the full 25,000 veh/h on all five scaling matrices. The isolated-destination experiment reports the same two unserved rows.

The follow-up ran both revisions twice on the same inputs in before, after, after, before order. It kept solver gaps and iterations identical. The catalog improved in this control series, in line with the validation-count reduction. The original catalog series was slower in wall time and similar in CPU. Catalog performance varied between series, with a consistent reduction in validation work.

| Follow-up | Median wall s | Wall range s, before / after | Median CPU s |
|---|---:|---:|---:|
| Five-publication catalog | 8.632 → 6.071 | 8.274–8.990 / 5.589–6.554 | 7.913 → 5.219 |
| Related demand lookup | 1.016 → 1.240 | 0.973–1.059 / 1.188–1.293 | 0.972 → 1.035 |
| Mostly unique, 1,000 rows | 6.819 → 7.950 | 6.688–6.949 / 6.977–8.924 | 5.904 → 6.362 |

The related lookup used the same number of graph validations on both revisions. At 1,000 mostly unique rows the CPU median rose 7.8% in the recheck, consistent with the direction of the first series. The code detects unique pairs once per solve and bypasses route caching for those inputs. The limited samples and unchanged search count establish a measured slowdown on this host, with its cause and size across other hosts unresolved. [Alternating control samples](evidence/alternating-controls.json)

The largest workflow process high-water RSS in the operation traces was approximately 282.5 MiB before and 270.1 MiB after. Canonical solve samples reached 272.1 and 254.9 MiB in those processes. Process RSS includes allocations from earlier operations in the same process and does not isolate any single change.

| Candidate and affected code | Decision |
|---|---|
| Full-source, target-bounded and hybrid routing in the standalone routing harness | Rejected. Eight-origin target-bounded routing reduced 2,500 searches to eight in one pass, but changed 1,709 exact distances. The directed small fixture changed the selected tied route. The production bidirectional traversal stays in use. |
| Same-pair reuse in `assignment/msa.py` | Accepted. The per-loading cache reuses an exact path and cost. All-unique matrices take the direct search path. The original flow additions and OD accounting stay in row order. |
| Fixed-cost reuse in `assignment/msa.py` | Accepted. Alpha zero makes the initial route costs invariant. The update loop still evaluates the configured gap and convergence and checks conservation. Other scans and arithmetic keep the existing numerical order. |
| Baseline and graph-frame reuse in `experiments/repository.py`, `reference.py` and `run_bottleneck_bypass.py` | Accepted. Reuses validated data within a call. A selected reference and a paired frame read each avoid one graph validation. In the five-publication fixture, graph validations went from eight to five. Catalog timing is discussed below. |
| Fewer graph copies and detour query reuse in the scenario preparation harness | Deferred. Copy removal offered about 22 ms before each solve and would require a new ownership boundary. Detour caching saved about 1.40 s across eight candidate preparations. The full bypass effort remained dominated by downstream solves. |
| Presentation payload and rerun changes | Deferred. Both engines emit the same measured figure size. The existing verified geometry, labels and renderers are retained. |
| Process-wide Arrow thread setting | Rejected. The current mixed shutdown evidence supports a per-command workaround for a stall. |

Recorded graph and OD fingerprints, solver parameters, iteration counts, convergence, KPI values, scaled workload summaries and figure size matched in the before-and-after workflow. The [scientific replay](08-scientific-non-regression.md) provides the exact typed-table comparison. [Starting samples](evidence/baseline-workflows.json) · [Candidate samples](evidence/candidate-workflows.json) · [Machine-readable comparison](evidence/workflow-comparison.json) · [Routing study](evidence/routing.json)
