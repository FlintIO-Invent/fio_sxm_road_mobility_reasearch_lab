import math

import networkx as nx
import pytest

from sxm_mobility.assignment.bpr import bpr_time
from sxm_mobility.assignment.metrics import assignment_kpis, edge_metrics, top_bottlenecks
from sxm_mobility.assignment.msa import (
    SolverConfig,
    all_or_nothing_assignment,
    relative_gap,
    solve_assignment,
)
from sxm_mobility.demand.contract import (
    DemandInputError,
    read_bound_od,
    validate_od,
    write_bound_od,
)
from sxm_mobility.demand.od_generation import generate_od_weighted_total


def _serial():
    graph = nx.MultiDiGraph()
    graph.add_edge(1, 2, key=0, t0=60, capacity=100)
    graph.add_edge(1, 2, key=1, t0=120, capacity=1000)
    graph.add_edge(2, 3, key=0, t0=60, capacity=100)
    return graph


def test_preserved_serial_bpr_kpis_and_conservation():
    graph = _serial()
    graph[1][2][1].update(flow=1e7, time=1)
    result = solve_assignment(graph, [(1, 3, 100)], SolverConfig())
    assert result.diagnostics.iterations == 1
    assert result.diagnostics.status == "converged"
    assert result.diagnostics.relative_gap == result.diagnostics.max_node_residual_vph == 0
    assert graph[1][2][0]["flow"] == graph[2][3][0]["flow"] == 100
    assert graph[1][2][1]["flow"] == 0
    assert graph[1][2][0]["time"] == 69
    kpi = assignment_kpis(result)
    assert kpi["tstt"] == pytest.approx(13800 / 3600)
    assert kpi["delay"] == 0.5
    assert kpi["avg_travel_time_min"] == pytest.approx(2.3)
    assert kpi["avg_delay_min"] == pytest.approx(0.3)
    assert edge_metrics(graph)[0]["v_c"] == 1
    assert top_bottlenecks(graph)[0]["delay"] == 0.25


def test_parallel_equilibrium_limit_and_fixed_iteration():
    graph = nx.MultiDiGraph()
    graph.add_edge(1, 2, key=0, t0=60, capacity=100)
    graph.add_edge(1, 2, key=1, t0=70, capacity=100)
    od = [(1, 2, 200)]
    fixed = solve_assignment(graph.copy(), od, SolverConfig(30, tolerance=None))
    assert fixed.diagnostics.status == "fixed_iterations"
    assert not fixed.diagnostics.converged
    assert fixed.graph[1][2][0]["flow"] == pytest.approx(113.3333333333)
    assert fixed.diagnostics.relative_gap == pytest.approx(0.00618856089866)
    limit = solve_assignment(graph.copy(), od, SolverConfig(1, tolerance=1e-4))
    assert limit.diagnostics.status == "iteration_limit"
    assert limit.diagnostics.relative_gap == pytest.approx((40800 - 14000) / 40800)
    result = solve_assignment(graph, od, SolverConfig(300, tolerance=1e-4))
    assert result.diagnostics.status == "converged"
    assert graph[1][2][0]["flow"] == pytest.approx(114.676877, abs=0.02)
    assert result.diagnostics.max_node_residual_vph < 1e-9
    assert relative_gap(0, 0) == 0
    with pytest.raises(ArithmeticError):
        relative_gap(10, 11)


def test_deterministic_path_and_parallel_ties():
    links = [(1, 3, 0), (3, 4, 0), (1, 2, 6), (1, 2, 0), (2, 4, 0)]
    flows = []
    for edges in (links, reversed(links)):
        graph = nx.MultiDiGraph()
        for o, d, key in edges:
            graph.add_edge(o, d, key=key, t0=10, capacity=100)
        flows.append(all_or_nothing_assignment(graph, [(1, 4, 10)]))
    assert flows[0] == flows[1] == {(1, 2, 0): 10, (2, 4, 0): 10}


def test_repeated_pair_loading_preserves_ties_order_and_row_accounting(monkeypatch):
    graph = nx.MultiDiGraph()
    graph.add_nodes_from((1, 2, 3, 4, 5))
    for u, v, key in [(1, 3, 0), (3, 4, 0), (1, 2, 6), (1, 2, 0), (2, 4, 0)]:
        graph.add_edge(u, v, key=key, t0=10, capacity=1e17)
    demands = [(1, 4, 2.0**53), (2, 4, 1.0), (1, 4, 1.0), (1, 4, 1.0), (1, 2, 0.0), (1, 5, 5.0)]
    original = nx.bidirectional_dijkstra
    calls = []

    def count_search(routing, origin, destination, **kwargs):
        calls.append((origin, destination))
        return original(routing, origin, destination, **kwargs)

    monkeypatch.setattr(nx, "bidirectional_dijkstra", count_search)
    result = solve_assignment(
        graph, demands, SolverConfig(3, alpha=0, tolerance=None), allow_unserved=True
    )
    assert calls == [(1, 4), (2, 4)]
    assert result.diagnostics.iterations == 3
    assert result.diagnostics.status == "fixed_iterations"
    assert result.demand.requested_rows == 6
    assert result.demand.served_rows == 5
    assert result.demand.unserved[0].row == 5
    assert result.demand.unserved[0].reason == "unreachable"
    assert result.demand.unserved_demand_vph == 5
    assert result.demand.zero_demand_rows == 1
    assert graph[1][2][6]["flow"] == 0
    assert graph[1][3][0]["flow"] == 0
    assert graph[2][4][0]["flow"] == 2.0**53


def test_repeated_paths_are_searched_again_when_costs_change(monkeypatch):
    graph = nx.MultiDiGraph()
    graph.add_edge(1, 2, key=0, t0=60, capacity=10)
    graph.add_edge(1, 2, key=1, t0=70, capacity=100)
    original = nx.bidirectional_dijkstra
    keys = []

    def search(routing, origin, destination, **kwargs):
        keys.append(routing[origin][destination]["key"])
        return original(routing, origin, destination, **kwargs)

    monkeypatch.setattr(nx, "bidirectional_dijkstra", search)
    result = solve_assignment(graph, [(1, 2, 10)] * 4, SolverConfig(2, tolerance=None))
    assert keys[:2] == [0, 1]
    assert len(keys) == 1 + result.diagnostics.iterations
    assert graph[1][2][0]["flow"] == graph[1][2][1]["flow"] == 20


def test_closure_reports_unreachable_without_losing_served_flows():
    graph = _serial()
    graph[2][3][0].update(closed=True, capacity=0)
    od = [(1, 2, 100), (1, 3, 20), (3, 1, 0), (3, 3, 10)]
    with pytest.raises(ValueError, match="cannot route 1 OD rows"):
        solve_assignment(graph, od, SolverConfig())
    result = solve_assignment(graph, od, SolverConfig(), allow_unserved=True)
    assert (
        result.demand.requested_rows,
        result.demand.served_rows,
        result.demand.unserved_rows,
    ) == (4, 3, 1)
    assert (
        result.demand.requested_demand_vph,
        result.demand.served_demand_vph,
        result.demand.unserved_demand_vph,
    ) == (130, 110, 20)
    assert result.demand.unserved[0].row == 1
    assert result.demand.unserved[0].reason == "unreachable"
    assert result.demand.zero_demand_rows == result.demand.same_node_rows == 1
    assert result.diagnostics.max_node_residual_vph == 0
    assert assignment_kpis(result)["avg_travel_time_min"] == pytest.approx(69 * 100 / 110 / 60)
    assert next(row for row in edge_metrics(graph) if row["closed"])["v_c"] is None


def test_fully_unserved_and_zero_demand_have_null_averages():
    graph = nx.MultiDiGraph()
    graph.add_nodes_from([1, 2])
    for q in (0, 100):
        result = solve_assignment(graph.copy(), [(1, 2, q)], SolverConfig(), allow_unserved=True)
        assert result.diagnostics.status == "no_served_demand"
        assert result.diagnostics.relative_gap == 0
        assert result.demand.unserved_demand_vph == q
        assert assignment_kpis(result)["avg_delay_min"] is None
        assert assignment_kpis(result)["tstt"] == 0


@pytest.mark.parametrize("demand", [-1, float("inf"), float("nan"), "2", True, 10**400])
def test_invalid_demand_and_unknown_endpoints_are_reported(demand):
    with pytest.raises(DemandInputError) as caught:
        validate_od([(9, 8, demand), (1, False, 10)], _serial())
    assert {issue.reason for issue in caught.value.issues} == {
        "missing_origin",
        "missing_destination",
        "invalid_destination",
        "invalid_demand",
    }


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_iterations": 0},
        {"max_iterations": 1.2},
        {"alpha": -1},
        {"alpha": math.inf},
        {"beta": 0},
        {"beta": math.nan},
        {"tolerance": -1},
        {"tolerance": 1},
    ],
)
def test_invalid_solver_parameters(kwargs):
    with pytest.raises(ValueError):
        SolverConfig(**kwargs)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("capacity", 0),
        ("capacity", -1),
        ("capacity", math.inf),
        ("t0", math.nan),
        ("t0", 0),
        ("length", -1),
    ],
)
def test_invalid_active_links_are_rejected(field, value):
    graph = _serial()
    graph[1][2][0][field] = value
    with pytest.raises(ValueError, match=field):
        solve_assignment(graph, [(1, 3, 100)], SolverConfig())


def test_exact_bpr_values():
    assert bpr_time(60, 0, 100) == 60
    assert bpr_time(60, 100, 100) == 69
    assert bpr_time(60, 200, 100) == 204
    with pytest.raises(ValueError, match="capacity"):
        bpr_time(60, 100, 0)


def test_seeded_compatible_od_round_trip(tmp_path):
    graph = _serial()
    reordered = nx.MultiDiGraph()
    reordered.add_nodes_from(reversed(list(graph)))
    reordered.add_edges_from(reversed(list(graph.edges(keys=True, data=True))))
    od = generate_od_weighted_total(graph, 250, 25000, 42)
    assert od == generate_od_weighted_total(reordered, 250, 25000, 42)
    assert math.fsum(row[2] for row in od) == pytest.approx(25000)
    assert all(o != d for o, d, _ in od)
    path = tmp_path / "od.parquet"
    identity = write_bound_od(path, graph, "test-graph", od)
    assert read_bound_od(path, graph, "test-graph") == (od, identity)
    with pytest.raises(ValueError, match="identity or schema"):
        read_bound_od(path, graph, "other-graph")
    with pytest.raises(ValueError, match="at least one"):
        generate_od_weighted_total(graph, 0, 100)
    assert generate_od_weighted_total(graph, 0, 0) == []
