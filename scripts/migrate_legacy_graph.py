"""Explicit conversion of the reviewed repository pickle into a legacy GraphML export."""

import argparse
import json
from pathlib import Path

from sxm_mobility.network.legacy import export_repository_pickle


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New isolated directory")
    parser.add_argument("--trust-repository-pickle", action="store_true", required=True)
    args = parser.parse_args()
    print(json.dumps(export_repository_pickle(args.output), indent=2))


if __name__ == "__main__":
    main()
