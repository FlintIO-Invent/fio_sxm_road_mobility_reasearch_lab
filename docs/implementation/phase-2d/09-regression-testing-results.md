# Regression testing and engineering checks

All 94 Phase 2C tests were retained. Phase 2D added 17 tests covering geometry preparation, exact directed keys, hover and coordinate alignment, extent, malformed and missing geometry, empty collections, rendering and attribution, selected graph changes, exact-content cache behavior, signed and unavailable metrics, ranked-sample denominators, nonconvergence, and an empty case batch. Existing app tests continue to exercise cross-page baseline selection, unmatched and corrupt comparisons, and legacy classification.

| Check | Phase 2C baseline rerun | Phase 2D |
|---|---:|---:|
| Full suite | 94 passed | 111 passed |
| Statement coverage on `sxm_mobility` and `scripts/apps` | 2,159 / 2,666 (80.98%) | 2,283 / 2,799 (81.56%) |
| Fast CI profile | 93 passed, 1 extended replay deselected in Phase 2C | 110 passed, 1 extended replay deselected |
| Ruff lint and format | Clean | Clean |
| Expanded mypy | 64 files, 0 errors | 66 files, 0 errors |
| Legacy map warnings | 8 | 0 |

Local checks used the locked full environment for pinned offline graph replay. The CI-equivalent dev/dashboard/API environment also ran lock and compatibility verification, lint, format, mypy, workflow syntax validation, the fast suite and the CLI/API/dashboard smoke. Browser verification is separate from automated CI and used loopback. [Full test trace](evidence/after-tests.txt) · [Static checks](evidence/after-static.txt) · [Local CI trace](evidence/ci-equivalent.txt)
