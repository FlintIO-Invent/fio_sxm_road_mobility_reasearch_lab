# Browser verification

Local headless Chrome 150.0.7871.125, on Intel macOS, used the locked dashboard environment and a disposable copy of the Phase 2C publications. Browser routing denied non-loopback requests. All five pages were visited in each of three viewport sizes. The 25,000 veh/h reference persisted across navigation. Switching to the 18,000 veh/h reference showed the expected unmatched state. Both map modes showed the same road and overlay data. Keyboard arrow navigation changed the map mode. SVG also drew with WebGL2 disabled.

| Page | Desktop before / after | Mobile before / after |
|---|---|---|
| Executive Summary | [Before](evidence/before/1440-executive-summary.png) · [After](evidence/after/1440-executive-summary.png) | [Before](evidence/before/390-executive-summary.png) · [After](evidence/after/390-executive-summary.png) |
| Network Performance | [Before](evidence/before/1440-network-performance.png) · [After](evidence/after/1440-network-performance.png) | [Before](evidence/before/390-network-performance.png) · [After](evidence/after/390-network-performance.png) |
| Peak-Hour Demand | [Before](evidence/before/1440-peak-hour-demand.png) · [After](evidence/after/1440-peak-hour-demand.png) | [Before](evidence/before/390-peak-hour-demand.png) · [After](evidence/after/390-peak-hour-demand.png) |
| Network Improvements | [Before](evidence/before/1440-network-improvements.png) · [After](evidence/after/1440-network-improvements.png) | [Before](evidence/before/390-network-improvements.png) · [After](evidence/after/390-network-improvements.png) |
| Evidence & Limitations | [Before](evidence/before/1440-evidence-limitations.png) · [After](evidence/after/1440-evidence-limitations.png) | [Before](evidence/before/390-evidence-limitations.png) · [After](evidence/after/390-evidence-limitations.png) |

| Spatial workflow | Before with external network blocked | After |
|---|---|---|
| Ranked bottlenecks | [Legacy Mapbox](evidence/before/1440-network-performance-map.png) | [Local SVG](evidence/after/1440-network-performance-local.png) · [MapLibre](evidence/after/1440-network-performance-maplibre.png) · [Tablet](evidence/after/768-network-performance-local.png) · [Mobile](evidence/after/390-network-performance-local.png) |
| Indicative connection | [Legacy Mapbox](evidence/before/1440-network-improvements-map.png) | [Local SVG](evidence/after/1440-network-improvements-local.png) · [MapLibre](evidence/after/1440-network-improvements-maplibre.png) · [Tablet](evidence/after/768-network-improvements-local.png) · [Mobile](evidence/after/390-network-improvements-local.png) |
| Browser without WebGL2 | | [SVG fallback](evidence/after/webgl-disabled.png) |

A separate bounded bypass fixture provided four actual published case rows. Changing the selected concept changed the coordinates and the tooltip. One of the selections lacked convergence and carried a non-comparable label. The scientific closure diagnostics showed unserved trips. A disposable copy with a corrupt demand result produced a checksum warning and an unavailable assessment with no exception. [Connector hover](evidence/states/connector-hover.png) · [Unserved and withheld outcome](evidence/states/non-comparable-closure.png) · [Checksum failure](evidence/states/corrupt-comparison.png) · [Unmatched baseline](evidence/after/unmatched-baseline.png)

The before run recorded failures from the blocked legacy CARTO host. The current run made no external tile requests and showed no uncaught application exceptions. One font resource from `fonts.gstatic.com` was blocked, and ordinary fallback fonts rendered. There were no local HTTP errors in the matrix. No browser test contacted an external tile service. Firefox, Safari, native phones, assistive technologies and a live approved external provider remain unverified. [Before browser observations](evidence/before-browser.json) · [After browser observations](evidence/after-browser.json) · [State verification](evidence/browser-states.json)

## Reproduce locally

Open the five-page fixture using the locked dashboard and run the browser harness with the local Chrome and Playwright tooling. These scripts are separate from CI.

```bash
SXM_DATA_DIR="$TRUSTED_RESEARCH_ROOT" uv run --no-sync streamlit run scripts/streamlit_app.py --server.address 127.0.0.1 --server.port 18686
python docs/implementation/phase-2d/evidence/check_browser.py http://127.0.0.1:18686 "$CAPTURE_DIR"
```

The state harness takes one loopback URL backed by a copy containing a bounded matched bypass batch with multiple geometries, and a second loopback URL backed by a disposable copy with an intentionally invalid demand Parquet file. Never modify published research to reproduce this check. [Browser harness](evidence/check_browser.py) · [State harness](evidence/check_browser_states.py)
