"""The enrollment signer runs on the room computer's Python, not the container's.

The room guide installs Ubuntu 22.04, whose Python is 3.10. The signer imported
modules written for 3.12, so it died at start while the installer said the room
was ready, and every QR enrollment failed.
"""

import ast
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
SIGNER = REPO / "scripts" / "enroll_signer.py"
OLDEST = (3, 10)
NEWER_THAN_OLDEST = {
    ("enum", "StrEnum"),
    ("datetime", "UTC"),
    ("typing", "Self"),
    ("typing", "override"),
}


def signer_modules() -> list[Path]:
    """Every project file the signer loads, followed from its imports."""
    seen: list[Path] = []
    queue = [SIGNER]
    while queue:
        path = queue.pop()
        if path in seen:
            continue
        seen.append(path)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app."):
                queue.append(REPO / "houston" / (node.module.replace(".", "/") + ".py"))
    return seen


@pytest.mark.parametrize("path", signer_modules(), ids=lambda path: path.name)
def test_signer_code_stays_readable_by_ubuntu_22_04(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), feature_version=OLDEST)
    imported = {
        (node.module, alias.name)
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    assert not imported & NEWER_THAN_OLDEST
    assert not any(isinstance(node, getattr(ast, "TypeAlias", ())) for node in ast.walk(tree))


unix_signer = pytest.mark.skipif(
    os.name == "nt",
    reason="The room enrollment signer uses a Unix socket on the Linux computer.",
)


@pytest.fixture
def socket_path():
    """A Unix socket path is limited to about a hundred characters.

    pytest's own folders can be longer, and so can the path of a checkout.
    """
    with tempfile.TemporaryDirectory(prefix="kg-") as short:
        yield str(Path(short) / "s")


@pytest.fixture
def signer(tmp_path, socket_path):
    """A real signer process, on the oldest Python this machine has."""
    certs = tmp_path / "certs"
    certs.mkdir()
    for name in ("enrollment-ca.crt", "enrollment-ca.key"):
        (certs / name).write_text("card\n", encoding="utf-8")
    python = shutil.which("python3.10") or shutil.which("python3.11") or sys.executable
    process = subprocess.Popen(
        [
            *(python, str(SIGNER), "--socket", socket_path),
            *("--cert-dir", str(certs), "--state-dir", str(tmp_path)),
        ],
        cwd=REPO,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.monotonic() + 10
    while not os.path.exists(socket_path):
        if process.poll() is not None or time.monotonic() > deadline:
            break
        time.sleep(0.02)
    assert process.poll() is None, process.stderr.read()
    yield process, socket_path
    process.kill()
    process.wait()


def ask(path: str, line: bytes) -> dict:
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(10)
        client.connect(path)
        client.sendall(line)
        return json.loads(client.makefile("rb").readline())


def check(path: str) -> int:
    return subprocess.run(
        [sys.executable, str(SIGNER), "--socket", path, "--check"], check=False
    ).returncode


@unix_signer
def test_signer_starts_and_answers(signer):
    _process, path = signer
    assert ask(path, b'{"op": "ping"}\n') == {"ok": True}
    assert check(path) == 0
    assert check(path + "-missing") == 1


@pytest.mark.parametrize("line", [b"[]\n", b"not json\n", b"\xff\xfe\n"])
@unix_signer
def test_signer_survives_nonsense(signer, line):
    process, path = signer
    assert ask(path, line) == {"ok": False, "error": "json"}
    assert ask(path, b'{"op": "ping"}\n') == {"ok": True}
    assert process.poll() is None


@unix_signer
def test_signer_survives_a_client_that_hangs_up(signer):
    """The API gives up after its own timeout. That used to kill the signer."""
    process, path = signer
    for _ in range(20):
        with socket.socket(socket.AF_UNIX) as client:
            client.connect(path)
            client.sendall(b'{"op": "ping"}\n')
    assert ask(path, b'{"op": "ping"}\n') == {"ok": True}
    assert process.poll() is None


@unix_signer
def test_signer_survives_a_silent_client(signer):
    process, path = signer
    with socket.socket(socket.AF_UNIX) as silent:
        silent.connect(path)
        assert ask(path, b'{"op": "ping"}\n') == {"ok": True}
    assert process.poll() is None
