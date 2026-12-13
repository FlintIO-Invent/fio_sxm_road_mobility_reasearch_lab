"""Measure locked research operations in one process, with fresh runs for writers."""

import argparse
import importlib.metadata
import json
import resource
import shutil
from pathlib import Path
from platform import platform
from time import perf_counter, process_time

from apps.components import line_coordinates, network_figure, prepare_network
from apps.corridors import ranked_corridors
from benchmark_routing import fixtures

from sxm_mobility.assignment import msa
from sxm_mobility.assignment.metrics import assignment_kpis
from sxm_mobility.config import settings
from sxm_mobility.demand.contract import account_demand, od_fingerprint
from sxm_mobility.experiments import run_baseline
from sxm_mobility.experiments.artifact_schema import BOTTLENECKS
from sxm_mobility.experiments.reference import load_baseline_reference
from sxm_mobility.experiments.repository import ArtifactRepository


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    parser.add_argument("run_root", type=Path)
    parser.add_argument("--repetitions", type=int, default=5)
    args = parser.parse_args()
    repository = ArtifactRepository(args.fixture)
    measurements = {}

    def sample(name, operation, repeats=args.repetitions):
        rows = measurements.setdefault(name, [])
        result = None
        for _ in range(repeats):
            wall, cpu = perf_counter(), process_time()
            result = operation()
            rows.append(
                {
                    "wall_s": perf_counter() - wall,
                    "cpu_s": process_time() - cpu,
                    "process_peak_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                }
            )
        return result

    baselines = sample("discover_two_baselines", lambda: repository.published("baseline"))
    baseline = next(record for record in baselines if record.manifest.total_demand_vph == 25000)
    bundle = sample("graph_for", lambda: repository.graph_for(baseline))
    od, od_id = sample("demand_for_with_graph", lambda: repository.demand_for(baseline, bundle))
    sample("discover_all_five", repository.published)
    sample("related_demand", lambda: repository.related(baseline, "demand_reduction"))
    config = msa.SolverConfig(**baseline.manifest.analysis["solver_config"])
    settings.baseline_run = baseline.run_id
    sample("load_reference", lambda: load_baseline_reference(None, config, repository=repository))

    edges = sample("edges_for_display", lambda: repository.graph_edges(baseline))

    def graph_frames():
        if hasattr(repository, "graph_frames"):
            return repository.graph_frames(baseline)
        return repository.graph_nodes(baseline), repository.graph_edges(baseline)

    sample("paired_graph_frames", graph_frames)
    ranked = sample("ranked_table", lambda: repository.table(baseline, BOTTLENECKS))
    line_coordinates.cache_clear()
    prepared = sample("prepare_geometry", lambda: prepare_network(edges, ranked, top_n=15))
    figure = sample("local_svg_figure", lambda: network_figure(prepared))
    sample("tile_free_maplibre", lambda: network_figure(prepared, "MapLibre"))
    sample(
        "corridors",
        lambda: ranked_corridors(ranked, edges, baseline.manifest.analysis["kpis"]["delay"]),
    )
    payload = sample("serialize_svg_figure", figure.to_json)

    graph = bundle.graph
    links = msa._ordered_edges(graph)
    routing = msa._routing_graph(graph, links)
    sample(
        "reachability_and_accounting",
        lambda: account_demand(graph, routing, od, allow_unserved=True),
    )
    sample("graph_copy", graph.copy)
    sample("all_or_nothing", lambda: msa.all_or_nothing_assignment(graph, od))
    assigned = sample("canonical_solve", lambda: msa.solve_assignment(graph.copy(), od, config))

    short = msa.SolverConfig(max_iterations=2, tolerance=None)
    fixed = msa.SolverConfig(max_iterations=6, alpha=0, tolerance=None)
    sample("fixed_cost_six_iterations", lambda: msa.solve_assignment(graph.copy(), od, fixed))
    scaled = {}
    for name, rows in fixtures(graph, od):
        if name not in {
            "mostly-unique-500",
            "mostly-unique-1000",
            "mostly-unique-2500",
            "duplicate-2500",
            "shared-origin-2500",
        }:
            continue
        result = sample(
            f"{name}_two_iterations",
            lambda rows=rows: msa.solve_assignment(graph.copy(), rows, short, allow_unserved=True),
            repeats=2,
        )
        scaled[name] = {
            "od_id": od_fingerprint(rows, bundle.graph_id),
            "rows": len(rows),
            "pairs": len({(o, d) for o, d, _ in rows}),
            "origins": len({o for o, _, _ in rows}),
            "requested_vph": result.demand.requested_demand_vph,
            "served_vph": result.demand.served_demand_vph,
            "iterations": result.diagnostics.iterations,
        }
    disconnected = graph.copy()
    disconnected.remove_edges_from(list(disconnected.in_edges(od[0][1], keys=True)))
    closed = sample(
        "isolated_destination_two_iterations",
        lambda: msa.solve_assignment(disconnected.copy(), od, short, allow_unserved=True),
        repeats=2,
    )
    args.run_root.mkdir()
    shutil.copytree(repository.base_path, args.run_root / "processed" / "base")
    settings.data_dir = args.run_root
    sample("baseline_command_in_process", run_baseline.main, repeats=2)
    print(
        json.dumps(
            {
                "platform": platform(),
                "versions": {
                    p: importlib.metadata.version(p)
                    for p in ("networkx", "pyarrow", "pandas", "plotly", "streamlit")
                },
                "graph_id": bundle.graph_id,
                "od_id": od_id,
                "od_rows": len(od),
                "unique_pairs": len({(o, d) for o, d, _ in od}),
                "unique_origins": len({o for o, _, _ in od}),
                "demand_vph": assigned.demand.requested_demand_vph,
                "served_vph": assigned.demand.served_demand_vph,
                "solver_config": baseline.manifest.analysis["solver_config"],
                "iterations": assigned.diagnostics.iterations,
                "status": assigned.diagnostics.status,
                "gap": assigned.diagnostics.relative_gap,
                "kpis": assignment_kpis(assigned),
                "isolated_destination_unserved_rows": closed.demand.unserved_rows,
                "scaled": scaled,
                "figure_json_bytes": len(payload.encode()),
                "samples": measurements,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
