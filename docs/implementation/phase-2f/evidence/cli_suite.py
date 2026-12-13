"""Run isolated research commands with separate exit and publication evidence."""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from sxm_mobility.experiments.repository import ArtifactRepository


def baseline_ids(root):
    return sorted((root / "processed" / "runs").glob("baseline__*/manifest.json"))


def shutdown_stack(wrapper_pid, log):
    if shutil.which("sample") is None or shutil.which("pgrep") is None:
        return []
    output = subprocess.run(["pgrep", "-P", str(wrapper_pid)], capture_output=True, text=True)
    children = output.stdout.split()
    if len(children) != 1:
        return []
    path = log.with_suffix(".sample.txt")
    try:
        subprocess.run(
            ["sample", children[0], "1", "10", "-file", str(path)],
            timeout=8,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return []
    if not path.exists():
        return []
    relevant = ("ThreadPool", "__cxa_finalize", "fcntl", "Py_Finalize")
    return [
        line.strip() for line in path.read_text().splitlines() if any(x in line for x in relevant)
    ][:12]


def run(root, log, script, timeout, **settings):
    environment = {k: v for k, v in os.environ.items() if not k.startswith("SXM_")}
    environment.update(SXM_DATA_DIR=str(root), SXM_PROJECT_ROOT=str(Path.cwd()), **settings)
    if environment.get("ARROW_IO_THREADS") == "default":
        del environment["ARROW_IO_THREADS"]
    start = perf_counter()
    native_stack = []
    with (
        log.open("w") as capture,
        subprocess.Popen(
            ["/usr/bin/time", "-lp", sys.executable, f"scripts/{script}.py"],
            env=environment,
            stdout=capture,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        ) as child,
    ):
        timed_out = False
        try:
            child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            native_stack = shutdown_stack(child.pid, log)
            try:
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
            except ProcessLookupError:
                child.wait()
    elapsed = perf_counter() - start
    text = log.read_text()
    metrics = {}
    for line in text.splitlines():
        words = line.split()
        if len(words) == 2 and words[0] in {"real", "user", "sys"}:
            metrics[words[0] + "_s"] = float(words[1])
        if "maximum resident set size" in line:
            metrics["max_rss_bytes"] = int(words[0])
    repository = ArtifactRepository(root)
    published = repository.published()
    return {
        "command": script,
        "configuration": settings,
        "timeout_s": timeout,
        "timed_out": timed_out,
        "exit_status": child.returncode,
        "wall_s": elapsed,
        **metrics,
        "native_stack_excerpt": native_stack,
        "published_experiments": sorted(r.manifest.experiment for r in published),
        "private_journals": len(repository.unpublished()),
    }


def copy_fixture(source, dest):
    shutil.copytree(source / "processed" / "base", dest / "processed" / "base")
    run = baseline_ids(source)[0].parent
    shutil.copytree(run, dest / "processed" / "runs" / run.name)
    return run.name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("replay", "shutdown", "defaults"))
    parser.add_argument("root", type=Path)
    parser.add_argument("--fixture", type=Path)
    args = parser.parse_args()
    args.root.mkdir()
    summary = args.root / "summary.json"
    outcomes = []
    definitions = Path("docs/implementation/phase-2a/evidence/scenarios.json").read_text().strip()

    def measure(name, root, script, timeout, **settings):
        result = run(root, args.root / f"{name}.txt", script, timeout, **settings)
        result["sample"] = name
        outcomes.append(result)
        summary.write_text(json.dumps(outcomes, indent=2) + "\n")
        print(name, result["exit_status"], result["timed_out"], result["wall_s"], flush=True)
        return result

    if args.mode == "replay":
        root = args.root / "replay"
        initial = [
            ("build", "build_graph", 150, {}),
            ("baseline-25k", "run_baseline", 120, {}),
            (
                "baseline-18k",
                "run_baseline",
                120,
                {"SXM_OD_TOTAL_DEMAND_VPH": "18000", "SXM_OD_SEED": "79"},
            ),
        ]
        for name, script, limit, extra in initial:
            result = measure(name, root, script, limit, ARROW_IO_THREADS="1", **extra)
            if result["exit_status"] != 0:
                raise SystemExit(f"{name} did not exit successfully")
        parent = baseline_ids(root)[0].parent.name
        for name, script, limit, extra in (
            ("generic", "run_scenarios", 220, {"SXM_SCENARIOS_JSON": definitions}),
            ("demand", "run_demand_reduction", 220, {"SXM_DEMAND_REDUCTIONS": "[0.1, 0.2, 0.4]"}),
            ("bypass", "run_bottleneck_bypass", 120, {"SXM_MAX_TO_TEST": "1"}),
        ):
            result = measure(
                name, root, script, limit, SXM_BASELINE_RUN=parent, ARROW_IO_THREADS="1", **extra
            )
            if result["exit_status"] != 0:
                raise SystemExit(f"{name} did not exit successfully")
    elif args.mode == "shutdown":
        if args.fixture is None:
            parser.error("--fixture is required")
        for script, extra, threads in (
            ("run_baseline", {}, "default"),
            (
                "run_scenarios",
                {"SXM_SCENARIOS_JSON": json.dumps([json.loads(definitions)[0]])},
                "default",
            ),
            ("run_demand_reduction", {"SXM_DEMAND_REDUCTIONS": "[0.2]"}, "default"),
            ("run_demand_reduction", {"SXM_DEMAND_REDUCTIONS": "[0.2]"}, "1"),
        ):
            name = f"{script}-{threads}"
            root = args.root / name
            parent = copy_fixture(args.fixture, root)
            measure(
                name, root, script, 75, SXM_BASELINE_RUN=parent, ARROW_IO_THREADS=threads, **extra
            )
    else:
        if args.fixture is None:
            parser.error("--fixture is required")
        for script, limit in (("run_demand_reduction", 230), ("run_bottleneck_bypass", 65)):
            root = args.root / script
            parent = copy_fixture(args.fixture, root)
            measure(script, root, script, limit, SXM_BASELINE_RUN=parent, ARROW_IO_THREADS="1")


if __name__ == "__main__":
    main()
