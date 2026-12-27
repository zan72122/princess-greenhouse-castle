import * as THREE from 'three';
import LIGHT from './light.json';
import { buildGeometry } from './loader.js';
import { makeMaterials, U } from './materials.js';
import { ENV, skyDome, cloudRelief, cloudSea, mountains, bakeEnvironment } from './env.js';
import { makeFlowers, makeFlames } from './flowers.js';

const TEX = ['ashlar', 'trim', 'slate', 'oak', 'iron', 'gold', 'paving', 'floor', 'soil', 'leaf', 'bark', 'terracotta', 'copper', 'rock', 'ground', 'glass', 'fabric', 'hair'];
export async function loadWorld(renderer, base, q, onProgress) {
  const jobs = []; let done = 0; const step = p => { jobs.push(p); p.then(() => onProgress(++done / jobs.length)); return p; };
  const tl = new THREE.TextureLoader(), tex = {}, aniso = Math.min(q.aniso, renderer.capabilities.getMaxAnisotropy());
  const lt = (n, srgb, f) => step(tl.loadAsync(f || `${base}tex/${n}.webp`).then(t => { t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; tex[n] = t; }));
  for (const n of TEX) { lt(n + '_c', n !== 'glass'); lt(n + '_n'); lt(n + '_r'); }
  let meta, buf, cl; step(fetch(base + 'world.json').then(r => r.json()).then(j => { meta = j; })); step(fetch(base + 'world.bin').then(r => r.arrayBuffer()).then(b => { buf = b; }));
  step(tl.loadAsync(base + 'clouds.webp').then(t => { t.flipY = false; t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.premultiplyAlpha = false; t.anisotropy = 4; t.colorSpace = THREE.NoColorSpace; cl = t; }));
  await Promise.all(jobs);
  const scene = new THREE.Scene(); ENV.uSun.value.set(...meta.sun).normalize(); ENV.uClouds.value = cl; ENV.uHeight.value = cloudRelief(renderer, q.level > 1 ? 1024 : 512); U.uTime = ENV.uTime = U.uTime;
  const dome = skyDome(); scene.environment = bakeEnvironment(renderer, dome); scene.add(dome);
  const mats = makeMaterials(tex, q), sun = new THREE.DirectionalLight(new THREE.Color().setRGB(...LIGHT.sunColor.map(x => x / LIGHT.sunColor[0])), LIGHT.sunColor[0] * Math.PI);
  const c = new THREE.Vector3(2, -13, 9); sun.position.copy(ENV.uSun.value).multiplyScalar(90).add(c); sun.target.position.copy(c); sun.castShadow = true; const S = sun.shadow; S.mapSize.set(q.shadow, q.shadow); Object.assign(S.camera, { left: -37, right: 37, top: 33, bottom: -30, near: 10, far: 175 }); S.bias = -.0006; S.normalBias = .035; S.radius = 2.2; scene.add(sun, sun.target);
  const doors = {}, noCast = new Set(['glass', 'wglass', 'stained', 'lampglass', 'room', 'curtain', 'floor_gh', 'soil']);
  for (const e of meta.meshes) {
    if (e.g === 'far') { scene.add(mountains(buildGeometry(e, buf))); continue; }
    const g = buildGeometry(e, buf);
    if (e.g.startsWith('proto:')) {
      let L = meta.inst.map((x, i) => ({ ...x, i })).filter(i => i.k === e.g.slice(6)); if (q.level < 2) L = L.filter((_, i) => i % 2 === 0); const im = new THREE.InstancedMesh(g, e.m === 'bark' ? barkInst(mats) : mats.foliage, L.length), M = new THREE.Matrix4(), IL = new Float32Array(L.length * 4), Y = new THREE.Vector3(0, 1, 0);
      L.forEach((x, k) => { M.compose(new THREE.Vector3(...x.p), new THREE.Quaternion().setFromAxisAngle(Y, x.a), new THREE.Vector3(x.s, x.s, x.s)); im.setMatrixAt(k, M); const l = meta.instLight?.[x.i] || [.3, .3, .4, .8]; IL.set([l[0], l[1], l[2], l[3]], k * 4); });
      g.setAttribute('iLight', new THREE.InstancedBufferAttribute(IL, 4)); im.castShadow = e.g !== 'proto:tuft'; im.receiveShadow = true; im.frustumCulled = false; im.name = e.g; scene.add(im); continue;
    }
    if (e.g.startsWith('door:')) { const k = e.g.slice(5); const D = doors[k] || (doors[k] = new THREE.Group()); D.position.set(...meta.doors[k]); D.name = k; const mm = e.m === 'glass' ? mats.glass : dynMat(mats[e.m], e.m); const o = new THREE.Mesh(g, mm); o.castShadow = e.m !== 'glass'; o.receiveShadow = e.m !== 'glass'; o.name = k + ':' + e.m; D.add(o); scene.add(D); continue; }
    const m = mats[e.m]; if (!m) { console.warn('no material', e.m); continue; }
    const o = new THREE.Mesh(g, m); o.name = e.m; o.castShadow = !noCast.has(e.m); o.receiveShadow = !['glass', 'lampglass', 'room'].includes(e.m); if (['wglass', 'stained', 'lampglass'].includes(e.m)) o.renderOrder = 2; scene.add(o);
  }
  const sea = cloudSea(q.level); scene.add(sea);
  const flowers = makeFlowers(meta, q.level); scene.add(flowers.group);
  const flames = makeFlames([...meta.lamps.map(l => l.flame), ...meta.gate_lanterns]); scene.add(flames); meta.lamps.forEach((l, i) => U.uLampPos.value[i].set(...l.flame));
  scene.traverse(o => { if (o.isMesh) o.matrixAutoUpdate = false, o.updateMatrix(); });
  return { scene, sun, meta, mats, tex, doors, flowers, flames, dome };
}
const dynCache = {};
import { patch } from './materials.js';
function dynMat(src, n) { if (dynCache[n]) return dynCache[n]; const m = new THREE.MeshStandardMaterial({ name: n + '_dyn', map: src.map, normalMap: src.normalMap, roughnessMap: src.roughnessMap, roughness: src.roughness, metalness: src.metalness }); return dynCache[n] = patch(m, { dynamic: true, orm: true, key: n + '_dyn' }); }
function barkInst(mats) { if (dynCache.bk) return dynCache.bk; const s = mats.bark; return dynCache.bk = patch(new THREE.MeshStandardMaterial({ name: 'barkinst', map: s.map, normalMap: s.normalMap, roughnessMap: s.roughnessMap }), { key: 'barkinst', orm: true, vertPars: 'attribute vec4 iLight;' }); }
