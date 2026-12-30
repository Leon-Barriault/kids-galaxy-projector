#!/usr/bin/env bash
#
# Run the projector's rendering-maths checks under plain Node.
#
# These cover the parts of the render that are arithmetic rather than pixels:
# the bevel profile and normal welding in BeveledPatchRelief.js, the radiance
# field in StudioEnvironment.js, and the tone-curve exposure match behind
# GalaxyScene.js. None of it needs a GPU, a browser or a running server, which
# is the point - the Playwright checks in scripts/ cannot run without Chromium,
# and these numbers are exactly the ones worth catching before you get that far.
#
# The modules under test import three by bare specifier, resolved in the browser
# by the importmap in houston/static/index.html. Node has no importmap, so this
# assembles a scratch directory with a node_modules shim pointing at the same
# vendored build and runs there. Nothing is written inside the repository.

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
projector="${repo_root}/houston/static/projector"
vendor="${repo_root}/houston/static/vendor/three.module.js"

command -v node >/dev/null || { echo "node required" >&2; exit 1; }
[ -f "${vendor}" ] || { echo "vendored three.js not found at ${vendor}" >&2; exit 1; }

scratch="$(mktemp -d)"
trap 'rm -rf "${scratch}"' EXIT

mkdir -p "${scratch}/node_modules/three"
cat > "${scratch}/node_modules/three/package.json" <<'JSON'
{ "name": "three", "version": "0.0.0", "type": "module", "main": "index.js", "exports": "./index.js" }
JSON
printf "export * from '%s';\n" "${vendor}" > "${scratch}/node_modules/three/index.js"
echo '{ "type": "module" }' > "${scratch}/package.json"

cp "${projector}/BeveledPatchRelief.js" "${projector}/StudioEnvironment.js" \
   "${projector}/ManifestStrokeSurface.js" "${projector}/ManifestMaps.js" \
   "${projector}/ManifestMapsClient.js" "${projector}/ReliefFields.js" \
   "${projector}/FrontViewProjection.js"    "${projector}/PlanetLoader.js" \
   "${projector}/LiveUpdates.js" "${projector}/ProjectorBehaviorController.js" \
   "${projector}/ProjectorBuildWatcher.js" "${projector}/ShuttlePointer.js" \
   "${projector}/PlanetEntity.js" "${projector}/ThemeVisualFactory.js" \
   "${projector}/ThemeAsteroidFactory.js" "${projector}/MotionPolicy.js" \
   "${projector}/WallPresentation.js" "${projector}/PlanetAnimator.js" \
   "${projector}/StrokePaintTimeline.js" "${projector}/StrokeReplay.js" \
   "${projector}/ThemeRegistry.js" "${projector}/HolidayRegistry.js" \
   "${projector}/AtmosphereRim.js" \
   "${projector}/ArrivalPresentation.js" "${projector}/ScreenWakeLock.js" \
   "${projector}/GalleryView.js" "${projector}/SaturnPlanetRings.js" \
   "${projector}/PaintedColour.js" "${projector}/PlanetBody.js" \
   "${projector}/PictureRate.js" "${projector}/PlanetShadows.js" \
   "${projector}/VisitPlan.js" "${projector}/HolidayScene.js" "${projector}/PaintedOnce.js" \
   "${projector}/HolidayName.js" "${projector}/messages.js" \
   "${projector}/HolidayFriends.js" "${projector}/Astronauts.js" \
   "${projector}/SpaceSuit.js" "${projector}/GoldenVisor.js" \
   "${projector}/CardFriends.js" "${projector}/PlanetSurface.js" \
   "${projector}/ChristmasGrove.js" "${projector}/FriendShapes.js" \
   "${scratch}/"
cp -r "${projector}/holidays" "${scratch}/"
cp "${repo_root}/scripts/js/"*.mjs "${scratch}/"

# PlanetLoader imports PlanetEntity, which pulls in the composed render helpers
# and most of the projector. The functions under test touch none of that, so the
# import is stubbed rather than the whole scene graph copied in. The stub keeps
# just enough of the lifecycle (id, order, dispose) for the planet-rendering
# switch check to drive PlanetLoader.
cat > "${scratch}/PlanetEntity.js" <<'JS'
export class PlanetEntity {
  constructor({ payload, order } = {}) {
    this.id = payload?.id;
    this.order = order;
    this.disposed = false;
    this.mesh = { userData: {} };
  }

  applyTexture() {}

  startPainting() {}

  takeOrbit(orbit) {
    Object.assign(this, orbit);
  }

  update() {}

  dispose() {
    this.disposed = true;
  }
}
JS

status=0
for check in check_relief_geometry.mjs check_studio_environment.mjs \
             check_internal_gap_fill.mjs check_front_view_projection.mjs \
             check_planet_rendering_switch.mjs check_projector_build_watcher.mjs \
             check_shuttle_pointer.mjs check_christmas_visuals.mjs \
             check_orbit_lanes.mjs check_wall_presentation.mjs \
             check_stroke_replay.mjs check_painted_strokes.mjs \
             check_picture_rate.mjs check_visit_plan.mjs \
             check_wall_stays_current.mjs \
             check_holiday_registry.mjs check_holiday_scenes.mjs check_friends.mjs \
             derive_tone_exposure.mjs; do
  echo "=============================================================="
  echo "  ${check}"
  echo "=============================================================="
  if ! (cd "${scratch}" && node "${check}"); then
    status=1
  fi
done

if [ "${status}" -eq 0 ]; then
  echo "All projector rendering-maths checks passed."
else
  echo "Projector rendering-maths checks FAILED." >&2
fi
exit "${status}"
