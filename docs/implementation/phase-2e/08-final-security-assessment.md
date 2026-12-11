# Final security assessment

The candidate uses the same PyPI service, pip-audit version, marker contexts and alias grouping as the December 4 starting scan. OSV provides upstream severity and affected ranges. A scanner result is point-in-time evidence about the selected advisory sources. It does not substitute for review of the repository's native parsing, browser transport and filesystem boundaries.

## Before and after

| Measure | Starting lock | Candidate | Removed from exposure |
|---|---:|---:|---:|
| Affected packages | 20 | 4 | 16 |
| Unique advisory records | 158 | 87 | 71 |
| Critical | 8 | 5 | 3 |
| High | 92 | 49 | 43 |
| Moderate | 49 | 29 | 20 |
| Low | 9 | 4 | 5 |

The comparable final scan introduced zero advisory matches. The three critical matches resolved were in AnyIO, certifi and GitPython. High matches cleared through GitPython (27), Tornado (6), urllib3 (4), lxml (1), protobuf (1) and PyArrow (1). Removing Black eliminated three more high matches. All affected package identifiers and aliases are recorded in the disposition evidence. [Advisory disposition](evidence/audit-disposition.json)

| Profile | Starting findings | Candidate findings |
|---|---:|---:|
| Core, artifact processing, dashboard, database or jobs | 125 per profile | 61 per profile, all from Pillow |
| Geo and notebook libraries | 126 each | 61 each, all from Pillow |
| API | 132 | 66 across Pillow and Starlette |
| Development | 150 | 82 across Pillow, Virtualenv and Filelock |
| All extras | 158 | 87 across four distributions |

## Residual exposure

| Package | Matching records | Condition | Deployment and operating controls |
|---|---:|---|---|
| Pillow 12.1.0 | 61 (5 critical, 37 high, 19 moderate) | The selected Streamlit release constrains Pillow below 13. All examined newer 12.x versions add critical matches. Pillow 13 removes previously supported APIs and needs a separate compatibility decision. | Keep the dashboard on loopback. Continue to accept only trusted local assets and research geometry. Keep arbitrary image uploads and unreviewed image inputs outside the application. |
| Starlette 0.50.0 | 5 (2 high, 2 moderate, 1 low) | The locked FastAPI range excludes the fixed Starlette 1.x series. Starlette 1.x is a breaking upgrade. | Keep Uvicorn on loopback with the existing minimal health route. Separate public exposure review from a FastAPI/Starlette compatibility update. |
| Filelock 3.20.3 | 2 (moderate) | The locked Virtualenv excludes Filelock 4, which includes a cross-version locking protocol change. The checked 3.x alternatives introduced findings with no starting advisory removed. | Keep developer caches private and use trusted hook configurations. Coordinate any future lock-protocol and cache migration. |
| Virtualenv 20.36.1 | 19 (10 high, 6 moderate, 3 low) | Compatible 20.x alternatives add findings. The fixed 21.x toolchain introduces a broader dependency change. | Use the approved uv-backed local hooks and private caches. Test external hooks and cache isolation separately before adopting the major change. |

The candidate retains the existing trusted-root, verified-byte, GraphML and historical pickle controls. These controls continue to apply after patching the selected native parsers. A collectively replaced artifact and manifest can still appear consistent. Do not expose the dashboard, API or artifact roots publicly. Release or relaxation of that restriction requires a separate security and deployment decision.

[Candidate advisory register](evidence/after-register.tsv) · [Candidate profile counts](evidence/after-security-summary.json) · [Rejected candidate versions](evidence/residual-options.json) · [Remaining release metadata](evidence/residual-releases.json)
