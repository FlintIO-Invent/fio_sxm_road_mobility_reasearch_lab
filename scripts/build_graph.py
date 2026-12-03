from pathlib import Path

from loguru import logger

from sxm_mobility.config import settings
from sxm_mobility.experiments.run_manager import base_dir
from sxm_mobility.network.build_graph import build_reference_graph
from sxm_mobility.network.bundle import write_graph_bundle


def main() -> None:
    path = base_dir()
    if path.exists():
        raise FileExistsError(
            f"Graph bundle path already exists: {path}. Use a fresh SXM_DATA_DIR."
        )
    graph, provenance = build_reference_graph(
        Path(settings.project_root) / "notebooks" / "cache",
        settings.place_query,
        settings.network_type,
        settings.default_speed_kph,
        settings.default_capacity_vph_per_lane,
    )
    bundle = write_graph_bundle(graph, path, provenance)
    logger.info("Verified graph {} in {}", bundle.graph_id, path)


if __name__ == "__main__":
    main()
