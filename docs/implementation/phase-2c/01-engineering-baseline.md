# Engineering baseline

Phase 2C started from the dirty Phase 2B working tree on `main` at `5209fd1`. The pre-change copy contained the Phase 1 audit, Phase 2A and Phase 2B reports and evidence, current source, CLI scripts, tests, notebooks, pinned inputs and development configuration. Its temporary environment and research roots were outside the checkout. The [Phase 1 roadmap](../../audits/repository-health/11-prioritized-improvement-roadmap.md) provides the audit IDs used in these reports.

| Fresh baseline check | Result |
|---|---|
| Full regression and original coverage scope | 72 passed, 8 Mapbox deprecation warnings, 54.91 s, 2,071/2,582 statements (80.2%) |
| Ruff 0.14.13 lint | 12 diagnostics, including CLI module-docstring placement, import sorting and one implicit `zip` truncation |
| Ruff formatting | 8 files needed formatting |
| Black 25.12.0 | 8 files needed formatting with the previous tool configuration |
| mypy 1.19.1 | 56 errors in 29 files before the duplicate `apps.executive` module stopped analysis |
| Lock and environment | uv 0.13.12 resolved 138 lock entries, with different installed subsets per profile |
| Fresh advisory scan | 158 matches in 20 packages across all applicable locked extras |
| July baseline CLI, uninstrumented | 27.78, 20.42 and 19.80 s wall, 23.04, 19.20 and 18.93 s user CPU, 200.2–201.0 MB process peaks |

Coverage uses `--cov=sxm_mobility --cov=scripts/apps`, as in the earlier audits. Tool checks use `ruff check src scripts tests`, `ruff format --check src scripts tests`, `black --check src scripts tests` and `mypy src scripts tests` before remediation. The pre-change full pytest command added `--cov-report=term-missing -o addopts=`. Fresh outputs are in [the evidence directory](evidence/). The test timing is a single run and the timed CLI included validation and publication.

Phase 1's nine tests, 21% coverage and 1.8/5 health score are historical context. Phase 2C uses reproducible check results and finding-level disposition in the [implementation summary](12-implementation-summary.md).
