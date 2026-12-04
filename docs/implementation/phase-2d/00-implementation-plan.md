# Phase 2D implementation plan

The working tree started clean on `main` at `171cf68`. Phase 1 captured CARTO key watermarks, mobile usability constraints, fragile connector hover alignment and ambiguous aggregation. Phases 2A–2C added a sealed analytical reference, shared artifact validation and local CI. The fresh baseline passed 94 tests with 2,159 of 2,666 statements covered. Ruff lint, Ruff format and expanded mypy passed. Phase 2D uses a disposable copy of the two Phase 2C baselines and their matched publications.

| Finding | Planned scope and acceptance check |
|---|---|
| UI-01 | Preserve a single selected validated baseline. Exercise all pages and missing, corrupt, unmatched, legacy and unpublished data states without using historical results as current evidence. |
| UI-02 | Preserve design and navigation. Check 1440, 768 and 390 px layouts, compare keyboard controls and improve readings of ranked segments, outcomes and withheld metrics. |
| UI-03 | Replace deprecated traces. Assess provider requirements. Supply a tile-free MapLibre mode and an SVG mode for restricted browsers, with OSM attribution, data-driven extent, correct hover labels and component diagnostics. |
| ARCH-02 | Share validated geometry preparation and corridor presentation. Profile reads, WKT and figure creation while retaining checksum and lineage validation. |

Use headless Chrome on loopback, block external resources in controlled runs and retain before and after captures. Continue the security restrictions established in Phase 2C. Preserve the engine, sealed inputs, repository history, lock and prior evidence. External basemap activation requires an approved provider and terms. No traffic models, redesign, accounts, paid service, public release or deployment are in scope.
