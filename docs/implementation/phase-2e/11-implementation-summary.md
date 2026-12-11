# Phase 2E implementation summary

Phase 2E applies targeted dependency fixes and is ready for owner review. The fresh assessment reproduced Phase 2C's 158 records across 20 packages. The candidate reduces the scan to 87 records across four packages, with no new matching advisory. Three critical and 43 high matches were removed from the environment. All 111 existing tests passed. Statement coverage on the original targets is 81.60%. The work is constrained to source-checkout dependency metadata, the lock, documentation and evidence.

| Work package | Acceptance evidence |
|---|---|
| Baseline and inventory | Fresh verified lock, tests and profiles. Direct and transitive dependencies reviewed against maintained consumers. |
| Remediation | Four isolated groups with reviewed changes, locked installation, targeted tests, smoke checks and rescans. |
| Scientific and artifact compatibility | Rebuilt July graph and complete bounded matched cohort, exact read-back and preservation of older publication trust boundaries. |
| Application | Existing loopback dashboard and API checked. Five pages, maps, attribution and failure states verified in Chrome. |
| Environments and CI | Intel macOS CPython 3.12.16 verified locally. Ubuntu is the intended remote workflow. Optional platforms and notebook kernels remain outside executed coverage. |
| Security reassessment | Profile-based final scan and explicit remaining mitigations. Loopback and trusted-input restrictions remain. |
| Rollback and documentation | Paired rollback rehearsed from the original Git revision. Twelve reports and supporting evidence retained. |

## Changed files

`pyproject.toml` and `uv.lock` hold the bounded dependency changes. `README.md` and `doc/how-it-works.md` explain the updated local setup and remaining restrictions. Phase 2E reports and evidence capture the comparison and owner gates. Earlier phase documentation, code, tests, workflow, graph inputs, research outputs, and repository licensing were preserved.

## Owner review and Phase 2F

Keep the dashboard and API on loopback and keep all artifact and developer caches trusted. Review the controlled upgrade paths for Pillow/Streamlit and Starlette/FastAPI and the Virtualenv/Filelock toolchain separately. A public deployment still requires a security and deployment acceptance decision. No scientific calibration, algorithm optimization, external map provider or redesign work begins as part of this review.

[Fresh inventory](01-dependency-security-baseline.md) · [Change register](04-dependency-change-register.md) · [Scientific verification](05-scientific-compatibility-verification.md) · [Final security assessment](08-final-security-assessment.md) · [Rollback](10-lockfile-and-rollback-guide.md)
