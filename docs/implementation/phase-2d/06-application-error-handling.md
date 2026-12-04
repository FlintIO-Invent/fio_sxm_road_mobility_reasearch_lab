# Application error handling

Audit UI-01 and ARCH-02. The shared artifact reader still checks paths, structure, manifests, artifact hashes and parent lineage. The presentation shows a short diagnosis and disposition. Detailed path and parser errors are recorded in the local application log.

| Condition | Controlled outcome |
|---|---|
| No current baseline or only historical research | Sidebar explains that a validated baseline is required. Legacy baselines stay explicitly classified. Evidence & Limitations remains readable. |
| Selected baseline fails validation | Failed runs are excluded. The previously selected ID prompts selection of another validated baseline, with no cross-baseline fallback. |
| Unsupported schema, malformed manifest or missing inventory | Discovery excludes the invalid run and groups diagnostics into schema or restore/republish actions. |
| No compatible comparison or unavailable parent | Matched pages show a missing assessment. A malformed comparison without an identifiable parent cannot be matched. |
| Known matching manifest with bad checksum | The record is excluded with a visible checksum or parent reference warning. The reference and its other pages remain available. |
| Empty scenario batch | Shows an explicit zero-case state. The baseline remains active. |
| Failed or interrupted publication | Sidebar counts unpublished states and points to the private journal. Neither state becomes a valid result. |
| Post-validation graph or table failure | The affected component receives an empty view with a visible warning. Verified baseline metadata and independent evidence remain usable. |
| Unserved or unconverged result | A visible warning and case status accompany the result. Comparable benefit ranking excludes rows with withheld outcomes. |
| External basemap unavailable | Available modes render local geometry. The SVG mode handles a browser with disabled WebGL. |

The retained analytical tests exercise schema, checksums, path safety, missing manifests, parent compatibility and publication recovery. The new app tests cover empty ranked data, checksum changes after a prior rendered chart, fixed-iteration diagnostics and an empty generic run. [Regression checks](09-regression-testing-results.md) · [Browser screenshots and outcomes](10-browser-verification.md)
