"""Deterministic static traffic assignment with demand and solver diagnostics."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache, partial
from numbers import Integral
from typing import Any, Literal

import networkx as nx

from sxm_mobility.assignment.bpr import finite_value, travel_time
from sxm_mobility.demand.contract import DemandAccounting, Node, ODRow, account_demand

type Link = tuple[Node, Node, int]
type SolverStatus = Literal["converged", "iteration_limit", "fixed_iterations", "no_served_demand"]
type LinkRecord = tuple[Node, Node, int, dict[str, Any]]


@dataclass(frozen=True)
class SolverConfig:
    max_iterations: int = 30
    alpha: float = 0.15
    beta: float = 4.0
    tolerance: float | None = 0.01

    def __post_init__(self) -> None:
        if type(self.max_iterations) is not int or self.max_iterations < 1:
            raise ValueError("max_iterations must be a positive integer")
        finite_value(self.alpha, "alpha")
        finite_value(self.beta, "beta", positive=True)
        if self.tolerance is not None and finite_value(self.tolerance, "tolerance") >= 1:
            raise ValueError("tolerance must be less than 1")


@dataclass(frozen=True)
class SolverDiagnostics:
    iterations: int
    status: SolverStatus
    converged: bool
    relative_gap: float
    system_cost_veh_seconds_per_hour: float
    shortest_path_cost_veh_seconds_per_hour: float
    max_node_residual_vph: float
    balance_tolerance_vph: float


@dataclass(frozen=True)
class AssignmentResult:
    graph: nx.MultiDiGraph
    demand: DemandAccounting
    diagnostics: SolverDiagnostics


def _node_order(node: Node) -> tuple:
    return type(node).__name__, node


def _is_closed(attrs: dict) -> bool:
    closed = attrs.get("closed", False)
    if type(closed) is not bool:
        raise ValueError(f"closed flag must be a boolean, got {closed!r}")
    return closed


def _ordered_edges(graph: nx.MultiDiGraph) -> list[LinkRecord]:
    if not isinstance(graph, nx.MultiDiGraph):
        raise ValueError("Assignment requires a directed multigraph")
    for _, _, key in graph.edges(keys=True):
        if not isinstance(key, Integral) or isinstance(key, bool):
            raise ValueError(f"Link keys must be integers, got {key!r}")
    return sorted(
        graph.edges(keys=True, data=True),
        key=lambda edge: (_node_order(edge[0]), _node_order(edge[1]), edge[2]),
    )


def _routing_graph(graph: nx.MultiDiGraph, links: list[LinkRecord]) -> nx.DiGraph:
    routing = nx.DiGraph()
    routing.add_nodes_from(sorted(graph, key=_node_order))
    routing.add_edges_from((u, v) for u, v, *_ in links)
    return routing


def _set_route_costs(routing: nx.DiGraph, active_links: list[LinkRecord]) -> None:
    for attrs in routing.edges.values():
        attrs["time"] = math.inf
    # Active links are sorted by (origin, destination, key), so the lowest key wins ties.
    for u, v, key, attrs in active_links:
        edge = routing[u][v]
        if attrs["time"] < edge["time"]:
            edge.update(time=attrs["time"], key=key)


def _load_shortest_paths(
    routing: nx.DiGraph, od: Sequence[ODRow], *, repeated_pairs: set[tuple[Node, Node]]
) -> tuple[dict[Link, float], float]:
    direct = partial(nx.bidirectional_dijkstra, routing, weight="time")
    search: Callable[[Node, Node], tuple[float, list[Node]]] = direct
    if repeated_pairs:
        # The cache belongs to this cost state only. Accumulate in original OD row order.
        memoized = cache(direct)

        def repeated_search(origin: Node, destination: Node) -> tuple[float, list[Node]]:
            find = memoized if (origin, destination) in repeated_pairs else direct
            return find(origin, destination)

        search = repeated_search
    auxiliary: dict[Link, float] = defaultdict(float)
    costs = []
    for origin, destination, demand in od:
        if demand == 0 or origin == destination:
            continue
        distance, path = search(origin, destination)
        costs.append(demand * distance)
        for u, v in zip(path, path[1:], strict=False):
            auxiliary[(u, v, routing[u][v]["key"])] += demand
    return dict(auxiliary), math.fsum(costs)


def _repeated_pairs(od: Sequence[ODRow]) -> set[tuple[Node, Node]]:
    seen: set[tuple[Node, Node]] = set()
    repeated = set()
    for origin, destination, demand in od:
        if demand == 0 or origin == destination:
            continue
        pair = origin, destination
        if pair in seen:
            repeated.add(pair)
        seen.add(pair)
    return repeated


def all_or_nothing_assignment(graph: nx.MultiDiGraph, od: Sequence[ODRow]) -> dict[Link, float]:
    """Assign every valid OD row on current costs. Unroutable inputs raise explicitly."""
    links = []
    for u, v, key, attrs in _ordered_edges(graph):
        if not _is_closed(attrs):
            time = finite_value(attrs.get("time", attrs.get("t0")), "link time", positive=True)
            links.append((u, v, key, {"time": time}))
    routing = _routing_graph(graph, links)
    served, _ = account_demand(graph, routing, od, allow_unserved=False)
    _set_route_costs(routing, links)
    return _load_shortest_paths(routing, served, repeated_pairs=_repeated_pairs(served))[0]


def relative_gap(system_cost: float, shortest_path_cost: float) -> float:
    system = finite_value(system_cost, "system cost")
    shortest = finite_value(shortest_path_cost, "shortest path cost")
    if math.isclose(system, shortest, rel_tol=1e-12):
        return 0.0
    if shortest > system:
        raise ArithmeticError("Shortest path cost exceeds the cost of feasible assigned flows")
    return (system - shortest) / system


def _check_flow_balance(
    graph: nx.MultiDiGraph, links: list[LinkRecord], served: Sequence[ODRow], total: float
) -> tuple[float, float]:
    expected: dict[Node, list[float]] = defaultdict(list)
    actual: dict[Node, list[float]] = defaultdict(list)
    for o, d, q in served:
        expected[o].append(q)
        expected[d].append(-q)
    for u, v, _, attrs in links:
        flow = attrs["flow"]
        actual[u].append(flow)
        actual[v].append(-flow)
    residual = max(
        (abs(math.fsum(actual[node]) - math.fsum(expected[node])) for node in graph), default=0.0
    )
    tolerance = max(1e-8, total * 1e-10)
    if residual > tolerance:
        raise ArithmeticError(
            f"Flow conservation residual {residual:.6g} veh/h exceeds {tolerance:.6g}"
        )
    return residual, tolerance


def solve_assignment(
    graph: nx.MultiDiGraph,
    od: Sequence[ODRow],
    config: SolverConfig,
    *,
    allow_unserved: bool = False,
) -> AssignmentResult:
    """Assign OD in place, with cold initialization and a final feasible-flow gap."""
    links = _ordered_edges(graph)
    active = []
    for u, v, key, attrs in links:
        if _is_closed(attrs):
            continue
        edge = (u, v, key)
        finite_value(attrs.get("t0"), f"edge {edge} t0", positive=True)
        finite_value(attrs.get("capacity"), f"edge {edge} capacity", positive=True)
        if "length" in attrs:
            finite_value(attrs["length"], f"edge {edge} length", positive=True)
        active.append((u, v, key, attrs))

    routing = _routing_graph(graph, active)
    served, accounting = account_demand(graph, routing, od, allow_unserved=allow_unserved)
    for *_, attrs in links:
        attrs.update(flow=0.0, time=attrs.get("t0") if not attrs.get("closed", False) else None)
    system_cost = shortest_cost = gap = 0.0
    iterations = 0
    status: SolverStatus = (
        "no_served_demand" if accounting.served_demand_vph == 0 else "iteration_limit"
    )
    if accounting.served_demand_vph > 0:
        repeated_pairs = _repeated_pairs(served)
        _set_route_costs(routing, active)
        auxiliary, shortest_cost = _load_shortest_paths(
            routing, served, repeated_pairs=repeated_pairs
        )
        for iterations in range(1, config.max_iterations + 1):
            step = 1.0 / iterations
            for u, v, key, attrs in active:
                flow = (1.0 - step) * attrs["flow"] + step * auxiliary.get((u, v, key), 0.0)
                attrs["flow"] = flow
                attrs["time"] = travel_time(
                    attrs["t0"], flow, attrs["capacity"], config.alpha, config.beta
                )
            # With alpha zero, BPR returns the initial free-flow cost at every iteration.
            if config.alpha:
                _set_route_costs(routing, active)
                auxiliary, shortest_cost = _load_shortest_paths(
                    routing, served, repeated_pairs=repeated_pairs
                )
            system_cost = math.fsum(attrs["flow"] * attrs["time"] for *_, attrs in active)
            gap = relative_gap(system_cost, shortest_cost)
            if config.tolerance is not None and gap <= config.tolerance:
                status = "converged"
                break
        if config.tolerance is None:
            status = "fixed_iterations"

    residual, balance_tolerance = _check_flow_balance(
        graph, links, served, accounting.served_demand_vph
    )
    diagnostics = SolverDiagnostics(
        iterations,
        status,
        status == "converged",
        gap,
        system_cost,
        shortest_cost,
        residual,
        balance_tolerance,
    )
    return AssignmentResult(graph, accounting, diagnostics)


def msa_traffic_assignment(
    G: nx.MultiDiGraph,
    od: Sequence[ODRow],
    iters: int = 30,
    alpha: float = 0.15,
    beta: float = 4.0,
) -> nx.MultiDiGraph:
    """Compatibility entry point for fixed-iteration callers with fully routable demand."""
    return solve_assignment(G, od, SolverConfig(iters, alpha, beta, tolerance=None)).graph
