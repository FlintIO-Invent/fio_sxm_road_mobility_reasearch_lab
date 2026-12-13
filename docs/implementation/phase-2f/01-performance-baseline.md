# Performance baseline

The Phase 1 audit located the routing hotspot on mixed historical inputs. Phase 2C isolated the canonical graph and recorded 7,500 weighted searches for the representative baseline. Phase 2D located presentation latency primarily in discovery and graph verification. These earlier figures inform the candidate selection. The current comparison starts from the Phase 2E.1 tree and its exact verified lock. [Phase 1 audit](../../audits/repository-health/07-performance-assessment.md) · [Phase 2C profile](../phase-2c/09-performance-profile.md) · [Phase 2D profile](../phase-2d/08-presentation-performance.md)

The measurement host was an Intel Core i5-5257U at 2.70 GHz with four logical CPUs and 8 GiB RAM, macOS 12.7.6 and CPython 3.12.16. The retained fixture has 1,961 nodes, 4,419 directed edges, 250 OD rows, 250 distinct pairs and 229 origins. It serves the full 25,000 veh/h. The locked BPR defaults are alpha 0.15 and beta 4.0. A maximum of 30 iterations and tolerance 0.01 permit convergence at iteration 29 with gap 0.00948416548.

| Operation | Starting wall time |
|---|---:|
| Canonical bundle load and validation, median of five | 1.085 s |
| OD generation / validation, medians of five | 41 ms / 1 ms |
| Graph copy / capacity mutation / closure mutation, medians of five | 28 / 34 / 27 ms |
| Five-iteration capacity / closure / demand / bypass solve, one per case | 4.67 / 4.05 / 4.42 / 5.42 s |
| Bypass candidate search, median of five | 0.437 s |
| Five-publication validated discovery / matched demand lookup, medians of five | 30.055 / 6.727 s |
| Graph edge frame / ranked results read, medians of five | 1.629 s / 3 ms |
| Corridor join / complete figure preparation, medians of five | 12 ms / 1.204 s |

In the separate cProfile run, all-or-nothing routing consumed 58.09 s inclusive, including 55.67 s in 7,500 weighted searches. Thirty projected cost refreshes took 0.94 s, 128,151 BPR evaluations took 0.107 s, and demand accounting took 0.065 s. The 29 relative-gap evaluations took 0.001 s and final conservation 0.010 s. Graph capture took 4.59 s. Publication took 2.81 s, including 2.77 s of stage validation and 0.26 ms for the final rename. Instrumented baseline wall and process CPU time were 69.31 s and 51.75 s. The process peak RSS was 385,904,640 bytes after preceding operations. Inclusive entries can overlap.

The separate uninstrumented workflow measured a median canonical solve of 24.80 s wall and 19.33 s CPU across five samples. The wall range was 16.03–39.58 s. Five-publication discovery in that series took a median 11.78 s wall and 9.03 s CPU, so the comparison uses that series for its before-and-after results. [Profile samples](evidence/baseline-profile.json) · [Uninstrumented samples](evidence/baseline-workflows.json) · [Performance comparison](09-performance-comparison.md)
