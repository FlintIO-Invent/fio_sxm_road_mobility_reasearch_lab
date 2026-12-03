# Phase 2A implementation plan

Work began on `main` at `5209fd1`, matching the local `origin/main` ref. Only Phase 1 audit documentation and evidence were present as untracked additions. The 12 reports and supporting probes were reviewed. No repository or ancestor `AGENTS.md` was present. The repository uses the conventions in `pyproject.toml`, its pre-commit configuration and the README.

The local `origin/develop` delta contains a notebook and exported research artifacts. It reproduces the historical 1,965-node GraphML and saved OD cohort and independently flags the incompatible pickle. Its convergence and demand-loss checks informed the plan. The audited branch and historical cohort remain separate from the Phase 2A reference.

| Work | Audit IDs | Implementation and acceptance |
| --- | --- | --- |
| Preserve reference behavior | DATA-01, TEST-01 | Capture existing pytest, Ruff, Black and mypy results in an archived checkout. Reuse the Phase 1 BPR, serial, parallel and disconnected checks as executable regressions. |
| Build and validate a canonical bundle | DATA-01, DATA-03, DATA-04 | Replay the July OSM cache offline, pin both raw files by checksum, normalize road, lane and speed attributes deterministically, validate all formats against one typed model fingerprint and repeat in separate processes. Use a new data root. |
| Validate OD and account for service | MOD-01, DATA-01 | Bind typed Parquet OD to the baseline graph and dataset identity. Separate input errors from legitimate scenario reachability loss. Persist row counts and demand rates by outcome. |
| Validate and instrument BPR/MSA | MOD-01, MOD-02 | Keep static BPR and successive averages. Start with zero flows, define tie handling and relative gap, verify conservation and expose convergence and fixed-iteration modes. |
| Persist correct KPIs | MOD-01, MOD-02, MOD-03 | Use served-demand denominators, null undefined averages, and separate total travel time from congestion delay. Persist an assigned link table and keep legacy column aliases where needed. |
| Require matched scenario inputs | MOD-03, MOD-04, ARCH-01 | Require a compatible baseline, explicit scenario definitions/effective settings, contextual warnings and per-case outcomes. Apply reductions to the exact parent OD. Keep the existing CLI and artifact layout. |
| Test and verify | TEST-01 | Run session-isolated unit and CLI regressions, repeated offline OSM builds, a 250-row, 25,000 veh/h reference and a bounded set of matched capacity, closure, connector and demand cases. Record the numerical outcomes and coverage. |

Full run publication and dashboard selection, empirical calibration and bypass feasibility stay outside Phase 2A. See the [Phase 1 scorecard](../../audits/repository-health/10-technical-health-scorecard.md).

## Completion record

All nine work packages were implemented and verified within the approved scope. The locked sample met the exploratory 1% gap tolerance, so the default 30-iteration cap was sufficient for the reference. The third offline replay verified the final implementation with another hash seed. The generic runner uses ranked bottlenecks and explicit connector definitions, and runs with incomplete or incompatible inputs fail before publishing an ordinary comparison. The historical notebook evidence was reviewed in place. [Implementation summary](07-implementation-summary.md) · [Verification](06-end-to-end-validation.md)
