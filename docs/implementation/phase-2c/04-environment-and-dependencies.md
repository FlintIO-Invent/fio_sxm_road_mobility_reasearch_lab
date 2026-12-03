# Environment and dependencies

Audit findings ENV-01 and ENV-02. The tested interpreter is CPython 3.12.16 with uv 0.13.12. Package metadata still declares Python >=3.12. The verification matrix below limits the support claim.

| Platform | Phase 2C status |
|---|---|
| macOS 12.7.6 Intel x86-64 | Core, dashboard, API, geo, dev, notebook libraries and both combined profiles installed in fresh local uv environments. The geo environment uses a locally built pyproj wheel with PROJ 9.9.0 |
| Ubuntu 24.04 x86-64 | Intended GitHub Actions runner using CPython 3.12.16. Package markers reviewed. Remote CI and full native geo replay remain unverified on this runner |
| macOS Apple Silicon | Intended with a native ARM64 Python and compatible wheels. Installation and geo replay remain unverified |
| Windows/WSL | WSL Ubuntu is the intended Windows-hosted route after an independent smoke run. Native Windows support remains unverified, including symlink permissions, file handling, and native geo packages |
| Other Python minors | Outside the verified support matrix |

Run the following from a checkout with uv on PATH. Each command installs one named profile into the active project environment. Use a different `UV_PROJECT_ENVIRONMENT` per profile for isolated verification.

| Profile | Exact install command | Scope |
|---|---|---|
| Core simulation | `uv sync --locked --python 3.12.16` | Baseline and matched experiments from a canonical bundle |
| Geospatial build | `uv sync --locked --python 3.12.16 --extra geo` | Pinned OSM replay via OSMnx, GeoPandas, pyproj, Shapely and lxml |
| Dashboard | `uv sync --locked --python 3.12.16 --extra dashboard` | Streamlit, Plotly and dashboard optional dependencies |
| API | `uv sync --locked --python 3.12.16 --extra api` | FastAPI and Uvicorn with a health endpoint |
| Development | `uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api` | Checks and smoke run. Add `--extra geo` for full offline replay |
| Research notebook | `uv sync --locked --python 3.12.16 --extra geo --extra viz` | Locked runtime libraries. An external Jupyter client/kernel is needed to run the historical notebook |

After sync, run `uv pip check --python .venv/bin/python` or supply the Python executable of your isolated environment. Notebook imports include NetworkX, Matplotlib and OSMnx. The notebook also reads a historical pickle through Python's standard library. Review its data source before running cells. Jupyter and ipykernel are outside this lock. The isolated notebook profile verified library imports. A complete notebook execution with a locked kernel remains unverified. The `viz` extra repeats libraries already in the base profile.

Use a compatible wheel when available. When pyproj 3.7.2 requires a source build, install a compatible native PROJ library, headers and `proj.db`, set `PROJ_DIR` to its prefix, and ensure the binaries are on PATH. Set `PROJ_DATA` to that same version's data directory where needed. Do not mix a native data directory from a different PROJ installation with a bundled wheel. The Intel run verified a locally built pyproj 3.7.2 with PROJ 9.9.0. OSMnx 2.0.7, GeoPandas 1.1.2, Shapely 2.1.2, NetworkX 3.6.1, pandas 2.3.3 and PyArrow 22.0.0 were the main locked packages exercised. [pyproj installation documentation](https://pyproj4.github.io/pyproj/stable/installation.html)

Core currently brings in Streamlit, Plotly, visualization/notebook libraries and DuckDB. Shapely, PyArrow, Plotly, Folium and Streamlit overlap among extras and base dependencies. The db and jobs extras declare SQLAlchemy/psycopg and Celery/Redis integrations, respectively. No maintained runner uses those integrations. This assessment preserves distribution metadata and optional consumers when proposing a split. All `[project]` declarations and `uv.lock` are preserved. Use a source checkout for CLI wrappers, the dashboard and study inputs. The wheel provides the Python package, the API module and reusable simulation logic. The packaged distribution remains an unresolved boundary for turnkey CLI and dashboard launches. See [the proposed changes](06-dependency-remediation-proposal.md). [uv project sync documentation](https://docs.astral.sh/uv/concepts/projects/sync/)

The recorded SHA-256 of the project lock is `34b8d49db81bf83cea7e6394963b0f25e1b2bc6679271151d464590269e49dd0`. The earlier tree has the same digest. [Isolated profile checks](evidence/verified-profiles.txt)
