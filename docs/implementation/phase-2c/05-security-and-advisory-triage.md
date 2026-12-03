# Security and advisory triage

Audit findings SEC-01 and SEC-02. The assessment on December 3, 2026 exported the lock with `uv export --locked --no-hashes --no-emit-project --format requirements-txt` for core, named extras and the union. It evaluated platform markers for CPython 3.12 on macOS Intel and Ubuntu x86-64 before scanning the pinned package/version pairs with pip-audit 2.9.0 and its PyPI service. OSV supplied affected ranges and severity, with GitHub advisory aliases retained. Per distribution, records sharing aliases were grouped. Each of the 158 matching records remained unique. Eight carry an upstream critical severity, 92 high, 49 moderate and nine low. Severity is the upstream label and does not establish exposure in this repository. [PyPA pip-audit](https://github.com/pypa/pip-audit) · [OSV](https://osv.dev/)

| Lock profile | Union of evaluated pins | Affected packages | Advisory matches |
|---|---:|---:|---:|
| Core | 84 | 13 | 125 |
| Dashboard | 85 | 13 | 125 |
| API | 95 | 15 | 132 |
| Geospatial | 89 | 14 | 126 |
| Notebook runtime (geo + viz) | 89 | 14 | 126 |
| Dev extra on core | 105 | 17 | 150 |
| Database extra | 88 | 13 | 125 |
| Jobs extra | 94 | 13 | 125 |
| All extras | 135 | 20 | 158 |

Counts use the union of marker-qualified pins for the two assessed platforms in each profile, including transitive dependencies. Core currently installs dashboard dependencies. The notebook figures cover locked libraries and exclude any external Jupyter client or kernel. The [advisory register](evidence/advisories.tsv) lists locked versions, alias groups, all retrieved affected ranges, reported fixes, severity and CVSS vectors, profiles, runtime applicability, compatibility concerns and the advisory sources. [Locked profile pins](evidence/locked-profiles.json)

| Boundary | Verified control and residual exposure |
|---|---|
| GraphML and graph bundle | Canonical readers reject symlink leaves and non-regular files. They check hashes before parsing the same bytes, require UTF-8 and reject DTD/entity declarations. Baseline graph loads check the sealed manifest digest before parsing. Graph validation still depends on NetworkX, PyArrow and geometry libraries |
| Pickle | Baseline/experiment discovery and dashboard never deserialize the companion pickle. The builder checks its own newly written private pickle. Explicit historical conversion accepts only a SHA-pinned repository file and verifies the exported GraphML. The old notebook and low-level pickle utility remain trusted-input tools |
| Run manifests, Parquet, geometry | Reader schema, identity, lineage and size/hash checks precede consumption. Tables and OD inputs parse the actual verified bytes. Checksums prove consistency with a trusted manifest. A party able to replace both a manifest and its artifacts can forge a consistent publication. Untrusted Parquet, WKT and geometry downloads remain outside the reader's trust boundary |
| Paths | Run IDs and allowed relative paths reject traversal. Nested symlinks are rejected and leaf opens use no-follow where supported. FIFOs and other non-regular leaf files are rejected. This does not isolate the reader from a party controlling the artifact directory tree or able to rename its ancestors concurrently |
| Dashboard and map services | Connector hover names are HTML-escaped. The current pages accept selected validated runs and do not expose file upload. CARTO remains the browser's external basemap dependency. Map requests and provider terms require separate review before wider distribution |
| Settings and secrets | No automatic dotenv, secret material or external URLs supplied by users through Settings. Set trusted environment values and launch from a trusted working directory. Local env files are ignored. Run metadata records modeled inputs and dependency provenance |

**Deployment restriction.** Keep Streamlit and Uvicorn on loopback with trusted local users and owner-controlled artifact roots. Do not expose either service publicly or accept third-party uploads until the patched dependency set has passed compatibility checks and the deployment boundary has been reviewed. Use only trusted checkout, hook and notebook inputs and private development caches. The offline canonical builder avoids the Requests/urllib3/certifi outbound path. Any approved live acquisition needs separate TLS review. Native Parquet decoding is in every simulation profile. Keep external datasets out of the application data root pending review.

These are repository hardening changes. The advisory matches remain open against the unchanged lock. See the [dependency remediation proposal](06-dependency-remediation-proposal.md).
