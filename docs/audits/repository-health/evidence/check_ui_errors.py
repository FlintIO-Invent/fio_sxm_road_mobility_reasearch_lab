"""Probe valid absence and malformed file handling with Streamlit AppTest."""
import tempfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

from sxm_mobility.config import settings
from sxm_mobility.experiments.run_manager import runs_dir

page = "scripts/pages/home/1_overview.py"
with tempfile.TemporaryDirectory() as scratch:
    settings.data_dir = Path(scratch)
    app = AppTest.from_file(page).run(timeout=90)
    print("no runs", [item.value for item in app.info], "exceptions", len(app.exception))
    folder = runs_dir() / "baseline__audit"
    folder.mkdir(parents=True)
    app = AppTest.from_file(page).run(timeout=90)
    print("run missing manifest", [item.message.splitlines()[0] for item in app.exception])
    (folder / "manifest.json").write_text("{}")
    app = AppTest.from_file(page).run(timeout=90)
    print("empty manifest and missing KPI", [item.value for item in app.error], "exceptions", len(app.exception))
    (folder / "results_baseline.parquet").write_text("broken file fixture")
    app = AppTest.from_file(page).run(timeout=90)
    print("run invalid parquet", [item.message.splitlines()[0] for item in app.exception])
