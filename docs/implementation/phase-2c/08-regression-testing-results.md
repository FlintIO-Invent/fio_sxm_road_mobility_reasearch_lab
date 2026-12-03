# Regression testing results

Audit finding TEST-01. All 72 Phase 2B tests were retained. Phase 2C adds settings and CLI validation, artifact trust-boundary checks, and effective settings provenance checks.

| Added coverage | Evidence |
|---|---|
| Process environment, precedence, dotenv behaviour and numeric/identifier/JSON validation | `tests/test_settings.py` checks actual Settings instances and an invalid baseline CLI startup in a fresh directory |
| SHA-bound parsing and regular files | `tests/test_artifact_repository.py` verifies that the bytes passed to a result parser remain the verified snapshot after the file changes, and that the reader rejects FIFO input |
| Graph bundle path and identity | `tests/test_graph_bundle.py` covers symlinks, XML declarations, UTF-8 enforcement, and replacement of a canonical graph manifest with another valid manifest for the same graph |
| Scenario defaults and provenance | `tests/test_matched_experiments.py` verifies that a changed rank limit, finite capacity fraction and closure flag affect outputs and are sealed in the manifest |
| CLI and local applications | `scripts/ci_smoke.py` exercises public entry points, an actual baseline and bounded matched publication, HTTP health and dashboard reference selection |

The original covered package targets are `sxm_mobility` and `scripts/apps`. They include the new local file boundary and exclude the smoke harness and historical evidence scripts. The fast suite deselects only the full pinned OSM replay. Controlled fixtures still validate analytical assignment, cross-format graph schemas, atomic publish and recovery, parent and input lineage, preservation of historical results, and selected-baseline navigation in the dashboard.

| Run | Test results | Original statement coverage |
|---|---:|---:|
| Fresh Phase 2B baseline | 72 passed | 2,071/2,582 (80.21%) |
| Phase 2C full | 94 passed | 2,159/2,666 (80.98%) |
| Phase 2C CI-equivalent fast | 93 passed, 1 deselected | 2,124/2,666 (79.67%) |

The full run covers 35 additional statements through pinned replay and its graph-processing paths. Eight warnings are carried forward from Plotly Mapbox deprecations. The full suite took 122.72 s and the fast suite took 175.98 s during overlapping local verification. These suite timings describe the recorded runs and do not establish a comparative speed difference. Coverage priorities include bypass candidate geometry variations, optional integrations, and presentation paths that require browser exercises. [Before test results](evidence/before-tests.txt) · [Full test results](evidence/after-tests.txt) · [Local CI trace](evidence/ci-equivalent.txt)
