import * as THREE from 'three';
import { U } from './materials.js';
import { Sound } from './sound.js';
const TAU = Math.PI * 2, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), ease = t => t * t * (3 - 2 * t);
const polar = (deg, r) => [Math.sin(deg * Math.PI / 180) * r, Math.cos(deg * Math.PI / 180) * r];

/** walkable floor of the terrace, the porch and the greenhouse, sampled on a 12.5 cm grid; A* plus string pulling */
class Nav {
  constructor(lamps) {
    this.s = .125; this.h = 10.4; this.n = Math.round(this.h * 2 / this.s) + 1; this.ok = new Uint8Array(this.n * this.n); this.obst = [];
    for (const l of lamps) this.obst.push([l.base[0], l.base[2], .20]); for (const a of [17, -17]) this.obst.push([...polar(a, 8.9), .40]); for (const a of [58, -52, 140, -150]) this.obst.push([...polar(a, 10.0), .72]); this.obst.push([...polar(-38, 9.7), .45]);
    this.towers = [[-105, 11.4, 2.2], [100, 11.3, 1.85], [174, 11.25, 1.65]].map(([a, d, r]) => [...polar(a, d), r]); for (const [x, z, r] of this.towers) this.obst.push([x, z, r + .30]);          // the three tower drums that stand into the terrace
    for (let j = 0; j < this.n; j++) for (let i = 0; i < this.n; i++) this.ok[j * this.n + i] = this.free(i * this.s - this.h, j * this.s - this.h) ? 1 : 0;
  }
  free(x, z) {
    const r = Math.hypot(x, z), B = .50; let ok = false; if (r > 6.45 + B && r < 10.45 - B) ok = !(Math.abs(x) < 1.55 + B && z > 0 && z < 8.25 + B) || Math.abs(x) < .34; if (Math.abs(x) < .34 && z > 3.2 && z < 9.4) ok = true; if (r > 2.28 + B && r < 4.55 - B) ok = true;
    if (!ok) return false; for (const [ox, oz, or] of this.obst) if (Math.hypot(x - ox, z - oz) < or + (r < 5 ? .36 : B)) return false; return true;
  }
  cell(x, z) { return [clamp(Math.round((x + this.h) / this.s), 0, this.n - 1), clamp(Math.round((z + this.h) / this.s), 0, this.n - 1)]; }
  nearest(x, z) { const [ci, cj] = this.cell(x, z), n = this.n; for (let R = 0; R < n; R++) { let b = null, bd = 1e9; for (let j = cj - R; j <= cj + R; j++) for (let i = ci - R; i <= ci + R; i++) { if (Math.max(Math.abs(i - ci), Math.abs(j - cj)) !== R || i < 0 || j < 0 || i >= n || j >= n || !this.ok[j * n + i]) continue; const d = (i - ci) ** 2 + (j - cj) ** 2; if (d < bd) { bd = d; b = [i, j]; } } if (b) return b; } return [ci, cj]; }
  clear(a, b) { const d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = Math.ceil(d / .7); for (let i = 1; i < k; i++) { const x = Math.round(a[0] + (b[0] - a[0]) * i / k), y = Math.round(a[1] + (b[1] - a[1]) * i / k); if (!this.ok[y * this.n + x]) return false; } return true; }
  path(x0, z0, x1, z1) {
    const n = this.n, S = this.nearest(x0, z0), E = this.nearest(x1, z1), id = c => c[1] * n + c[0], g = new Float32Array(n * n).fill(1e9), from = new Int32Array(n * n).fill(-1), heap = [], push = (k, f) => { let i = heap.push([k, f]) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][1] <= heap[i][1]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } }, pop = () => { const t = heap[0], l = heap.pop(); if (heap.length) { heap[0] = l; let i = 0; for (;;) { let m = i; const a = 2 * i + 1, b = a + 1; if (a < heap.length && heap[a][1] < heap[m][1]) m = a; if (b < heap.length && heap[b][1] < heap[m][1]) m = b; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return t; };
    g[id(S)] = 0; push(id(S), 0); const e = id(E); while (heap.length) { const [k, f] = pop(); if (k === e) break; const i = k % n, j = (k / n) | 0; if (f > g[k] + Math.hypot(i - E[0], j - E[1]) + .01) continue; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= n || b >= n || !this.ok[b * n + a]) continue; const q = b * n + a, c = g[k] + Math.hypot(di, dj); if (c < g[q]) { g[q] = c; from[q] = k; push(q, c + Math.hypot(a - E[0], b - E[1])); } } }
    if (from[e] < 0) return []; const P = []; for (let k = e; k >= 0; k = from[k]) P.push([k % n, (k / n) | 0]); P.reverse(); const out = []; let a = 0; while (a < P.length - 1) { let b = Math.min(P.length - 1, a + 60); while (b > a + 1 && !this.clear(P[a], P[b])) b--; out.push(P[b]); a = b; } return out.map(([i, j]) => [i * this.s - this.h, j * this.s - this.h]);
  }
}

const CAMS = { castle: { pos: [38, 6.5, 66], at: [0, -7.6, 1.5], fov: 34, min: 14, max: 120 }, house: { pos: [9.5, 5.2, 17.5], at: [0, 2.6, 1.0], fov: 38, min: 3, max: 40 }, her: { off: [2.0, 1.55, 3.9], fov: 40, min: 1.2, max: 14 } };
export class Game {
  constructor(W, cam, ctl, el, ui, cap) { Object.assign(this, { W, cam, ctl, el, ui, cap }); this.lamp = new Float32Array(8); this.on = new Array(8).fill(false); this.bloom = 0; this.bloomT = 0; this.door = 0; this.yaw = .3; this.raise = 0; this.raiseT = 0; this.pos = new THREE.Vector2(.6, 9.4); this.vel = new THREE.Vector2(); this.path = []; this.keys = new Set(); this.mode = 'castle'; this.fly = null; this.auto = false; this.look = [0, 0]; this.shadowClock = 0; this.time = 0; this.sound = new Sound(); }
  async init() { for (const k in this.W.doors) this.W.doors[k].traverse(o => { o.matrixAutoUpdate = true; }); this.nav = new Nav(this.W.meta.lamps); this.apply(); this.W.princess.set(this.pos.x, this.pos.y, this.yaw); if (!this.cap) this.bind(); }
  apply() {
    U.uLampA.value.set(...this.lamp.slice(0, 4)); U.uLampB.value.set(...this.lamp.slice(4, 8)); for (let i = 0; i < 8; i++) this.W.flames.userData.set(i, this.lamp[i]);
    const f = this.W.flowers.u; f.uBloom.value = 1; f.uWave.value = this.bloom * 5.7; f.uGlow.value = Math.min(1, this.bloom * 1.1); { const n = this.bloom * this.bloom * (3 - 2 * this.bloom), k = 1 + .30 * n; U.uNight.value.setRGB(1 - .29 * n, 1 - .26 * n, 1 - .10 * n);            // as the flowers wake, dusk leans into night; every flame and flower keeps its strength
      U.uStar.value = this.bloom * k; U.uRoom.value = .85 * k; U.uWaveR.value = this.bloom * 100; const g = U.uGate.value = (.55 + .45 * Math.min(1, Math.max(0, (this.bloom * 100 - 38) / 12))) * k; for (let i = 8; i < 12; i++) this.W.flames.userData.set(i, g);
      U.uLampA.value.multiplyScalar(k); U.uLampB.value.multiplyScalar(k); f.uGlow.value *= k; }
    this.W.doors.doorR.rotation.y = ease(this.door) * 1.75; this.W.doors.doorL.rotation.y = -ease(this.door) * 1.75;
  }
  /** fixed state for deterministic captures */
  pose(v) { this.lamp.fill(v.lamps ?? 0); this.bloom = v.bloom ?? 0; this.door = v.door ?? 0; this.pos.set(v.princess[0], v.princess[1]); this.apply(); const P = this.W.princess; P.set(v.princess[0], v.princess[1], v.princess[2] ?? 0, v.raise ?? 0, v.look?.[0] ?? 0, v.look?.[1] ?? 0); P.cloth(0, 0, 9); P.face(0, .25 + .75 * this.bloom, 9); P.light(); }

  // ---------------------------------------------------------------- input
  bind() {
    const ray = new THREE.Raycaster(), p = new THREE.Vector2(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), hit = new THREE.Vector3(); let d = null;
    this.el.addEventListener('pointerdown', e => { d = { x: e.clientX, y: e.clientY, t: performance.now(), n: (d && performance.now() - d.t < 60 ? 2 : 1) }; if (this.fly && this.fly.t > .15) this.fly = null; });
    this.el.addEventListener('pointerup', e => { if (!d || Math.hypot(e.clientX - d.x, e.clientY - d.y) > 9 || performance.now() - d.t > 500) return; p.set(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); ray.setFromCamera(p, this.cam);
      let best = null, bd = .55 * Math.max(1, this.cam.position.distanceTo(this.ctl.target) * .055); this.W.meta.lamps.forEach((l, i) => { const v = new THREE.Vector3(l.flame[0], l.flame[1] - .5, l.flame[2]), k = ray.ray.distanceToPoint(v); if (k < bd) { bd = k; best = i; } });
      if (best !== null) { this.auto = false; this.toLamp(best); return; }
      if (ray.ray.intersectPlane(plane, hit) && Math.hypot(hit.x, hit.z) < 11.8) { this.auto = false; this.walk(hit.x, hit.z); } });
    const map = { ArrowUp: 'f', KeyW: 'f', ArrowDown: 'b', KeyS: 'b', ArrowLeft: 'l', KeyA: 'l', ArrowRight: 'r', KeyD: 'r' };
    addEventListener('keydown', e => { if (map[e.code]) { this.keys.add(map[e.code]); this.path = []; this.auto = false; if (this.mode === 'castle') this.view('her'); e.preventDefault(); } else if (e.code === 'Digit1') this.view('castle'); else if (e.code === 'Digit2') this.view('house'); else if (e.code === 'Digit3') this.view('her'); else if (e.code === 'KeyR') this.reset(); });
    addEventListener('keyup', e => this.keys.delete(map[e.code])); addEventListener('blur', () => this.keys.clear());
    this.ui.bind({ view: m => this.view(m), auto: () => this.tour(), reset: () => this.reset(), sound: on => this.sound.enable(on) });
  }
  begin() { this.sound.start(); this.view('house', 3.2); this.ui.state(this.on, this.mode, this.auto); }
  walk(x, z) { const P = this.nav.path(this.pos.x, this.pos.y, x, z); if (P.length) { this.path = P; this.ui.mark?.(P[P.length - 1]); } }
  toLamp(i) { const l = this.W.meta.lamps[i], r = Math.hypot(l.base[0], l.base[2]), k = l.kind === 'ext' ? (r - 1.05) / r : (r - .95) / r; this.want = i; this.walk(l.base[0] * k, l.base[2] * k); }
  view(m, dur = 1.9) {
    this.mode = m; this.ui.state(this.on, m, this.auto); const c = CAMS[m], to = new THREE.Vector3(), at = new THREE.Vector3();
    if (m === 'her') { at.set(this.pos.x, 1.12, this.pos.y); const [az, d] = this.portrait(); to.set(at.x + Math.sin(az) * d, 1.5, at.z + Math.cos(az) * d); this.greet = az - .20; } else { to.set(...c.pos); at.set(...c.at); if (innerWidth < innerHeight) to.sub(at).multiplyScalar(m === 'castle' ? 1.75 : 1.5).add(at); }
    this.ctl.minDistance = c.min; this.ctl.maxDistance = c.max * (innerWidth < innerHeight ? 1.4 : 1); this.ctl.maxPolarAngle = m === 'castle' ? Math.PI * .70 : Math.PI * .545;
    if (!dur) { this.cam.position.copy(to); this.ctl.target.copy(at); this.cam.fov = c.fov; this.cam.updateProjectionMatrix(); this.fly = null; } else this.fly = { t: 0, dur, p0: this.cam.position.clone(), a0: this.ctl.target.clone(), p1: to, a1: at, f0: this.cam.fov, f1: c.fov };
  }
  /** where to stand for a portrait: on her floor, clear of posts and rail, the low sun raking across her face */
  portrait() {
    const [px, pz] = [this.pos.x, this.pos.y], sun = Math.atan2(this.W.meta.sun[0], this.W.meta.sun[2]), inside = Math.hypot(px, pz) < 6, wrap = a => Math.abs(((a + Math.PI) % TAU + TAU) % TAU - Math.PI), open = this.door > .1; let best = [this.yaw, 3], bs = -1e9;
    for (let k = 0; k < 72; k++) for (const d of inside ? [3.2, 2.8, 2.4] : [4.2, 3.8, 3.3, 2.9, 2.5]) {
      const a = k / 72 * TAU; let pen = 0; for (const t of [.3, .5, .7, .85, 1]) { const x = px + Math.sin(a) * d * t, z = pz + Math.cos(a) * d * t, r = Math.hypot(x, z), over = r - (inside ? 5.0 : 10.05); if (over > 0) pen += over * 20 + 1;
        if (inside ? r < 2.6 && t > .6 : r < 7.4 || (Math.abs(x) < 1.7 && z > 0 && z < (open ? 9.15 : 8.3))) pen += 6; for (const [ox, oz, or] of this.nav.obst) { const q = or + (t > .6 ? .55 : .35) - Math.hypot(x - ox, z - oz); if (q > 0) pen += q * 12 + 1; } }
      const s = -pen - Math.abs(wrap(a - sun) - .85) * 1.1 - wrap(a - this.yaw) * .2 + d * .35; if (s > bs) { bs = s; best = [a, d]; } }
    return best;
  }
  tour() { this.auto = !this.auto; if (this.auto) { if (this.on.every(Boolean)) this.reset(); if (this.mode === 'castle') this.view('house'); this.wait = .2; } else this.path = []; this.ui.state(this.on, this.mode, this.auto); }
  reset() { this.on.fill(false); this.bloomT = 0; this.fin = 0; this.done = false; this.want = null; this.ui.state(this.on, this.mode, this.auto); this.ui.say('ランプが消えて、星花がつぼみに戻りました'); }

  light(i) {
    if (this.on[i]) return; this.on[i] = true; const n = this.on.filter(Boolean).length; this.raiseT = 1.15; this.sound.chime(n); this.ui.state(this.on, this.mode, this.auto);
    if (n === 8) { this.done = true; this.fin = 1; } else this.ui.say(`ランプが灯りました　あと${8 - n}つ`);
  }
  open() { this.bloomT = 1; this.sound.finale(); this.ui.say('星花がいっせいに開きました'); if (this.auto) { this.auto = false; this.view('house', 3.4); this.walk(0, 3.4); } this.ui.state(this.on, this.mode, this.auto); }
  // ---------------------------------------------------------------- frame
  update(dt) {
    this.time += dt; if (this.fin > 0 && (this.fin -= dt) <= 0) this.open(); const P = this.W.princess, sp = 1.75; let tx = 0, tz = 0;
    if (this.auto && !this.path.length && this.raise < .05 && (this.wait -= dt) < 0) { let b = -1, bd = 1e9; this.W.meta.lamps.forEach((l, i) => { if (this.on[i]) return; const d = Math.hypot(l.base[0] - this.pos.x, l.base[2] - this.pos.y) + (l.kind === 'int' ? 30 : 0); if (d < bd) { bd = d; b = i; } }); if (b >= 0) this.toLamp(b); this.wait = .5; }
    if (this.keys.size) { const f = new THREE.Vector3(); this.cam.getWorldDirection(f); f.y = 0; f.normalize(); const k = this.keys, a = (k.has('f') ? 1 : 0) - (k.has('b') ? 1 : 0), b = (k.has('r') ? 1 : 0) - (k.has('l') ? 1 : 0); tx = f.x * a - f.z * b; tz = f.z * a + f.x * b; const l = Math.hypot(tx, tz) || 1; tx *= sp / l; tz *= sp / l; }
    else if (this.path.length) { const [x, z] = this.path[0], dx = x - this.pos.x, dz = z - this.pos.y, d = Math.hypot(dx, dz); if (d < (this.path.length > 1 ? .16 : .05)) { this.path.shift(); } if (this.path.length) { const s = this.path.length === 1 ? Math.min(sp, d * 2.6 + .12) : sp; tx = dx / (d || 1) * s; tz = dz / (d || 1) * s; } }
    // the leaves swing first; she waits a beat in front of them
    const dd = Math.hypot(this.pos.x, this.pos.y - 8.05), near = dd < 2.7, want = near ? 1 : 0; if (near && this.door < .62 && Math.abs(this.pos.x) < 1.2) { const zt = this.pos.y; if ((zt > 8.2 && zt < 9.35 && tz < 0) || (zt < 7.6 && zt > 5.6 && tz > 0)) { tx *= .12; tz *= .12; } }
    const od = this.door; this.door = clamp(this.door + Math.sign(want - this.door) * dt / 1.15, 0, 1); if (Math.abs(want - this.door) < dt) this.door = want; if (od !== this.door) { if ((od === 0 && want) || (od === 1 && !want)) this.sound.door(); if ((this.shadowClock += dt) > .12 || this.door === want) { this.W.dirty.world = true; this.shadowClock = 0; } }
    this.vel.x = damp(this.vel.x, tx, 6, dt); this.vel.y = damp(this.vel.y, tz, 6, dt); let nx = this.pos.x + this.vel.x * dt, nz = this.pos.y + this.vel.y * dt;
    if (!this.nav.free(nx, nz) && this.nav.free(this.pos.x, this.pos.y)) { if (this.nav.free(nx, this.pos.y)) nz = this.pos.y; else if (this.nav.free(this.pos.x, nz)) nx = this.pos.x; else { nx = this.pos.x; nz = this.pos.y; } } const mx = nx - this.pos.x, mz = nz - this.pos.y; this.pos.set(nx, nz);
    const v = Math.hypot(this.vel.x, this.vel.y); let yawT = this.yaw; if (v > .12) { yawT = Math.atan2(this.vel.x, this.vel.y); this.greet = null; } else if (this.mode === 'her' && this.greet != null) yawT = this.greet;
    // light whatever lamp is within reach of the wand
    let cl = null, cd = 1.62; this.W.meta.lamps.forEach((l, i) => { const d = Math.hypot(l.base[0] - nx, l.base[2] - nz); if (!this.on[i] && !this.done && d < cd && (l.kind === 'int') === (Math.hypot(nx, nz) < 6)) { cd = d; cl = i; } }); if (cl !== null && this.raise < .3) this.light(this.faceLamp = cl);
    if (this.raiseT > 0) { this.raiseT -= dt; const l = this.W.meta.lamps[this.faceLamp]; yawT = Math.atan2(l.base[0] - nx, l.base[2] - nz) + .25; } this.raise = damp(this.raise, this.raiseT > 0 ? 1 : 0, 5, dt); let dy = ((yawT - this.yaw + Math.PI) % TAU + TAU) % TAU - Math.PI; this.yaw += dy * (1 - Math.exp(-5.5 * dt));
    let hy = clamp(dy * .5, -.4, .4), hp = this.raise * -.22 + Math.sin(this.time * .7) * .015; if (this.bloomT && this.bloom < .98) hp = -.18; hy += Math.sin(this.time * .43) * .05 * (v < .1 ? 1 : 0); this.look[0] = damp(this.look[0], hy, 4, dt); this.look[1] = damp(this.look[1], hp, 4, dt);
    P.set(nx, nz, this.yaw, ease(clamp(this.raise, 0, 1)), this.look[0], this.look[1]); P.cloth(this.vel.x, this.vel.y, dt); P.face(this.time, this.bloomT ? 1 : this.raise > .3 ? .15 : .30, dt); P.light(); this.W.dirty.near = true;
    for (let i = 0; i < 8; i++) { const t = this.on[i] ? 1 : 0, f = this.on[i] ? 1 + .05 * Math.sin(this.time * 7.3 + i * 2) * Math.sin(this.time * 3.1 + i) : 0; this.lamp[i] = damp(this.lamp[i], f * t, this.on[i] ? 3.2 : 2.2, dt); } this.bloom = this.bloomT ? Math.min(1, this.bloom + dt / 5.2) : Math.max(0, this.bloom - dt / 2.2); this.apply();
    // camera flights and follow
    if (this.fly) { const F = this.fly; F.t = Math.min(1, F.t + dt / F.dur); const e = ease(F.t); if (this.mode === 'her') F.a1.set(nx, 1.12, nz); this.cam.position.lerpVectors(F.p0, F.p1, e); this.cam.position.y += Math.sin(e * Math.PI) * Math.min(6, F.p0.distanceTo(F.p1) * .06); this.ctl.target.lerpVectors(F.a0, F.a1, e); this.cam.fov = F.f0 + (F.f1 - F.f0) * e; this.cam.updateProjectionMatrix(); if (F.t >= 1) this.fly = null; }
    else if (this.mode === 'her') { this.cam.position.x += mx; this.cam.position.z += mz; this.ctl.target.x = damp(this.ctl.target.x + mx, nx, 3, dt); this.ctl.target.z = damp(this.ctl.target.z + mz, nz, 3, dt); if (v > .4 && this.idleCam !== false) { const o = this.cam.position.clone().sub(this.ctl.target), r = Math.hypot(o.x, o.z); if (Math.hypot(nx, nz) < 5.6 && r > 3.2) { o.x *= 1 - dt * .5; o.z *= 1 - dt * .5; this.cam.position.copy(this.ctl.target).add(o); } } }
    if (this.mode === 'her' && !this.fly && this.cam.position.y < 2.6) { const r = Math.hypot(this.cam.position.x, this.cam.position.z); if (r > 10.05 && r < 12.5) { const k = 1 - (1 - 10.05 / r) * Math.min(1, dt * 6); this.cam.position.x *= k; this.cam.position.z *= k; } }          // stay on her side of the balustrade
    if (!this.fly && this.cam.position.y < 6) for (const [x, z, r] of this.nav.towers) { const q = this.cam.position, d = Math.hypot(q.x - x, q.z - z), R = r + .55; if (d < R && d > .01) { const k = 1 + (R / d - 1) * Math.min(1, dt * 10); q.x = x + (q.x - x) * k; q.z = z + (q.z - z) * k; } }          // and outside the towers
    if (this.cam.position.y < -37) this.cam.position.y = -37;
  }
}
