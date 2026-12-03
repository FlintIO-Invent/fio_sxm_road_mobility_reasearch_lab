# Dashboard integration

The five existing Streamlit pages retain their navigation, cards, maps and visual theme. A sidebar selector lists validated baselines with their modeled demand, seed and run suffix. The selection stays in the shared Streamlit session across navigation. The page reference caption shows the full baseline ID, synthetic demand, requested/served/unserved rates and solver status/gap. An expander shows the graph and OD IDs and the OSM snapshot timestamp.

| Page | Reader integration |
| --- | --- |
| Executive Summary | Reads the selected baseline KPIs and matched corridor geometry. Shows strategy results only if they belong to the same baseline and have eligible comparison rows. |
| Network Performance | Joins ranked bottlenecks to the exact baseline's graph snapshot. Shows an explicit state when no ranked links exist. |
| Peak-Hour Demand | Loads the selected baseline's demand sweep and uses that baseline's actual delay. Plots available comparable levels and shows solver and demand details for the whole batch. Bounded sweeps can have different tested levels. |
| Network Improvements | Loads the matched bypass result and geometry table. Maps eligible comparisons on the baseline graph. Missing or invalid geometry/results stay out of the display. |
| Evidence & Limitations | Lists IDs and settings for the selected reference and its matched generic, demand and bypass analyses. Keeps the existing methodological context visible. |

The current data root may be empty or contain only legacy research. In that case the sidebar distinguishes legacy records from validated results and the result pages display an empty state. When a selected baseline becomes unavailable, the selector requests a new choice instead of silently swapping to another baseline. Related corrupt results with readable lineage are named and excluded. A corrupt manifest whose parent is unreadable is unmatchable and remains visible through repository inspection.

All five navigation routes and the two-baseline separation were exercised in local headless Chrome and in Streamlit AppTest. The existing CARTO tiles and Plotly Mapbox integration were left in place. The Mapbox deprecation warnings remain. Phase 2D owns basemap stabilization.

[Executive Summary](evidence/executive-summary.png) · [Network Performance](evidence/network-performance.png) · [Peak-Hour Demand](evidence/peak-hour-demand.png) · [Network Improvements](evidence/network-improvements.png) · [Evidence & Limitations](evidence/evidence-limitations.png) · [Unrelated baseline empty state](evidence/unrelated-baseline-empty.png)
