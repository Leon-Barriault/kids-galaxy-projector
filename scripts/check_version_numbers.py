#!/usr/bin/env python3
"""Every part of the kit has the number of the newest version in CHANGELOG.md.

People see it on the page that gives a tablet its app, in the list of Windows apps and on
the release page. With a tag, such as v1.4.0, this also checks that the tag says the same:

    python3 scripts/check_version_numbers.py [TAG]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = ("android/app/build.gradle.kts", "android/manager/build.gradle.kts")
PARTS = {
    **dict.fromkeys(APPS, r'versionName = "(.+)"'),
    "houston/app/factory.py": r'version="(.+)"',
    "packaging/windows/KidsGalaxyServer.iss": r'#define MyAppVersion "(.+)"',
}


def found(name: str, pattern: str) -> str:
    match = re.search(pattern, (ROOT / name).read_text(encoding="utf-8-sig"), re.MULTILINE)
    return match[1] if match else "no number"


def android_code(version: str) -> str:
    """Android only looks at this number to know which app is newer: 1.4.0 is 10400."""
    major, minor, patch = (int(part) for part in version.split("."))
    return str(major * 10_000 + minor * 100 + patch)


def main(tag: str | None) -> int:
    version = found("CHANGELOG.md", r"^## \[(\d+\.\d+\.\d+)\]")
    problems = [
        f"{name} says {number}"
        for name, pattern in PARTS.items()
        if (number := found(name, pattern)) != version
    ]
    problems += [
        f"{name} has versionCode {code}, not {android_code(version)}"
        for name in APPS
        if (code := found(name, r"versionCode = (\d+)")) != android_code(version)
    ]
    if tag is not None and tag != f"v{version}":
        problems.append(f"the tag is {tag}")
    if problems:
        print(f"FAIL: the newest version in CHANGELOG.md is {version}, but:", file=sys.stderr)
        print("\n".join(f"  {problem}" for problem in problems), file=sys.stderr)
        return 1
    print(f"Every part has the number {version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
