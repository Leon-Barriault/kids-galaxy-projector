from datetime import UTC, datetime, timedelta

import pytest

from app.application.enrollment_use_cases import EnrollmentUseCases
from app.domain.enrollment import (
    EnrollmentToken,
    PublicKeyInfo,
    TabletRecord,
    TabletRole,
    TabletStatus,
    hash_token,
)
from app.domain.enrollment_errors import (
    EnrollmentSignerUnavailableError,
    LastManagerError,
    ManagerAlreadyLinkedError,
    SetupLockedError,
    TokenUsedError,
)
from app.infrastructure.enrollment_store import JsonEnrollmentStore
from app.ports import CertificateSigner, CertificateSignerUnavailable

CSR = "-----BEGIN CERTIFICATE REQUEST-----\nOK\n"


class FakeSigner(CertificateSigner):
    def inspect_csr(self, csr_pem: str) -> PublicKeyInfo:
        if "BAD" in csr_pem:
            raise ValueError("csr")
        return PublicKeyInfo("EC", 256, "prime256v1")

    def sign_tablet(self, csr_pem: str, **_kwargs) -> str:
        return "-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----\n"

    def room_ca_pem(self) -> str:
        return "-----BEGIN CERTIFICATE-----\nCA\n-----END CERTIFICATE-----\n"

    def enrollment_ca_pem(self) -> str:
        return "-----BEGIN CERTIFICATE-----\nECA\n-----END CERTIFICATE-----\n"

    def ca_fingerprint_sha256(self) -> str:
        return "ab" * 32

    def revoke_serial(self, serial_hex: str, *, legacy: bool) -> None:
        self.last_revoked = (serial_hex, legacy)


def _cases(tmp_path):
    store = JsonEnrollmentStore(tmp_path)
    signer = FakeSigner()
    return EnrollmentUseCases(store, signer), store, signer


def test_mint_and_enroll_burns_token(tmp_path):
    cases, store, _signer = _cases(tmp_path)
    minted = cases.mint_token("kid")
    result = cases.enroll(minted["token"], "-----BEGIN CERTIFICATE REQUEST-----\nOK\n")
    assert result["role"] == "kid"
    assert result["tablet_id"].startswith("tablet-")
    try:
        cases.enroll(minted["token"], "-----BEGIN CERTIFICATE REQUEST-----\nOK\n")
        raise AssertionError("burned token must fail")
    except TokenUsedError:
        pass
    assert store.load_tablets()[0].status is TabletStatus.LINKED


def test_the_room_knows_which_kinds_of_tablet_it_has(tmp_path):
    cases, _store, _signer = _cases(tmp_path)
    cases.import_legacy_tablet(name="kid-1", role_value="kid", serial="AB12")
    assert not cases.kid_already_linked(), "a card made ahead is not a tablet yet"
    cases.enroll(cases.mint_token("kid")["token"], CSR)
    assert cases.kid_already_linked()
    assert not cases.manager_already_linked()
    cases.enroll(cases.mint_token("manager")["token"], CSR)
    assert cases.manager_already_linked()


def test_setup_requires_unlock_and_blocks_second_manager(tmp_path):
    cases, store, _signer = _cases(tmp_path)
    try:
        cases.mint_setup_token("manager")
        raise AssertionError("locked setup must fail")
    except SetupLockedError:
        pass
    cases.unlock_setup()
    minted = cases.mint_setup_token("manager")
    cases.enroll(minted["token"], "-----BEGIN CERTIFICATE REQUEST-----\nOK\n")
    try:
        cases.mint_setup_token("manager")
        raise AssertionError("second manager QR must fail")
    except ManagerAlreadyLinkedError:
        pass
    tablets = store.load_tablets()
    tablets.append(TabletRecord("tablet-kid", TabletRole.KID, 1, "CC", TabletStatus.LINKED, False))
    store.save_tablets(tablets)


def test_cannot_remove_last_manager(tmp_path):
    cases, store, _signer = _cases(tmp_path)
    store.save_tablets(
        [
            TabletRecord(
                "tablet-mgr",
                TabletRole.MANAGER,
                1,
                "AA",
                TabletStatus.LINKED,
                False,
            )
        ]
    )
    try:
        cases.remove_tablet("tablet-mgr", "CC")
        raise AssertionError("last manager must stay")
    except LastManagerError:
        pass


def test_the_computer_of_the_room_can_remove_the_last_manager(tmp_path):
    cases, _store, _signer = _cases(tmp_path)
    linked = cases.enroll(cases.mint_token("manager")["token"], CSR)
    cases.remove_tablet(linked["tablet_id"], None)
    assert not cases.manager_already_linked()


def test_a_forgotten_tablet_stays_refused(tmp_path):
    cases, _store, _signer = _cases(tmp_path)
    cases.import_legacy_tablet(name="kid-1", role_value="kid", serial="AB12")
    linked = cases.enroll(cases.mint_token("kid")["token"], CSR)
    made_ahead = cases.list_tablets()["tablets"][0]
    assert [item["in_use"] for item in cases.list_tablets()["tablets"]] == [False, True]
    cases.remove_tablet(made_ahead["tablet_id"], None)
    assert cases.forget_removed_tablets() == {"forgotten": 1}

    names = [item["tablet_id"] for item in cases.list_tablets()["tablets"]]
    assert names == [linked["tablet_id"]]
    assert cases.is_revoked("AB12")
    cases.import_legacy_tablet(name="kid-1", role_value="kid", serial="AB12")
    assert len(cases.list_tablets()["tablets"]) == 1, "a restart does not bring it back"


def test_remove_kid_revokes_serial(tmp_path):
    cases, store, signer = _cases(tmp_path)
    store.save_tablets(
        [
            TabletRecord("tablet-kid", TabletRole.KID, 1, "BB", TabletStatus.LINKED, True),
            TabletRecord(
                "tablet-mgr",
                TabletRole.MANAGER,
                1,
                "AA",
                TabletStatus.LINKED,
                False,
            ),
        ]
    )
    cases.remove_tablet("tablet-kid", "AA")
    assert cases.is_revoked("BB")
    assert signer.last_revoked[0] == "BB"
    listed = cases.list_tablets("fr")
    assert listed["tablets"][0]["name"].startswith("Tablette")


def test_relink_and_legacy_import(tmp_path):
    cases, store, _signer = _cases(tmp_path)
    cases.import_legacy_tablet(name="kid-1", role_value="kid", serial="dd")
    cases.import_legacy_tablet(name="kid-1", role_value="kid", serial="dd")
    tablet_id = store.load_tablets()[0].tablet_id
    minted = cases.prepare_relink(tablet_id)
    assert minted["role"] == "kid"
    cases.mark_seen("DD")
    assert store.load_tablets()[0].last_seen_at is not None


def test_a_tablet_tells_its_name_and_keeps_it(tmp_path):
    cases, _store, _signer = _cases(tmp_path)
    linked = cases.enroll(cases.mint_token("kid")["token"], CSR)
    cases.mark_seen(linked["serial"], "  Tablette\n de Léon\u202e" + "x" * 90)
    cases.mark_seen(linked["serial"])
    name = cases.list_tablets()["tablets"][0]["device_name"]
    assert name.startswith("Tablette de Léonx")
    assert len(name) == 60
    cases.remove_tablet(linked["tablet_id"], None)
    assert cases.list_tablets()["tablets"][0]["device_name"] == name


def test_mark_seen_cannot_restore_a_burned_token(tmp_path):
    import threading

    cases, store, _signer = _cases(tmp_path)
    minted = cases.mint_token("kid")
    store.save_tablets(
        [TabletRecord("tablet-kid", TabletRole.KID, 1, "BB", TabletStatus.LINKED, False)]
    )
    errors: list[BaseException] = []

    def enroll_once() -> None:
        try:
            cases.enroll(minted["token"], "-----BEGIN CERTIFICATE REQUEST-----\nOK\n")
        except BaseException as error:
            errors.append(error)

    def touch_session() -> None:
        for _ in range(40):
            cases.mark_seen("BB")

    workers = [
        threading.Thread(target=enroll_once),
        threading.Thread(target=touch_session),
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert errors == []
    tokens = store.load_tokens()
    assert tokens[0].burned is True
    serials = {item.serial for item in store.load_tablets()}
    linked = [
        item
        for item in store.load_tablets()
        if item.status is TabletStatus.LINKED and item.serial != "BB"
    ]
    assert linked
    assert "BB" in serials


def test_legacy_relink_issues_a_tablet_uuid(tmp_path):
    cases, store, _signer = _cases(tmp_path)
    cases.import_legacy_tablet(name="kid-1", role_value="kid", serial="dd")
    tablet_id = store.load_tablets()[0].tablet_id
    assert tablet_id.startswith("tablet-")
    minted = cases.prepare_relink(tablet_id)
    result = cases.enroll(minted["token"], "-----BEGIN CERTIFICATE REQUEST-----\nOK\n")
    assert result["tablet_id"].startswith("tablet-")


def test_enroll_rejects_expired_token(tmp_path):
    from app.domain.enrollment_errors import TokenExpiredError

    cases, store, _signer = _cases(tmp_path)
    now = datetime.now(UTC)
    store.save_tokens(
        [
            EnrollmentToken(
                hash_token("expired-token-value-123"),
                TabletRole.KID,
                now - timedelta(minutes=1),
            )
        ]
    )
    try:
        cases.enroll("expired-token-value-123", "-----BEGIN CERTIFICATE REQUEST-----\nOK\n")
        raise AssertionError("expired token must fail")
    except TokenExpiredError:
        pass
    assert store.load_tokens()[0].burned is True


def test_expired_token_and_store_roundtrip(tmp_path):
    store = JsonEnrollmentStore(tmp_path)
    now = datetime.now(UTC)
    store.save_tokens(
        [
            EnrollmentToken(
                hash_token("old-token-value-123"),
                TabletRole.KID,
                now - timedelta(minutes=1),
            )
        ]
    )
    store.unlock_setup(now.timestamp() + 10)
    assert store.setup_unlocked_until() > now.timestamp()
    store.revoke_serial("ff")
    assert "FF" in store.revoked_serials()


class DownSigner(FakeSigner):
    def ensure_ready(self) -> None:
        raise CertificateSignerUnavailable("signer socket")

    def revoke_serial(self, serial_hex: str, *, legacy: bool) -> None:
        raise CertificateSignerUnavailable("signer socket")


CSR = "-----BEGIN CERTIFICATE REQUEST-----\nOK\n"


def test_no_qr_code_is_shown_while_the_signer_is_down(tmp_path):
    """The code used to appear, get scanned, and only then fail."""
    cases = EnrollmentUseCases(JsonEnrollmentStore(tmp_path), DownSigner())
    with pytest.raises(EnrollmentSignerUnavailableError):
        cases.mint_token("kid")


def test_a_code_survives_a_signer_that_is_down(tmp_path):
    """The adult restarts the room and presses Retry. The same code must work."""
    cases, store, _signer = _cases(tmp_path)
    minted = cases.mint_token("kid")
    with pytest.raises(EnrollmentSignerUnavailableError):
        EnrollmentUseCases(store, DownSigner()).enroll(minted["token"], CSR)
    assert cases.enroll(minted["token"], CSR)["role"] == "kid"


def test_a_tablet_is_removed_even_when_the_cancel_list_cannot_be_refreshed(tmp_path):
    cases, store, _signer = _cases(tmp_path)
    tablet = cases.enroll(cases.mint_token("kid")["token"], CSR)

    down = EnrollmentUseCases(store, DownSigner())
    assert down.remove_tablet(tablet["tablet_id"], None)["status"] == "removed"

    assert down.is_revoked(tablet["serial"])
    assert store.load_tablets()[0].status is TabletStatus.REMOVED
