# Phase 2C implementation plan

The Phase 2B working tree on `main` at `5209fd1` was copied to temporary storage before code changes. The Phase 1 audit and Phase 2A/2B contracts and evidence establish the scientific and artifact reference. Fresh baseline checks returned 72 tests, 80% statement coverage, 12 Ruff diagnostics, eight Ruff formatting differences, and 56 mypy diagnostics before the duplicate dashboard module stopped checking. The first isolated representative baseline served the same 25,000 veh/h cohort and reached a relative gap of 0.9484%. Repeated timing and advisory exports use the untouched Phase 2B copy.

| Work package | Audit references | Scope and verification |
| --- | --- | --- |
| Quality and typing | CODE-02, ARCH-02 | Use locked Ruff as linter and formatter, unify dashboard import resolution, type maintained contracts, and document third-party boundaries. |
| Configuration | CODE-01 | Inventory active settings, validate process inputs and preserve defaults and provenance. |
| Environments and dependencies | ENV-01, ENV-02 | Verify locked profiles in isolation and document OS/native prerequisites. Keep declarations and lock versions unchanged. |
| Security | SEC-01, SEC-02 | Refresh advisories by profile, harden exact-byte graph and result reads and UI escaping, and write an approval-ready remediation plan. |
| CI and regression | TEST-01, ENV-01, ARCH-01 | Add GitHub Actions, fast offline tests, CLI plus local health smokes, negative security and configuration tests, and retain the original coverage targets. |
| Performance | PERF-01 | Measure canonical inputs on Phase 2B and Phase 2C, profile the main analytical and artifact boundaries, and rank proposed optimizations without implementing them. |
| Hygiene, licensing and standards | SEC-03, SEC-04 | Establish ignore and retention rules, record the owner's licensing decision, and add a concise AGENTS.md. |
| End-to-end and documentation | ARCH-01, TEST-01 | Verify a representative isolated baseline, bounded matched cases, sealed lineage and dashboard/API startup. Record limitations and approvals in 13 reports. |

High-risk advisories and license decisions are owner approval items. Current trust-boundary fixes do not claim package remediation or protection from a malicious owner of the research directory. No graph, demand, solver or comparative KPI assumptions change. Basemap replacement, broader optimization, distribution and empirical calibration remain outside this phase.
