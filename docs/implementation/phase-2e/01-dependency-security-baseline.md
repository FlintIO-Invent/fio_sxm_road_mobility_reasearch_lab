# Fresh dependency security baseline

On December 4, 2026, pip-audit 2.9.0 queried the PyPI vulnerability service for the pinned distributions exported by uv 0.13.12. The marker evaluation used CPython 3.12.16 for Intel macOS and Ubuntu amd64. Each profile preserves its marker-qualified pins. Union results combine the two platforms without double-counting the same package/version. The scan has no suppressed findings. Advisory aliases are grouped per distribution and version. OSV supplied version ranges and upstream severity. The scanner used an isolated tool environment and did not install or import target packages. [PyPA pip-audit](https://github.com/pypa/pip-audit) · [PyPI version JSON](https://docs.pypi.org/api/json/) · [OSV API](https://google.github.io/osv.dev/api/)

| Profile | Affected packages | Advisory records |
|---|---:|---:|
| Core simulation | 13 | 125 |
| Artifact processing (`io`) | 13 | 125 |
| Geospatial construction | 14 | 126 |
| Dashboard | 13 | 125 |
| API | 15 | 132 |
| Development | 17 | 150 |
| Research notebook libraries | 14 | 126 |
| Database or jobs extra | 13 | 125 each |
| All extras | 20 | 158 |

The fresh findings include eight critical, 92 high, 49 moderate and nine low upstream ratings. The original Phase 2C and fresh Phase 2E scans have identical package/version/advisory keys, alias sets and published fixes. No record appeared or disappeared in this comparison. Upstream ratings describe the advisories. Reachability depends on the project's enabled packages, routes and data trust model.

[Baseline register with ranges and sources](evidence/before-register.tsv) · [Profile pins and platform contexts](evidence/before-profiles.json) · [Scanner output](evidence/before-audit.txt) · [Phase 2C advisory triage](../phase-2c/05-security-and-advisory-triage.md)
