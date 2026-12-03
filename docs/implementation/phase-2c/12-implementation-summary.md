# Phase 2C implementation summary

Phase 2C strengthens repository verification, typing, environment configuration and artifact handling. The fresh July replay preserves the reference graph, synthetic OD and validated numerical outcomes. Relevant scope and the original measurements are in the [implementation plan](00-implementation-plan.md) and [engineering baseline](01-engineering-baseline.md).

| Engineering check | Before | Phase 2C |
|---|---:|---:|
| Full tests | 72 | 94 |
| Statement coverage | 80.21% | 80.98% |
| Ruff diagnostics / formatting differences | 12 / 8 | 0 / 0 |
| Expanded mypy | 56 preliminary errors | 0 across 64 files |
| Fast CI-equivalent tests | No workflow | 93 passed plus CLI, API and dashboard smoke |

## Audit disposition

| Finding | Phase 2C status |
|---|---|
| CODE-01, CODE-02 | Resolved within maintained Python. Settings have explicit validation and documented provenance. Ruff lint and format checks and mypy pass with scoped third-party exceptions |
| ARCH-01, TEST-01 | Matched lineage and atomic publication retained and verified. Deterministic GitHub Actions and CLI/API/dashboard smoke are in place. Linux remote execution awaits the normal workflow |
| ARCH-02 | Typed analytical and publication boundaries tightened. Broader graph-copy decisions and presentation caching remain optimization proposals |
| ENV-01 | Locked profiles passed locally. Linux, Apple Silicon and WSL require platform verification. Native Windows is unverified |
| ENV-02 | Dependency profiles and overlap documented. Declaration cleanup, wheel/CLI distribution and a locked notebook kernel await approval |
| SEC-01 | Routine loaders use validated inputs and do not deserialize the companion pickle. Trusted builder, migration and historical notebook boundaries are explicit |
| SEC-02 | 158 records across 20 affected locked packages assessed. Compatible patches and deployment review remain outstanding. Loopback-only application operation with trusted artifacts applies |
| SEC-03 | Ignore and retention rules established. Existing historical datasets and evidence were preserved |
| SEC-04 | OSM attribution and code metadata documented. The standalone code license and derived-data redistribution remain owner decisions |
| PERF-01 | Baseline and profiling evidence collected. Optimization work remains separate |

## Code and repository changes

- Development and documentation changed in `pyproject.toml`, `.pre-commit-config.yaml`, `.gitignore`, `README.md` and `doc/how-it-works.md`. Added `.github/workflows/ci.yml`, `AGENTS.md`, and the Phase 2C reports and evidence.
- Maintained applications and CLI work covered `scripts/apps/components.py`, the peak-hour demand page, all four experiment wrappers, and the new `scripts/ci_smoke.py`.
- Package changes covered Settings, assignment/KPI contracts, OD serialization, schema/readers/publication, matched runners, canonical graph validation, a small regular-file reader, and Ruff cleanup of helpers, network and scenario logic.
- Added `tests/test_settings.py` and extended artifact, graph and experiment tests. Presentation imports use one namespace. Existing tracked research, notebook/cache inputs, earlier reports and `uv.lock` were verified against the baseline.

The [file inventory](evidence/changed-files.tsv) identifies changes relative to the preserved Phase 2B working copy.

## Owner decisions and next scope

Approve a separate lock remediation change before any public service release. Confirm the code license and copyright holder, derived-data distribution permissions, and platform coverage for any supported public release. Consider profiling-backed optimizations under a separately approved performance scope. Phase 2D should assess application and map delivery, including CARTO terms and availability, attribution, fallback behaviour and browser verification. Continue using the validated Phase 2A/2B numerical and artifact boundaries.

## Verification reports

- [Code quality and typing](02-code-quality-and-typing.md) · [Settings inventory](03-configuration-management.md) · [Locked environments](04-environment-and-dependencies.md)
- [Advisory triage](05-security-and-advisory-triage.md) · [Dependency approval proposal](06-dependency-remediation-proposal.md)
- [Continuous integration](07-continuous-integration.md) · [Regression results](08-regression-testing-results.md)
- [Performance profile](09-performance-profile.md) · [Repository standards and licensing](10-repository-hygiene-and-standards.md) · [End-to-end replay](11-end-to-end-validation.md)
