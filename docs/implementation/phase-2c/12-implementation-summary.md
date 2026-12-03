# Phase 2C implementation summary

Phase 2C strengthens repository verification, typing, environment configuration and artifact handling. The fresh July replay preserves the reference graph, synthetic OD and validated numerical outcomes. Relevant scope and the original measurements are in the [implementation plan](00-implementation-plan.md) and [engineering baseline](01-engineering-baseline.md).

| Engineering check | Before | Phase 2C |
|---|---:|---:|
| Full tests | 72 | 94 |
| Statement coverage | 80.21% | 80.98% |
| Ruff diagnostics / formatting differences | 12 / 8 | 0 / 0 |
| Expanded mypy | 56 preliminary errors | 0 across 64 files |
| Fast CI-equivalent tests | No workflow | 93 passed plus CLI, API and dashboard smoke |

## Acceptance review

The recorded full and fast runs, loopback smoke, publication replay and profiles were recovered from the isolated Phase 2C workspace. The remaining verification used those artifacts, a direct read-back against Phase 2B, and fresh static checks on the working tree.

| Work package | Classification | Acceptance evidence and limitations |
|---|---|---|
| 0. Establish context | Completed and verified | Branch and pre-change work preserved. Fresh tests, coverage, lint, typing, advisory and timing baselines are recorded |
| 1. Code quality and maintainability | Completed and verified | Locked Ruff lint and formatting are clean. Pre-commit uses the same checks. Existing maintained entry points pass |
| 2. Static typing and contracts | Completed with limitations | Maintained core, CLI and presentation pass mypy. Expanded checks cover 64 files. External libraries with incomplete stubs retain narrow import exceptions and runtime contract validation |
| 3. Configuration management | Completed and verified | Active variables, consumers, defaults and manifest provenance documented and tested. Invalid settings fail before the affected CLI publishes |
| 4. Environments and dependency architecture | Completed with limitations | Core, geo, dashboard, API, dev, notebook libraries and combined profiles verified on Intel macOS. Ubuntu CI, Apple Silicon, WSL and a fully locked notebook kernel need verification |
| 5. Security and advisory triage | Completed with limitations | Profile-based advisory register and trusted-root hardening verified. Locked package fixes require approval. Loopback-only applications and approved local artifacts remain required |
| 6. Continuous integration | Completed with limitations | GitHub Actions configured and syntax checked. Local equivalent and CLI, API and dashboard smoke passed. Remote Ubuntu execution remains unverified |
| 7. Regression coverage | Completed and verified | 94 full tests and 80.98% statement coverage on the original targets, including prior analytical and publication tests |
| 8. Performance profiling | Completed with limitations | Three uninstrumented runs per phase, instrumented attribution and repeated dashboard checks. Timings describe one host and one cohort. Algorithmic changes are deferred by scope |
| 9. Repository hygiene and licensing | Completed with limitations | Ignore rules and retention policy verified. Existing research and audit records preserved. Code licensing and derived-data distribution await owner confirmation |
| 10. Persistent development guidance | Completed and verified | Root AGENTS.md records required checks, scientific boundaries, retention and approval gates |
| 11. End-to-end verification | Completed and verified | Isolated July graph, two baselines, three matched experiment batches and private failure paths. Analytical results compared with Phases 2A and 2B |
| 12. Documentation | Completed and verified | All 13 reports, supporting evidence, README and developer guide are present |

All required Phase 2C acceptance checks were completed locally. The two baseline publications and eight matched cases reproduce the Phase 2B analytical tables exactly, with fresh run IDs and valid parent links. The specified Phase 2A cases pass the numerical cross-check. [Final local verification](evidence/final-checks.txt) Lock remediation, license selection, remote rollout, Phase 2D and optimization implementation are deferred by scope or await approval.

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
