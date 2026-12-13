# Regression testing

The starting Phase 2E.1 archive passed all 111 tests in the current locked environment. It covered 2,284 of 2,799 statements (81.60%) on the original targets, `sxm_mobility` and `scripts/apps`. The extended test uses the pinned cached OSM input. [Starting test trace](evidence/baseline-tests.txt)

The additions verify repeated-pair route reuse with exact ties and parallel edges, row order and unreachable accounting, cost-state invalidation, fresh baseline discovery after artifact replacement, single validation for paired frames, and order-independent scenario isolation. The operation-count assertions are deterministic. Timings use the standalone benchmark programs.

| Check | Result |
|---|---|
| Focused optimization suite | 63 passed |
| Full suite with offline OSM replay | 116 passed in 57.88 s |
| Original coverage targets | 2,319 of 2,837 statements, 81.74% |
| Fast CI suite | 115 passed, one extended test deselected |
| Ruff | Lint passed and 73 files formatted, including benchmark tools |
| Expanded mypy | 66 files passed |
| Locked environment | CPython 3.12.16, offline lock check and both dependency profiles passed |
| Local CI smoke | CLI, publication, FastAPI and Streamlit passed |
| Desktop Chromium at 1,440 px | All five pages, baseline persistence, local SVG and tile-free MapLibre passed |

The browser recorded zero uncaught JavaScript errors and zero HTTP errors. It blocked one external font request and recorded one corresponding console error. The smoke session used loopback and blocked external requests. [Final tests](evidence/candidate-tests.txt) · [Focused tests](evidence/candidate-targeted.txt) · [Fast CI](evidence/fast-ci.txt) · [Static and lock checks](evidence/engineering-checks.txt) · [Browser evidence](evidence/browser.json)
