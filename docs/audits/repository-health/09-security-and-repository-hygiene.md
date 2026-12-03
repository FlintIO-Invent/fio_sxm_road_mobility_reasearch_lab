# Security and repository hygiene

## Trust boundaries

- The baseline, generic scenario, demand reduction and bypass entry points deserialize a pickle from the configured data root. Native `pickle.load` executes Python object reconstruction. A replaced or externally supplied graph must be treated as an executable trust boundary. The audit loaded only the checked-in pickle in the isolated checkout. No public upload route connects to the engine on this revision. [Graph loader](../../../src/sxm_mobility/io/osm_ingest.py#L145) · [Python pickle security guidance](https://docs.python.org/3.13/library/pickle.html)
- The web UI reads manifests and Parquet from the data root, and passes WKT into Shapely and Plotly. Static custom CSS is injected with `unsafe_allow_html=True`. The executive markup helpers escape interpolated text. The map hover path assembles HTML-like labels from artifact values and warrants keeping the same trusted-data boundary. No vulnerability exploit or public endpoint testing was performed. [Executive markup](../../../scripts/apps/executive.py#L316) · [hover labels](../../../scripts/apps/components.py#L131)
- The FastAPI application exposes `/health` and framework-default documentation. No authentication, deployment configuration, authorization or database connection is defined in the application. The audit bound both servers only to loopback. A publicly served dashboard would expose the available result tables and maps, and external map tiles bring network and attribution dependencies. [API](../../../src/sxm_mobility/api/app.py#L5) · [map style](../../../scripts/apps/components.py#L157)

## Advisory scan

PyPA `pip-audit 2.9.0` queried the PyPI advisory service on December 3, 2026 from a separate tool environment. The scan used the locked requirements export across all extras and checked 134 packages applicable to the scanner's Python 3.9/macOS marker context. It reported 158 advisory records across 20 package versions. This count reflects the export and that environment. Advisory records may overlap, and package-level matches do not establish reachability or severity in this application. Review the production subset separately from development and optional extras. [PyPA scanner scope](https://github.com/pypa/pip-audit)

| Packages for early triage | Locked versions and advisory count |
| --- | --- |
| UI and HTTP | Streamlit 1.53.0 (2), Tornado 6.5.4 (15), Starlette 0.50.0 (5), urllib3 2.6.3 (5), requests 2.32.5 (1), anyio 4.12.1 (2), certifi 2026.1.4 (1), idna 3.11 (1) |
| File processing and runtime | Pillow 12.1.0 (61), GitPython 3.1.46 (34), PyArrow 22.0.0 (1), protobuf 6.33.4 (1), lxml 6.0.2 (1), pydantic-settings 2.12.0 (1) |
| Tooling and other | virtualenv 20.36.1 (19), Black 25.12.0 (3), filelock 3.20.3 (2), Pygments 2.19.2 (1), pytest 9.0.2 (1), python-dotenv 1.2.1 (1) |

A second scan of 115 installed pinned distributions in the exercised dashboard/API/dev environment reported 157 advisory records across 19 versions. The locally editable project was excluded from the installed pins. No fixes were applied. See the [command log](06-testing-and-functional-health.md) and [advisory IDs](evidence/dependency-advisories.tsv).

## Credential and repository checks

- Filename and pattern scans of the current tree plus selected text file types in local Git history reported no matches for common private-key headers and provider-token patterns. The current tree additionally had a generic quoted credential-assignment search. This is a bounded review of likely strings, not exhaustive binary or entropy scanning. No discovered secret values were exported.
- `.gitignore` covers Python bytecode, `.venv`, raw/interim data, notebook checkpoints, OS artifacts and logs. `git check-ignore -v -n` found no root ignore rules for `.env`, `.env.local`, `.coverage`, test/type/lint cache dirs, normal `build/` and `dist/`, fresh OSM cache or generated processed data. Some tools maintain their own nested ignore files. [Ignore rules](../../../.gitignore#L1)
- Tracked data, cache and notebooks totaled 9,449,322 bytes on `main`. Largest single files are GraphML (3,210,264 bytes), graph pickle (1,417,759), July Overpass JSON (1,393,702) and February Overpass JSON (1,375,029). This is manageable at present and grows with every tracked run or cache snapshot. Some checked-in artifacts are empty. Keep deliberate baseline fixtures with data provenance and route new generated runs to an explicit retention policy.
- Project metadata labels the code MIT and the README repeats the label, but no standalone license file was present. The checked-in OSM source and derivatives merit an explicit source/license statement with attribution that also covers outputs shared outside the dashboard. [Project metadata](../../../pyproject.toml#L7) · [OSM attribution and licensing](https://www.openstreetmap.org/copyright)

See [SEC-01 through SEC-04 and ARCH-01](10-technical-health-scorecard.md).
