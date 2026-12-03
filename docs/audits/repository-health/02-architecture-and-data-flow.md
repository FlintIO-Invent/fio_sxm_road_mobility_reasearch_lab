# Architecture and data flow

The repository implements a file-based batch simulation engine and a separate, read-oriented Streamlit interface. Shared Python functions implement network augmentation, synthetic OD generation, assignment and scoring. Batch scripts orchestrate these functions using a singleton settings object and convention-based artifact paths. FastAPI provides a separate health route.

```mermaid
flowchart LR
    CFG["SXM_ environment settings and Python defaults"]
    OSM["Nominatim area and Overpass OSM roads"]
    CACHE["OSMnx JSON request cache"]
    BUILD["build_graph.py and OSMnx"]
    BASE["Base graph pickle, GraphML and node/edge Parquet"]
    OD["Seeded, road-weighted synthetic OD"]
    ASSIGN["NetworkX shortest paths + AoN + MSA + BPR"]
    KPI["TSTT, delay, edge v/c, bottlenecks"]
    BL["Baseline OD, KPI, bottlenecks and manifest"]
    EXP["Generic scenarios, demand sweep, bypass sweep"]
    RUN["Scenario result tables, optional details or geometry, manifest"]
    DASH["Five Streamlit pages"]
    HTTP["FastAPI /health"]
    CFG --> BUILD
    CFG --> OD
    CFG --> EXP
    OSM --> BUILD
    CACHE <--> BUILD
    BUILD --> BASE
    BASE --> OD
    BASE --> ASSIGN
    OD --> ASSIGN
    ASSIGN --> KPI
    KPI --> BL
    BASE --> EXP
    BL --> EXP
    EXP -->|"modified graph or OD"| ASSIGN
    KPI -->|"scenario scoring"| EXP
    EXP --> RUN
    BASE --> DASH
    BL --> DASH
    RUN -->|"demand and bypass artifacts"| DASH
```

## Execution trace

1. `scripts/build_graph.py` resolves settings and invokes `network.build_graph.build_graph`. OSMnx queries the place, downloads and simplifies the driving graph, calculates speed and travel time, and returns a directed multigraph. The package adds cost and capacity attributes, attempts to retain the largest strong component, and persists the graph in a Python pickle, GraphML and portable WKT-bearing Parquet. [Build wrapper](../../../scripts/build_graph.py#L29) · [network builder](../../../src/sxm_mobility/network/build_graph.py#L6) · [tabular export](../../../src/sxm_mobility/io/osm_ingest.py#L202)
2. Baseline reads the pickle, samples road-weighted OD with seeded random draws and saves the matrix. NetworkX routes each OD under the current link costs. Fixed-iteration MSA updates directional link flows, and BPR updates times. Baseline writes aggregate TSTT and delay, trip averages, top 50 edges and metadata. The assigned graph lives in memory. [Baseline](../../../src/sxm_mobility/experiments/run_baseline.py#L36) · [OD generation](../../../src/sxm_mobility/demand/od_generation.py#L50) · [MSA](../../../src/sxm_mobility/assignment/msa.py#L122)
3. Generic scenarios use the latest readable baseline KPI and OD, with a synthetic fallback. Capacity changes target the first configured number of edges, closure removes the first edge, and the prototype connector links the first and last node in graph order. The scenario runner scores each changed graph and writes scenario totals, deltas and serialized parameters. [Generic orchestration](../../../src/sxm_mobility/experiments/run_scenarios.py#L32) · [scenario runner](../../../src/sxm_mobility/scenarios/runner.py#L12)
4. Demand reduction reads saved baseline OD and reassigns it at the full level and eight fixed reductions. Bypass reads saved OD, bottleneck ranking and tabular network assets, computes a current reference assignment, proposes a schematic connector per bottleneck row and reassigns OD for each proposal. Bypass writes result and map geometry tables. [Demand runner](../../../src/sxm_mobility/experiments/run_demand_reduction.py#L28) · [bypass runner](../../../src/sxm_mobility/experiments/run_bottleneck_bypass.py#L114)
5. The router registers Executive Summary, Network Performance, Peak-Hour Demand, Network Improvements and Evidence & Limitations. The pages read the latest named folders for the requested experiment, cache Parquet by path and modification time, and assemble charts and maps from artifacts. There is no navigation route for the generic scenario results and no UI control that launches simulations. [Router](../../../scripts/streamlit_app.py#L9) · [overview artifact reads](../../../scripts/pages/home/1_overview.py#L35) · [map composition](../../../scripts/apps/components.py#L57)

## Boundaries and coupling

- The engine is usable as a modular Python batch core. OD, assignment, KPI logic and scenario graph mutations have callable boundaries independent of Streamlit. No circular import was identified in the application import graph. The main coupling is through the global settings singleton, shared mutable graph objects, filesystem naming, and DataFrame column conventions.
- `RunManifest` has no stable graph, parent, OD, settings or schema IDs. A minute-resolution folder is created before files are written. Readers consider directory names immediately, so failed or concurrent work can surface a partial run. Each page picks experiments independently, and may summarize different generations together. [Run manager](../../../src/sxm_mobility/experiments/run_manager.py#L22)
- The bypass runner and scenario catalog both derive connector characteristics. Several pages duplicate cache wrappers, run selection and KPI presentation. Config contains long UI label dictionaries and undeployed toggles alongside engine settings. Generic callers copy graphs before scenario objects copy them again. [Config](../../../src/sxm_mobility/config.py#L79) · [scenario loop](../../../src/sxm_mobility/experiments/run_scenarios.py#L125)
- Persistence is local file storage with JSON manifests and Parquet tables. OSMnx handles HTTP cache, Streamlit handles per-function dataframe caching, and the domain layer maintains no assignment-result cache or DB-backed service. The FastAPI route returns only a health status. [FastAPI app](../../../src/sxm_mobility/api/app.py#L5)

The current structure supports continued batch research once the graph, assignment, and artifact contracts are repaired. A larger web or job architecture depends on a concrete delivery need and validated result interfaces. See [ARCH-01, ARCH-02 and DATA-03](10-technical-health-scorecard.md).
