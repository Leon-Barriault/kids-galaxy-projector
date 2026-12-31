"""Run the room's real nginx files in front of a server that says yes to everything."""

from __future__ import annotations

import json
import socket
import subprocess
import threading
import time
from collections.abc import Callable
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.infrastructure.certificate_signer import write_nginx_crl
from tests.helpers_enrollment import write_enrollment_pki

ROOT = Path(__file__).resolve().parents[2]
#: The room in Docker includes this file. The native Windows room starts from the other one.
LINUX_GATEWAY = ROOT / "deployment" / "nginx" / "kids-galaxy.conf"
WINDOWS_GATEWAY = ROOT / "packaging" / "windows" / "nginx-kids-galaxy.conf"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def issue_server_card(cert_dir: Path) -> None:
    subprocess.run(
        ["openssl", "genrsa", "-out", str(cert_dir / "server.key"), "2048"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "openssl",
            "req",
            "-new",
            "-key",
            str(cert_dir / "server.key"),
            "-out",
            str(cert_dir / "server.csr"),
            "-subj",
            "/CN=localhost",
        ],
        check=True,
        capture_output=True,
    )
    ext = cert_dir / "server.ext"
    ext.write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n"
        "subjectAltName=DNS:localhost,IP:127.0.0.1\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl",
            "x509",
            "-req",
            "-in",
            str(cert_dir / "server.csr"),
            "-CA",
            str(cert_dir / "ca.crt"),
            "-CAkey",
            str(cert_dir / "ca.key"),
            "-CAcreateserial",
            "-out",
            str(cert_dir / "server.crt"),
            "-days",
            "2",
            "-sha256",
            "-extfile",
            str(ext),
        ],
        check=True,
        capture_output=True,
    )
    (cert_dir / "server-fullchain.crt").write_text(
        (cert_dir / "server.crt").read_text(encoding="utf-8")
        + (cert_dir / "ca.crt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


class _YesServer(BaseHTTPRequestHandler):
    """Repeats what the gateway asked, so that a test can look at it."""

    def _yes(self) -> None:
        heard = {name.lower(): value for name, value in self.headers.items()}
        self.send_response(200)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(json.dumps({"path": self.path, "headers": heard}).encode())

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = _yes

    def log_message(self, *_args) -> None:
        return


@contextmanager
def real_gateway(
    folder: Path,
    gateway: Path = LINUX_GATEWAY,
    prepare: Callable[[Path], None] = lambda certs: None,
):
    """Yield the tablet door's port. Everything it lets through answers 200.

    `prepare` gets the folder of the room's certificates before the door opens.
    """
    certs = folder / "certs"
    write_enrollment_pki(certs)
    issue_server_card(certs)
    prepare(certs)
    write_nginx_crl(certs)
    port = free_port()
    server = ThreadingHTTPServer(("127.0.0.1", 0), _YesServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    site = (
        gateway.read_text(encoding="utf-8")
        .replace("listen 8443 ssl;", f"listen 127.0.0.1:{port} ssl;")
        .replace("/etc/nginx/certs/", f"{certs}/")
        .replace("@@CERT_DIR@@", str(certs))
        .replace("@@LOG_DIR@@", str(folder))
        .replace("http://127.0.0.1:8000", f"http://127.0.0.1:{server.server_port}")
    )
    assert f"127.0.0.1:{port}" in site
    here = "\n".join(
        [
            f"access_log {folder / 'access.log'};",
            *(
                f"{kind}_temp_path {folder / kind};"
                for kind in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi")
            ),
        ]
    )
    if "http {" in site:
        # The room of Windows writes no log. The tests write one, to see what would be in it.
        site = site.replace("\n    access_log off;\n", "\n", 1)
        site = site.replace("http {", f"http {{\n{here}", 1)
    else:
        site = (
            f"error_log {folder / 'nginx-error.log'};\npid {folder / 'nginx.pid'};\n"
            "events { worker_connections 64; }\n"
            f"http {{\n{here}\n{site}\n}}\n"
        )
    conf = folder / "nginx.conf"
    conf.write_text(site, encoding="utf-8")
    nginx = subprocess.Popen(
        ["nginx", "-c", str(conf), "-g", "daemon off;"], stderr=subprocess.PIPE, text=True
    )
    try:
        for _ in range(50):
            assert nginx.poll() is None, nginx.stderr.read()
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.1)
        yield port
    finally:
        nginx.terminate()
        nginx.wait(timeout=5)
        server.shutdown()
        server.server_close()
