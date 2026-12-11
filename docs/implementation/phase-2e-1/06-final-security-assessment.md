# Final security assessment

On December 11, 2026, pip-audit 2.9.0 checked the full profile-pin union against the PyPI vulnerability service, using uv 0.13.12 exports and CPython 3.12.16 marker contexts for Intel macOS and Ubuntu amd64. Identifiers sharing aliases were grouped within each package/version. OSV supplied affected ranges, severity and publication timestamps. The clean candidate scan checked 128 unique pins across the same marker and profile matrix. [PyPA pip-audit](https://github.com/pypa/pip-audit) · [OSV API](https://google.github.io/osv.dev/api/) · [Candidate profile summary](evidence/after-summary.json)

| Measure | Phase 2E retained | Phase 2E.1 fresh start | Candidate |
|---|---:|---:|---:|
| Affected packages | 4 | 4 | 0 |
| Advisory records | 87 | 114 | 0 |
| Critical | 5 | 5 | 0 |
| High | 49 | 49 | 0 |
| Moderate | 29 | 33 | 0 |
| Low | 4 | 27 | 0 |

Every Phase 2E record still matched the starting lock on December 11. The 27 additional records were all Filelock advisories dated December 4 by OSV, including four moderate and 23 low. No starting advisory was suppressed. The candidate resolved all 114 fresh matches, with zero remaining critical, high, moderate or low matches and zero newly introduced matches. [Baseline register](evidence/before-register.tsv) · [Advisory context and timestamps](evidence/advisory-context.json) · [Final scanner output](evidence/after-audit.txt)

The starting runtime advisories comprised 61 Pillow records in every core-derived profile and five Starlette records on the API profile. Virtualenv's 19 and Filelock's 29 records were developer-only. Pillow 13.0.0, Starlette 1.3.1, Virtualenv 21.17.3 and Filelock 4.4.2 are installed through their supported dependency relationships. Standalone runtime, geospatial and notebook profiles continue to exclude Virtualenv and Filelock. [Starting profile pins](evidence/before-profiles.json) · [Final profile pins](evidence/after-profiles.json)

The scan measures known records in the selected advisory service at the time of verification. Runtime surfaces still include HTTP, dashboard WebSockets, the dashboard server's built-in static and upload handling, and the parsing of trusted research artifacts. Developer tooling still creates environments and uses local caches. Continue to bind the API and dashboard to loopback, use owner-controlled artifact roots and private caches, and keep arbitrary image content outside the maintained workflows. Any public deployment requires a distinct security acceptance review.
