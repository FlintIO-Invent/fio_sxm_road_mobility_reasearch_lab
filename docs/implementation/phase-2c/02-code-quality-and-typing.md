# Code quality and typing

Audit findings CODE-02 and ARCH-02.

Ruff is the single formatter for `src/`, `scripts/` and `tests/`. Lint and format checks share the configuration in `pyproject.toml`. Local pre-commit hooks run the same checks using the already synchronized uv environment. Black is dormant and stays in the dependency lock pending approval. Prior phase evidence, notebooks and historical data are retained as authored.

| Change | Scope |
|---|---|
| Mechanical | Ruff import grouping and formatting, accurate CLI wrapper docstrings, explicit non-strict `zip` for adjacent path nodes and consistent `apps.executive` import in tests |
| Typing | One module path per file, explicit `src` and `scripts` import roots, solver and publication status literals, directed multiedge record, shared prepared-scenario interface, typed assignment KPIs with nullable averages, context-manager return and exception types |
| Behaviour | Settings validation, exact-byte artifact reads, rejection of non-regular files and GraphML declarations, escaped connector hover text, and a checked Streamlit baseline guard |

Mypy checks the package, CLI, app adapters and Streamlit pages with `check_untyped_defs = true`. The clean target is `uv run --no-sync mypy`. The expanded command is `uv run --no-sync mypy src scripts tests`. External type exceptions are limited to NetworkX, pandas, PyArrow, Shapely, OSMnx and Plotly. The locked environment lacks complete type information for those packages. Graph topology, WKT values, OD identity and result tables still rely on the existing runtime validators. Phase 2C keeps dynamic compatibility fields in manifests and scenario rows so existing publications remain readable. No new stubs were installed.

Scenario and reader exceptions retain narrow, domain-specific categories. The publication context deliberately catches and re-raises interruptions during setup so journals can record failed or interrupted work. Legacy conversion and notebook-facing wrappers remain available. The seven presentation label dictionaries removed from Settings had no callers in maintained Python, notebooks, or the historical branch checked during the audit.
