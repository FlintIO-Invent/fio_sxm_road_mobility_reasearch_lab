# Phase 2B implementation plan

The working branch is `main` at `5209fd1`. Phase 2A exists as uncommitted source, tests and documentation. The pre-change workspace was copied to an isolated directory for the regression and static-analysis baseline. The Phase 1 and Phase 2A reports, notebook and CLI consumers, active loaders, tracked historical manifests and the Phase 2A run artifacts informed this plan. No repository or ancestor AGENTS.md was present.

| Work | Audit finding | Implementation and acceptance |
| --- | --- | --- |
| Versioned contracts | ARCH-01, ARCH-02, DATA-03 | Keep graph/OD and analytical schema v1. Add one versioned publication envelope and Arrow result contracts on the existing filenames. Validate inventory, schemas and lineage through one reader. |
| Lifecycle and publication | ARCH-01 | Run the four entry points in private same-volume staging. Assign UTC and UUID identities, validate before a directory rename, retain failure/abandonment diagnostics and test concurrent discovery. |
| Lineage and baseline lookup | DATA-03, ARCH-01 | Seal the exact graph snapshot with each baseline, bind OD and case records to it, and pin parent manifest digests and effective solver settings. Record source, configuration, runtime and code provenance. |
| Shared reader and recovery | ARCH-02, SEC-01, DATA-04 | Use a data-root-scoped repository, explicit status classifications, safe identifier resolution and typed GraphML. Preserve legacy findings and document an isolated trusted conversion. |
| Dashboard integration | UI-01, ARCH-01, ARCH-02 | Add a shared baseline selector and provenance strip. Use only validated related artifacts and handle unavailable or unusable references in the existing pages. |
| Configuration and architecture | CODE-01, ARCH-02 | Construct the repository at CLI/UI boundaries, preserve current modeling functions, centralize artifact paths and record effective settings. |
| Tests and verification | TEST-01, ARCH-01, ARCH-02 | Verify lifecycle, local atomicity, corruption, legacy classification, current and unrelated references, all four CLI families and all five dashboard pages in isolated roots. |

Phase 2A's mathematical implementations and model assumptions are the reference. The CARTO service, empirical calibration, engine optimization and deployment remain separate work.

## Completion record

The plan was completed on the working tree. The publication envelope uses a per-baseline graph snapshot so comparison commands can consume a prior baseline after the workspace base changes. The dashboard uses an explicit empty state for legacy-only data. Verified outcomes and scope limits are recorded in the [implementation summary](09-implementation-summary.md).
