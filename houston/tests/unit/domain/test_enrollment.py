from datetime import UTC, datetime, timedelta

from app.domain.enrollment import (
    EnrollmentToken,
    PublicKeyInfo,
    TabletRecord,
    TabletRole,
    TabletStatus,
    can_mint_token,
    can_remove_tablet,
    certificate_window,
    ensure_public_key,
    hash_token,
    new_enrollment_token,
    token_ttl,
    tokens_match,
)


def test_token_has_at_least_256_bits_and_hash_is_stable():
    token = new_enrollment_token()
    assert len(token) >= 32
    digest = hash_token(token)
    assert len(digest) == 64
    assert tokens_match(token, digest)
    assert not tokens_match(token + "x", digest)


def test_manager_token_ttl_is_shorter_than_kid():
    assert token_ttl(TabletRole.MANAGER) == timedelta(minutes=3)
    assert token_ttl(TabletRole.KID) == timedelta(minutes=5)


def test_active_token_caps():
    now = datetime.now(UTC)
    kid_tokens = [
        EnrollmentToken(f"{index:064x}", TabletRole.KID, now + timedelta(minutes=4))
        for index in range(5)
    ]
    assert not can_mint_token(kid_tokens, TabletRole.KID, now)
    manager_tokens = [EnrollmentToken("a" * 64, TabletRole.MANAGER, now + timedelta(minutes=2))]
    assert not can_mint_token(manager_tokens, TabletRole.MANAGER, now)


def test_public_key_rules():
    ensure_public_key(PublicKeyInfo("EC", 256, "prime256v1"))
    ensure_public_key(PublicKeyInfo("RSA", 2048))
    try:
        ensure_public_key(PublicKeyInfo("RSA", 1024))
        raise AssertionError("short RSA must fail")
    except ValueError:
        pass


def test_certificate_window_backdates_one_day():
    now = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)
    not_before, not_after = certificate_window(now, TabletRole.KID)
    assert not_before == now - timedelta(hours=24)
    assert not_after == now + timedelta(days=730)


def test_cannot_remove_last_manager_or_self():
    tablets = [
        TabletRecord("tablet-a", TabletRole.MANAGER, 1, "AA", TabletStatus.LINKED, False),
        TabletRecord("tablet-b", TabletRole.KID, 1, "BB", TabletStatus.LINKED, False),
    ]
    try:
        can_remove_tablet(tablets, "tablet-a", "CC")
        raise AssertionError("last manager must stay")
    except PermissionError as error:
        assert str(error) == "last_manager"
    try:
        can_remove_tablet(tablets, "tablet-b", "BB")
        raise AssertionError("self revoke must fail")
    except PermissionError as error:
        assert str(error) == "self"
    can_remove_tablet(tablets, "tablet-a", None)  # The computer of the room has no card.
