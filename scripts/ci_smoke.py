"""Exercise the public CLI and loopback applications with a disposable research root."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen

import networkx as nx
from streamlit.testing.v1 import AppTest

from sxm_mobility.config import settings
from sxm_mobility.experiments.artifact_schema import CASES
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.network.attributes import add_freeflow_time_and_capacity
from sxm_mobility.network.bundle import write_graph_bundle

ROOT = Path(__file__).resolve().parent.parent


def check_http(
    command: list[str], port_option: str, endpoint: str, log: Path, env: dict[str, str]
) -> bytes:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with log.open("w+", encoding="utf-8") as output:
        with subprocess.Popen(
            [sys.executable, "-m", *command, port_option, str(port)],
            cwd=ROOT,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
        ) as process:
            try:
                deadline = monotonic() + 30
                while process.poll() is None and monotonic() < deadline:
                    try:
                        with urlopen(f"http://127.0.0.1:{port}{endpoint}", timeout=2) as response:
                            return response.read()
                    except (URLError, TimeoutError):
                        sleep(0.1)
                output.seek(0)
                raise RuntimeError(f"{endpoint} unavailable. Service log:\n{output.read()}")
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()


def run_smoke(root: Path) -> None:
    repository = ArtifactRepository(root)
    graph = nx.MultiDiGraph(crs="EPSG:4326")
    graph.add_nodes_from(
        [(1, {"x": -63.1, "y": 18.0}), (2, {"x": -63.2, "y": 18.1}), (3, {"x": -63.1, "y": 18.2})]
    )
    graph.add_edges_from(
        [(1, 2), (2, 3), (3, 1)],
        length=500,
        maxspeed="40",
        highway="residential",
        oneway=True,
    )
    bundle = write_graph_bundle(
        add_freeflow_time_and_capacity(graph),
        repository.base_path,
        {"construction": {"place_query": "CI ring", "network_type": "drive"}},
    )
    env = {
        **{
            name: value for name, value in os.environ.items() if not name.upper().startswith("SXM_")
        },
        "SXM_DATA_DIR": str(root),
        "SXM_OD_N_PAIRS": "15",
        "SXM_OD_TOTAL_DEMAND_VPH": "60",
        "SXM_OD_SEED": "19",
        "SXM_MSA_ITERS": "4",
    }
    subprocess.run(
        [sys.executable, "scripts/run_baseline.py"], cwd=ROOT, env=env, check=True, timeout=30
    )
    (baseline,) = repository.published("baseline")
    assert repository.graph_for(baseline).graph_id == bundle.graph_id
    od, identity = repository.demand_for(baseline)
    assert identity == baseline.manifest.inputs.od_id and abs(sum(row[2] for row in od) - 60) < 1e-9
    assert baseline.manifest.analysis["od_seed"] == 19
    assert baseline.manifest.analysis["solver_config"]["max_iterations"] == 4
    env.update(
        SXM_BASELINE_RUN=baseline.run_id,
        SXM_SCENARIOS_CAP_TOP_K="1",
        SXM_SCENARIOS_DO_CLOSURE="false",
    )
    subprocess.run(
        [sys.executable, "scripts/run_scenarios.py"], cwd=ROOT, env=env, check=True, timeout=30
    )
    (comparison,) = repository.published("scenarios")
    assert comparison.manifest.inputs.parent_manifest_sha256 == baseline.manifest_sha256
    assert repository.table(comparison, CASES)["comparison_status"].tolist() == ["comparable"]

    api = check_http(
        ["uvicorn", "sxm_mobility.api.app:app", "--host", "127.0.0.1"],
        "--port",
        "/health",
        root / "api.log",
        env,
    )
    assert json.loads(api) == {"status": "ok"}
    dashboard = check_http(
        [
            "streamlit",
            "run",
            "scripts/streamlit_app.py",
            "--server.address=127.0.0.1",
            "--server.headless=true",
        ],
        "--server.port",
        "/_stcore/health",
        root / "dashboard.log",
        env,
    )
    assert dashboard.strip().lower() == b"ok"
    settings.data_dir = root
    app = AppTest.from_file(str(ROOT / "scripts/streamlit_app.py"), default_timeout=30).run()
    assert not app.exception and app.sidebar.selectbox[0].value == baseline.run_id
    print("Passed CLI, publication, API and dashboard smoke checks.")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="sxm-ci-") as temporary:
        run_smoke(Path(temporary))
