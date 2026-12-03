# Continuous integration

Audit findings TEST-01, ENV-01 and ARCH-01. The [GitHub Actions workflow](../../../.github/workflows/ci.yml) runs on push or pull request with read-only contents permissions, pinned setup actions, a pinned uv binary, and CPython 3.12.16 on Ubuntu 24.04. A single environment keeps the deterministic suite inexpensive. Intel macOS passed the Phase 2C local equivalent. Ubuntu is the intended GitHub runner.

The job checks the lock, installs the combined dev/dashboard/API environment and verifies dependency compatibility. It then runs Ruff lint and format checks, mypy, the fast coverage suite, and the [functional smoke](../../../scripts/ci_smoke.py). The smoke creates a disposable directed ring, runs the baseline and bounded scenario CLI processes, verifies the resulting graph and OD lineage and effective settings, polls both local health endpoints, and executes the dashboard script against the published baseline using Streamlit AppTest.

Run locally from the repository root.

```bash
uv lock --check
uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api
uv pip check --python .venv/bin/python
uv run --no-sync ruff check src scripts tests
uv run --no-sync ruff format --check src scripts tests
uv run --no-sync mypy
uv run --no-sync pytest -m 'not extended' --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing
uv run --no-sync python scripts/ci_smoke.py
actionlint .github/workflows/ci.yml
```

Extended verification uses a separately synchronized geo profile.

```bash
uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api --extra geo
uv run --no-sync pytest --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing
```

The extended replay uses the checked-in July OSM inputs and rejects outgoing acquisition. Neither workflow path requires CARTO or a live traffic dataset. Representative full-scale runs use the isolated [end-to-end commands](11-end-to-end-validation.md). The workflow was checked with actionlint 1.7.12. No remote workflow run was triggered or observed. [uv GitHub Actions guide](https://docs.astral.sh/uv/guides/integration/github/)
