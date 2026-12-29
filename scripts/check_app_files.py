#!/usr/bin/env python3
"""The app files that Android's tools just built are ones that a room can share.

The server reads an app file without Android's tools. This holds that reader, and the
build without an ID card, against real files.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "houston"))

from app.domain.app_sharing import PACKAGES
from app.infrastructure.app_file_reader import read_app_file


def main(paths: list[str]) -> int:
    apps = [read_app_file(Path(path)) for path in paths]
    for app in apps:
        problem = app.problem()
        print(
            f"{app.path.name}: {app.package} {app.version_name} ({app.version_code}), "
            f"{app.size / 1e6:.1f} MB: {problem or 'can be shared'}"
        )
    if any(app.problem() for app in apps) or not all(app.version_name for app in apps):
        return 1
    missing = set(PACKAGES.values()) - {app.package for app in apps}
    if missing:
        print(f"no file for {', '.join(sorted(missing))}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
