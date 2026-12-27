import * as THREE from 'three';
import { patch, U } from './materials.js';

/** One star-flower: five balloon-bud petals that unfurl into a star, calyx, stamens. All vertices are placed by the bloom value. */
function flowerGeometry(ns = 9, nt = 4) {
  const P = [], K = [], I = [];                                           // K = (kind, petal angle, s, t)
  for (let p = 0; p < 5; p++) {
    const a = p / 5 * Math.PI * 2, o = P.length / 3;
    for (let i = 0; i <= ns; i++) for (let j = 0; j <= nt; j++) { P.push(0, 0, 0); K.push(0, a, i / ns, j / nt * 2 - 1); }
    for (let i = 0; i < ns; i++) for (let j = 0; j < nt; j++) { const q = o + i * (nt + 1) + j; I.push(q, q + 1, q + nt + 1, q + 1, q + nt + 2, q + nt + 1); }
  }
  for (let p = 0; p < 5; p++) {                                            // calyx sepals
    const a = (p + .5) / 5 * Math.PI * 2, o = P.length / 3;
    for (let i = 0; i <= 4; i++) for (let j = 0; j <= 2; j++) { P.push(0, 0, 0); K.push(1, a, i / 4, j - 1); }
    for (let i = 0; i < 4; i++) for (let j = 0; j < 2; j++) { const q = o + i * 3 + j; I.push(q, q + 3, q + 1, q + 1, q + 3, q + 4); }
  }
  for (let p = 0; p < 6; p++) {                                            // stamens: filament with anther, pistil at 5
    const a = p < 5 ? (p + .5) / 5 * Math.PI * 2 : 0, o = P.length / 3, prof = [[0, .012], [.55, .010], [.78, .010], [.84, .030], [.93, .034], [1, .004]], m = 6;
    prof.forEach(([y, r]) => { for (let j = 0; j < m; j++) { const t = j / m * Math.PI * 2; P.push(Math.cos(t) * r, y, Math.sin(t) * r); K.push(p < 5 ? 2 : 3, a, y, 0); } });
    for (let i = 0; i < prof.length - 1; i++) for (let j = 0; j < m; j++) { const q = o + i * m + j, q2 = o + i * m + (j + 1) % m; I.push(q, q + m, q2, q2, q + m, q2 + m); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(P.length).fill(1), 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setAttribute('aK', new THREE.Float32BufferAttribute(K, 4)); g.setAttribute('aTint', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 4).fill(1), 4)); g.setAttribute('aW', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3), 1)); g.setIndex(I); return g;
}
const FN = /* glsl */`
attribute vec4 aK; attribute vec4 iA; attribute vec3 iL; attribute vec4 iTintA; varying vec4 vK; varying float vBl; varying vec3 vIL2; varying vec3 vCA; varying float vEl; varying float vRnd;
uniform float uBloom, uWave;
float bloomOf(vec3 c,float rnd){ float d=length(c.xz); return smoothstep(0.,1.,clamp((uWave-d*.34-rnd*.55)/1.35,0.,1.))*uBloom; }
vec3 petal(float s,float t,float a,float b){                               // cylindrical blend from closed balloon to open star
  float w=.40*pow(max(sin(3.14159*pow(min(s*.985+.012,1.),.74)),0.),.80), cup=t*t;
  float rc=.315*pow(max(sin(3.14159*pow(min(s*.985+.012,1.),.80)),0.),.62)*(1.-.20*cup*cup)+.018*s*(1.-cup), hc=.74*s+.02, pc=t*.6283;
  float ro=.07+.93*s, ho=.05+.30*s-.36*s*s+cup*.10*(1.-s)+.03*sin(s*7.)*cup, po=atan(t*w,ro);
  float e=b, e2=smoothstep(0.,1.,clamp(b*1.35-(1.-s)*.35,0.,1.));
  float r=mix(rc,ro,e2)+.16*sin(3.14159*e2)*s, h=mix(hc,ho,e2)+.12*sin(3.14159*e2)*s, ph=a+mix(pc,po,mix(e2,e,.3));
  return vec3(sin(ph)*r,h,cos(ph)*r); }
vec3 place(vec4 k,vec3 raw,float b){
  if(k.x<.5) return petal(k.z,k.w,k.y,b);
  if(k.x<1.5){ float s=k.z,w=.13*(1.-s*s); float r=mix(.10+.23*sin(3.14159*min(1.,s*.5)),.08+.34*s,b), h=mix(-.01+.24*s,.01+.03*s-.20*s*s,b); return vec3(sin(k.y)*r+cos(k.y)*w*k.w,h-.015,cos(k.y)*r-sin(k.y)*w*k.w); }
  float g=smoothstep(.35,1.,b), len=k.x<2.5?.40:.50; float lean=(k.x<2.5?.34:0.)*g; vec3 q=vec3(raw.x,raw.y*len*(.35+.65*g),raw.z); vec2 d=vec2(sin(k.y),cos(k.y)); q.xz+=d*(.03+lean*raw.y*raw.y); return q+vec3(0.,.05,0.); }
`;
export function makeFlowers(meta, quality) {
  const L = meta.flowers, n = L.length, group = new THREE.Group(); group.name = 'flowers';
  const u = { uBloom: { value: 1 }, uWave: { value: 0 }, uGlow: { value: 0 }, uDim: { value: 1 } };
  const g = flowerGeometry(quality > 1 ? 9 : 6, quality > 1 ? 4 : 2), mat = new THREE.MeshPhysicalMaterial({ name: 'starflower', roughness: .46, side: THREE.DoubleSide, sheen: .35, sheenRoughness: .5, sheenColor: new THREE.Color(.8, .85, 1) });
  const A = new Float32Array(n * 4), IL = new Float32Array(n * 3), TA = new Float32Array(n * 4);
  const pal = [[.44, .78, 1.0], [.62, .52, 1.0], [1.0, .47, .70], [.50, .92, .86], [.86, .66, 1.0]], mesh = new THREE.InstancedMesh(g, mat, n), M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), yaw = new THREE.Quaternion();
  L.forEach((f, i) => {
    v.set(...f.d).normalize(); q.setFromUnitVectors(up, v); yaw.setFromAxisAngle(up, f.r * 6.283); q.multiply(yaw); M.compose(new THREE.Vector3(...f.p), q, new THREE.Vector3(1, 1, 1).multiplyScalar(f.s)); mesh.setMatrixAt(i, M);
    A.set([f.p[0], f.p[1], f.p[2], f.r], i * 4); const l = meta.flowerLight?.[i] || [.3, .3, .4, .7]; IL.set(l.slice(0, 3), i * 3); const c = f.k ? (f.s > .25 ? [.46, .66, 1.0] : [[.70, .84, 1.0], [.86, .74, 1.0], [1.0, .82, .78]][Math.floor(f.r * 997) % 3]) : pal[Math.floor(f.r * 997) % 5]; TA.set([...c, f.k], i * 4);
  });
  g.setAttribute('iA', new THREE.InstancedBufferAttribute(A, 4)); g.setAttribute('iL', new THREE.InstancedBufferAttribute(IL, 3)); g.setAttribute('iTintA', new THREE.InstancedBufferAttribute(TA, 4));
  patch(mat, { key: 'starflower', dynamic: true, lampK: .55, noTint: true, uniforms: u, vertPars: FN, fragPars: 'varying vec4 vK; varying float vBl; varying vec3 vIL2; varying vec3 vCA; varying float vRnd; varying float vEl; uniform float uGlow;',
    vertNormal: /* glsl */`float bl=bloomOf(iA.xyz,iA.w); float sway=sin(uTime*.9+iA.x*3.+iA.z*2.)*.03; vec3 P0=place(aK,position,bl);
      { float e=.02; vec4 ks=aK, kt=aK; if(aK.x<1.5){ float sg=aK.z>.5?-1.:1., tg=aK.w>0.?-1.:1.; ks.z+=e*sg; kt.w+=e*4.*tg; vec3 a=(place(ks,position,bl)-P0)*sg, b=(place(kt,position,bl)-P0)*tg; objectNormal=normalize(cross(b,a)+vec3(0.,1e-6,0.)); if(aK.x>.5) objectNormal=-objectNormal; } else objectNormal=normalize(vec3(position.x,.25,position.z)+1e-5); }`,
    vert: 'transformed=P0; transformed.xz+=sway*transformed.y; vK=aK; vBl=bl; vIL2=iL; vCA=iTintA.rgb; vEl=iTintA.a; vRnd=iA.w;',
    color: /* glsl */`{ float s=vK.z,t=abs(vK.w); vec3 col;
      if(vK.x<.5){ float vein=smoothstep(.10,.0,t)*.35+smoothstep(.06,.0,abs(fract(t*3.+s*.6)-.5))*.18*smoothstep(1.,.2,s); vec3 tip=vCA*vCA, mid=mix(vCA,vec3(1.),.22), core=vec3(1.,.90,.62); col=mix(core,mid,smoothstep(.04,.34,s)); col=mix(col,tip,smoothstep(.45,1.,s)); col*=1.-vein*.45; col=mix(vec3(.42,.52,.58)*mix(vec3(1.),vCA,.7),col,.35+.65*vBl); }
      else if(vK.x<1.5) col=vec3(.30,.50,.20)*(.75+.5*s); else col=mix(vec3(.75,.80,.50),vec3(1.,.66,.16),smoothstep(.7,.85,s)); diffuseColor.rgb=col; gAO=mix(.62,1.,smoothstep(0.,.5,s)); }`,
    emissive: /* glsl */`{ float s=vK.z; float pu=.86+.14*sin(uTime*1.3+vRnd*40.); float g=uGlow*vBl*pu; vec3 e=vec3(0.); if(vK.x<.5){ float edge=pow(abs(vK.w),3.); e=mix(vec3(1.,.72,.34)*1.9,vCA*vCA*(.52+.55*edge),smoothstep(.02,.42,s))*(1.05-.42*s)*(1.-.25*smoothstep(.10,.0,abs(vK.w))); } else if(vK.x<1.5) e=vec3(.20,.34,.16)*.55; else e=vec3(1.,.62,.18)*2.4*smoothstep(.7,.85,s); totalEmissiveRadiance+=e*g*(1.35+.95*vEl); }`,
    light: '#if defined(RE_IndirectDiffuse)\n iblIrradiance=(vIL2*.72+uStarCol*uStar*.05)*PI*gAO;\n#endif\n#if NUM_DIR_LIGHTS > 0\n if(vK.x<1.5){ float bt=max(0.,dot(-geometryNormal,directionalLights[0].direction)); reflectedLight.directDiffuse+=directionalLights[0].color*bt*sunShade()*material.diffuseColor*(vK.x<.5?mix(1.,.45,smoothstep(.10,.0,abs(vK.w))):.5)*.16; }\n#endif',
  });
  mesh.frustumCulled = false; mesh.castShadow = false; mesh.receiveShadow = true; mesh.name = 'starflowers'; group.add(mesh);
  // star-dust: tiny faceted solids that drift up while the flowers open
  const N = quality > 1 ? 420 : 200, sg = starGeo(1, .42, .34), sm = new THREE.MeshStandardMaterial({ name: 'stardust', color: 0x111111, roughness: .4 }), S = new THREE.InstancedMesh(sg, sm, N), sA = new Float32Array(N * 4); const rnd = mulberry(7);
  for (let i = 0; i < N; i++) { const f = L[Math.floor(rnd() * n)]; M.makeTranslation(0, 0, 0); S.setMatrixAt(i, M); sA.set([f.p[0] + (rnd() - .5) * .5, f.p[1], f.p[2] + (rnd() - .5) * .5, rnd()], i * 4); }
  sg.setAttribute('iS', new THREE.InstancedBufferAttribute(sA, 4)); const nv = sg.attributes.position.count; sg.setAttribute('aTint', new THREE.Float32BufferAttribute(new Float32Array(nv * 4).fill(1), 4)); sg.setAttribute('aW', new THREE.Float32BufferAttribute(new Float32Array(nv), 1));
  patch(sm, { key: 'stardust', dynamic: true, uniforms: u, noTint: true, vertPars: 'attribute vec4 iS; uniform float uGlow,uWave; varying float vLife; varying float vR;', fragPars: 'varying float vLife; varying float vR; uniform float uDim;',
    vert: `{ float r=iS.w; float T=fract(uTime*(.045+.035*r)+r*7.); vLife=smoothstep(0.,.12,T)*smoothstep(1.,.55,T)*clamp(uGlow,0.,1.)*step(length(iS.xz)*.34,uWave); vR=r; float an=uTime*(.7+r)+r*20.; mat2 R=mat2(cos(an),-sin(an),sin(an),cos(an)); vec3 q=transformed*(.010+.016*r)*vLife; q.xz=R*q.xz; q.xy=R*q.xy; vec3 c=iS.xyz; float hh=min(5.2,8.8-iS.y)*T; c+=vec3(sin(T*9.+r*30.)*.22*T,hh+.08,cos(T*7.+r*50.)*.22*T); c.xz*=1.-.10*T; transformed=q+c; }`,
    emissive: 'totalEmissiveRadiance+=mix(vec3(1.,.72,.34),vec3(.55,.80,1.),step(.45,vR))*5.*vLife*uDim;' });
  dimInGlass(S, U2 => u.uDim.value = U2); S.frustumCulled = false; S.name = 'stardust'; group.add(S);
  return { group, u };
}
/** the glass pass blurs the scene copy: tiny very bright solids are toned down there so they never swell into discs */
function dimInGlass(o, set) { o.onBeforeRender = r => { const t = r.getRenderTarget(); set(t && !t.depthTexture ? .30 : 1); o.material.uniformsNeedUpdate = true; }; }
export function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export function starGeo(R, r, th) {
  const P = [], v = [[0, 0, th], [0, 0, -th]]; for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r : R; v.push([Math.cos(a) * q, Math.sin(a) * q, 0]); }
  for (let i = 0; i < 10; i++) { const a = 2 + i, b = 2 + (i + 1) % 10; P.push(...v[0], ...v[a], ...v[b], ...v[1], ...v[b], ...v[a]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.computeVertexNormals(); return g;
}
/** flames: lathe teardrops, scale 0 when unlit */
export function makeFlames(pts) {
  const pr = [[0, -.045], [.016, -.040], [.026, -.022], [.027, 0], [.021, .024], [.011, .052], [.004, .076], [0, .092]].map(p => new THREE.Vector2(...p)), g = new THREE.LatheGeometry(pr, 12);
  const m = new THREE.ShaderMaterial({ name: 'flame', toneMapped: false, uniforms: { uTime: U.uTime, uDim: { value: 1 } }, vertexShader: 'attribute float iI; attribute float iR; uniform float uTime; varying float vY; varying float vF; varying float vI; void main(){ vec3 p=position; float y=(p.y+.045)/.137; vY=y; vI=iI; float f=sin(uTime*11.+iR*30.)*.5+sin(uTime*17.3+iR*60.)*.5; p.y*=1.+.10*f; p.x+=.010*y*y*sin(uTime*7.+iR*20.); p.z+=.008*y*y*sin(uTime*9.1+iR*40.); p*=1.25*smoothstep(0.,.25,iI); vec4 w=instanceMatrix*vec4(p,1.); vec3 n=normalize(normalMatrix*normal); vec4 mv=viewMatrix*w; vF=max(0.,dot(n,normalize(-mv.xyz))); gl_Position=projectionMatrix*mv; }',
    fragmentShader: 'uniform float uDim; varying float vY; varying float vF; varying float vI; void main(){ vec3 c=mix(vec3(1.,.36,.06),vec3(1.,.80,.42),pow(vF,1.3)); c=mix(vec3(.25,.35,1.)*.5,c,smoothstep(.0,.22,vY)); gl_FragColor=vec4(c*(5.+13.*vF*(1.-vY*.6))*clamp(vI,0.,1.2)*uDim,1.); }' });
  const o = new THREE.InstancedMesh(g, m, pts.length), M = new THREE.Matrix4(), I = new Float32Array(pts.length), R = new Float32Array(pts.length); pts.forEach((p, i) => { M.makeTranslation(p[0], p[1] - .02, p[2]); o.setMatrixAt(i, M); R[i] = (i * .618) % 1; });
  g.setAttribute('iI', new THREE.InstancedBufferAttribute(I, 1)); g.setAttribute('iR', new THREE.InstancedBufferAttribute(R, 1)); o.frustumCulled = false; o.name = 'flames'; dimInGlass(o, x => m.uniforms.uDim.value = x); o.userData.set = (i, x) => { I[i] = x; g.attributes.iI.needsUpdate = true; }; return o;
}
