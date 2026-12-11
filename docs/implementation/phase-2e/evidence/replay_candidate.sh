#!/usr/bin/env bash
# Run from the project root in the candidate locked environment.
set -euo pipefail
export SXM_PROJECT_ROOT="$PWD"
export SXM_DATA_DIR="$1"
repeat_graph="$2"
reference="$3"
evidence="$4"
mkdir -p "$evidence"

python scripts/build_graph.py
SXM_DATA_DIR="$repeat_graph" python scripts/build_graph.py
python scripts/run_baseline.py
SXM_OD_TOTAL_DEMAND_VPH=18000 SXM_OD_SEED=79 python scripts/run_baseline.py
SXM_BASELINE_RUN="$(python - <<'PY'
import os
from sxm_mobility.experiments.repository import ArtifactRepository
repository = ArtifactRepository(os.environ["SXM_DATA_DIR"])
print(next(row.run_id for row in repository.published("baseline") if row.manifest.total_demand_vph == 25000))
PY
)"
export SXM_BASELINE_RUN
SXM_SCENARIOS_JSON="$(cat docs/implementation/phase-2a/evidence/scenarios.json)" python scripts/run_scenarios.py
SXM_DEMAND_REDUCTIONS='[0.1, 0.2, 0.4]' python scripts/run_demand_reduction.py
SXM_MAX_TO_TEST=1 python scripts/run_bottleneck_bypass.py
python docs/implementation/phase-2b/evidence/verify_publication.py "$SXM_DATA_DIR" > "$evidence/publication.json"
python "$(dirname "$0")/verify_scientific_candidate.py" "$reference" "$SXM_DATA_DIR" "$repeat_graph" > "$evidence/scientific.json"
