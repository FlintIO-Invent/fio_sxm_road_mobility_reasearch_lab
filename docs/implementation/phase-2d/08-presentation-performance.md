# Presentation performance

Audit ARCH-02 and PERF-01. The Phase 2C AppTest reference measured an ordinary warm rerun near 5.17 s. Phase 2D repeated discovery and presentation operations on the same two validated baselines. The spatial run uses 4,419 edges, a stored 50-segment ranked sample and 15 highlights. The source revisions share the locked Intel macOS Python and dashboard libraries. Wall time below is the median of three samples unless specified. Raw evidence also contains CPU measurements.

| Operation | Phase 2C code | Phase 2D code |
|---|---:|---:|
| Discover and fully validate two baselines | 3.18 s | 4.43 s |
| Find matched demand publication | 1.76 s | 1.56 s |
| Verify and read selected road edges | 1.65 s | 1.85 s |
| Verify and read ranked table | 4.2 ms | 4.0 ms |
| Geometry preparation and figure construction together | 0.77 s | Measured separately |
| Geometry preparation, first run | — | 0.78 s |
| Geometry preparation, warm | — | 0.13 s |
| SVG / MapLibre construction from prepared geometry | — | 0.30 / 0.30 s |
| Corridor grouping | — | 14 ms |
| Figure JSON serialization | 90 ms | 86 ms |
| Resulting map figure JSON | 675 kB | 1,202 kB |
| Cold AppTest script and first selection, one run | 11.27 s | 9.76 s |
| Switch to 25,000 veh/h, one run | 8.61 s | 7.93 s |
| Same selection, warm AppTest | 7.84 s | 5.44 s |

The same-host samples overlapped local verification activity. Artifact timings vary and the current batches do not attribute latency changes to a specific code revision. Discovery and graph verification remain the larger measured costs. The SVG payload grew because hover data is aligned to every drawn vertex. The raw figures are serialized before browser rendering or transport compression.

The only cache is an in-process 8,192-entry LRU for exact WKT strings and immutable coordinates. There were 4,419 misses followed by 13,257 hits in this run. The artifact reader still revalidates research and reads checksummed bytes before the view passes geometry to the cache. A changed WKT string misses, and a corrupt artifact cannot reach the cache. A focused application test corrupts a graph after successful rendering and verifies that the next rerun withholds the chart. No manifests, selected references, dataframes, figures or external tiles are cached.

Future work can measure browser payload and repeated validation on larger trusted result catalogs before considering structural changes. This phase preserves full validation and implements no simulation optimization. [Phase 2C performance profile](../phase-2c/09-performance-profile.md) · [Before microbenchmark](evidence/performance-before.json) · [After microbenchmark](evidence/performance-after.json) · [Before application profile](evidence/app-before.json) · [After application profile](evidence/app-after.json) · [Measurement harness](evidence/profile_presentation.py)
