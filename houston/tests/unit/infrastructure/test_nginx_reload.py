from app.infrastructure import enrollment_ca


def test_windows_nginx_reload_uses_the_native_prefix(monkeypatch):
    calls = []

    def fake_run(command, **_kwargs):
        calls.append(command)

        class Result:
            returncode = 0

        return Result()

    monkeypatch.setattr(enrollment_ca.os, "name", "nt")
    monkeypatch.setenv("KIDS_GALAXY_NGINX", r"C:\Program Files\Kids Galaxy\Houston\nginx\nginx.exe")
    monkeypatch.setenv("KIDS_GALAXY_NGINX_PREFIX", r"C:\Program Files\Kids Galaxy\Houston\nginx")
    monkeypatch.setattr(enrollment_ca.subprocess, "run", fake_run)
    enrollment_ca.reload_nginx_gateway()
    assert calls
    assert calls[0][1:] == [
        "-p",
        r"C:\Program Files\Kids Galaxy\Houston\nginx",
        "-c",
        "conf/kids-galaxy.conf",
        "-s",
        "reload",
    ]
