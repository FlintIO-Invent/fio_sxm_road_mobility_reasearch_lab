# Repository inventory

Audited on December 3, 2026 against `main` at `5209fd1466e74c548b47ba6b75432819b3e89e44`. Paths and line numbers in these reports refer to this checkout.

## Git and development instructions

- The working tree was clean at entry, including untracked and ignored status checks. The local remote-tracking comparison with `origin/main` was 0 ahead and 0 behind. No remote fetch was performed.
- `main` has 19 commits. The August 17, 2026 merge `5209fd1` includes `197c6bd` for presentation changes, updated base data and lockfile. Previous merge bursts were March 1–3 and February 14–21, 2026. The initial commit was February 12.
- The local `origin/develop` ref is two commits ahead at `f623ccd`. Its 18-file delta is an isolated scenario notebook plus CSV, JSON and rendered outputs. The notebook work is separate evidence beyond the tested `main` tree. This audit reviewed the branch delta inventory and used `main` for execution and scoring.
- No `AGENTS.md` was present in the repository or checked parent directories. [README development guidance](../../../README.md#how-to-grow-the-codebase-safely-rules), [pre-commit hooks](../../../.pre-commit-config.yaml) and [tool settings](../../../pyproject.toml#L76) supply the local conventions.

## Tracked layout

138 tracked files at the audited revision, including 47 Python files and 4,399 Python lines counted by `wc -l`.

| Area | Role and contents |
| --- | --- |
| [src/sxm_mobility](../../../src/sxm_mobility) | Config, OSM artifact IO, network construction and attributes, synthetic demand, BPR/MSA and metrics, experiments, scenario primitives, and minimal API and visualization modules. |
| [scripts](../../../scripts) | Graph build and four experiment commands, Streamlit entry point, five page scripts, and two principal presentation helper modules. |
| [tests](../../../tests) | Five pytest modules for BPR, delay, OD scaling, dashboard display helpers and a toy engine pipeline. |
| [data/processed/base](../../../data/processed/base) | Checked-in graph pickle and GraphML, plus node and edge Parquet. This is the compute and presentation fixture. |
| [data/processed/runs](../../../data/processed/runs) | 22 historical runs and 74 files. Six baselines, four generic scenario batches, two demand sweeps, and ten bypass sweeps. Each folder holds a manifest and one or more Parquet artifacts. |
| [cache](../../../cache) and [notebooks/cache](../../../notebooks/cache) | Two JSON API responses per directory from geocoding and Overpass. The same geocoder cache name appears in both directories with different bytes. |
| [notebooks](../../../notebooks) | An exploratory notebook on `main`, with nine code cells, six Markdown cells, saved output, and a recorded Python 3.13.5 kernel. |
| [README](../../../README.md) and [doc](../../../doc) | Setup, conceptual explanation, existing pipeline notes and proposed improvements. Some material describes planned features or earlier defaults. |
| [pyproject.toml](../../../pyproject.toml) and [uv.lock](../../../uv.lock) | Python requirement, Hatch build, dependency extras, Ruff/Black/pytest configuration and universal lock. |
| [.streamlit/config.toml](../../../.streamlit/config.toml), [.pre-commit-config.yaml](../../../.pre-commit-config.yaml), [.gitignore](../../../.gitignore) | Local dashboard theme and telemetry preference, formatting hooks and ignore policy. |

## Entry points and deployment

| Entry point | Purpose |
| --- | --- |
| `python scripts/build_graph.py` | OSM build and base artifact export. |
| `python scripts/run_baseline.py` | Generate a synthetic OD scenario, assign network flow and publish baseline KPIs and bottlenecks. |
| `python scripts/run_scenarios.py` | Run generic capacity, closure and connector scenarios. |
| `python scripts/run_demand_reduction.py` | Sweep predefined uniform reductions in demand. |
| `python scripts/run_bottleneck_bypass.py` | Screen connectors around ranked bottlenecks and publish the KPI and geometry tables. |
| `streamlit run scripts/streamlit_app.py` | Serve the results dashboard from the checkout. |
| `uvicorn sxm_mobility.api.app:app` | Serve the FastAPI health endpoint. |
| `python -m pytest` | Run the repository suite. |

No tracked workflow, CI pipeline, container definition, deployed service manifest, database migration, or package-script entry point was found. The Hatch wheel includes the Python package. Dashboard and batch wrappers live in the checkout, and the sdist allowlist excludes them and the data. [Build config](../../../pyproject.toml#L101)

Potential cleanup candidates include duplicate acquisition paths, the unused weak-component helper and CSV exporter, old empty bypass runs, the two independent OSM cache locations, and extras for infrastructure without runtime callers. Keep historical run and notebook evidence until provenance and retention decisions are made. Relevant findings are [ARCH-02, ENV-02, DATA-03 and SEC-03](10-technical-health-scorecard.md).
