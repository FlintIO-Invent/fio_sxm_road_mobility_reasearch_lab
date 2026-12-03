import json
import os
from pathlib import Path
import networkx as nx
import pandas as pd

base = Path(os.environ["SXM_DATA_DIR"]) / "processed"
graph = nx.read_graphml(base/"base/graph.graphml", node_type=int, edge_key_type=int, force_multigraph=True)
run = max((base/"runs").glob("baseline__*"))
od = pd.read_parquet(run/"od.parquet")
b = pd.read_parquet(run/"baseline_bottlenecks.parquet").iloc[0]
targets = [(int(row.destination), float(row.demand)) for row in od.itertuples() if graph.in_degree(int(row.destination)) == 1 and row.origin != row.destination]
destination, _ = max(targets, key=lambda row: row[1])
u, v, key = next(iter(graph.in_edges(destination, keys=True)))
o, d = int(od.iloc[0].origin), int(od.iloc[0].destination)
print(json.dumps([
 {"type":"IncreaseCapacity","name":"Invalid capacity fixture","u":int(b.u),"v":int(b.v),"key":int(b.key),"pct":-1},
 {"type":"IncreaseCapacity","name":"First ranked capacity link","u":int(b.u),"v":int(b.v),"key":int(b.key),"pct":.25},
 {"type":"Closure","name":"Only incoming link to a requested destination","u":u,"v":v,"key":key},
 {"type":"AddConnector","name":"Synthetic directed connector","u":o,"v":d,"length_m":1000,"speed_kph":40,"capacity_vph":900},
]))
