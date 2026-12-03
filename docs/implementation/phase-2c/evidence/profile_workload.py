"""Profile the pinned research workload without network-backed UI or OSM calls."""

import argparse
import cProfile
import importlib.metadata
import json
import os
import platform
import pstats
import resource
from functools import partial
from pathlib import Path
from time import perf_counter, process_time

from apps.components import make_network_figure

from sxm_mobility.assignment.msa import SolverConfig, solve_assignment
from sxm_mobility.config import settings
from sxm_mobility.demand.contract import validate_od
from sxm_mobility.demand.od_generation import generate_od_weighted_total, scale_od
from sxm_mobility.experiments import run_baseline
from sxm_mobility.experiments.artifact_schema import BOTTLENECKS
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.network.build_graph import build_reference_graph
from sxm_mobility.network.bundle import load_graph_bundle, write_graph_bundle
from sxm_mobility.scenarios.catalog import (
    Closure,
    IncreaseCapacity,
    apply_connector,
    propose_connector_near_edge,
)

parser = argparse.ArgumentParser()
parser.add_argument("fixture_root", type=Path, help="Phase 2B/2C data root with a 25k baseline")
parser.add_argument("new_root", type=Path, help="Fresh folder for builds and the profiled baseline")
parser.add_argument("--repeat", type=int, default=3)
args = parser.parse_args()
assert not args.new_root.exists()
fixture = ArtifactRepository(args.fixture_root)
baseline = next(r for r in fixture.published("baseline") if r.manifest.total_demand_vph == 25000)
graph = fixture.graph_for(baseline)
od, od_id = fixture.demand_for(baseline, graph)
config = SolverConfig(**baseline.manifest.analysis["solver_config"])
short_config = SolverConfig(5, config.alpha, config.beta, tolerance=None)
measurements = {}
solver_outcomes = {}


def timing(label, function, *, count=1, capture=False):
    rows = measurements.setdefault(label, [])
    results = None
    for _ in range(count):
        profile = cProfile.Profile() if capture else None
        start, cpu = perf_counter(), process_time()
        results = profile.runcall(function) if profile else function()
        row = {
            "wall_s": perf_counter() - start,
            "cpu_s": process_time() - cpu,
            "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * (1 if os.uname().sysname == "Darwin" else 1024),
        }
        if profile:
            profile_name = args.new_root / (label.replace(" ", "-") + ".prof")
            profile.dump_stats(str(profile_name))
            stats = pstats.Stats(profile)
            selected_names = (
                "bidirectional_dijkstra",
                "_load_shortest_paths",
                "travel_time",
                "_set_route_costs",
                "account_demand",
                "relative_gap",
                "_check_flow_balance",
                "build_reference_graph",
                "add_freeflow_time_and_capacity",
                "canonicalize_graph",
                "_model_id",
                "sha256_file",
                "validate_staged",
                "validate_baseline",
                "_validate_bundle",
                "read_table",
                "allocate_lock",
                "replace",
                "rename",
                "capture_graph",
                "collect_provenance",
                "_record",
                "_verified_bytes",
                "_bundle_bytes",
                "open_regular_file",
                "publish",
            )
            row["profile"] = [
                {"function": name, "calls": v[1], "self_s": v[2], "inclusive_s": v[3]}
                for (_, _, name), v in stats.stats.items()
                if name in selected_names
            ]
        rows.append(row)
    return results


def solve_case(name, graph, rows):
    def perform():
        result = solve_assignment(graph.copy(), rows, short_config, allow_unserved=True)
        solver_outcomes[name] = {
            "iterations": result.diagnostics.iterations,
            "status": result.diagnostics.status,
            "gap": result.diagnostics.relative_gap,
            "unserved_vph": result.demand.unserved_demand_vph,
        }

    timing(name, perform)


args.new_root.mkdir()
for attempt in range(2):

    def build():
        return build_reference_graph(
            Path("notebooks/cache"),
            "Sint Maarten",
            "drive",
            settings.default_speed_kph,
            settings.default_capacity_vph_per_lane,
        )

    raw, provenance = timing("cached OSM build", build, capture=attempt == 1)
    base = args.new_root / f"build-{attempt}" / "processed" / "base"
    timing(
        "canonical bundle write and verify",
        partial(write_graph_bundle, raw, base, provenance),
        capture=attempt == 1,
    )
timing("bundle load validate", lambda: load_graph_bundle(base), count=args.repeat)
timing("generate OD", lambda: generate_od_weighted_total(graph.graph), count=args.repeat)
timing("validate OD", lambda: validate_od(od, graph.graph), count=args.repeat)
timing("copy graph", graph.graph.copy, count=args.repeat)
nodes = timing("read graph nodes", lambda: fixture.graph_nodes(baseline), count=args.repeat)
edges = timing("read graph edges", lambda: fixture.graph_edges(baseline), count=args.repeat)
bottlenecks = timing(
    "read result table", lambda: fixture.table(baseline, BOTTLENECKS), count=args.repeat
)
first = bottlenecks.iloc[0]
u, v, key = map(int, (first.u, first.v, first.key))
capacity = IncreaseCapacity("Profile capacity", "", u, v, key, 0.25)
closure = Closure("Profile closure", "", u, v, key)
for label, case in [("capacity", capacity), ("closure", closure)]:
    modified = timing(label + " mutation", partial(case.apply, graph.graph), count=args.repeat)
    solve_case(label + " fixed 5 assignment", modified, od)
scaled = timing("demand scaling", lambda: scale_od(od, 0.8), count=args.repeat)
solve_case("demand fixed 5 assignment", graph.graph, scaled)
candidate = timing(
    "bypass candidate search",
    lambda: propose_connector_near_edge(
        graph.graph,
        nodes,
        u,
        v,
        k_hops=6,
        max_straight_m=1200,
    ),
    count=args.repeat,
)
bypass = graph.graph.copy()
timing("bypass mutation", lambda: apply_connector(bypass, candidate))
solve_case("bypass fixed 5 assignment", bypass, od)
timing("artifact discovery", fixture.published, count=args.repeat)
timing(
    "related experiment lookup",
    lambda: fixture.related(baseline, "demand_reduction"),
    count=args.repeat,
)
timing(
    "corridor dataframe join",
    lambda: bottlenecks.merge(edges, on=["u", "v", "key"]),
    count=args.repeat,
)
timing(
    "prepare figure",
    lambda: make_network_figure(edges, len(edges), bottlenecks=bottlenecks),
    count=args.repeat,
)
settings.data_dir = args.new_root / "build-1"
timing("profiled representative baseline", run_baseline.main, capture=True)
published = ArtifactRepository(settings.data_dir).published("baseline")[0]
assert published.manifest.inputs.graph.graph_id == graph.graph_id
assert published.manifest.inputs.od_id == od_id
assert published.manifest.analysis["kpis"] == baseline.manifest.analysis["kpis"]
print(
    json.dumps(
        {
            "operating_system": platform.platform(),
            "python": platform.python_version(),
            "versions": {
                package: importlib.metadata.version(package)
                for package in (
                    "networkx",
                    "osmnx",
                    "pyarrow",
                    "pandas",
                    "shapely",
                    "streamlit",
                    "plotly",
                )
            },
            "graph_id": graph.graph_id,
            "nodes": len(graph.graph),
            "directed_edges": graph.graph.number_of_edges(),
            "od_id": od_id,
            "OD_rows": len(od),
            "unique_pairs": len({(o, d) for o, d, _ in od}),
            "unique_origins": len({o for o, _, _ in od}),
            "requested_demand_vph": baseline.manifest.total_demand_vph,
            "configuration": baseline.manifest.analysis["solver_config"],
            "baseline": published.manifest.analysis["solver_diagnostics"],
            "scenario_count": len(solver_outcomes),
            "scenario_outcomes": solver_outcomes,
            "measurements": measurements,
        },
        indent=2,
        allow_nan=False,
    )
)
