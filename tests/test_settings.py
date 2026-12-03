import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from sxm_mobility.config import Settings


def test_environment_and_dotenv_contract(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("SXM_OD_SEED=999\n", encoding="utf-8")
    monkeypatch.delenv("SXM_OD_SEED", raising=False)
    monkeypatch.setenv("SXM_PROJECT_ROOT", str(tmp_path))
    monkeypatch.delenv("SXM_DATA_DIR", raising=False)
    assert Settings().data_dir == tmp_path / "data"
    assert Settings().od_seed == 42
    monkeypatch.setenv("SXM_DATA_DIR", "isolated")
    monkeypatch.setenv("SXM_OD_SEED", "7")
    monkeypatch.setenv("SXM_DEMAND_REDUCTIONS", "[0, 0.25, 1]")
    monkeypatch.setenv("SXM_MSA_FIXED_ITERATIONS", "true")
    config = Settings()
    assert (config.data_dir, config.od_seed) == (Path("isolated"), 7)
    assert config.demand_reductions == (0, 0.25, 1)
    assert config.msa_fixed_iterations
    assert Settings(od_seed=9).od_seed == 9


@pytest.mark.parametrize(
    ("variable", "value", "error"),
    [
        ("od_mode", "random", "weighted_total"),
        ("od_n_pairs", "-1", "od_n_pairs"),
        ("od_n_pairs", "0", "requires SXM_OD_N_PAIRS"),
        ("od_seed", "-1", "od_seed"),
        ("msa_iters", "0", "msa_iters"),
        ("msa_tolerance", "1", "msa_tolerance"),
        ("bpr_alpha", "-1", "bpr_alpha"),
        ("bpr_beta", "NaN", "finite"),
        ("default_speed_kph", "0", "default_speed_kph"),
        ("default_capacity_vph_per_lane", "Infinity", "finite"),
        ("od_factor", "1.1", "od_factor"),
        ("demand_reductions", "[-0.1]", "demand_reductions"),
        ("baseline_run", "baseline__../bad", "baseline_run"),
        ("scenarios_json", "{", "SXM_SCENARIOS_JSON requires a JSON array"),
        ("scenarios_json", "{}", "SXM_SCENARIOS_JSON requires a JSON array"),
    ],
)
def test_invalid_settings_are_diagnosed(variable, value, error, monkeypatch):
    monkeypatch.setenv(f"SXM_{variable.upper()}", value)
    with pytest.raises(ValidationError, match=error):
        Settings()


def test_invalid_process_configuration_fails_before_research_publication(tmp_path):
    root = Path(__file__).resolve().parents[1]
    data = tmp_path / "research"
    launch = subprocess.run(
        [sys.executable, str(root / "scripts/run_baseline.py")],
        cwd=tmp_path,
        env={**os.environ, "SXM_DATA_DIR": str(data), "SXM_MSA_ITERS": "0"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert launch.returncode != 0
    assert "msa_iters" in launch.stderr
    assert not data.exists()
