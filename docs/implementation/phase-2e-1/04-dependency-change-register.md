# Dependency change register and rollback

The candidate uses targeted `uv lock --upgrade-package NAME==VERSION` selections. Project requirements raise the FastAPI and Streamlit floors. uv constraints record the fixed transitive floors. Other version changes follow the tested distributions' requirements. The scientific stack is preserved. The sole application change extends the existing sidebar foreground rule to the updated Streamlit selectbox markup.

| Group | Distribution | Phase 2E | Phase 2E.1 |
|---|---|---|---|
| API and shared ASGI | FastAPI | 0.128.0 | 0.133.0 |
| API and shared ASGI | Starlette | 0.50.0 | 1.3.1 |
| Dashboard | Streamlit | 1.54.0 | 1.66.1 |
| Dashboard and plotting | Pillow | 12.1.0 | 13.0.0 |
| Dashboard | itsdangerous | Absent | 2.2.0 |
| Dashboard | python-multipart | Absent | 0.0.31 |
| Developer | Virtualenv | 20.36.1 | 21.17.3 |
| Developer | Filelock | 3.20.3 | 4.4.2 |
| Developer | distlib | 0.4.0 | 0.4.3 |
| Developer | packaging | 25.0 | 26.3 |
| Developer | python-discovery | Absent | 1.6.1 |

Upstream Streamlit no longer requires Tornado 6.6.1, Blinker 1.9.0, Cachetools 6.2.4, GitPython 3.2.1, Tenacity 9.1.2 or toml 0.10.2. GitDB 4.0.12 and smmap 5.0.2 leave with GitPython. No other locked consumer requires these eight packages. The version delta covers eight upgrades, three additions and eight removals. [Exact lock delta](evidence/final-delta.json)

The API and developer groups were resolved independently from the Phase 2E pair. The dashboard group reused the API selections because Streamlit 1.66.1 adds Starlette as a core dependency. The final lock combines the three groups. No other locked distribution entry changed. [API trace](evidence/api-check.txt) · [Dashboard trace](evidence/dashboard-check.txt) · [Developer trace](evidence/dev-check.txt) · [Combined resolution](evidence/final-lock.txt)

| Isolated lock | Targeted tests passed | Advisory records | Affected packages |
|---|---:|---:|---:|
| Phase 2E fresh scan | Previous full result is 111 | 114 | 4 |
| FastAPI and Starlette | 42 | 109 | 3 |
| Streamlit and Pillow with the API pair | 41 | 48 | 2 |
| Virtualenv and Filelock on Phase 2E | 45 | 66 | 2 |
| Combined | Full and fast verification | 0 | 0 |

## Restore the verified Phase 2E dependency pair

The Phase 2E lock SHA-256 is `24bae674514b764b26719bbcdbab1b6f3b875211ebfca27a660404fede9de9c7`. The Phase 2E.1 lock SHA-256 is `a0282fb43e4bc7052751a6861cd6dbba3c2fcc16c62a6b9206ae03091a127dc3`. Phase 2E was already in the working tree at the start of this phase, so restoring from `HEAD` would restore Phase 2D. The paired patch restores the Phase 2E versions and manifest bytes independent of Git history. Back up the current pair and check for unrelated edits before applying it.

```bash
backup="$(mktemp -d)"
cp pyproject.toml uv.lock "$backup/"
patch=docs/implementation/phase-2e-1/evidence/restore-phase-2e.patch
git apply --check "$patch" && git apply "$patch"
shasum -a 256 pyproject.toml uv.lock
uv lock --check
uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api --extra geo
uv pip check --python .venv/bin/python
```

Choose your normal extras and use the native PROJ prerequisites for geo. Use private, separate hook and Virtualenv caches when switching across Filelock major versions. The rollback restores the prior advisory exposure. [Paired rollback patch](evidence/restore-phase-2e.patch) · [Exact file digests](evidence/lock-digests.json) · [Isolated rollback rehearsal](evidence/rollback.txt)
