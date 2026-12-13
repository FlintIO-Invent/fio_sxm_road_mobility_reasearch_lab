import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import networkx as nx
import pytest

from sxm_mobility.config import settings
from sxm_mobility.experiments import publication, run_baseline, run_demand_reduction, run_scenarios
from sxm_mobility.experiments import repository as repository_module
from sxm_mobility.experiments.artifact_schema import (
    BASELINE_KPI,
    CASES,
    SWEEP,
    ArtifactContractError,
    UnsupportedSchema,
    write_table,
)
from sxm_mobility.experiments.publication import RunPublication, new_identity
from sxm_mobility.experiments.repository import ArtifactRepository, ArtifactStatus
from sxm_mobility.network.attributes import add_freeflow_time_and_capacity
from sxm_mobility.network.bundle import sha256_file, write_graph_bundle


@pytest.fixture
def store(tmp_path, monkeypatch):
    store = ArtifactRepository(tmp_path)
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "od_n_pairs", 20)
    monkeypatch.setattr(settings, "od_total_demand_vph", 60)
    graph = nx.MultiDiGraph(crs="EPSG:4326")
    for node, x, y in [(1, -63.1, 18.01), (2, -63.12, 18.0), (3, -63.11, 18.02)]:
        graph.add_node(node, x=x, y=y)
    for u, v in ((1, 2), (2, 3), (3, 1)):
        graph.add_edge(u, v, length=100, maxspeed="40", highway="residential", oneway=True)
    write_graph_bundle(
        add_freeflow_time_and_capacity(graph),
        store.base_path,
        {
            "source": {"provider": "controlled fixture"},
            "construction": {"place_query": "Controlled fixture", "network_type": "drive"},
        },
    )
    return store


@pytest.fixture
def baseline(store):
    run_baseline.main()
    return store.published("baseline")[0]


def _manifest(path, update):
    filename = path / "manifest.json"
    manifest = json.loads(filename.read_text())
    update(manifest)
    filename.write_text(json.dumps(manifest), encoding="utf-8")


def test_latest_baseline_inputs_validate_once_and_recheck_replacement(store, baseline, monkeypatch):
    run_baseline.main()
    newest = store.published("baseline")[0]
    calls = []
    original = repository_module.load_graph_bundle

    def read_graph(path, **kwargs):
        calls.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(repository_module, "load_graph_bundle", read_graph)
    record, graph, od = store.baseline_inputs()
    assert record == newest
    assert graph.graph_id == record.manifest.inputs.graph.graph_id
    assert len(od) == record.manifest.n_pairs
    assert calls == [newest.path / "graph"]

    demand = newest.path / "od.parquet"
    replacement = newest.path / "replacement.parquet"
    replacement.write_bytes(b"different contents")
    replacement.replace(demand)
    with pytest.raises(ArtifactContractError, match="Checksum or size mismatch"):
        store.baseline_inputs(newest.run_id)
    assert store.baseline_inputs()[0] == baseline
    demand.unlink()
    demand.symlink_to(baseline.path / "od.parquet")
    with pytest.raises(ArtifactContractError, match="symlink"):
        store.baseline_inputs(newest.run_id)


def test_paired_graph_frames_remain_fresh(store, baseline, monkeypatch):
    calls = []
    original = store.graph_for

    def read_graph(record):
        calls.append(record)
        return original(record)

    monkeypatch.setattr(store, "graph_for", read_graph)
    nodes, edges = store.graph_frames(baseline)
    assert len(nodes) == len(edges) == 3
    assert calls == [baseline]
    (baseline.path / "graph" / "edges.parquet").write_bytes(b"changed")
    with pytest.raises(ArtifactContractError, match="Checksum or size mismatch"):
        store.graph_frames(baseline)


def test_same_second_and_concurrent_creation(store):
    now = datetime(2026, 12, 3, 8, 0, tzinfo=UTC)
    ids = {new_identity("baseline", now) for _ in range(100)}
    assert len(ids) == 100 and len({value.split("_")[-2] for value in ids}) == 1

    # All threads reach the running state before any private stage is abandoned.
    barrier = threading.Barrier(4)

    def stage():
        with pytest.raises(RuntimeError, match="interrupted"):
            with RunPublication(store, "baseline") as run:
                barrier.wait(timeout=15)
                raise RuntimeError("interrupted")
        return run.run_id

    with ThreadPoolExecutor(max_workers=4) as pool:
        actual = set(pool.map(lambda _: stage(), range(4)))
    assert len(actual) == 4
    assert not store.published()
    assert {entry.run_id for entry in store.unpublished()} == actual


def test_invalid_transitions_duplicates_and_preserved_publication(store, baseline, monkeypatch):
    draft = RunPublication(store, "baseline")
    with pytest.raises(ArtifactContractError, match="cannot publish"):
        draft.publish()
    with pytest.raises(ArtifactContractError, match="without publishing"):
        with draft:
            with pytest.raises(ArtifactContractError, match="transition"):
                draft._record("published")
    assert draft.status == "failed"
    with pytest.raises(ArtifactContractError, match="already been started"):
        with draft:
            pytest.fail("Re-entered an existing stage")
    monkeypatch.setattr(publication, "new_identity", lambda *_: baseline.run_id)
    with pytest.raises(FileExistsError, match="already exists"):
        with RunPublication(store, "baseline"):
            pytest.fail("Reused published identity")
    assert store.load(baseline.run_id).manifest_sha256 == baseline.manifest_sha256


def test_atomic_visibility_during_directory_rename(store, baseline, monkeypatch):
    original_rename = Path.rename
    ready = threading.Event()
    release = threading.Event()

    def intercept(path, target):
        if path.name == "artifacts" and path.parent.parent == store.staging_path:
            ready.set()
            assert release.wait(20)
        return original_rename(path, target)

    monkeypatch.setattr(Path, "rename", intercept)
    with ThreadPoolExecutor(max_workers=1) as pool:
        work = pool.submit(run_baseline.main)
        try:
            assert ready.wait(20)
            entries = store.unpublished()
            assert entries[0].status == ArtifactStatus.INCOMPLETE
            assert entries[0].diagnostic == "validating"
            assert [record.run_id for record in store.published()] == [baseline.run_id]
        finally:
            release.set()
        work.result(timeout=20)
    assert len(store.published()) == 2
    assert not store.unpublished()


@pytest.mark.parametrize("defect", ["missing", "corrupt", "write_failure"])
def test_failure_keeps_diagnostics_and_previous_publication(store, baseline, monkeypatch, defect):
    from sxm_mobility.experiments import run_baseline as runner

    real_write = runner.write_table

    def break_artifact(path, frame):
        if path.name != BASELINE_KPI:
            return real_write(path, frame)
        if defect == "write_failure":
            raise OSError("write fixture rejected")
        if defect == "corrupt":
            path.write_text("not parquet")

    monkeypatch.setattr(runner, "write_table", break_artifact)
    with pytest.raises((OSError, ValueError)):
        runner.main()
    assert [run.run_id for run in store.published()] == [baseline.run_id]
    (failure,) = store.unpublished()
    assert failure.status == ArtifactStatus.FAILED
    journal = json.loads((store.staging_path / failure.run_id / "lifecycle.json").read_text())
    assert journal["failure"]["phase"] == ("running" if defect == "write_failure" else "validating")
    assert journal["failure"]["message"]


def test_process_exit_leaves_private_unpublished_work(store, baseline):
    code = """
import os
import sys
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.repository import ArtifactRepository
with RunPublication(ArtifactRepository(sys.argv[1]), "baseline") as run:
    (run.work / "unfinished.txt").write_text("partial")
    os._exit(17)
"""
    child = subprocess.run(
        [sys.executable, "-c", code, str(store.data_root)], timeout=25, check=False
    )
    assert child.returncode == 17
    (record,) = store.unpublished()
    assert record.status == ArtifactStatus.INCOMPLETE and record.diagnostic == "running"
    assert [r.run_id for r in store.published()] == [baseline.run_id]


@pytest.mark.parametrize(
    ("defect", "status"),
    [
        ("metadata", ArtifactStatus.INVALID),
        ("checksum", ArtifactStatus.INVALID),
        ("version", ArtifactStatus.UNSUPPORTED),
        ("missing", ArtifactStatus.INVALID),
    ],
)
def test_published_reader_classifies_damaged_inputs(store, baseline, defect, status):
    if defect == "metadata":
        _manifest(baseline.path, lambda manifest: manifest.pop("inputs"))
    elif defect == "checksum":
        (baseline.path / BASELINE_KPI).write_text("damaged")
    elif defect == "version":
        _manifest(baseline.path, lambda manifest: manifest.update(schema_version=999))
    else:
        (baseline.path / BASELINE_KPI).unlink()
    assert store.inspect()[0].status == status
    assert store.published() == []
    with pytest.raises(UnsupportedSchema if defect == "version" else ArtifactContractError):
        store.load(baseline.run_id)


def test_no_manifest_path_escape_or_symlink(store, baseline, tmp_path):
    for value in ("../baseline", "/etc/passwd", "baseline__../../outside", "baseline__x\\y"):
        with pytest.raises(ArtifactContractError, match="identifier"):
            store.load(value)
    with pytest.raises(ArtifactContractError, match="not a result table"):
        store.table(baseline, "../outside")
    alias = store.runs_path / "baseline__other"
    alias.symlink_to(baseline.path, target_is_directory=True)
    assert any(
        entry.status == ArtifactStatus.INVALID and "symlink" in entry.diagnostic
        for entry in store.inspect()
    )
    with pytest.raises(ArtifactContractError, match="symlink"):
        store.load(alias.name)


def test_related_run_seals_actual_parent_and_demand(store, baseline, monkeypatch):
    monkeypatch.setattr(settings, "demand_reductions", (0.2,))
    run_demand_reduction.main()
    sweep = store.published("demand_reduction")[0]
    assert sweep.manifest.inputs.parent_manifest_sha256 == baseline.manifest_sha256
    row = store.table(sweep, SWEEP).iloc[0]
    assert row.scenario_od_id != row.reference_od_id and row.requested_demand_vph == pytest.approx(
        48
    )
    monkeypatch.setattr(settings, "od_seed", 43)
    run_baseline.main()
    second = store.published("baseline")[0]
    assert second.manifest.inputs.od_id != baseline.manifest.inputs.od_id
    assert not store.related(second, "demand_reduction")
    assert store.related(baseline, "demand_reduction")[0].record == sweep
    # A relative result computed for one input must not be relabelled as another.
    frame = store.table(sweep, SWEEP)
    frame.loc[0, "scenario_od_id"] = baseline.manifest.inputs.od_id
    write_table(sweep.path / SWEEP, frame)
    _manifest(
        sweep.path,
        lambda meta: meta["artifacts"].update(
            {
                SWEEP: {
                    "sha256": sha256_file(sweep.path / SWEEP),
                    "size_bytes": (sweep.path / SWEEP).stat().st_size,
                }
            }
        ),
    )
    with pytest.raises(ArtifactContractError, match="scaled OD"):
        store.load(sweep.run_id)


def test_missing_or_changed_parent_is_rejected(store, baseline, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "scenarios_json", "[]")
    run_scenarios.main()
    child = store.published("scenarios")[0]
    assert store.table(child, CASES).empty
    _manifest(baseline.path, lambda meta: meta["code"].update(dirty=False))
    with pytest.raises(ArtifactContractError, match="digest changed"):
        store.load(child.run_id)
    baseline.path.rename(tmp_path / "parked")
    with pytest.raises(ArtifactContractError, match="manifest"):
        store.load(child.run_id)


def test_graph_snapshot_survives_replacement_of_working_base(
    store, baseline, tmp_path, monkeypatch
):
    store.base_path.rename(tmp_path / "retired-base")
    assert store.graph_for(baseline).graph_id == baseline.manifest.inputs.graph.graph_id
    monkeypatch.setattr(settings, "scenarios_json", "[]")
    run_scenarios.main()
    assert store.published("scenarios")[0].manifest.inputs.parent_baseline_id == baseline.run_id


def test_legacy_results_are_explicit_and_pickle_not_loaded(monkeypatch):
    from sxm_mobility.network import bundle

    monkeypatch.setattr(
        bundle, "load_gpickle", lambda *_: pytest.fail("Routine discovery unpickled")
    )
    repository = ArtifactRepository(Path(__file__).resolve().parents[1] / "data")
    legacy = repository.inspect("baseline")
    assert len(legacy) == 6 and all(entry.status == ArtifactStatus.LEGACY for entry in legacy)
    assert repository.published() == []
    with pytest.raises(UnsupportedSchema):
        repository.load(legacy[0].run_id)


def test_explicit_legacy_graph_migration(tmp_path):
    from sxm_mobility.network.legacy import export_repository_pickle

    path = tmp_path / "export"
    metadata = export_repository_pickle(path)
    assert metadata["classification"] == "legacy_export"
    assert (metadata["nodes"], metadata["directed_edges"], metadata["crs"]) == (
        1961,
        4419,
        "epsg:4326",
    )
    assert metadata["geometries_verified"] > 0
    with pytest.raises(FileExistsError):
        export_repository_pickle(path)
    source = tmp_path / "data/processed/base"
    source.mkdir(parents=True)
    (source / "graph.gpickle").write_bytes(b"unreviewed graph")
    with pytest.raises(ValueError, match="exact reviewed"):
        export_repository_pickle(tmp_path / "other", repository=tmp_path)


def test_dashboard_matches_reference_across_pages(store, baseline, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from sxm_mobility.experiments import run_bottleneck_bypass
    from sxm_mobility.scenarios.catalog import ConnectorSpec

    monkeypatch.setattr(settings, "demand_reductions", (0.2,))
    monkeypatch.setattr(settings, "max_to_test", 1)
    monkeypatch.setattr(
        run_bottleneck_bypass,
        "propose_connector_near_edge",
        lambda *args, **kwargs: ConnectorSpec(a=1, b=2, length_m=100),
    )
    run_demand_reduction.main()
    run_bottleneck_bypass.main()
    monkeypatch.setattr(settings, "od_seed", 43)
    monkeypatch.setattr(settings, "od_total_demand_vph", 45)
    run_baseline.main()
    second = store.published("baseline")[0]
    root = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(root))

    demand_page = "pages/experiments/1_run_demand_reduction.py"
    app = AppTest.from_file(root / "streamlit_app.py", default_timeout=30).run()
    app.switch_page(demand_page).run()
    assert not app.exception and app.sidebar.selectbox[0].value == second.run_id
    assert any("No matched demand" in element.value for element in app.markdown)
    app.sidebar.selectbox[0].set_value(baseline.run_id).run()
    assert any(baseline.run_id in element.value for element in app.caption)

    for page in (
        "pages/home/1_overview.py",
        "pages/baseline/1_island_traffic_stress_test.py",
        demand_page,
        "pages/experiments/2_run_bottleneck_bypass.py",
        "pages/home/2_design.py",
    ):
        app.switch_page(page).run()
        assert not app.exception, page
        assert app.sidebar.selectbox[0].value == baseline.run_id
        assert any(baseline.run_id in element.value for element in app.caption), page
        assert any("Synthetic demand" in element.value for element in app.caption), page

    sweep = store.published("demand_reduction")[0]
    (sweep.path / SWEEP).write_text("damaged")
    app.switch_page(demand_page).run()
    assert not app.exception
    assert any("Checksum" in element.value for element in app.warning)


def test_dashboard_labels_legacy_when_no_current_baseline(monkeypatch):
    from streamlit.testing.v1 import AppTest

    root = Path(__file__).resolve().parents[1]
    monkeypatch.setattr(settings, "data_dir", root / "data")
    monkeypatch.syspath_prepend(str(root / "scripts"))
    app = AppTest.from_file(root / "scripts/streamlit_app.py", default_timeout=30).run()
    assert not app.exception
    assert any("Legacy research" in element.value for element in app.sidebar.caption)
    assert any("No validated baseline" in element.value for element in app.sidebar.info)


def test_concurrent_local_processes_reserve_distinct_run_ids(store):
    code = """
import sys
import time
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.repository import ArtifactRepository

with RunPublication(ArtifactRepository(sys.argv[1]), "baseline") as run:
    print(run.run_id, flush=True)
    time.sleep(0.3)
    raise SystemExit(12)
"""
    arguments = [sys.executable, "-c", code, str(store.data_root)]
    with subprocess.Popen(arguments, stdout=subprocess.PIPE, text=True) as first:
        with subprocess.Popen(arguments, stdout=subprocess.PIPE, text=True) as second:
            identifiers = {
                process.communicate(timeout=20)[0].strip() for process in (first, second)
            }
            assert first.returncode == second.returncode == 12
    assert len(identifiers) == 2 and {entry.run_id for entry in store.unpublished()} == identifiers
    assert not store.published()


def test_result_parser_consumes_verified_snapshot(store, baseline, monkeypatch):
    from sxm_mobility.experiments import repository

    result = baseline.path / BASELINE_KPI
    read_table = repository.read_table

    def replace_before_parse(path, *, data=None):
        result.write_bytes(b"replacement")
        assert data is not None
        return read_table(path, data=data)

    monkeypatch.setattr(repository, "read_table", replace_before_parse)
    assert len(store.table(baseline, BASELINE_KPI)) == 1
    with pytest.raises(ArtifactContractError, match="Checksum or size mismatch"):
        store.table(baseline, BASELINE_KPI)


def test_published_regular_file_read_rejects_fifo(store, baseline):
    import os

    if not hasattr(os, "mkfifo"):
        pytest.skip("requires filesystem FIFO support")
    result = baseline.path / BASELINE_KPI
    result.unlink()
    os.mkfifo(result)
    with pytest.raises(ArtifactContractError, match="regular file"):
        store.table(baseline, BASELINE_KPI)


def test_dashboard_keeps_network_when_ranked_geometry_is_unavailable(store, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(settings, "baseline_top_n_bottlenecks", 0)
    run_baseline.main()
    root = Path(__file__).resolve().parents[1] / "scripts"
    app = AppTest.from_file(root / "streamlit_app.py", default_timeout=30).run()
    app.switch_page("pages/baseline/1_island_traffic_stress_test.py").run()
    assert not app.exception
    assert len(app.get("plotly_chart")) == 1
    assert any("no available ranked bottlenecks" in item.value for item in app.info)
    graph_table = store.published("baseline")[0].path / "graph" / "edges.parquet"
    graph_table.write_text("modified after the first chart")
    app.run()
    assert not app.exception and not app.get("plotly_chart")
    assert any("Checksum" in item.value for item in app.sidebar.warning)


def test_dashboard_reports_nonconvergence_and_empty_cases(store, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(settings, "msa_fixed_iterations", True)
    monkeypatch.setattr(settings, "scenarios_enabled", False)
    run_baseline.main()
    run_scenarios.main()
    root = Path(__file__).resolve().parents[1] / "scripts"
    app = AppTest.from_file(root / "streamlit_app.py", default_timeout=30).run()
    assert not app.exception
    assert any("convergence was not established" in item.value.lower() for item in app.warning)
    app.switch_page("pages/home/2_design.py").run()
    assert not app.exception
    assert any("contains no cases" in item.value for item in app.info)


def test_dashboard_map_uses_the_graph_snapshot_of_the_selected_run(store, baseline, monkeypatch):
    from streamlit.testing.v1 import AppTest

    selected_graph = store.graph_for(baseline).graph.copy()
    for _, node in selected_graph.nodes(data=True):
        node["x"] += 0.1
    for _, _, attrs in selected_graph.edges(data=True):
        attrs.pop("geometry_wkt")
    store.base_path.rename(store.data_root / "original-test-base")
    write_graph_bundle(selected_graph, store.base_path, baseline.manifest.inputs.graph.model_dump())
    monkeypatch.setattr(settings, "od_seed", 99)
    run_baseline.main()
    latest = store.published("baseline")[0]
    assert latest.manifest.inputs.graph.graph_id != baseline.manifest.inputs.graph.graph_id

    root = Path(__file__).resolve().parents[1] / "scripts"
    app = AppTest.from_file(root / "streamlit_app.py", default_timeout=30).run()
    app.switch_page("pages/baseline/1_island_traffic_stress_test.py").run()
    assert not app.exception
    latest_lon = json.loads(app.get("plotly_chart")[0].proto.spec)["data"][0]["x"][0]
    app.sidebar.selectbox[0].set_value(baseline.run_id).run()
    assert not app.exception
    selected_lon = json.loads(app.get("plotly_chart")[0].proto.spec)["data"][0]["x"][0]
    assert latest_lon - selected_lon == pytest.approx(0.1)
