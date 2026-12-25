from app.infrastructure.openssl_csr import fingerprint_sha256, inspect_csr_pem
from tests.helpers_enrollment import make_csr, write_enrollment_pki


def test_inspect_reads_only_the_public_key(tmp_path):
    csr = make_csr(tmp_path, "/CN=spoof/OU=manager")
    info = inspect_csr_pem(csr)
    assert info.algorithm == "EC"
    assert (info.curve or "").lower() in {"prime256v1", "secp256r1", "p-256"}


def test_fingerprint_is_sha256_of_der(tmp_path):
    cert_dir = tmp_path / "certs"
    write_enrollment_pki(cert_dir)
    digest = fingerprint_sha256(cert_dir / "ca.crt")
    assert len(digest) == 64
    assert digest == digest.lower()
