"""Build profile-aware defensive advisory evidence from a pinned PyPI audit."""

import argparse
import csv
import json
import tomllib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

parser = argparse.ArgumentParser()
parser.add_argument("audit", type=Path)
parser.add_argument("project", type=Path)
parser.add_argument("prior_register", type=Path)
args = parser.parse_args()
dependencies = json.loads((args.audit / "scan.json").read_text())["dependencies"]
profiles = json.loads((args.audit / "profiles.json").read_text())
project = tomllib.loads((args.project / "pyproject.toml").read_text())["project"]
lock = tomllib.loads((args.project / "uv.lock").read_text())["package"]
declarations = {
    canonicalize_name(Requirement(name).name)
    for names in [project["dependencies"], *project["optional-dependencies"].values()]
    for name in names
}
with args.prior_register.open() as file:
    prior = list(csv.DictReader(file, delimiter="\t"))


def grouped_records(records):
    """Group intersecting alias sets within one distribution version."""
    grouped = []
    for record in records:
        identifiers = {record["id"], *record["aliases"]}
        fixes = set(record["fix_versions"])
        for index in reversed(range(len(grouped))):
            if grouped[index][0] & identifiers:
                other_ids, other_fixes = grouped.pop(index)
                identifiers.update(other_ids)
                fixes.update(other_fixes)
        grouped.append((identifiers, fixes))
    return grouped


def advisory_metadata(package, identifiers, matching):
    for identifier in sorted(identifiers, key=lambda value: (not value.startswith("GHSA-"), value)):
        if not identifier.startswith(("GHSA-", "PYSEC-")):
            continue
        try:
            with urlopen(f"https://api.osv.dev/v1/vulns/{identifier}", timeout=10) as response:
                item = json.load(response)
        except (URLError, ValueError, TimeoutError):
            continue
        ranges = []
        for affected in item.get("affected", []):
            if canonicalize_name(affected["package"]["name"]) != package:
                continue
            ranges.extend(
                ", ".join(f"{k}={v}" for event in group["events"] for k, v in event.items())
                for group in affected.get("ranges", [])
            )
        severity = item.get("database_specific", {}).get("severity")
        if severity or ranges:
            return (
                (severity or matching.get("severity") or "UNSPECIFIED").upper(),
                " | ".join(ranges) or matching.get("affected_ranges", "Matched by PyPI"),
                " | ".join(item["score"] for item in item.get("severity", []))
                or matching.get("cvss_vectors", ""),
                f"https://osv.dev/vulnerability/{identifier}",
            )
    return (
        matching.get("severity", "UNSPECIFIED"),
        matching.get("affected_ranges", "Matched by PyPI"),
        matching.get("cvss_vectors", ""),
        matching.get("sources", f"https://pypi.org/project/{package}/"),
    )


def summarize(advisory):
    package, version, identifiers, fixes = advisory
    same_package = [row for row in prior if row["package"] == package]
    matching = next(
        (row for row in same_package if identifiers.intersection(row["advisories"].split())), {}
    )
    severity, affected, cvss, source = advisory_metadata(package, identifiers, matching)
    parents = [
        item["name"]
        for item in lock
        if any(dependency["name"] == package for dependency in item.get("dependencies", []))
        or any(
            dependency["name"] == package
            for optional in item.get("optional-dependencies", {}).values()
            for dependency in optional
        )
    ]
    return {
        "package": package,
        "locked_version": version,
        "advisories": " ".join(sorted(identifiers)),
        "severity": severity,
        "cvss": cvss,
        "affected": affected,
        "fixed_in": ", ".join(sorted(fixes)),
        "dependency_type": "direct" if package in declarations else "transitive",
        "required_by": ", ".join(sorted(set(parents))),
        "profile_platforms": ", ".join(
            f"{profile}/{platform}"
            for platform, groups in profiles.items()
            for profile, pins in groups.items()
            if pins.get(package) == version
        ),
        "exposure": (matching or next(iter(same_package), {})).get("runtime_exposure", ""),
        "applicability": (matching or next(iter(same_package), {})).get(
            "applicability_to_repository", ""
        ),
        "source": source,
    }


work = [
    (canonicalize_name(item["name"]), item["version"], identifiers, fixes)
    for item in dependencies
    for identifiers, fixes in grouped_records(item["vulns"])
]
with ThreadPoolExecutor(max_workers=12) as pool:
    rows = sorted(pool.map(summarize, work), key=lambda row: (row["package"], row["advisories"]))
with (args.audit / "register.tsv").open("w") as file:
    writer = csv.DictWriter(file, rows[0].keys(), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)

summary = {"severity": dict(Counter(r["severity"] for r in rows)), "profiles": {}}
for profile in next(iter(profiles.values())):
    included = [
        row
        for row in rows
        if any(
            groups[profile].get(row["package"]) == row["locked_version"]
            for groups in profiles.values()
        )
    ]
    packages = {
        (package, version)
        for groups in profiles.values()
        for package, version in groups[profile].items()
    }
    summary["profiles"][profile] = {
        "pins": len(packages),
        "affected_packages": len({row["package"] for row in included}),
        "advisories": len(included),
    }
(args.audit / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
