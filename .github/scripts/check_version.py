"""Fail unless manifest.json carries a SemVer version above the latest tag.

Usage: python check_version.py <manifest.json> [latest-tag]
An empty or missing tag means no release exists yet: any valid version passes.
"""

import json
import re
import sys

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")


def parse(version: str) -> tuple[int, int, int, int, str]:
    """Return a sortable key; a pre-release sorts before its release."""
    match = SEMVER.match(version)
    if not match:
        raise ValueError(f"'{version}' is not a SemVer version (X.Y.Z[-pre])")
    major, minor, patch, pre = match.groups()
    return (int(major), int(minor), int(patch), 0 if pre else 1, pre or "")


def main() -> int:
    """Compare the manifest version with the latest tag."""
    manifest_path = sys.argv[1]
    latest_tag = sys.argv[2].strip() if len(sys.argv) > 2 else ""
    with open(manifest_path, encoding="utf-8") as file:
        version = json.load(file)["version"]
    try:
        current = parse(version)
    except ValueError as err:
        print(f"::error file={manifest_path}::{err}")
        return 1
    if not latest_tag:
        print(f"No release tag yet: manifest version {version} accepted.")
        return 0
    previous = latest_tag.removeprefix("v")
    if current <= parse(previous):
        print(
            f"::error file={manifest_path}::manifest.json version {version} must be "
            f"greater than the latest release {latest_tag}. Bump it in this PR."
        )
        return 1
    print(f"Version bump OK: {latest_tag} -> {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
