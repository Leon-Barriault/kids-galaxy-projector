#!/usr/bin/env python3
"""Small files that stand for the two apps, to test the installer of a pull request.

A pull request never sees the key that signs the real ones. No tablet installs these.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "houston"))

from tests.helpers_apk import write_apk

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    write_apk(folder / "kids-galaxy.apk", "com.kidsgalaxy", version_name="stand-in")
    write_apk(folder / "kids-galaxy-manager.apk", "com.kidsgalaxy.manager", version_name="stand-in")
    print(f"Two stand-ins are in {folder}. No tablet installs them.")
