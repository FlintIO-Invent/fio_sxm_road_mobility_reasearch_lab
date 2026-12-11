#!/bin/bash
set -euo pipefail
export SXM_PROJECT_ROOT="$1" SXM_DATA_DIR="$3"
export PATH="$2/bin:$PATH"
cd "$SXM_PROJECT_ROOT"
python scripts/build_graph.py
python scripts/run_baseline.py
SXM_OD_TOTAL_DEMAND_VPH=18000 SXM_OD_SEED=79 python scripts/run_baseline.py
SXM_BASELINE_RUN=$(python - <<'PY'
import os
from sxm_mobility.experiments.repository import ArtifactRepository
repository = ArtifactRepository(os.environ['SXM_DATA_DIR'])
print(next(row.run_id for row in repository.published('baseline') if row.manifest.total_demand_vph == 25000))
PY
)
export SXM_BASELINE_RUN
SXM_SCENARIOS_JSON="$(cat docs/implementation/phase-2a/evidence/scenarios.json)" python scripts/run_scenarios.py
SXM_DEMAND_REDUCTIONS='[0.1, 0.2, 0.4]' python scripts/run_demand_reduction.py
SXM_MAX_TO_TEST=1 python scripts/run_bottleneck_bypass.py
