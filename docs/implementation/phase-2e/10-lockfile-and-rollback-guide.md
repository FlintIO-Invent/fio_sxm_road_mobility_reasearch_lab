# Lockfile review and rollback

Original release point `49231dd85f6d8ca85e2d902549481c2a4e6b8474` contains the complete Phase 2D source and dependency pair. Original lock SHA-256 is `34b8d49db81bf83cea7e6394963b0f25e1b2bc6679271151d464590269e49dd0`. Candidate SHA-256 is `24bae674514b764b26719bbcdbab1b6f3b875211ebfca27a660404fede9de9c7`. Work was resolved in isolation, with a matched snapshot of the two dependency files before each upgrade group.

Rollback is a deliberate replacement of only `pyproject.toml` and `uv.lock`. Save the current pair first. If the project manifest has unrelated unpublished edits, restore only its dependency changes or reconcile those edits with the archived original before making the replacement. Use another project environment directory to smoke-test the restored interpreter and installation.

```bash
old=49231dd85f6d8ca85e2d902549481c2a4e6b8474
backup="$(mktemp -d)"
cp pyproject.toml uv.lock "$backup/"
git show "$old:pyproject.toml" > "$backup/original.pyproject.toml"
git show "$old:uv.lock" > "$backup/original.uv.lock"
shasum -a 256 "$backup/original.uv.lock"
# After checking the files and retaining any unrelated edits:
cp "$backup/original.pyproject.toml" pyproject.toml
cp "$backup/original.uv.lock" uv.lock
uv lock --check
uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api --extra geo
uv pip check --python .venv/bin/python
uv run --no-sync python scripts/ci_smoke.py
```

The original lock was restored and synced in isolation. Its advisory exposure returns with the restored versions. Keep the existing loopback and trusted-input restrictions after any rollback. Research artifacts and source history are preserved by changing only the dependency pair. [Rollback rehearsal](evidence/rollback.txt) · [Exact dependency register](04-dependency-change-register.md)
