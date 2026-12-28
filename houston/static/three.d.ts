/** Ambient stand-in so checkJs can run without Three's published types. */
declare module 'three';

declare module 'three/addons/controls/OrbitControls.js' {
  export class OrbitControls {
    constructor(camera: unknown, domElement: unknown);
    enableDamping: boolean;
    dampingFactor: number;
    enablePan: boolean;
    minDistance: number;
    maxDistance: number;
    autoRotate: boolean;
    autoRotateSpeed: number;
    target: { set(x: number, y: number, z: number): void };
    update(): void;
    dispose(): void;
  }
}
