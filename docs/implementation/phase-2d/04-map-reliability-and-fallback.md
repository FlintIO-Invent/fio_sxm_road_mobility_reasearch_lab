# Map reliability and fallback

Both spatial pages use **Local map** by default. It uses Plotly SVG and serves the graph and overlays from the running Streamlit application. The user can switch to **MapLibre** for a WebGL map canvas with a local white background. The graph, bottlenecks, connector choice, legends and underlying results stay tied to the same selected reference. The map appears with linked OSM attribution.

| Operating condition | Behavior |
|---|---|
| No external network, key absent, or tile requests blocked | Both available modes use local geometry and make no basemap requests. No provider-side tile failure can remove the road overlay. |
| WebGL unavailable or limited | Choose Local map. The default uses SVG and keeps pan, zoom, labels, overlay styling and tables. |
| MapLibre canvas fails in the browser | The explicit map mode control remains separate from the Plotly canvas. Browser-side failure is not by itself a reliable automatic Streamlit event. |
| Loopback Streamlit connection lost | Restore the local session before switching modes or accessing more research. The fallback removes the tile dependency and still requires the local server. |
| Invalid geometry | A warning gives the affected feature count and directs the user to local diagnostics and the supporting table. |

There is no external style setting, key or tile cache in this phase. Credential absence, rejection and restricted access are handled by removing the operational dependency. Future tile access stays subject to owner approval. [Provider assessment](02-mapping-provider-and-renderer-assessment.md) · [Browser evidence](10-browser-verification.md)
