import * as THREE from 'three';
import LIGHT from './light.json';
import { buildGeometry, inflate } from './loader.js';
import { makeMaterials, U } from './materials.js';
import { ENV, skyDome, cloudRelief, cloudSea, mountains, bakeEnvironment } from './env.js';
import { makeFlowers, makeFlames } from './flowers.js';
import { Princess } from './princess.js';

const TEX = ['ashlar', 'trim', 'slate', 'oak', 'iron', 'gold', 'paving', 'floor', 'soil', 'leaf', 'bark', 'terracotta', 'copper', 'rock', 'ground', 'glass', 'fabric', 'hair', 'dress'];
export async function loadWorld(renderer, base, q, onProgress) {
  const jobs = []; let done = 0; const step = p => { jobs.push(p); p.then(() => onProgress(++done / jobs.length)); return p; };
  const tl = new THREE.TextureLoader(), tex = {}, aniso = Math.min(q.aniso, renderer.capabilities.getMaxAnisotropy());
  const lt = (n, srgb, f) => step(tl.loadAsync(f || `${base}tex/${n}.webp`).then(t => { t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; tex[n] = t; }));
  for (const n of TEX) { lt(n + '_c', n !== 'glass'); lt(n + '_n'); lt(n + '_r'); }
  let meta, buf, cl; step(fetch(base + 'world.json').then(r => r.json()).then(j => { meta = j; })); step(fetch(base + 'world.mz').then(r => r.arrayBuffer()).then(inflate).then(b => { buf = b; }));
  step(tl.loadAsync(base + (q.level > 1 ? 'clouds.webp' : 'clouds_s.webp')).then(t => { t.flipY = false; t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.premultiplyAlpha = false; t.anisotropy = 4; t.colorSpace = THREE.NoColorSpace; cl = t; }));
  await Promise.all(jobs);
  const scene = new THREE.Scene(); ENV.uSun.value.set(...meta.sun).normalize(); ENV.uClouds.value = cl; ENV.uHeight.value = cloudRelief(renderer, q.level > 1 ? 1024 : 512); U.uTime = ENV.uTime = U.uTime;
  const dome = skyDome(); scene.environment = bakeEnvironment(renderer, dome); scene.add(dome);
  const mats = makeMaterials(tex, q), sun = new THREE.DirectionalLight(new THREE.Color().setRGB(...LIGHT.sunColor.map(x => x / LIGHT.sunColor[0])), LIGHT.sunColor[0] * Math.PI);
  const c = new THREE.Vector3(2, -13, 9); sun.position.copy(ENV.uSun.value).multiplyScalar(90).add(c); sun.target.position.copy(c); sun.castShadow = true; const S = sun.shadow; S.mapSize.set(q.shadow, q.shadow); Object.assign(S.camera, { left: -37, right: 37, top: 33, bottom: -30, near: 10, far: 175 }); S.bias = -.0006; S.normalBias = .035; S.radius = 2.2; scene.add(sun, sun.target);
  const near = new THREE.DirectionalLight(0x000000, 0); near.castShadow = true; near.shadow.mapSize.set(q.shadow / 2, q.shadow / 2); Object.assign(near.shadow.camera, { left: -1.35, right: 1.35, top: 1.35, bottom: -1.35, near: .5, far: 46 }); near.shadow.bias = -.00012; near.shadow.normalBias = .006; near.shadow.radius = 1.6; scene.add(near, near.target);
  const doors = {}, noCast = new Set(['glass', 'lampglass', 'curtain', 'floor_gh', 'soil']);
  for (const e of meta.meshes) {
    if (e.g === 'far') { scene.add(mountains(buildGeometry(e, buf))); continue; }
    if (e.g.startsWith('princess:')) continue; const g = buildGeometry(e, buf);
    if (e.g.startsWith('proto:')) {
      let L = meta.inst.map((x, i) => ({ ...x, i })).filter(i => i.k === e.g.slice(6)); if (q.level < 2) L = L.filter((_, i) => i % 2 === 0); const im = new THREE.InstancedMesh(g, e.m === 'bark' ? barkInst(mats) : mats.foliage, L.length), M = new THREE.Matrix4(), IL = new Float32Array(L.length * 4), Y = new THREE.Vector3(0, 1, 0);
      L.forEach((x, k) => { M.compose(new THREE.Vector3(...x.p), new THREE.Quaternion().setFromAxisAngle(Y, x.a), new THREE.Vector3(x.s, x.s, x.s)); im.setMatrixAt(k, M); const l = meta.instLight?.[x.i] || [.3, .3, .4, .8]; const gt = (l[4] || 0) * 3.6; IL.set([l[0] + gt, l[1] + gt * .55, l[2] + gt * .24, l[3]], k * 4); });
      g.setAttribute('iLight', new THREE.InstancedBufferAttribute(IL, 4)); im.castShadow = e.g !== 'proto:tuft'; im.receiveShadow = true; im.frustumCulled = false; im.name = e.g; { const n = im.count; im.onBeforeRender = r => { const t = r.getRenderTarget(); im.count = t && !t.depthTexture ? 0 : n; }; }      /* ward and cliff planting never shows through the dome: leave it out of the glass's own picture */ scene.add(im); continue;
    }
    if (e.g.startsWith('door:')) { const k = e.g.slice(5); const D = doors[k] || (doors[k] = new THREE.Group()); D.position.set(...meta.doors[k]); D.name = k; const mm = e.m === 'glass' ? mats.glass : dynMat(mats[e.m], e.m); const o = new THREE.Mesh(g, mm); o.castShadow = e.m !== 'glass'; o.receiveShadow = e.m !== 'glass'; o.name = k + ':' + e.m; D.add(o); scene.add(D); continue; }
    if (e.m === 'glass') {                                                                                    // panes seen from within are drawn first, panes seen from outside over them
      const P = g.attributes.position, ix = g.index.array, A = [], B = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
      for (let i = 0; i < ix.length; i += 3) { a.fromBufferAttribute(P, ix[i]); b.fromBufferAttribute(P, ix[i + 1]).sub(a); c.fromBufferAttribute(P, ix[i + 2]).sub(a); const n = b.cross(c); (n.dot(c.set(a.x, a.y - 2.6, a.z > 6.4 ? a.z - 5 : a.z)) > 0 ? B : A).push(ix[i], ix[i + 1], ix[i + 2]); }
      [A, B].forEach((I, k) => { if (!I.length) return; const h = new THREE.BufferGeometry(); for (const n in g.attributes) h.setAttribute(n, g.attributes[n]); h.setIndex(I); h.computeBoundingSphere(); const o = new THREE.Mesh(h, mats.glass); o.name = 'glass'; o.renderOrder = k; scene.add(o); }); continue;
    }
    const m = mats[e.m]; if (!m) { console.warn('no material', e.m); continue; }
    const o = new THREE.Mesh(g, m); o.name = e.m; o.castShadow = !noCast.has(e.m); o.receiveShadow = !['glass', 'lampglass', 'room'].includes(e.m); if (['wglass', 'stained', 'lampglass'].includes(e.m)) o.renderOrder = 2; scene.add(o);
  }
  const sea = cloudSea(q.level); scene.add(sea);
  const flowers = makeFlowers(meta, q.level); scene.add(flowers.group);
  const flames = makeFlames([...meta.lamps.map(l => l.flame), ...meta.gate_lanterns]); scene.add(flames); meta.lamps.forEach((l, i) => U.uLampPos.value[i].set(...l.flame));
  const princess = new Princess(meta, buf, tex, mats);
  scene.traverse(o => { if (o.isMesh) o.matrixAutoUpdate = false, o.updateMatrix(); });
  scene.add(princess.g);
  // static world and princess never share a shadow map, so only the small one is redrawn while she moves
  const cap = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }));      // drawn first in every pass: tells the shaders whether they are filling the glass's own picture
  cap.frustumCulled = false; cap.renderOrder = -1e6; cap.name = 'cap'; cap.userData.noDepth = true; cap.onBeforeRender = r => { const t = r.getRenderTarget(); U.uCap.value = t && !t.depthTexture ? 2.5 : 1e4; }; scene.add(cap);
  const sm = renderer.shadowMap, draw = sm.render, dirty = { world: true, near: true };
  sm.render = (lights, sc, camera) => {
    if (dirty.world) { princess.g.visible = false; sm.needsUpdate = true; draw.call(sm, [sun], sc, camera); princess.g.visible = true; dirty.world = false; }
    if (dirty.near) { const t = princess.g.position; near.target.position.set(t.x, t.y + .9, t.z); near.position.copy(ENV.uSun.value).multiplyScalar(4).add(near.target.position); near.updateMatrixWorld(); near.target.updateMatrixWorld(); sm.needsUpdate = true; draw.call(sm, [near], princess.g, camera); dirty.near = false; }
  };
  return { dirty, near, scene, princess, sun, meta, mats, tex, doors, flowers, flames, dome };
}
const dynCache = {};
import { patch } from './materials.js';
function dynMat(src, n) { if (dynCache[n]) return dynCache[n]; const m = new THREE.MeshStandardMaterial({ name: n + '_dyn', map: src.map, normalMap: src.normalMap, roughnessMap: src.roughnessMap, roughness: src.roughness, metalness: src.metalness }); return dynCache[n] = patch(m, { dynamic: true, orm: true, key: n + '_dyn' }); }
function barkInst(mats) { if (dynCache.bk) return dynCache.bk; const s = mats.bark; return dynCache.bk = patch(new THREE.MeshStandardMaterial({ name: 'barkinst', map: s.map, normalMap: s.normalMap, roughnessMap: s.roughnessMap }), { key: 'barkinst', orm: true, vertPars: 'attribute vec4 iLight;' }); }
