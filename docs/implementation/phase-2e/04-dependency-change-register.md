# Dependency change register

The candidate upgrades 15 packages and removes Black and its exclusive pytokens dependency. It adds no new packages. Direct minimum versions are documented in the project requirements. Transitive minimums are uv constraints so they do not pull unused optional profiles into core. The candidate lock pins the exact releases.

| Group | Distribution | Original | Candidate | Direct or transitive |
|---|---|---|---|---|
| Artifact/settings | PyArrow | 22.0.0 | 23.0.1 | Direct core and io |
| Artifact/settings | pydantic-settings | 2.12.0 | 2.14.2 | Direct core |
| Artifact/settings | python-dotenv | 1.2.1 | 1.2.2 | Transitive |
| Transport/geo/ASGI | Requests | 2.32.5 | 2.33.0 | Transitive |
| Transport/geo/ASGI | urllib3 | 2.6.3 | 2.8.0 | Transitive |
| Transport/geo/ASGI | certifi | 2026.1.4 | 2026.10.18 | Transitive |
| Transport/geo/ASGI | idna | 3.11 | 3.15 | Transitive |
| Transport/geo/ASGI | lxml | 6.0.2 | 6.1.0 | Direct geo |
| Transport/geo/ASGI | AnyIO | 4.12.1 | 4.14.2 | Transitive |
| Dashboard | Streamlit | 1.53.0 | 1.54.0 | Direct core and dashboard |
| Dashboard | Tornado | 6.5.4 | 6.6.1 | Transitive |
| Dashboard | protobuf | 6.33.4 | 6.33.5 | Transitive |
| Dashboard | GitPython | 3.1.46 | 3.2.1 | Transitive |
| Tooling | pytest | 9.0.2 | 9.0.3 | Direct dev |
| Tooling | Pygments | 2.19.2 | 2.20.0 | Transitive |
| Tooling | Black | 25.12.0 | Removed | Direct dev |
| Tooling | pytokens | 0.3.0 | Removed | Black-only dependency |

| Cumulative group | Isolated tests passed | Affected packages | Advisory records |
|---|---:|---:|---:|
| Starting lock | 111 | 20 | 158 |
| Artifact and settings | 55 | 17 | 155 |
| Transport, geo and ASGI | 40 | 11 | 144 |
| Dashboard | 41 | 7 | 92 |
| Tooling | 47 | 4 | 87 |

Each group passed its CLI, publication, API and dashboard smoke. The tooling group's lock review initially flagged removal of pytokens. Parent analysis confirmed Black was its sole consumer. The reviewed candidate then passed installation, tests, smoke, hooks configuration and rescan with that removal.

uv also dropped four `s390x` wheel metadata entries for unchanged Greenlet 3.3.0. The files remain published and unyanked. SQLAlchemy's Greenlet dependency marker excludes `s390x`. The optional dependency's version, source distribution, x86-64 wheels, and evaluated platform profiles are preserved. [Greenlet metadata verification](evidence/greenlet-wheel-metadata.json)

The small-group record, install files and test trace document the exact impact. Dependency floors in the uv project config govern this source-checkout lock. Consumers installing only a built package with another resolver should use the approved environment if they need these verified transitive pins. Ruff remains the formatter and linter. Historical Black results remain in the audit evidence.

[Exact lock delta](evidence/lock-delta.tsv) · [Group verification](evidence/group-results.json) · [Rationale and compatibility gates](03-remediation-plan.md)
