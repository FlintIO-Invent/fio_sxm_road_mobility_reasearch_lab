"""Compare cached replays with the committed numerical and display artifacts."""
from pathlib import Path

import networkx as nx
import pandas as pd

from sxm_mobility.io.osm_ingest import load_gpickle

original = Path("data/processed/base")
tracked_graph = load_gpickle(original / "graph.gpickle")
tracked_edges = pd.read_parquet(original / "edges.parquet")
tracked_nodes = pd.read_parquet(original / "nodes.parquet")
identity = ["u", "v", "key"]
reference = tracked_edges.set_index(identity).sort_index()

for name in ("cache-build-root", "cache-build-notebook"):
    base = Path(name, "processed/base")
    graph = load_gpickle(base / "graph.gpickle")
    nodes = pd.read_parquet(base / "nodes.parquet")
    edges = pd.read_parquet(base / "edges.parquet")
    graphml = nx.read_graphml(base / "graph.graphml")
    actual = edges.set_index(identity).sort_index()
    common = reference.index.intersection(actual.index)
    print(name, len(graph), graph.number_of_edges(), "WCC/SCC",
          nx.number_weakly_connected_components(graph), nx.number_strongly_connected_components(graph))
    print("internal bundle key sets match",
          set(graph) == set(nodes.node_id) == {int(n) for n in graphml},
          set(graph.edges(keys=True)) == set(actual.index) ==
          {(int(o), int(d), int(k)) for o, d, k in graphml.edges(keys=True)})
    print("matches tracked pickle keys", set(graph) == set(tracked_graph),
          set(graph.edges(keys=True)) == set(tracked_graph.edges(keys=True)))
    print("matches tracked Parquet keys", set(graph) == set(tracked_nodes.node_id),
          actual.index.equals(reference.index))
    print("distribution of common edge differences", len(common),
          {key: float((actual.loc[common, key] - reference.loc[common, key]).abs().max())
           for key in ("length", "speed_kph", "capacity", "t0")})

    if set(graph.edges(keys=True)) == set(tracked_graph.edges(keys=True)):
        print("compared with tracked pickle model attributes",
              {attr: (sum(data[attr] != tracked_graph[u][v][k][attr] for u, v, k, data in graph.edges(keys=True, data=True)),
                      max(abs(data[attr]-tracked_graph[u][v][k][attr]) for u, v, k, data in graph.edges(keys=True, data=True)))
               for attr in ("length", "speed_kph", "capacity", "t0")})

cold = pd.read_parquet("cache-build-root/processed/base/edges.parquet").set_index(identity).sort_index()
warm = pd.read_parquet("cache-build-warm/processed/base/edges.parquet").set_index(identity).sort_index()
print("same root-cache replay, keys match", cold.index.equals(warm.index))
for attr in ("length", "speed_kph", "capacity", "t0", "highway", "lanes"):
    same = cold[attr].eq(warm[attr])
    print("same root-cache replay", attr, "changed rows", int((~same).sum()))
