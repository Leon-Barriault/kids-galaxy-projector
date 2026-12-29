"""The checks on GitHub run on the Python that a room runs, not on an older one.

The image of the room moved to Python 3.15 while every test stayed on 3.12, so nobody
would have seen a program that works on one of them only.
"""

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def python_of(job: str) -> str:
    workflow = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = re.search(rf"^  {job}:\n(.*?)(?=^  \S|\Z)", workflow, re.MULTILINE | re.DOTALL)[1]
    return re.search(r'python-version: "([\d.]+)"', steps)[1]


def test_the_integration_tests_use_the_python_of_the_room_image():
    image = (REPO / "houston" / "Dockerfile").read_text(encoding="utf-8")
    assert python_of("integration-tests") == re.match(r"FROM python:([\d.]+)-slim", image)[1]


def test_the_windows_tests_use_the_python_of_the_windows_room():
    pins = json.loads((REPO / "packaging" / "windows" / "pins.json").read_text(encoding="utf-8"))
    assert pins["python"]["version"].startswith(python_of("windows-unit-tests") + ".")
