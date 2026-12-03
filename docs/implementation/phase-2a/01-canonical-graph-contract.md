# Canonical graph contract

## Source and study boundary

DATA-01, DATA-03 and DATA-04 identified that the February display tables and July compute pickle came from different snapshots, and that repeating the same replay changed capacity on some links.

The reference build uses the newest tracked suitable snapshot, the July OSM cache under `notebooks/cache/`. Its Overpass base timestamp is **July 18, 2026 at 01:23:13 UTC**. Phase 1 reproduced the July pickle's 1,961-node, 4,419-edge topology. The earlier February table/GraphML research cohort remains useful for historical comparisons. The reference maintains the archived Nominatim boundary for the place query `Sint Maarten` and the `drive` filter. The area was not expanded.

| Response | Checked-in SHA-256 |
| --- | --- |
| Nominatim `2bea6e32b2153b4b162dfca3b5ab0378f3aa32d6.json` | `60f81f38e5939c8658195fad189ab89cd41b1102fc5c0b96420c1ae4037a7279` |
| Overpass `f3b8109c188590149f1fd25923fb7022512e9ac6.json` | `b24a175105b304b394abe871f2ed608fcdf29ea71c3575b03857d8e759626101` |

The CLI verifies the bytes, replays only these two responses in a temporary cache, and disables OSMnx DNS setup and live HTTP for that replay. OSMnx 2.0.7 simplifies the driving network and the builder keeps its largest strongly connected component. The manifest identifies the source, both checksums, CRS, model normalization policies, and effective processing settings. [Reference builder](../../../src/sxm_mobility/network/build_graph.py)

## Canonical representations

| Item | Contract |
| --- | --- |
| Node | Positive signed 64-bit OSM node ID with finite longitude and latitude in EPSG:4326. `nodes.parquet` carries `node_id` and a validated matching `osmid` alias. |
| Directed multiedge | `(u, v, key)`, with parallel keys reissued from zero in a stable order based on OSM way ID, geometry and raw normalized road tags. Both directions are represented explicitly when present. IDs are scoped to the graph fingerprint. |
| Geometry | Valid 2D EPSG:4326 LineStrings, serialized as WKT. An edge without OSM geometry uses its endpoint coordinates. |
| Model fields | Positive finite length (m), modeled speed (km/h), modeled lanes, capacity (veh/h) and `t0` (s). Check `t0 = 3.6 × length / speed`. Oneway is boolean, and the modeled road class and speed source are explicit. |
| CRS and identity | GraphML and pickle graph attributes carry EPSG:4326. Both Parquet schemas carry CRS and graph identity metadata. The graph ID is SHA-256 over ordered typed node and edge records plus schema version and CRS. |
| Bundle | `graph.graphml`, `graph.gpickle`, `nodes.parquet`, `edges.parquet`, and `graph-bundle.json` under `processed/base`. The manifest records all four artifact SHA-256 digests. |

A mixed speed tag uses the lowest recognized numeric limit, converting mph with 1.609344 km/h per mph. Untagged speed uses the median tagged speed of the modeled class, then the configured fallback of 40 km/h. Mixed lanes use the lowest positive whole count or one when tags are absent or unusable. Mixed road classes use the class with the lowest declared per-lane capacity and a lexical tie-break. This is deterministic and makes the assumptions visible. Capacity is modeled lanes times the class rate, with 900 veh/h/lane the default for classes outside the table. These are modeling proxies. [Attribute implementation](../../../src/sxm_mobility/network/attributes.py)

The writer validates all four files from a staging directory before reserving a new target. The manifest is written last. An existing base path is rejected. Readers verify all four digests and compare typed GraphML and Parquet node, link, geometry and model records. The writer checks the pickle round trip while it still controls the bytes. Simulation reads the typed GraphML from the validated bundle and checks the accompanying pickle digest. Full run publication, archival migration and authenticated artifact distribution are separate work. [Bundle implementation](../../../src/sxm_mobility/network/bundle.py)

## Configuration and verification

Set `SXM_DATA_DIR` to a fresh directory before running `scripts/build_graph.py`. The pinned build requires the `geo` extra and its native runtime prerequisites. `SXM_PLACE_QUERY` and `SXM_NETWORK_TYPE` must match the cached boundary and filter. `SXM_DEFAULT_SPEED_KPH` and `SXM_DEFAULT_CAPACITY_VPH_PER_LANE` are effective inputs and are recorded. Different fallback values can produce a different graph fingerprint.

The test suite verifies mixed tags, exact mph conversion, invalid attributes, incompatible files, CRS and stable typed round trips. Two actual isolated July builds used distinct Python hash seeds. See [end-to-end validation](06-end-to-end-validation.md).
