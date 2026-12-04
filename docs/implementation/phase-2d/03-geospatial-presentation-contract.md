# Geospatial presentation contract

Audit UI-03 and ARCH-02. Pages use `ReferenceView` and the shared artifact repository to select the current sealed baseline, read its exact graph snapshot, and obtain matched tables. The connector geometry comes from the selected matched bypass publication and is filtered to its explicit case ID. The spatial layer receives already verified frames. Invalid checksums and wrong parents are excluded before plotting.

| Boundary | Contract |
|---|---|
| CRS and coordinates | The sealed manifest declares EPSG:4326. Supported WKT comprises valid, nonempty, finite two-dimensional LineStrings in longitude, latitude order, within geographic ranges. No projection library or web lookup is required for display. Other CRS or types produce diagnostics. |
| Roads and ranked segments | Road overlays retain directed `(u, v, key)` identity, including parallel edges. Ranked highlights use up to 15 published rows ordered by stored delay. The source segment lookup uses the selected graph and takes its geometry and road label. |
| Connectors | A matched case supplies straight-line plotted geometry. Labels and endpoint markers describe the schematic input and distance. The result table presents solver status and withheld outcome separately. |
| Hover | Each drawn point has its own label entry. A separator with null coordinates and null label breaks independent lines. Road text is escaped before the renderer interprets the tooltip markup. |
| Extent | Bounding longitude and latitude come from all valid roads and connector coordinates. The SVG view pads the ranges and corrects local x/y scale by the cosine of center latitude. The MapLibre initial zoom is conservative for narrow displays. |
| Errors | A malformed feature produces a user-visible count and a local log entry with its identity and error. Remaining valid roads can still be drawn. Unavailable network geometry leaves the page and its evidence table usable. |
| Semantics | Reported delay and flow/capacity come from published results. The renderer performs coordinate and label preparation only. |

Both visual modes consume the same geometry structure. Native SVG and MapLibre figures use the same labels and line break positions. [Implementation](../../../scripts/apps/components.py) · [Regression tests](../../../tests/test_map_presentation.py)
