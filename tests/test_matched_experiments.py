import json
from dataclasses import replace

import networkx as nx
import pandas as pd
import pytest

from sxm_mobility.config import settings
from sxm_mobility.experiments import run_baseline, run_demand_reduction, run_scenarios
from sxm_mobility.experiments.reference import load_baseline_reference, solver_from_settings
from sxm_mobility.experiments.run_manager import (
    base_dir,
    latest_run,
    read_manifest,
    scenarios_path,
    solution_experiment_path,
)
from sxm_mobility.network.attributes import add_freeflow_time_and_capacity
from sxm_mobility.network.bundle import write_graph_bundle


@pytest.fixture
def reference(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "od_n_pairs", 24)
    monkeypatch.setattr(settings, "od_total_demand_vph", 60)
    graph = nx.MultiDiGraph(crs="EPSG:4326")
    graph.add_node(1, x=-63.1, y=18.0)
    graph.add_node(2, x=-63.12, y=18.0)
    graph.add_node(3, x=-63.11, y=18.02)
    for u, v in ((1, 2), (2, 3), (3, 1)):
        graph.add_edge(u, v, length=100, maxspeed="40", highway="residential", oneway=True)
    bundle = write_graph_bundle(
        add_freeflow_time_and_capacity(graph),
        base_dir(),
        {"construction": {"place_query": "Controlled fixture", "network_type": "drive"}},
    )
    run_baseline.main()
    return bundle


def test_disconnected_and_invalid_case_do_not_stop_batch(reference, monkeypatch):
    definitions = [
        {"type": "IncreaseCapacity", "name": "invalid", "u": 1, "v": 2, "key": 0, "pct": -1},
        {"type": "Closure", "name": "closure", "u": 1, "v": 2, "key": 0},
        {"type": "IncreaseCapacity", "name": "capacity", "u": 1, "v": 2, "key": 0, "pct": 0.25},
        {"type": "AddConnector", "name": "connector", "u": 1, "v": 3, "length_m": 500},
    ]
    monkeypatch.setattr(settings, "scenarios_json", json.dumps(definitions))
    run_scenarios.main()
    run = latest_run("scenarios")
    assert run
    frame = pd.read_parquet(scenarios_path(run)).set_index("scenario_name")
    assert frame.loc["invalid", "comparison_status"] == "failed"
    assert frame.loc["invalid", "error"]
    closure = frame.loc["closure"]
    assert closure.comparison_status == "non_comparable_unserved"
    assert closure.unserved_demand_vph > 0
    assert closure.requested_demand_vph == pytest.approx(
        closure.served_demand_vph + closure.unserved_demand_vph
    )
    assert closure.requested_rows == closure.served_rows + closure.unserved_rows
    assert "lost mobility" in closure.warnings_json
    assert pd.isna(closure.delay_improvement)
    assert closure.max_node_residual_vph < 1e-8
    for label in ("capacity", "connector"):
        result = frame.loc[label]
        assert result.comparison_status == "comparable"
        assert result.parent_graph_id == reference.graph_id != result.scenario_graph_id
        assert result.scenario_od_id == result.reference_od_id
        assert result.requested_demand_vph == pytest.approx(60)


def test_demand_percentages_and_zero_case(reference, monkeypatch):
    monkeypatch.setattr(settings, "demand_reductions", (0.2, 1))
    monkeypatch.setattr(settings, "od_factor", 0.75)
    run_demand_reduction.main()
    run = latest_run("demand_reduction")
    assert run
    table = pd.read_parquet(solution_experiment_path(run)).set_index("reduction_pct")
    assert table.index.to_list() == [20, 25, 100]
    assert table.loc[20, "requested_demand_vph"] == pytest.approx(48)
    assert table.loc[25, "requested_demand_vph"] == pytest.approx(45)
    assert table.loc[25, "comparison_status"] == "comparable_with_demand_change"
    assert table.loc[25, "scenario_od_id"] != table.loc[25, "reference_od_id"]
    assert table.loc[25, "scenario_graph_id"] == reference.graph_id
    assert table.loc[100, "served_demand_vph"] == 0
    assert table.loc[100, "comparison_status"] == "non_comparable_no_served_demand"
    assert pd.isna(table.loc[100, "avg_delay_min"])
    with pytest.raises(ValueError, match="SXM_OD_FACTOR"):
        run_demand_reduction.demand_cases((0.2,), 1.1)


def test_empty_and_incompatible_reference(reference, monkeypatch):
    monkeypatch.setattr(settings, "scenarios_json", "[]")
    run_scenarios.main()
    run = latest_run("scenarios")
    assert run
    assert pd.read_parquet(scenarios_path(run)).empty
    assert read_manifest(run)["analysis"]["status"] == "empty_configuration"
    with pytest.raises(ValueError, match="graph identity"):
        load_baseline_reference(replace(reference, graph_id="different"), solver_from_settings())
    monkeypatch.setattr(settings, "msa_iters", 2)
    with pytest.raises(ValueError, match="solver configuration"):
        run_scenarios.main()
    monkeypatch.setattr(settings, "baseline_run", "baseline__missing")
    with pytest.raises(ValueError, match="No requested baseline"):
        run_demand_reduction.main()


def test_fixed_iteration_runs_warn_and_suppress_improvement(reference, monkeypatch):
    monkeypatch.setattr(settings, "msa_fixed_iterations", True)
    monkeypatch.setattr(settings, "msa_iters", 1)
    run_baseline.main()
    monkeypatch.setattr(
        settings,
        "scenarios_json",
        json.dumps(
            [
                {"type": "IncreaseCapacity", "u": 1, "v": 2, "key": 0, "pct": 0.25},
            ]
        ),
    )
    run_scenarios.main()
    run = latest_run("scenarios")
    assert run
    row = pd.read_parquet(scenarios_path(run)).iloc[0]
    assert row.comparison_status == "non_comparable_solver_status"
    assert row.solver_status == row.reference_solver_status == "fixed_iterations"
    assert pd.isna(row.delay_improvement_pct)
    assert pd.notna(row.served_cohort_delta_delay)


def test_bypass_uses_matched_reference_and_writes_geometry(reference, monkeypatch):
    from sxm_mobility.experiments import run_bottleneck_bypass
    from sxm_mobility.experiments.run_manager import (
        bottleneck_bypass_edge_experiment_path,
        bottleneck_bypass_experiment_path,
    )
    from sxm_mobility.scenarios.catalog import ConnectorSpec

    monkeypatch.setattr(settings, "max_to_test", 1)
    monkeypatch.setattr(
        run_bottleneck_bypass,
        "propose_connector_near_edge",
        lambda *args, **kwargs: ConnectorSpec(a=1, b=2, length_m=100),
    )
    run_bottleneck_bypass.main()
    run = latest_run("bottleneck_bypass")
    assert run
    result = pd.read_parquet(bottleneck_bypass_experiment_path(run)).iloc[0]
    geometry = pd.read_parquet(bottleneck_bypass_edge_experiment_path(run)).iloc[0]
    assert result.scenario_id == geometry.scenario_id
    assert result.parent_graph_id == reference.graph_id != result.scenario_graph_id
    assert result.scenario_od_id == result.reference_od_id
    assert result.comparison_status == "comparable"
    assert geometry.key == 1
    assert geometry.t0 == 9
    assert geometry.geometry_wkt.startswith("LINESTRING")


def test_ranked_scenario_settings_are_applied_and_sealed(reference, monkeypatch):
    monkeypatch.setattr(settings, "scenarios_json", None)
    monkeypatch.setattr(settings, "scenarios_cap_top_k", 1)
    monkeypatch.setattr(settings, "scenarios_cap_pct", 1.25)
    monkeypatch.setattr(settings, "scenarios_do_closure", True)
    run_scenarios.main()
    run = latest_run("scenarios")
    assert run
    cases = pd.read_parquet(scenarios_path(run))
    assert cases["scenario_type"].tolist() == ["IncreaseCapacity", "Closure"]
    assert cases["comparison_status"].tolist() == ["comparable", "non_comparable_unserved"]
    assert json.loads(cases.iloc[0]["scenario_definition_json"])["pct"] == 1.25
    assert read_manifest(run)["analysis"]["experiment_parameters"] == {
        "enabled": True,
        "selection": "ranked_bottlenecks",
        "capacity_top_k": 1,
        "capacity_fraction": 1.25,
        "close_top_edge": True,
    }


def test_matched_case_order_preserves_parent_and_results(reference, monkeypatch):
    definitions = [
        {"type": "IncreaseCapacity", "name": "invalid", "u": 1, "v": 2, "key": 0, "pct": -1},
        {"type": "Closure", "name": "closure", "u": 1, "v": 2, "key": 0},
        {"type": "IncreaseCapacity", "name": "capacity", "u": 1, "v": 2, "key": 0, "pct": 0.25},
    ]
    outputs = []
    for cases in (definitions, list(reversed(definitions))):
        monkeypatch.setattr(settings, "scenarios_json", json.dumps(cases))
        run_scenarios.main()
        run = latest_run("scenarios")
        assert run
        outputs.append(pd.read_parquet(scenarios_path(run)).sort_values("scenario_name"))
    pd.testing.assert_frame_equal(
        outputs[0].reset_index(drop=True), outputs[1].reset_index(drop=True), check_exact=True
    )
    loaded = load_baseline_reference(reference, solver_from_settings())
    assert loaded.bundle.graph_id == reference.graph_id
    assert not any(attrs.get("closed") for *_, attrs in loaded.bundle.graph.edges(data=True))
