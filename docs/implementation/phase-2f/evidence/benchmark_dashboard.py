"""Measure Streamlit script response against an existing two-baseline local fixture."""

import argparse
import json
import os
import resource
import sys
from pathlib import Path
from time import perf_counter, process_time

parser = argparse.ArgumentParser()
parser.add_argument("data_root", type=Path)
parser.add_argument("baseline_id")
args = parser.parse_args()
os.environ["SXM_DATA_DIR"] = str(args.data_root.resolve())
sys.path.insert(0, str(Path("scripts").resolve()))

samples = {}
peak_scale = 1 if sys.platform == "darwin" else 1024


def measure(label, run):
    wall, cpu = perf_counter(), process_time()
    app = run()
    samples[label] = {
        "wall_s": perf_counter() - wall,
        "cpu_s": process_time() - cpu,
        "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * peak_scale,
    }
    assert not app.exception, app.exception
    return app


def start():
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(
        str(Path("scripts/streamlit_app.py").resolve()), default_timeout=35
    ).run()


app = measure("cold script and first selection", start)
assert len(app.sidebar.selectbox[0].options) == 2
assert app.sidebar.selectbox[0].value != args.baseline_id
measure(
    "switch to 25k baseline", lambda: app.sidebar.selectbox[0].set_value(args.baseline_id).run()
)
assert app.sidebar.selectbox[0].value == args.baseline_id
for index in range(5):
    measure(f"warm same selection {index + 1}", app.run)
    assert app.sidebar.selectbox[0].value == args.baseline_id
print(json.dumps(samples, indent=2))
