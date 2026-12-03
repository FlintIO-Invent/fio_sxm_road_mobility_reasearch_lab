"""Run the unmodified build entry point against repository cache only."""
import runpy
import sys
from pathlib import Path
from unittest.mock import patch

import osmnx as ox

cache = Path(sys.argv[1]).resolve()
ox.settings.cache_folder = cache
ox.settings.use_cache = True
ox.settings.log_console = True


def no_request(*args, **kwargs):
    raise RuntimeError("OSM cache miss. Live OSM calls disabled in this audit.")


with patch("requests.sessions.Session.request", side_effect=no_request):
    runpy.run_path("scripts/build_graph.py", run_name="__main__")
