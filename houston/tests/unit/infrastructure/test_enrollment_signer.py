import pytest

from app.domain.enrollment import TabletRole
from app.infrastructure.certificate_signer import (
    LocalEnrollmentSigner,
    SignerUnavailable,
    UnavailableSigner,
    write_nginx_crl,
)
from app.infrastructure.openssl_csr import fingerprint_sha256, inspect_csr_pem
from tests.helpers_enrollment import make_csr, write_enrollment_pki


def test_inspect_and_sign_with_local_enrollment_ca(tmp_path):
    cert_dir = tmp_path / "certs"
    write_enrollment_pki(cert_dir)
    csr = make_csr(tmp_path, "/CN=ignored/OU=manager")
    info = inspect_csr_pem(csr)
    assert info.algorithm == "EC"
    signer = LocalEnrollmentSigner(cert_dir, tmp_path / "state")
    pem = signer.sign_tablet(
        csr,
        role=TabletRole.KID,
        common_name="tablet-11111111-1111-4111-8111-111111111111",
        serial_hex="A" * 32,
        not_before="20261224120000Z",
        not_after="20281225120000Z",
    )
    assert "BEGIN CERTIFICATE" in pem
    assert signer.ca_fingerprint_sha256() == fingerprint_sha256(cert_dir / "ca.crt")
    assert "BEGIN CERTIFICATE" in signer.room_ca_pem()
    assert "BEGIN CERTIFICATE" in signer.enrollment_ca_pem()
    signer.revoke_serial("A" * 32, legacy=False)
    signer.revoke_serial("B" * 32, legacy=True)
    assert (cert_dir / "enrollment-ca.crl").is_file()
    assert (cert_dir / "ca.crl").is_file()
    assert (cert_dir / "enrollment-ca-db" / "index.txt").is_file()


def test_unavailable_signer_still_inspects(tmp_path):
    csr = make_csr(tmp_path)
    signer = UnavailableSigner()
    assert signer.inspect_csr(csr).algorithm == "EC"
    with pytest.raises(SignerUnavailable):
        signer.sign_tablet(csr)
    with pytest.raises(SignerUnavailable):
        signer.room_ca_pem()
    signer.revoke_serial("AA", legacy=True)


def test_write_nginx_crl_keeps_inode_and_advances_mtime(tmp_path):
    cert_dir = tmp_path / "certs"
    write_enrollment_pki(cert_dir)
    write_nginx_crl(cert_dir)
    crl = cert_dir / "ca.crl"
    before = crl.stat()
    write_nginx_crl(cert_dir)
    after = crl.stat()
    assert after.st_ino == before.st_ino
    assert int(after.st_mtime) > int(before.st_mtime)
    assert crl.read_text(encoding="utf-8").count("BEGIN X509 CRL") >= 2
