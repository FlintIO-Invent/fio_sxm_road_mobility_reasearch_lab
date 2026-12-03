# Repository hygiene and standards

Audit findings SEC-03 and SEC-04. The [root AGENTS.md](../../../AGENTS.md) establishes project layout, supported commands, mathematical and interpretation rules, compatibility, artifact preservation and approval gates.

| Item | Retention and handling |
|---|---|
| Existing historical research | Preserve tracked graph and result files, the 22 historical run classifications and audit evidence. Keep historical publications distinct from sealed research |
| Pinned offline cache and fixtures | Preserve both pinned July cache files under `notebooks/cache/` and small deterministic fixtures needed by tests. Review additions for provenance, size, sensitivity, attribution and reproducibility |
| New graph and research outputs | Prefer an isolated `SXM_DATA_DIR` outside the checkout. Default `data/processed/base/` and `data/processed/runs/` ignore new files. An explicitly reviewed curated artifact in an ignored path needs targeted force-add. Existing tracked files remain tracked |
| Private diagnostic journals | Keep failed/interrupted journals with their isolated research root while diagnosing. Publish only reviewed, minimized evidence in a report. Owner chooses retention or disposal of raw diagnostic directories |
| Evidence | Track summaries, command logs, fixture specifications and small verification JSON/TSV under audit or implementation evidence. Keep bulky graphs, generated result sets, coverage data and binary profiler traces in isolated storage |
| Local tool outputs | Ignore env files, virtualenvs, Python and development caches, coverage, build outputs, local acquisition caches and diagnostic logs. A sanitized `.env.example` may be tracked if separately needed |

The package declaration says MIT. This Phase 2C working tree provides no standalone code license or confirmed copyright statement. The owner must confirm the intended license, holder and applicable year(s) before adding a LICENSE file. The README now attributes the road network to OpenStreetMap contributors and links ODbL terms. Keep attribution with maps and separately check redistribution terms for derived graph or database artifacts and external map tiles. [OpenStreetMap copyright and licensing](https://www.openstreetmap.org/copyright)
