"""Time the same sealed reference at the artifact, geometry and figure boundaries."""

import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

from sxm_mobility.experiments.artifact_schema import BASELINE, BOTTLENECKS
from sxm_mobility.experiments.repository import ArtifactRepository

parser = argparse.ArgumentParser()
parser.add_argument("data_root", type=Path)
parser.add_argument("--before", action="store_true")
args = parser.parse_args()
repository = ArtifactRepository(args.data_root)
summary = {}


def sample(label, operation, repetitions=3):
    data = []
    result = None
    for _ in range(repetitions):
        start, cpu = perf_counter(), process_time()
        result = operation()
        data.append({"wall_s": perf_counter() - start, "cpu_s": process_time() - cpu})
    summary[label] = data
    return result


entries = sample("discover_validate_baselines", lambda: repository.inspect(BASELINE))
baseline = next(
    r.record for r in entries if r.record and r.record.manifest.total_demand_vph == 25000
)
sample("find_matched_demand", lambda: repository.related(baseline, "demand_reduction"))
edges = sample("verify_load_graph_edges", lambda: repository.graph_edges(baseline))
ranked = sample("verify_load_ranked_table", lambda: repository.table(baseline, BOTTLENECKS))
if args.before:
    from apps.components import make_network_figure

    figure = sample(
        "prepare_geometry_and_figure",
        lambda: make_network_figure(edges, len(edges), bottlenecks=ranked, top_n=15),
    )
else:
    from apps.components import line_coordinates, network_figure, prepare_network
    from apps.corridors import ranked_corridors

    def prepare():
        return prepare_network(edges, ranked, top_n=15)

    sample("prepare_geometry_cold", prepare, 1)
    prepared = sample("prepare_geometry_warm", prepare)
    figure = sample("construct_svg_figure", lambda: network_figure(prepared))
    sample("construct_maplibre_figure", lambda: network_figure(prepared, "MapLibre"))
    sample(
        "ranked_corridor_summary",
        lambda: ranked_corridors(ranked, edges, baseline.manifest.analysis["kpis"]["delay"]),
    )
    summary["exact_wkt_cache"] = line_coordinates.cache_info()._asdict()
payload = sample("figure_serialization", figure.to_json)
summary["figure_json_bytes"] = len(payload.encode("utf-8"))
summary.update(baseline_id=baseline.run_id, roads=len(edges), ranked_sample=len(ranked))
print(json.dumps(summary, indent=2))
