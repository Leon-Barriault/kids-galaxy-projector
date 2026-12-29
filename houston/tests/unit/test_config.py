"""
Settings parsing.

Environment values arrive as strings and may be blank or malformed. Defaults
must hold in every one of those cases, because a bad value here would otherwise
disable a safety limit (e.g. the upload size cap) at runtime.
"""

from pathlib import Path

import pytest

from app.config import (
    DEFAULT_ADVERTISE_SCHEME,
    DEFAULT_MAX_FILE_SIZE,
    DEFAULT_MAX_STORED_PLANETS,
    DEFAULT_RATE_LIMIT_SECONDS,
    Settings,
)


class TestDefaults:
    def test_sensible_defaults_with_empty_environment(self):
        settings = Settings.from_env({})
        assert settings.upload_dir == Path("uploads")
        assert settings.static_dir == Path("static")
        assert settings.max_file_size == DEFAULT_MAX_FILE_SIZE
        assert settings.max_stored_planets == DEFAULT_MAX_STORED_PLANETS
        assert settings.allowed_origins == ()
        assert settings.authorization_enabled is True

    def test_defaults_to_production_mode(self):
        assert Settings.from_env({}).is_development is False


class TestOverrides:
    def test_reads_paths_and_limits(self):
        settings = Settings.from_env(
            {
                "UPLOAD_DIR": "/data/planets",
                "STATIC_DIR": "/srv/static",
                "MAX_FILE_SIZE": "1048576",
                "MAX_STORED_PLANETS": "5",
            }
        )
        assert settings.upload_dir == Path("/data/planets")
        assert settings.static_dir == Path("/srv/static")
        assert settings.max_file_size == 1048576
        assert settings.max_stored_planets == 5

    def test_blank_values_fall_back_to_defaults(self):
        settings = Settings.from_env({"MAX_FILE_SIZE": "   ", "UPLOAD_DIR": ""})
        assert settings.max_file_size == DEFAULT_MAX_FILE_SIZE
        assert settings.upload_dir == Path("uploads")

    def test_non_numeric_values_fall_back_rather_than_crash(self):
        settings = Settings.from_env({"MAX_FILE_SIZE": "five megabytes"})
        assert settings.max_file_size == DEFAULT_MAX_FILE_SIZE

    def test_rate_limit_accepts_fractional_seconds(self):
        settings = Settings.from_env({"RATE_LIMIT_SECONDS": "0.5"})
        assert settings.rate_limit_seconds == 0.5

    def test_rate_limit_blank_and_invalid_keep_the_default(self):
        assert Settings.from_env({}).rate_limit_seconds == DEFAULT_RATE_LIMIT_SECONDS
        assert (
            Settings.from_env({"RATE_LIMIT_SECONDS": "soon"}).rate_limit_seconds
            == DEFAULT_RATE_LIMIT_SECONDS
        )


class TestAllowedOrigins:
    def test_wildcard_only_when_explicitly_requested(self):
        assert Settings.from_env({"ALLOWED_ORIGINS": "*"}).allowed_origins == ("*",)

    def test_comma_separated_list_is_split_and_trimmed(self):
        settings = Settings.from_env(
            {"ALLOWED_ORIGINS": "http://10.42.0.1:8000, https://kids-galaxy.local "}
        )
        assert settings.allowed_origins == (
            "http://10.42.0.1:8000",
            "https://kids-galaxy.local",
        )

    def test_empty_entries_are_dropped(self):
        settings = Settings.from_env({"ALLOWED_ORIGINS": "http://a,,http://b,"})
        assert settings.allowed_origins == ("http://a", "http://b")

    def test_secure_mode_allows_no_cross_origin_reads_by_default(self):
        settings = Settings.from_env({"AUTHORIZATION_ENABLED": "true"})
        assert settings.allowed_origins == ()

    def test_secure_mode_keeps_an_explicit_origin_list(self):
        settings = Settings.from_env(
            {"AUTHORIZATION_ENABLED": "true", "ALLOWED_ORIGINS": "https://kids-galaxy.local"}
        )
        assert settings.allowed_origins == ("https://kids-galaxy.local",)

    def test_default_is_not_a_wildcard(self):
        assert Settings.from_env({}).allowed_origins == ()
        assert Settings.from_env({"INSECURE_DEV": "1"}).allowed_origins == ()


class TestEnvironmentFlag:
    def test_development_aliases(self):
        for value in ("development", "dev", "local", "DEVELOPMENT"):
            assert Settings.from_env({"ENVIRONMENT": value}).is_development is True

    def test_production_is_not_development(self):
        for value in ("production", "prod", "staging"):
            assert Settings.from_env({"ENVIRONMENT": value}).is_development is False


class TestDiscoveryAdvertisement:
    def test_defaults_to_http(self):
        assert Settings.from_env({}).advertise_scheme == DEFAULT_ADVERTISE_SCHEME
        assert Settings.from_env({}).advertise_scheme == "http"

    def test_https_is_accepted_for_mtls_field_deployments(self):
        settings = Settings.from_env({"ADVERTISE_SCHEME": "https", "PORT": "8443"})
        assert settings.advertise_scheme == "https"
        assert settings.port == 8443

    def test_scheme_is_case_and_whitespace_tolerant(self):
        assert Settings.from_env({"ADVERTISE_SCHEME": " HTTPS "}).advertise_scheme == "https"

    def test_unknown_scheme_falls_back_instead_of_advertising_a_bad_url(self):
        assert Settings.from_env({"ADVERTISE_SCHEME": "ftp"}).advertise_scheme == "http"

    def test_advertise_host_defaults_to_the_room_local_name(self):
        assert Settings.from_env({}).advertise_host == "kids-galaxy.local"

    def test_advertise_host_accepts_the_short_alias(self):
        settings = Settings.from_env({"ADVERTISE_HOST": "galaxy.local"})
        assert settings.advertise_host == "galaxy.local"

    def test_advertise_host_rejects_a_public_name(self):
        assert Settings.from_env({"ADVERTISE_HOST": "evil.example"}).advertise_host == (
            "kids-galaxy.local"
        )


class TestAuthorizationSettings:
    def test_authorization_is_on_by_default(self):
        assert Settings.from_env({}).authorization_enabled is True

    def test_insecure_dev_is_an_explicit_opt_out(self):
        settings = Settings.from_env({"INSECURE_DEV": "1"})
        assert settings.authorization_enabled is False
        assert settings.insecure_dev is True

    def test_insecure_dev_defaults_off(self):
        assert Settings.from_env({}).insecure_dev is False

    def test_explicit_authorization_flag_wins_over_insecure_dev(self):
        settings = Settings.from_env({"INSECURE_DEV": "1", "AUTHORIZATION_ENABLED": "true"})
        assert settings.authorization_enabled is True

    def test_secure_deployment_can_enable_authorization(self):
        assert Settings.from_env({"AUTHORIZATION_ENABLED": "true"}).authorization_enabled is True

    def test_trusted_role_proxies_default_to_loopback_only(self):
        assert Settings.from_env({}).trusted_role_proxy_hosts == ("127.0.0.1", "::1")

    def test_trusted_role_proxy_hosts_are_parsed_as_csv(self):
        settings = Settings.from_env({"TRUSTED_ROLE_PROXY_HOSTS": "127.0.0.1, ::1, 10.0.0.2"})
        assert settings.trusted_role_proxy_hosts == (
            "127.0.0.1",
            "::1",
            "10.0.0.2",
        )


@pytest.mark.parametrize("value", ["0", "-1"])
@pytest.mark.parametrize(
    ("key", "field"),
    [
        ("MAX_STORED_PLANETS", "max_stored_planets"),
        ("GALLERY_SIZE", "gallery_size"),
        ("MAX_FILE_SIZE", "max_file_size"),
        ("MAX_DIMENSION", "max_dimension"),
        ("TEXTURE_SIZE", "texture_size"),
    ],
)
def test_a_limit_of_nothing_is_not_a_limit(key, field, value):
    """MAX_STORED_PLANETS=0 kept every planet and showed none of them."""
    assert getattr(Settings.from_env({key: value}), field) == getattr(Settings(), field)


class TestSharingTheApps:
    def test_the_folder_and_the_name_the_adult_knows(self):
        settings = Settings.from_env(
            {"APPS_DIR": "/app/apps", "APPS_FOLDER_NAME": " houston/apps ", "ROOM_ADDRESS": " "}
        )
        assert settings.apps_dir == Path("/app/apps")
        assert settings.apps_folder_name == "houston/apps"
        assert settings.room_address is None

    @pytest.mark.parametrize(
        ("raw", "address"),
        [
            ("192.168.0.52", "192.168.0.52"),
            (" 10.42.0.1 ", "10.42.0.1"),
            ("kids-galaxy.local", None),
            ("192.168.0.52:8443", None),
            ("999.1.1.1", None),
            ("fe80::1", None),
        ],
    )
    def test_only_an_address_that_a_link_can_hold(self, raw, address):
        assert Settings.from_env({"ROOM_ADDRESS": raw}).room_address == address
