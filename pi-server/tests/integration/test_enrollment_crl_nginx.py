"""QR-enrolled cards must pass nginx CRL checks, then fail after revocation."""

from __future__ import annotations

import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest

from app.domain.enrollment import TabletRole
from app.infrastructure.certificate_signer import LocalEnrollmentSigner, write_nginx_crl
from tests.helpers_enrollment import make_csr, write_enrollment_pki


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _issue_server(cert_dir: Path) -> None:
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


@pytest.mark.skipif(shutil.which("nginx") is None, reason="nginx is required")
def test_enrolled_certificate_is_rejected_by_nginx_after_revocation(tmp_path):
    cert_dir = tmp_path / "certs"
    state_dir = tmp_path / "state"
    write_enrollment_pki(cert_dir)
    _issue_server(cert_dir)
    write_nginx_crl(cert_dir)
    signer = LocalEnrollmentSigner(cert_dir, state_dir)
    csr = make_csr(tmp_path)
    serial = "A" * 32
    pem = signer.sign_tablet(
        csr,
        role=TabletRole.KID,
        common_name="tablet-11111111-1111-4111-8111-111111111111",
        serial_hex=serial,
        not_before="20261224120000Z",
        not_after="20281225120000Z",
    )
    client_cert = tmp_path / "tablet.crt"
    client_key = tmp_path / "tablet.key"
    client_cert.write_text(
        pem + (cert_dir / "enrollment-ca.crt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    client_key.write_text((tmp_path / "tablet.key").read_text(encoding="utf-8"), encoding="utf-8")

    port = _free_port()
    conf = tmp_path / "nginx.conf"
    conf.write_text(
        "\n".join(
            [
                "worker_processes 1;",
                f"error_log {tmp_path / 'error.log'};",
                "pid " + str(tmp_path / "nginx.pid") + ";",
                "events { worker_connections 32; }",
                "http {",
                f"  access_log {tmp_path / 'access.log'};",
                f"  client_body_temp_path {tmp_path / 'body'};",
                f"  proxy_temp_path {tmp_path / 'proxy'};",
                f"  fastcgi_temp_path {tmp_path / 'fastcgi'};",
                f"  uwsgi_temp_path {tmp_path / 'uwsgi'};",
                f"  scgi_temp_path {tmp_path / 'scgi'};",
                "  server {",
                f"    listen 127.0.0.1:{port} ssl;",
                f"    ssl_certificate {cert_dir / 'server-fullchain.crt'};",
                f"    ssl_certificate_key {cert_dir / 'server.key'};",
                f"    ssl_client_certificate {cert_dir / 'ca.crt'};",
                f"    ssl_crl {cert_dir / 'ca.crl'};",
                "    ssl_verify_client on;",
                "    ssl_verify_depth 2;",
                "    location / { return 200 'ok'; }",
                "  }",
                "}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    proc = subprocess.Popen(
        ["nginx", "-c", str(conf), "-g", "daemon off;"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        time.sleep(0.4)
        if proc.poll() is not None:
            err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
            raise AssertionError(f"nginx exited: {err}")
        before = subprocess.run(
            [
                "curl",
                "-sk",
                "--cert",
                str(client_cert),
                "--key",
                str(client_key),
                f"https://127.0.0.1:{port}/",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert before.returncode == 0, before.stderr
        assert "ok" in before.stdout
        signer.revoke_serial(serial, legacy=False)
        write_nginx_crl(cert_dir)
        crl_text = subprocess.run(
            [
                "openssl",
                "crl",
                "-in",
                str(cert_dir / "enrollment-ca.crl"),
                "-noout",
                "-text",
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert serial in crl_text.replace(":", "").upper()
        combined = (cert_dir / "ca.crl").read_text(encoding="utf-8")
        assert combined.count("BEGIN X509 CRL") >= 2
        # Reload can race on a busy runner. Restart so nginx rereads ca.crl.
        subprocess.run(
            ["nginx", "-c", str(conf), "-s", "quit"],
            check=False,
            capture_output=True,
        )
        proc.wait(timeout=5)
        proc = subprocess.Popen(
            ["nginx", "-c", str(conf), "-g", "daemon off;"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        after = None
        for _ in range(20):
            time.sleep(0.2)
            after = subprocess.run(
                [
                    "curl",
                    "-sk",
                    "--cert",
                    str(client_cert),
                    "--key",
                    str(client_key),
                    f"https://127.0.0.1:{port}/",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if after.returncode != 0 or "ok" not in after.stdout:
                break
        assert after is not None
        assert after.returncode != 0 or "ok" not in after.stdout
    finally:
        proc.terminate()
        proc.wait(timeout=5)
