import * as THREE from 'three';
import { U } from './materials.js';
const TAU = Math.PI * 2, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export class Game {
  constructor(W, cam, ctl, el, ui, cap) { Object.assign(this, { W, cam, ctl, el, ui, cap }); this.lamp = new Float32Array(8); this.lampT = new Float32Array(8); this.bloom = 0; this.door = 0; this.pos = new THREE.Vector2(0, 10); }
  async init() { for (const k in this.W.doors) this.W.doors[k].traverse(o => { o.matrixAutoUpdate = true; }); this.apply(); }
  apply() {
    U.uLampA.value.set(...this.lamp.slice(0, 4)); U.uLampB.value.set(...this.lamp.slice(4, 8)); for (let i = 0; i < 8; i++) this.W.flames.userData.set(i, this.lamp[i]); for (let i = 8; i < 12; i++) this.W.flames.userData.set(i, 1);
    const f = this.W.flowers.u; f.uBloom.value = 1; f.uWave.value = this.bloom * 4.2; f.uGlow.value = Math.min(1, this.bloom * 1.1); U.uStar.value = this.bloom; U.uRoom.value = .85 + .35 * this.bloom;
    this.W.doors.doorR.rotation.y = this.door * 1.75; this.W.doors.doorL.rotation.y = -this.door * 1.75;
  }
  pose(v) { this.lamp.fill(v.lamps ?? 0); this.bloom = v.bloom ?? 0; this.door = v.door ?? 0; this.pos.set(v.princess[0], v.princess[1]); this.apply(); const P = this.W.princess; P.set(v.princess[0], v.princess[1], v.princess[2] ?? 0, v.raise ?? 0, v.look?.[0] ?? 0, v.look?.[1] ?? 0); P.cloth(0, 0, 9); P.light(); }
  view() {} begin() {} update() {}
}
