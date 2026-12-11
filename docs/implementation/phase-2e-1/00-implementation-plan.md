# Phase 2E.1 implementation plan

The starting point is `main` at `49231dd`, with the verified Phase 2E changes already in the working tree. The starting lock SHA-256 is `24bae674514b764b26719bbcdbab1b6f3b875211ebfca27a660404fede9de9c7`. Before resolving candidates, the manifest and lock were copied together to private scratch storage and the starting diff was recorded. The Phase 2E regression and scientific evidence is the comparison baseline.

1. Query the current PyPI advisory service with the Phase 2E scanner and marker profiles. Cross-reference advisory aliases, ranges and severity with the retained evidence and current OSV metadata.
2. Evaluate Pillow with Streamlit, Starlette with FastAPI, and Virtualenv with Filelock on copies of the verified starting lock. Select the smallest fixed changes supported by upstream constraints, the project and Intel macOS. Treat any new dependencies as part of the group review.
3. Require targeted uv resolution, locked installation, dependency consistency, relevant existing tests, application or hook smoke tests, and a comparable advisory scan for each group. Keep any accepted group when a different group fails. If framework constraints couple groups, test the shared change explicitly and record its package and runtime implications.
4. Verify the combined lock through the full and fast regression suites, original coverage targets, lint, formatting, expanded typing, artifact read-back, both offline reference baselines and eight matched cases, and loopback browser checks. The canonical July graph and the Phase 2E numerical and publication contracts are the acceptance reference.
5. Apply only the verified dependency pair to the working tree. Rehearse exact restoration of the Phase 2E pair from a paired reverse patch or a saved backup. Retain the existing loopback, trusted-input and cache restrictions.

[Phase 2E scientific evidence](../phase-2e/05-scientific-compatibility-verification.md) · [Phase 2E advisory register](../phase-2e/evidence/after-register.tsv) · [Phase 2E dependency review](../phase-2e/04-dependency-change-register.md)
