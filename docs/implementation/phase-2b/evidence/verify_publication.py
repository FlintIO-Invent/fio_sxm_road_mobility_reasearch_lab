"""Exercise and read back the isolated Phase 2B publication and failure cohort."""

import json
import subprocess
import sys
from pathlib import Path

from sxm_mobility.experiments.artifact_schema import BYPASS_CASES, CASES, SWEEP, ArtifactContractError
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.repository import ArtifactRepository, ArtifactStatus

root = Path(sys.argv[1])
repository = ArtifactRepository(root)
baselines = {round(run.manifest.total_demand_vph): run for run in repository.published("baseline")}
first, second = baselines[25000], baselines[18000]
assert first.manifest.inputs.graph == second.manifest.inputs.graph
assert first.manifest.inputs.od_id != second.manifest.inputs.od_id
assert len(repository.published()) == 5

proof = {"baselines": [], "experiments": []}
for baseline in baselines.values():
    graph = repository.graph_for(baseline)
    od, od_id = repository.demand_for(baseline, graph)
    meta = baseline.manifest.analysis
    proof["baselines"].append({
        "id": baseline.run_id,
        "graph_id": graph.graph_id,
        "od_id": od_id,
        "nodes": len(graph.graph),
        "directed_edges": graph.graph.number_of_edges(),
        "demand": meta["demand"],
        "diagnostics": meta["solver_diagnostics"],
        "kpis": meta["kpis"],
        "code": baseline.manifest.code.model_dump(),
        "output_artifacts_verified": len(baseline.manifest.artifacts),
        "OD_file_rows": len(od),
    })

for experiment, file in [("scenarios", CASES), ("demand_reduction", SWEEP), ("bottleneck_bypass", BYPASS_CASES)]:
    (entry,) = repository.related(first, experiment)
    record = entry.record
    assert record is not None
    assert record.manifest.inputs.parent_manifest_sha256 == first.manifest_sha256
    assert repository.related(second, experiment) == []
    rows = repository.table(record, file)
    proof["experiments"].append({
        "experiment": experiment,
        "id": record.run_id,
        "parent": record.manifest.inputs.parent_baseline_id,
        "reference_od_id": record.manifest.inputs.od_id,
        "case_status_counts": rows["comparison_status"].value_counts().to_dict(),
        "parameters": record.manifest.analysis["experiment_parameters"],
        "output_artifacts_verified": len(record.manifest.artifacts),
    })

try:
    with RunPublication(repository, "baseline") as invalid:
        invalid.publish()
except ArtifactContractError as error:
    assert "Missing required artifact" in str(error)
else:
    raise AssertionError("Invalid run was published")

child_code = """
import os
import sys
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.repository import ArtifactRepository
with RunPublication(ArtifactRepository(sys.argv[1]), "baseline") as run:
    (run.work / "unfinished.txt").write_text("private")
    os._exit(17)
"""
existing = {entry.run_id for entry in repository.unpublished()}
child = subprocess.run([sys.executable, "-c", child_code, str(root)], timeout=30, check=False)
assert child.returncode == 17
abandoned, = [entry for entry in repository.unpublished() if entry.run_id not in existing]
assert abandoned.status == ArtifactStatus.INCOMPLETE
assert invalid.run_id in {entry.run_id for entry in repository.unpublished() if entry.status == ArtifactStatus.FAILED}
assert len(repository.published()) == 5
proof["invalid_publication_hidden"] = invalid.run_id
proof["interrupted_publication_hidden"] = abandoned.run_id
proof["second_baseline_related_runs"] = 0

legacy = ArtifactRepository("data").inspect()
assert not ArtifactRepository("data").published()
proof["tracked_legacy_classifications"] = {status.value: sum(item.status == status for item in legacy)
                                           for status in {item.status for item in legacy}}
print(json.dumps(proof, indent=2, allow_nan=False))
