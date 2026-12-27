import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { loadWorld } from './world.js';
import { Post } from './post.js';
import { U } from './materials.js';
import { Game } from './game.js';
import { UI } from './ui.js';
import { renderDepthPNG } from './depth_pass.js';
import { VIEWS } from './views.js';

const Q = new URLSearchParams(location.search), CAP = Q.has('cap');
const mobile = /iPhone|iPad|Android|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && innerWidth < 1100);
const LV = { low: 1, mid: 2, high: 3 }[Q.get('q')] || (mobile ? 1 : 3);
const q = { level: LV, msaa: LV > 1 ? 4 : 2, aoDiv: LV > 2 ? 2 : 2, shadow: LV > 2 ? 4096 : 2048, aniso: LV > 1 ? 8 : 4, dpr: LV > 2 ? 2 : 1.5 };
const canvas = document.getElementById('view'), renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: CAP });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false; renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.info.autoReset = false;   // ACES + sRGB live in post.js
renderer.transmissionResolutionScale = LV > 2 ? 1 : LV > 1 ? .75 : .6; U.uTS.value = 1 / renderer.transmissionResolutionScale;
const cam = new THREE.PerspectiveCamera(38, 1, .1, 3000), ctl = new OrbitControls(cam, canvas); Object.assign(ctl, { enableDamping: true, dampingFactor: .06, minDistance: 1.2, maxDistance: 130, maxPolarAngle: Math.PI * .72, zoomSpeed: .8, rotateSpeed: .55 });
const ui = CAP ? { progress() {}, ready() {}, fail: e => console.error(e), state() {}, say() {}, bind() {} } : new UI(); if (CAP) document.querySelectorAll('#hud,#start').forEach(e => e.remove()); const post = new Post(renderer, q); let W, game, scale = 1;
function resize() { const w = CAP ? +(Q.get('w') || 1920) : innerWidth, h = CAP ? +(Q.get('h') || 1080) : innerHeight, d = CAP ? 1 : Math.min(devicePixelRatio, q.dpr) * scale; renderer.setPixelRatio(d); renderer.setSize(w, h, !CAP || true); post.size(Math.floor(w * d), Math.floor(h * d)); cam.aspect = w / h; cam.updateProjectionMatrix(); }
addEventListener('resize', () => CAP || resize());

(async () => {
  resize(); W = await loadWorld(renderer, 'assets/', q, p => ui.progress(p)); game = new Game(W, cam, ctl, canvas, ui, CAP); await game.init('assets/', q); resize();
  window.__app = api;
  if (CAP) { window.ready = true; return; }
  ui.ready(() => game.begin()); game.view('castle', 0); loop();
})().catch(e => { console.error(e); ui.fail(e); });

let last = performance.now(), acc = 0, frames = 0, still = 0;
function loop() {
  requestAnimationFrame(loop); const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); last = now; if (document.hidden || api.hold) return;
  U.uTime.value += dt; game.update(dt); ctl.update(); 
  renderer.info.reset(); post.render(W.scene, cam, W.sun, U.uTime.value);
  acc += dt; frames++; if (acc > 2.5) { const fps = frames / acc; acc = 0; frames = 0; if (fps < 32 && scale > .55) { scale = Math.max(.55, scale * .85); resize(); still = 0; } else if (fps > 57 && scale < 1 && ++still > 4) { scale = Math.min(1, scale * 1.12); resize(); still = 0; } window.__fps = fps; }
}
/** deterministic capture: identical state, clock and lens for every shot */
const api = {
  THREE, get W() { return W; }, get game() { return game; }, cam, renderer, post, U, VIEWS,
  shot(name, over = {}) { const v = { ...VIEWS[name], ...over }; U.uTime.value = v.t ?? 12; game.pose(v); cam.position.set(...v.pos); cam.fov = v.fov; cam.near = v.near ?? .1; cam.updateProjectionMatrix(); cam.lookAt(...v.at); cam.updateMatrixWorld(); W.dirty.world = W.dirty.near = true; renderer.info.reset(); post.render(W.scene, cam, W.sun, U.uTime.value); const i = renderer.info; return { calls: i.render.calls, tris: i.render.triangles }; },
  async depth(name, range) { this.shot(name); const { blob, range: rg } = await renderDepthPNG(renderer, W.scene, cam, { width: post.w, height: post.h, range, skip: o => o.userData.noDepth === true }); const b = new Uint8Array(await blob.arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return { png: btoa(s), range: rg }; },
};
