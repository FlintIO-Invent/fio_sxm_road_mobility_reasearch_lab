# Dependency inventory and exposure

Core simulation installs Arrow, the settings loader and the dashboard stack, even when a CLI does not invoke Streamlit. The `io` extra shares core Arrow. Geo adds OSMnx, GeoPandas, native PROJ through pyproj and lxml. Notebook runtime uses geo and plotting libraries. Jupyter and ipykernel remain outside the lock. API adds FastAPI, Starlette, Uvicorn and their dependencies. The declared database and job extras were retained because prior distribution consumers can still install them. No additional affected package came uniquely from either optional infrastructure extra in this scan.

| Affected package | Lock relationship and maintained workflow | Exposure and decision |
|---|---|---|
| PyArrow | Direct core and `io`. Imported in graph, OD and experiment artifact parsing. Streamlit also depends on it. | Native parsing is on the normal path. Patch and verify all historical and canonical artifacts. |
| Pydantic Settings | Direct core. Imported by the repository settings boundary. | Process environment is trusted. Patch and verify settings and actual CLI publication. |
| python-dotenv | Through Pydantic Settings and Uvicorn's optional server dependencies. | The maintained CLI does not automatically read dotenv files. Patch compatible package nevertheless. |
| lxml | Direct geo extra. NetworkX uses it for GraphML writing when installed. | Canonical reads reject DTD and entity declarations and use verified bytes. Patch native wheel and replay cached OSM. |
| Requests | Through Folium, OSMnx and Streamlit. Modeled OSM acquisition is pinned offline. | External transport features still apply to optional live consumers. Patch without enabling network acquisition. |
| urllib3 | Requests transport. | Patch jointly with Requests and verify the current TLS and hostname dependency chain. |
| certifi | Requests, Pyogrio and pyproj. | Outbound trust store can be used by these libraries. Patch the certificate baseline. |
| idna | Requests and AnyIO. | Hostname support is transitive. Patch with transport and verify API startup. |
| AnyIO | Starlette and watchfiles. | Included in ASGI scheduling and task boundaries. Patch compatible AnyIO with FastAPI held constant. |
| Starlette | FastAPI requires `>=0.40.0,<0.51.0` in the current lock. | The only app route is GET health. Shared HTTP handling remains relevant. Fixed Starlette crosses its breaking 1.x boundary and requires a FastAPI upgrade. |
| Streamlit | Direct core and dashboard. Imported by all five pages. | Connected browser sessions exercise its HTTP and WebSocket paths. Patch within existing application surfaces. |
| Tornado | Streamlit dependency. | Web server runs on the normal dashboard path. Patch and exercise browser sessions and health. |
| protobuf | Streamlit protocol dependency. | Session messages and widgets are reachable with normal browser use. Patch within protobuf 6 and verify session behavior. |
| GitPython | Streamlit dependency. The repository's own provenance code invokes the Git CLI. | Avoid untrusted repositories, paths and configuration. Patch without changing provenance behavior. |
| Pillow | Matplotlib and Streamlit. Streamlit constrains Pillow below 13 in the selected version. | Native codecs are installed. Maintained pages have no image upload or arbitrary image decode workflow. Pillow 13 is outside the supported range. Every tested 12.x alternative adds matches, including two rated critical upstream. Streamlit 1.68 can accept Pillow 13, which still has documented breaking upstream changes. |
| Pygments | Rich and IPython at runtime, plus pytest in developer profiles. | Trusted terminal and notebook rendering. Patch. |
| pytest | Direct dev extra with pytest-cov. | Test runner consumes reviewed source and fixtures. Patch and run original coverage checks. |
| Black | Direct dev extra before remediation. | Maintained formatting and hooks moved to locked Ruff in Phase 2C. No notebook, hook or maintained application depends on Black. Removing it also affects optional external developer use. |
| Filelock | Virtualenv in the developer profile. The locked Virtualenv requires Filelock below 4. | Existing private hook and cache paths are the trust boundary. Fixed Filelock 4 changes a lock protocol and requires a different Virtualenv dependency set. |
| Virtualenv | Pre-commit in the developer profile. | Used for external hook environments and developer tooling. Local repository hooks run via locked uv. The fixed series changes the toolchain and dependency set. The tested 20.x alternatives introduced 12 matches without resolving the existing records. Keep caches private until separately reviewed. |

The per-record register maps each affected distribution to all profile/platform combinations, declaring parents, direct/transitive status, and affected and fixed versions. [Baseline advisory register](evidence/before-register.tsv) · [PyPI candidate and wheel evidence](evidence/candidate-releases.json)
