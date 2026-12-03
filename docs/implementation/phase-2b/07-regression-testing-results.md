# Regression testing results

The pre-change checks used a temporary copy of the working tree, including the uncommitted Phase 2A implementation. Before and after used the locked CPython 3.12.16 geo environment on Intel macOS 12.7.6. The coverage targets remain `sxm_mobility` and `scripts/apps`.

| Check | Before Phase 2B | After Phase 2B |
| --- | --- | --- |
| Pytest | 52 passed in 28.06 s | 72 passed in 71.75 s |
| Statement coverage | 1,201 of 1,783 statements, 67% | 2,070 of 2,582 statements, 80% |
| Ruff | 15 diagnostics | 12 diagnostics |
| Black | 14 files would be reformatted | 8 files would be reformatted |
| Whole-repository mypy | 45 errors in 26 files before deeper checking | 56 errors in 29 files before deeper checking |
| Focused mypy | — | Passed on 11 artifact and experiment modules with third-party stubs excluded |

The new cases cover exclusive IDs and concurrency, duplicate-ID rejection, legal and illegal transitions, reader visibility at the rename boundary, missing and corrupt files, writing failures and abrupt subprocess exit, manifest version and checksum enforcement, path and symlink rejection, exact baseline/OD lineage, legacy classification and the trusted graph export. Streamlit AppTest verifies all five pages, an unrelated baseline, a corrupt sweep and the legacy empty state. Existing Phase 2A graph, demand, MSA, KPI and scenario tests passed.

```sh
python -m pytest --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing -o addopts=
ruff check --no-cache --statistics src scripts tests
black --check src scripts tests
mypy src scripts tests
mypy --ignore-missing-imports --follow-imports=silent src/sxm_mobility/experiments src/sxm_mobility/network/legacy.py
```

Whole-repository mypy still encounters missing third-party stubs and the inherited duplicate dashboard module import. The eight Plotly Mapbox deprecation warnings are from the existing map implementation. No dependency changes accompanied this work. [Regression suite](../../../tests/test_artifact_repository.py) · [Before pytest](evidence/before-tests.txt) · [After pytest](evidence/after-tests.txt) · [Before Ruff](evidence/before-ruff.txt) · [After Ruff](evidence/after-ruff.txt) · [Before Black](evidence/before-black.txt) · [After Black](evidence/after-black.txt) · [Before mypy](evidence/before-mypy.txt) · [After mypy](evidence/after-mypy.txt) · [Focused mypy](evidence/focused-mypy.txt)
