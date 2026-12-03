# Performance assessment

The performance envelope is that of a small local research network. Repeated shortest paths dominate model CPU time. Each default 30-iteration solve can request up to 7,500 weighted paths for 250 OD rows, with additional edge-wide scans inside each iteration. The bypass runner does this repeatedly after running candidate-search shortest paths. The tests below are single, instrumented observations. Host background activity, multiple concurrent audit processes and cold imports affected wall time.

## Environment and workload

- Intel Core i5-5257U 2.70 GHz, four logical CPUs, 8 GiB RAM, macOS 12.7.6, CPython 3.12.16, NetworkX 3.6.1, pandas 2.3.3, PyArrow 22.0.0, Plotly 6.5.2, Streamlit 1.53.0. Browser was local Chrome 150.0.7871.125 using headless software WebGL.
- Assignment workload was the checked-in `MultiDiGraph` with 1,961 nodes and 4,419 directed edges. Default baseline generated 250 OD rows totaling 25,000 veh/h. The iteration comparison, demand sweep, and bypass smoke test used 250 saved rows, with 248 present pairs and 24,891.499 veh/h served. Display data had 1,965 nodes and 4,423 directed edges.
- CLI timings use macOS `/usr/bin/time -l` with process peak RSS converted from bytes to MiB. Per-operation timings use Python `perf_counter()`. Browser ready times measure navigation through visible headline and chart element where applicable, before tile completion.

## CLI measurements

| Command and workload | Wall | User CPU | Peak RSS |
| --- | ---: | ---: | ---: |
| Default baseline, 250 fresh rows × 30 iterations, cold process | 337.74 s | 50.14 s | 115.6 MiB |
| Matched reference baseline, 250 fresh rows × 5 iterations | 47.48 s | 10.14 s | 109.9 MiB |
| Generic scenarios, 7 cases × 5 iterations, 250 fresh OD rows | 105.78 s | 53.83 s | 128.8 MiB |
| Demand reduction, one reference plus 8 cases × 5 iterations, 250 saved OD rows | 154.12 s | 64.91 s | 137.8 MiB |
| Bypass smoke check, one reference plus 3 candidate solves × 5 iterations, 250 saved OD rows | 109.64 s | 35.24 s | 132.3 MiB |

The cold default baseline spent substantial wall time before its first log entry. The extraction and timing runs overlapped dependency and browser checks. The shorter bypass run quantifies the capped workload; the full 50-bottleneck default can require up to 382,500 OD path requests at 30 iterations, before candidate search. This is a work bound, with no measured full-sweep time.

## Iteration sensitivity on the current pickle and historical OD

Relative gap uses `(Σ v×t − Σ q×shortest_time) / Σ v×t`, evaluated with the final link costs and routed OD. Unserved rows are excluded and reported separately. The probe routes 24,891.499 veh/h and finds a maximum node-balance error of 3.24e-12 veh/h across these runs.

| Iterations | Assignment wall | Relative gap | TSTT veh-h/h | Delay veh-h/h | Max v/c |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5.129 s | 76.037% | 31,209.190 | 27,333.353 | 5.959 |
| 5 | 24.245 s | 12.910% | 8,890.311 | 4,608.401 | 4.412 |
| 30 | 76.920 s | 0.889% | 8,257.975 | 4,141.752 | 4.406 |
| 100 | 134.058 s | 0.245% | 8,218.953 | 4,139.413 | 4.405 |

Thirty iterations gave a near but materially looser solution on this fixture. The 100-iteration TSTT is about 0.47% lower than the 30-iteration TSTT, and delay is about 0.057% lower. These are numerical sensitivity results for one combination of graph and OD. Flow balance holds for the served trips, while accounting for total requested demand remains incomplete. [Timing and solver probe](evidence/bench-retry.txt)

## IO, rendering and scaling

- February and July cached rebuilds each took about 232 s on the cold shared host, including three-plus minutes of startup and font-cache work. They started from 12,052/12,208 OSM nodes and 2,144/2,106 ways. The warmed February replay finished in 16.83 s with 272.4 MiB peak RSS. The first “Downloading + building” log to final saved Parquet covers roughly 17 s in the concurrent replays, including cached extraction, graph simplification, attributes and IO. [Cold build](evidence/build-root-cache.txt) · [Warm build](evidence/build-warm-cache.txt)
- Read times were 0.36 s for the 1.42 MB pickle, 2.26 s for 3.21 MB GraphML and 0.24 s for 0.45 MB edge Parquet. On scratch output, writes took 0.10 s for pickle, 1.01 s for GraphML and 0.06 s for edge Parquet. Network figure construction took 0.55 s and JSON serialization 0.12 s. The figure was 626,024 bytes, with 31,644 base coordinate slots including line separators. Peak RSS of the complete benchmark process was 157.9 MiB. [Benchmark evidence](evidence/bench-retry.txt)
- Chrome observed 146.38 s for the initial executive session under cold concurrent activity. Subsequent routes reached content in 2.14–7.45 s. These are one-off local measurements. Maps use all available edges, parse WKT again during figure generation, and depend on browser tile and GPU performance. Cached Parquet reads reduce disk IO. Cache hits/misses were inferred from source and were not separately instrumented. [Browser timings](evidence/browser.txt) · [Map construction](../../../scripts/apps/components.py#L15)
- The repeated search, copying and classification operations scale as scenario counts increase. Exact duplicate OD aggregation or origin-grouped shortest paths may reduce work. Benchmark changes against route ties, flow accounting and model gap. By default the bypass candidate search can examine up to 800 eligible pairs per bottleneck and does more neighborhood pair filtering. No multiprocessing or background worker is wired into the CLI. [Assignment loop](../../../src/sxm_mobility/assignment/msa.py#L139) · [Candidate enumeration](../../../src/sxm_mobility/scenarios/catalog.py#L246)
- Periodically remeasure WKT parsing, output size, route searches, candidate searches, browser frame rate and peak memory using consistent warm/cold conditions. Live OSM acquisition latency and larger networks were outside the measurement. See [PERF-01](10-technical-health-scorecard.md).
