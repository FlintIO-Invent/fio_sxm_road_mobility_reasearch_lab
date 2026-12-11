# Regression testing

The preserved baseline test suite includes small BPR and MSA examples, route ties, unreachable OD, flow conservation, diagnostics and KPI arithmetic. It also checks typed graph bundles, the guarded offline OSM replay, schema/path safety, legacy classification, atomic publication and parent lineage. The five-page application and local mapping have deterministic integration and presentation tests from Phase 2D.

Coverage uses the original targets, `sxm_mobility` and `scripts/apps`. The browser harness and Phase 2E evidence scripts are outside those targets. The application, engine and existing tests have no source changes. The candidate exercised one additional measured statement.

| Check | Starting lock | Candidate lock |
|---|---|---|
| Full regression suite | 111 passed | 111 passed |
| Fast local CI regression | Included in the full run | 110 passed, one extended test deselected |
| Covered statements | 2,283 of 2,799 (81.56%) | 2,284 of 2,799 (81.60%) |
| Ruff lint and format | Pass | Pass, including Phase 2E Python evidence programs |
| Expanded mypy | 66 files, zero errors | 66 files, zero errors |
| Workflow and lock | Existing workflow | `actionlint`, `uv lock --check` and package consistency pass |

```bash
uv lock --check
uv pip check --python .venv/bin/python
uv run --no-sync ruff check src scripts tests
uv run --no-sync ruff format --check src scripts tests
uv run --no-sync mypy src scripts tests
uv run --no-sync pytest --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing
uv run --no-sync python scripts/ci_smoke.py
```

Ordinary CI deselects the extended offline OSM replay. The full locked environment includes geo and uses the pinned cache. An auxiliary shell invocation stopped after the successful full pytest run. The fast CI and native runtime checks were completed in separate invocations. Browser verification exercises the existing app over loopback separately. The replay uses the previously matched bounded bypass and demand settings. [Before engineering evidence](evidence/before-tests.txt) · [Final full engineering trace](evidence/final-engineering.txt) · [Fast CI-equivalent verification](evidence/final-ci.txt) · [Native verification](evidence/native-profile.txt)
