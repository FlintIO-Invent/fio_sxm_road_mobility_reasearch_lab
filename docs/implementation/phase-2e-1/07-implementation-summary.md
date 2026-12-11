# Phase 2E.1 implementation summary

The residual dependency review evaluates the Pillow/Streamlit, Starlette/FastAPI and Virtualenv/Filelock upgrade paths on the verified Phase 2E lock. Fresh assessment found 114 records across four distributions. The candidate scan found zero records across the same profile and platform contexts. This closes the known findings from the comparable scan. Keep the services on loopback and use owner-controlled research artifacts and private developer caches.

The dependency changes are in `pyproject.toml` and `uv.lock`. One selector in `scripts/apps/executive.py` restores the original sidebar contrast after a markup change in the new Streamlit. Environment documentation links to the new verification, and this phase records the acceptance evidence and a tested exact restore to the earlier Phase 2E pair. Historical research and Phase 2E evidence are preserved.

Both synthetic baselines and all eight matched case rows reproduced Phase 2E exactly. The final full suite passed 111 tests with 81.67% statement coverage. The local CI-equivalent run passed 110 tests and the CLI, API, dashboard and publication smoke checks. Expanded mypy, Ruff lint and formatting passed. [Verification detail](05-scientific-and-application-verification.md)

Proceed to Phase 2F after the owner reviews the dependency diff and compatibility results. Keep any public deployment decision separate and repeat the advisory scan before changing the exposure of either service. The authorized scope ends with this review.

[Plan](00-implementation-plan.md) · [Pillow and Streamlit](01-pillow-streamlit-compatibility.md) · [Starlette and FastAPI](02-starlette-fastapi-compatibility.md) · [Virtualenv and Filelock](03-virtualenv-filelock-compatibility.md) · [Change register and rollback](04-dependency-change-register.md) · [Scientific and application verification](05-scientific-and-application-verification.md) · [Security assessment](06-final-security-assessment.md)
