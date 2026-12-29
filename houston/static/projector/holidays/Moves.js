/**
 * How the few living things on the little moon move.
 *
 * Every function gives `move(mesh, time, home)`, where home is the place on the ground.
 */
import * as THREE from 'three';

import { groundAt } from './HolidayMoon.js';

/** A ghost hangs in the air and sways. */
export function floats({ over = 0.8, beat = 0 } = {}) {
  return (mesh, time, home) => {
    mesh.position.y = home.y + over + Math.sin(time * 0.9 + beat) * 0.22;
    mesh.rotation.z = Math.sin(time * 0.6 + beat) * 0.07;
  };
}

/** A butterfly goes round a flower and never twice on the same line. */
export function flutters({ over = 1.4, beat = 0 } = {}) {
  return (mesh, time, home) => {
    const round = time * 0.7 + beat;
    const x = Math.sin(round) * 1.1 + Math.sin(round * 0.37) * 0.7;
    const z = Math.cos(round * 0.83) * 0.7;
    mesh.position.set(home.x + x, home.y + over + Math.sin(round * 1.9) * 0.28 + Math.sin(time * 5 + beat) * 0.05, home.z + z);
    mesh.rotation.set(0.55, Math.atan2(Math.cos(round) * 1.1, -Math.sin(round * 0.83) * 0.6), 0, 'YXZ');
  };
}

/** A rabbit crosses the hill in hops, and comes again after a while. */
export function hops({ from, to, z, hop = 0.95, beat = 0.95, rest = 14 }) {
  const many = Math.ceil(Math.abs(to - from) / hop);
  const forward = Math.sign(to - from);
  return (mesh, time) => {
    const now = time % (many * beat + rest);
    mesh.visible = now < many * beat;
    if (!mesh.visible) return;
    const step = Math.floor(now / beat);
    const air = Math.min(1, (now / beat - step) / 0.62);
    const high = Math.sin(air * Math.PI);
    groundAt(from + forward * hop * (step + THREE.MathUtils.smoothstep(air, 0, 1)), z, mesh.position);
    mesh.position.y += high * 0.52;
    mesh.rotation.set(0, forward * 1.35, -forward * Math.cos(air * Math.PI) * (air < 1 ? 0.24 : 0), 'ZYX');
  };
}
