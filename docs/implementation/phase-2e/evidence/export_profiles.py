import json
import os
import subprocess
import sys
from pathlib import Path

from packaging.markers import default_environment
from packaging.requirements import Requirement

project, destination = map(Path, sys.argv[1:3])
destination.mkdir(parents=True, exist_ok=True)
platforms = {
    "macos-intel": dict(
        sys_platform="darwin",
        platform_machine="x86_64",
        os_name="posix",
        platform_system="Darwin",
        platform_release="21.6.0",
    ),
    "ubuntu-amd64": dict(
        sys_platform="linux",
        platform_machine="x86_64",
        os_name="posix",
        platform_system="Linux",
        platform_release="6.8.0",
    ),
}
profiles = {
    "core": [],
    "artifact": ["io"],
    "geo": ["geo"],
    "dashboard": ["dashboard"],
    "api": ["api"],
    "dev": ["dev"],
    "notebook": ["geo", "viz"],
    "db": ["db"],
    "jobs": ["jobs"],
    "all": [],
}
matrix = {platform: {} for platform in platforms}
pins = set()
for profile, extras in profiles.items():
    arguments = [arg for extra in extras for arg in ("--extra", extra)]
    if profile == "all":
        arguments = ["--all-extras"]
    raw = subprocess.check_output(
        [
            os.environ["AUDIT_UV"],
            "export",
            "--locked",
            "--no-hashes",
            "--no-emit-project",
            "--format",
            "requirements-txt",
            *arguments,
        ],
        cwd=project,
        text=True,
        stderr=subprocess.PIPE,
    )
    for platform, fields in platforms.items():
        environment = {**default_environment(), **fields}
        selected = {}
        for line in raw.splitlines():
            if not line or line.lstrip().startswith("#"):
                continue
            requirement = Requirement(line)
            if requirement.marker and not requirement.marker.evaluate(environment):
                continue
            (specifier,) = list(requirement.specifier)
            assert specifier.operator == "==", line
            selected[requirement.name] = specifier.version
        matrix[platform][profile] = dict(sorted(selected.items()))
        pins.update(f"{name}=={version}" for name, version in selected.items())
(destination / "profiles.json").write_text(json.dumps(matrix, indent=2, sort_keys=True) + "\n")
(destination / "audit-pins.txt").write_text("\n".join(sorted(pins)) + "\n")
