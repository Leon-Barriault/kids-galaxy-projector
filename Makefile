.PHONY: help install-dev lint lint-python lint-docker lint-shell lint-kotlin \
        arch i18n version test test-unit test-integration test-android build-android \
        docker-up docker-down pi-up dev-up certs setup-room install-room stop-room \
        open-projector vendor-three verify check-projector

help:
	@echo "Kids Galaxy Projector - common targets"
	@echo "  make install-dev      - install runtime + test dependencies"
	@echo "  make install-projector-checks - adds Playwright + Chromium for the browser checks"
	@echo "  make lint             - lint all layers (Python, Docker, shell, Kotlin)"
	@echo "  make arch             - enforce clean-architecture boundaries"
	@echo "  make i18n             - English/French catalog key parity"
	@echo "  make version          - every part has the number of the newest version"
	@echo "  make test-unit        - fast unit tests (domain/application/infrastructure)"
	@echo "  make test-integration - end-to-end API tests"
	@echo "  make test             - both Python suites"
	@echo "  make test-android     - JVM unit tests for the Android app"
	@echo "  make build-android    - assemble the debug APK"
	@echo "  make verify           - lint + arch + all tests (what CI runs)"
	@echo "  make check-projector  - play every browser check of the wall and its pages"
	@echo "  make check-render-math - bevel/environment/tone-curve checks, no GPU needed"
	@echo "  make dev-up           - full debug environment: server + emulator"
	@echo "  make docker-up        - start local stack (no hardware needed)"
	@echo "  make pi-up            - deploy the secure mTLS gateway"
	@echo "  make docker-down"
	@echo "  make setup-room       - start the galaxy computer for a real room"
	@echo "  make install-room     - preflight, certificates, and start the room"
	@echo "  make stop-room        - stop the galaxy program and keep the planets"
	@echo "  make open-projector   - open the galaxy page full screen"
	@echo "  make certs            - generate mTLS certificates"
	@echo "  make vendor-three     - refresh the vendored Three.js build"

install-dev:
	cd houston && pip install -r requirements-dev.txt

install-projector-checks:
	cd houston && pip install -r requirements-projector.txt
	python -m playwright install --with-deps chromium

# -------------------- linting --------------------

lint: lint-python lint-docker lint-shell lint-kotlin

lint-python:
	cd houston && ruff check . --config ruff.toml
	cd houston && ruff format --check . --config ruff.toml

lint-docker:
	hadolint --config .hadolint.yaml houston/Dockerfile

lint-shell:
	shellcheck -x scripts/setup_hotspot.sh scripts/start_kiosk.sh scripts/dev-up.sh \
		scripts/setup_room.sh scripts/stop_room.sh scripts/open_projector.sh \
		scripts/open_manager.sh scripts/prepare_kid_tablet.sh scripts/prepare_manager_tablet.sh \
		scripts/build_tablets.sh scripts/setup_host.sh scripts/check_room.sh \
		scripts/backup_room.sh scripts/restore_room.sh scripts/update_room.sh \
		scripts/clear_planet_names.sh scripts/reset_manager_pin.sh \
		scripts/rollback_room.sh scripts/production_certs.sh \
		scripts/check_production_certs.sh scripts/enroll_tablet.sh \
		scripts/create_tablet_keystore.sh \
		scripts/provision_kid_tablet.sh \
		scripts/replace_kid_tablet.sh scripts/wsl_bringup.sh \
		scripts/check_wsl_detect.sh scripts/print_windows_commands.sh \
		scripts/install_room.sh scripts/check_install_room.sh \
		scripts/check_room_scripts.sh \
		scripts/js/run-checks.sh \
		scripts/lib/room.sh scripts/lib/wsl.sh scripts/lib/room_address.sh \
		scripts/lib/install_preflight.sh scripts/lib/enroll.sh scripts/lib/wall.sh \
		houston/certs/generate_certs.sh

lint-kotlin:
	@command -v ktlint >/dev/null 2>&1 || { echo "Install ktlint: https://github.com/pinterest/ktlint"; exit 1; }
	cd android && ktlint --relative --editorconfig=.editorconfig \
		"app/src/**/*.kt" "manager/src/**/*.kt" "connection/src/**/*.kt" \
		"look/src/**/*.kt"

# -------------------- architecture --------------------

# These guard the layering. They are cheap and catch the mistake that is easiest
# to make by accident: reaching for a framework type inside the domain.
arch:
	@echo "==> Kotlin domain must not import Android or Compose"
	@! grep -rn "^import \(android\|androidx\)" android/app/src/main/kotlin/com/kidsgalaxy/domain/ \
		|| { echo "FAIL: domain layer is not framework-free"; exit 1; }
	@echo "==> Kotlin dependencies must point inwards"
	@! grep -rn "com\.kidsgalaxy\.\(data\|presentation\|ui\|di\)" android/app/src/main/kotlin/com/kidsgalaxy/domain/ \
		|| { echo "FAIL: domain depends on an outer layer"; exit 1; }
	@echo "==> Python domain/application must not import FastAPI or Pillow"
	@! grep -rn "^\(import\|from\) \(fastapi\|starlette\|PIL\)" houston/app/domain/ houston/app/application/ \
		|| { echo "FAIL: domain/application depends on a framework"; exit 1; }
	@echo "==> Projector assets must not reference the public internet"
	@! grep -rnE "https?://" \
		houston/static/index.html \
		houston/static/galaxy.js \
		houston/static/projector/ \
		houston/static/manager/index.html \
		houston/static/manager/manager.css \
		houston/static/get/ \
		|| { echo "FAIL: static assets reference remote resources"; exit 1; }
	@echo "All architecture boundaries hold."

# English and Canadian French catalogs must have the same keys. Missing or
# extra keys, mismatched placeholders, and French punctuation without a
# non-breaking space fail the gate.
i18n:
	python3 scripts/check_i18n_parity.py

# The apps, the server and the Windows setup carry the number of the newest version in
# CHANGELOG.md. BRANCHING.md tells how a version is made.
version:
	python3 scripts/check_version_numbers.py

# -------------------- tests --------------------

test-unit:
	cd houston && python -m pytest tests/unit/ -v --cov=app --cov=main --cov-report=term-missing

test-integration:
	cd houston && python -m pytest tests/integration/ -v --cov=app --cov=main --cov-report=term-missing

test: test-unit test-integration

test-android:
	cd android && ./gradlew testDebugUnitTest

build-android:
	cd android && ./gradlew assembleDebug

verify: lint arch i18n version test test-android

# The projector needs WebGL, a live server and a real EventSource. This target
# plays every browser check, about ten minutes. Run it before a pull request that
# changes the wall: the pull request itself only runs the first four. GitHub plays
# the others at night (.github/workflows/wall-checks.yml).
check-projector:
	@command -v python3 >/dev/null || { echo "python3 required"; exit 1; }
	python3 scripts/check_projector.py
	python3 scripts/check_projector_reconnect.py
	python3 scripts/check_setup_page.py
	python3 scripts/check_manager_page.py
	python3 scripts/check_webgl_export_snapshot.py
	python3 scripts/check_ring_color_fidelity.py
	python3 scripts/check_wall_memory.py
	python3 scripts/check_projector_live_after_snapshot.py
	python3 scripts/check_manifest_stroke_projection.py
	python3 scripts/check_graphics_recovery.py
	python3 scripts/check_planet_visits.py
	python3 scripts/check_seasonal_themes.py
	python3 scripts/check_astronauts.py
	python3 scripts/check_projector_snapshot_framing.py
	python3 scripts/check_front_view_rendering.py
	python3 scripts/check_stroke_edges.py

check-render-math:
	@command -v node >/dev/null || { echo "node required"; exit 1; }
	bash scripts/js/run-checks.sh

# -------------------- local stack --------------------

# Everything a debugging session needs, in one step: the server container
# built and healthy, then an emulator if no device is attached. This is what
# Android Studio runs as a before-launch step of "App (local debug)".
dev-up:
	./scripts/dev-up.sh

docker-up:
	docker compose up --build

docker-down:
	docker compose down

# Field deployment. FastAPI stays on loopback; nginx is the tablet door.
# Certificates must already exist (make certs or scripts/setup_room.sh).
pi-up:
	@test -f houston/certs/ca.crt -a -f houston/certs/server.crt \
		-a -f houston/certs/server.key -a -f houston/certs/ca.crl \
		-a -f houston/certs/server-fullchain.crt \
		-a -f houston/certs/enrollment-ca.crt \
		|| { echo "Generate certificates first: make certs SERVER_IP=<lan-ip>"; exit 1; }
	ROOM_UID="$$(id -u)" ROOM_GID="$$(id -g)" \
		docker compose -f docker-compose.secure.yml up -d --build

certs:
	@test -n "$(SERVER_IP)" || { echo "Set SERVER_IP to this computer's LAN address."; exit 1; }
	cd houston/certs && chmod +x generate_certs.sh && SERVER_IP="$(SERVER_IP)" ./generate_certs.sh

# One first-time start for the computer that feeds the projector.
setup-room:
	bash scripts/setup_room.sh

install-room:
	bash scripts/install_room.sh

stop-room:
	bash scripts/stop_room.sh

open-projector:
	bash scripts/open_projector.sh

# Refresh the vendored Three.js build. Pinned so the offline projector and the
# import map cannot drift apart.
# Three.js version vendored into houston/static/vendor. Bump here only.
THREE_VERSION ?= 0.185.1

# NOTE: since r16x, three.module.js is NOT self-contained - it imports from
# three.core.js. Both must be vendored or the projector fails to load offline.
vendor-three:
	cd houston/static/vendor && npm pack three@$(THREE_VERSION) \
		&& tar -xzf three-$(THREE_VERSION).tgz \
		&& cp package/build/three.module.js three.module.js \
		&& cp package/build/three.core.js three.core.js \
		&& mkdir -p jsm/controls \
		&& cp package/examples/jsm/controls/OrbitControls.js jsm/controls/OrbitControls.js \
		&& cp package/LICENSE THREE_LICENSE.txt \
		&& rm -rf package three-$(THREE_VERSION).tgz
	@echo "Vendored Three.js $(THREE_VERSION) refreshed."
	@test -f houston/static/vendor/three.core.js \
		|| { echo "ERROR: three.core.js missing - the projector will not load."; exit 1; }
