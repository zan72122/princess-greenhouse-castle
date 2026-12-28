import * as THREE from 'three';
import { COMMON } from './glsl.js';

// The sun uses two shadow tiers: a static map of the whole castle and a tight, high resolution one that follows the princess.
{ const C = THREE.ShaderChunk, a = C.lights_fragment_begin, i = a.indexOf('#pragma unroll_loop_start', a.indexOf('( NUM_DIR_LIGHTS > 0 )')), end = '#pragma unroll_loop_end', j = a.indexOf(end, i) + end.length;
  C.lights_fragment_begin = a.slice(0, i) + 'directionalLight=directionalLights[0]; getDirectionalLightInfo(directionalLight,directLight); directLight.color*=(directLight.visible&&receiveShadow)?sunShade():1.; RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);' + a.slice(j);
  const g = k => `getShadow(directionalShadowMap[${k}],directionalLightShadows[${k}].shadowMapSize,directionalLightShadows[${k}].shadowIntensity,directionalLightShadows[${k}].shadowBias,directionalLightShadows[${k}].shadowRadius,vDirectionalShadowCoord[${k}])`;
  C.shadowmap_pars_fragment += `
float sunShade(){ float sh=1.;
#if NUM_DIR_LIGHTS > 0 && defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
 sh=${g(0)};
 { vec4 q=vDirectionalShadowCoord[0]; vec3 c=q.xyz/q.w; if(all(greaterThan(c,vec3(.002)))&&all(lessThan(c,vec3(.998)))){            // the sun is a disc: shadows of far casters blur (74 m wide map, 165 m deep)
   float bz=0.,bn=0.; for(int i=0;i<8;i++){ float a=float(i)*2.399963+.4; vec2 o=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/8.)*.00150; float z=unpackRGBAToDepth(texture2D(directionalShadowMap[0],c.xy+o)); if(z<c.z-.0012){ bz+=z; bn+=1.; } }
   if(bn>0.){ float gap=(c.z-bz/bn)*165.; float rad=gap*.0050/74.; float w=smoothstep(2.0,5.0,gap); if(w>0.){ float s=0.; float ja=h31(vec3(floor(gl_FragCoord.xy),1.))*6.2832; for(int i=0;i<20;i++){ float a=float(i)*2.399963+ja; vec2 o=vec2(cos(a),sin(a)*1.0)*sqrt((float(i)+.5)/20.)*rad*1.7; s+=step(c.z-.0009,unpackRGBAToDepth(texture2D(directionalShadowMap[0],c.xy+o))); } sh=mix(sh,s/20.,w); } } } }
#if NUM_DIR_LIGHT_SHADOWS > 1
 if(sh>.003) sh=min(sh,${g(1)});
#endif
#endif
 return sh; }
`; }
export const U = {                                  // shared by every surface
  uTime: { value: 0 }, uLampA: { value: new THREE.Vector4() }, uLampB: { value: new THREE.Vector4() },
  uStar: { value: 0 }, uRoom: { value: 1 }, uGate: { value: 1 }, uWaveR: { value: 0 }, uNight: { value: new THREE.Color(1, 1, 1) }, uTS: { value: 1 },
  uCap: { value: 1e4 },
  uLampPos: { value: Array.from({ length: 8 }, () => new THREE.Vector3()) },
  uLampCol: { value: new THREE.Color(1.0, .56, .22) }, uStarCol: { value: new THREE.Color(.50, .82, 1.0) },
  uProbe: { value: new THREE.Color(.4, .35, .45) }, uProbeStar: { value: 0 },
};
/** the castle answers the greenhouse: window light rises as the ring of bloom light passes, dome first, bridge last */
const ROOMW = 'float roomW(vec3 p){ return uRoom*(1.+.42*smoothstep(0.,9.,uWaveR-length(p-vec3(0.,3.,0.)))); }';
const BAKE_SCALE = { stat: 2.4, lamp: 2.6, star: 2.2, room: 1.6, gate: 2.6 };
export const LAMP_GAIN = 8.0, STAR_GAIN = 5.2, GATE_GAIN = 3.6;

const VERT_PARS = b => /* glsl */`
attribute vec4 aTint; attribute float aW; varying vec4 vTint; varying float vAOp; float gAOv=1.; varying vec3 vWP; varying vec3 vWN;
uniform float uTime;
${b ? `attribute vec4 bk0,bk1,bk2,bk3; varying vec4 vBk; varying float vSunV;
uniform vec4 uLampA,uLampB; uniform float uStar,uRoom,uGate,uWaveR; uniform vec3 uLampCol,uStarCol; ${ROOMW}` : ''}
`;
const VERT_MAIN = b => /* glsl */`
vTint=vec4(aTint.rgb,aW); vAOp=gAOv;
#ifdef USE_INSTANCING
 vWP=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz; vWN=normalize(mat3(modelMatrix)*mat3(instanceMatrix)*objectNormal);
#else
 vWP=(modelMatrix*vec4(transformed,1.)).xyz; vWN=normalize(mat3(modelMatrix)*objectNormal);
#endif
${b ? `{ vec4 l1=bk1*bk1*${BAKE_SCALE.lamp.toFixed(2)}, l2=bk2*bk2*${BAKE_SCALE.lamp.toFixed(2)};
 float lamp=(dot(l1,uLampA)+dot(l2,uLampB))*${LAMP_GAIN.toFixed(2)};
 vec3 st=bk0.rgb*bk0.rgb*${BAKE_SCALE.stat.toFixed(2)}; st*=1.+1.9*exp(-dot(st,vec3(.33))*6.5); vBk=vec4(st+uLampCol*lamp+uStarCol*(bk3.x*bk3.x*${BAKE_SCALE.star.toFixed(2)}*uStar*${STAR_GAIN.toFixed(2)})
  +vec3(1.,.55,.24)*(bk3.y*bk3.y*${BAKE_SCALE.room.toFixed(2)}*roomW(vWP)*2.7+bk3.z*bk3.z*${BAKE_SCALE.gate.toFixed(2)}*uGate*${GATE_GAIN.toFixed(2)}),bk0.a); vSunV=bk3.w; }` : ''}
`;
const FRAG_PARS = b => /* glsl */`
varying vec4 vTint; varying float vAOp; varying vec3 vWP; varying vec3 vWN; uniform float uTime; uniform vec3 uLampPos[8]; uniform vec4 uLampA,uLampB; uniform vec3 uLampCol,uStarCol; uniform vec3 uProbe; uniform float uStar,uCap,uTS;
${b ? 'varying vec4 vBk; varying float vSunV;' : ''}
${COMMON}
float gAO=1.; float gCav=1.;
float lampI(int i){ return i<4?uLampA[i]:uLampB[i-4]; }
`;

/**
 * Injects tint, grime, baked multi-light irradiance and lamp highlights into a Standard/Physical material.
 * o.baked  : geometry carries bk0..3     o.dynamic : lit by probe + analytic lamps
 * o.color / o.rough / o.normal / o.emissive : extra GLSL run at the matching stage
 */
export function patch(mat, o = {}) {
  const b = !!o.baked;
  mat.onBeforeCompile = s => {
    for (const k in U) s.uniforms[k] = U[k];
    for (const k in (o.uniforms || {})) s.uniforms[k] = o.uniforms[k];
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_PARS(b) + (o.vertPars || ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (o.vert || ''))
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + VERT_MAIN(b));
    if (o.vertNormal) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + o.vertNormal);
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_PARS(b) + (o.fragPars || ''));
    f = f.replace('#include <map_fragment>', (o.mapOverride || '#include <map_fragment>') + '\n' + (o.noTint ? '' : 'diffuseColor.rgb*=vTint.rgb;') + (b ? '\ngAO=vBk.a;' : '') + '\n' + (o.color || ''));
    f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (o.orm ? 'gCav=texelRoughness.r;' : '') + (o.rough || ''));
    if (o.normal) f = f.replace('#include <normal_fragment_maps>', (o.normalOverride ? '' : '#include <normal_fragment_maps>\n') + o.normal);
    f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (o.emissive || ''));
    const amb = b ? 'iblIrradiance+=vBk.rgb*PI*gCav;'
      : o.dynamic ? `{ vec3 e=getIBLIrradiance(geometryNormal); float lum=max(.05,dot(e,vec3(.33))); iblIrradiance+=(e/lum*.35+.65)*uProbe*PI*gCav*gAO*(.75+.25*inverseTransformDirection(geometryNormal,viewMatrix).y); }`
      : o.instProbe ? `{ vec3 e=getIBLIrradiance(geometryNormal); float lum=max(.05,dot(e,vec3(.33))); vec3 l=vIL.rgb; l*=1.+2.2*exp(-dot(l,vec3(.33))*5.); iblIrradiance+=(e/lum*.4+.6)*l*PI*gCav*gInner*(.72+.28*inverseTransformDirection(geometryNormal,viewMatrix).y); }`
      : 'iblIrradiance+=getIBLIrradiance(geometryNormal)*gCav*gAO;';
    const lampDiffuse = o.dynamic || o.lampDiffuse;
    if (o.sharpGlass) f = f.replace('#include <transmission_fragment>', /* glsl */`
#ifdef USE_TRANSMISSION
 { material.transmission=transmission; material.transmissionAlpha=1.;                                  // a sheet 6 mm thick shifts what lies behind it by millimetres: look straight through, bent only by the ripple of the glass and its drawn edge
   vec2 sz=transmissionSamplerSize*uTS, rp=(normal-nonPerturbedNormal).xy*sz.y*.016+(vUvW-.5)*gEdge*sz.y*.0016; rp=clamp(rp,-sz.y*.0016,sz.y*.0016);
   vec4 tr=textureLod(transmissionSamplerMap,(gl_FragCoord.xy+rp)/sz,0.); vec3 v=normalize(cameraPosition-vWorldPosition), n=normalize(vWN)*sign(dot(vWN,v)+1e-6);
   vec3 F=EnvironmentBRDF(n,v,material.specularColor,material.specularF90,material.roughness);
   material.transmissionAlpha=tr.a; totalDiffuse=mix(totalDiffuse,(1.-F)*diffuseColor.rgb*vec3(.985,.998,.994)*tr.rgb,material.transmission); }
#endif`);
    f = f.replace('#include <lights_fragment_maps>', /* glsl */`
#if defined(RE_IndirectDiffuse) && defined(USE_ENVMAP)
  ${amb}
#endif
#if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
  #ifdef USE_ANISOTROPY
  radiance+=getIBLAnisotropyRadiance(geometryViewDir,geometryNormal,material.roughness,material.anisotropyB,material.anisotropy);
  #else
  radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness);
  #endif
  { float so=${b ? 'smoothstep(0.02,.75,gAO+.12*(1.-material.roughness))' : 'gAO'}; radiance*=so*mix(1.,gCav,.7); ${o.dynamic ? 'radiance+=uProbe*.42*gAO;' : ''} ${b ? 'radiance=mix(vBk.rgb*1.15,radiance,clamp(so+.15,0.,1.));' : ''} }
  #ifdef USE_CLEARCOAT
  clearcoatRadiance+=getIBLRadiance(geometryViewDir,geometryClearcoatNormal,material.clearcoatRoughness)*gAO;
  #endif
#endif
${o.lamps || lampDiffuse ? `
for(int i=0;i<8;i++){ float I=lampI(i); if(I<.004) continue; vec3 Lv=uLampPos[i]-vWP; float d2=max(dot(Lv,Lv),.02); if(d2>260.) continue;
  vec3 lv=normalize((viewMatrix*vec4(Lv,0.)).xyz); float nl=dot(geometryNormal,lv);
  vec3 E=uLampCol*(I*${LAMP_GAIN.toFixed(2)}*3.14159)/max(d2,.20);
  ${lampDiffuse ? `reflectedLight.directDiffuse+=E*max(0.,mix(nl,nl*.8+.2,smoothstep(.06,.9,d2)))*BRDF_Lambert(material.diffuseColor)*gAO*${(o.lampK ?? .8).toFixed(2)};` : ''}
  if(nl>0.) reflectedLight.directSpecular+=E*nl*BRDF_GGX(lv,geometryViewDir,geometryNormal,material)*${b ? 'smoothstep(.0,.35,gAO)' : 'gAO'};
}` : ''}
${o.light || ''}
`);
    if (o.sharpGlass) f = f.replace('#include <opaque_fragment>', /* glsl */`#include <opaque_fragment>
#ifdef USE_TRANSMISSION
 { float cv=clamp(material.transmissionAlpha*1.08-.08,0.,1.), rf=max(0.,dot(reflectedLight.directSpecular+reflectedLight.indirectSpecular,vec3(.3,.6,.1))-.05); gl_FragColor.a=1.-(1.-cv)/(1.+rf*1.7); }
#else
 { vec3 sp=reflectedLight.directSpecular+reflectedLight.indirectSpecular; float f=dot(EnvironmentBRDF(normal,normalize(vViewPosition),material.specularColor,material.specularF90,material.roughness),vec3(.333)); gl_FragColor=vec4(sp,clamp(f+gEdge*.13,0.,1.)); }            // light devices: the pane is laid over the picture instead of drawing the whole castle twice
#endif`);
    if (b) f = f.replace('#include <aomap_fragment>', '');
    if (o.end) f = f.replace('#include <opaque_fragment>', o.end + '\n#include <opaque_fragment>');
    f = f.replace('#include <opaque_fragment>', '#include <opaque_fragment>\n gl_FragColor.rgb=clamp(gl_FragColor.rgb,vec3(0.),vec3(uCap));');          // hot single pixels would grow into beads when glass magnifies them
    s.fragmentShader = f; mat.userData.shader = s;
  };
  mat.customProgramCacheKey = () => (o.key || mat.name) + (b ? 'B' : 'D');
  return mat;
}

const GRIME = /* glsl */`
{ float big=fbm3(vWP*vec3(.35,.22,.35)), vast=fbm3(vWP*vec3(.11,.07,.11)+5.), str=n3(vec3(vWP.x*5.,vWP.y*.35,vWP.z*5.))*.6+n3(vec3(vWP.x*11.,vWP.y*.5,vWP.z*11.))*.4;
  float wall=1.-abs(vWN.y); float occ=smoothstep(.78,.12,gAO);
  float streak=smoothstep(.50,.84,str)*wall*smoothstep(.28,.60,big+occ*.40);
  diffuseColor.rgb*=.78+.26*big+.24*vast;
  diffuseColor.rgb*=mix(vec3(.93,.96,1.05),vec3(1.05,1.,.93),smoothstep(.35,.62,vast));                                                    // rain side cooler, lee side warmer: slow change over whole walls, not stone by stone
  diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.55,.53,.52),streak*.62);
  diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.60,.62,.50),occ*.45);
  float damp=smoothstep(-14.8,-18.0,vWP.y+1.6*(big-.5))*smoothstep(.32,.62,big+.2); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.46,.58,.36),damp*.68*wall);
}`;

export function makeMaterials(tex, quality) {
  const T = (n, rep) => { const o = {}; for (const [k, s] of [['map', 'c'], ['normalMap', 'n'], ['roughnessMap', 'r']]) { const t = tex[n + '_' + s].clone(); t.repeat.set(1 / rep, 1 / rep); t.needsUpdate = true; o[k] = t; } return o; };
  const std = (name, t, rep, p = {}, o = {}) => { const m = new THREE.MeshStandardMaterial({ name, ...(t ? T(t, rep) : {}), roughness: 1, metalness: 0, shadowSide: THREE.DoubleSide, ...p }); return patch(m, { baked: true, orm: !!t, key: name, ...o }); };
  const M = {};
  M.ashlar = std('ashlar', 'ashlar', 4, { normalScale: new THREE.Vector2(1.1, 1.1) }, { color: GRIME });
  M.trim = std('trim', 'trim', 1.6, {}, { color: GRIME });
  M.slate = std('slate', 'slate', 1.0, { roughness: .92, side: THREE.DoubleSide }, { color: 'diffuseColor.rgb=mix(vec3(dot(diffuseColor.rgb,vec3(.3,.6,.1))),diffuseColor.rgb,.70)*vec3(1.05,1.,.97); diffuseColor.rgb*=.80+.45*fbm3(vWP*.5); { float m=smoothstep(.60,.80,fbm3(vWP*1.3+9.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.20,.25,.12),m*.35);} ' });
  M.oak = std('oak', 'oak', .8, {}, { color: 'diffuseColor.rgb*=.62;' });
  M.iron_gh = std('iron_gh', 'iron', 1.0, { metalness: 1, envMapIntensity: 1.0 }, { lamps: true, color: 'diffuseColor.rgb*=mix(.74,.54,smoothstep(.7,.2,gAO));', rough: 'roughnessFactor=min(1.,roughnessFactor*1.15+.06);' });
  M.iron_lamp = std('iron_lamp', 'iron', .5, { metalness: 1 }, { lamps: true, color: 'diffuseColor.rgb*=.55;' });
  M.iron_dark = std('iron_dark', 'iron', .5, { metalness: 1 }, { color: 'diffuseColor.rgb*=vec3(.16,.15,.16);' });
  M.gold = std('gold', 'gold', .6, { metalness: 1, envMapIntensity: 1.15 }, { lamps: true, color: 'diffuseColor.rgb*=mix(vec3(1.),vec3(.50,.38,.30),smoothstep(.75,.15,gAO));' });
  M.copper = std('copper', 'copper', 1.6, { metalness: 1 });
  M.paving = std('paving', 'paving', 4, {}, { lamps: true, color: 'diffuseColor.rgb*=.84+.32*fbm3(vWP*.45); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.62,.62,.50),smoothstep(.75,.2,gAO)*.6);' });
  M.floor_gh = std('floor_gh', 'floor', 1, { metalness: 1, envMapIntensity: 1.0 }, { lamps: true, color: 'diffuseColor.rgb*=.90+.2*fbm3(vWP*.8);' });
  M.soil = std('soil', 'soil', 1.0);
  M.bark = std('bark', 'bark', .5);
  M.terracotta = std('terracotta', 'terracotta', .5, {}, { rough: 'roughnessFactor=max(roughnessFactor,.80);' });
  M.rock = std('rock', 'rock', 8, { shadowSide: THREE.DoubleSide }, { key: 'rock', light: 'iblIrradiance*=1.6;', ...TRIPLANAR(8), color: 'diffuseColor.rgb=mix(vec3(dot(diffuseColor.rgb,vec3(.3,.6,.1))),diffuseColor.rgb,.30)*vec3(1.02,1.01,1.17); diffuseColor.rgb*=.74+.52*fbm3(vWP*.16); { float up=smoothstep(.45,.85,vWN.y+.25*(n3(vWP*1.7)-.5)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.115,.150,.055)*(.7+.7*n3(vWP*3.)),up*.8);} ' });
  M.ground = std('ground', 'ground', 3, {}, { color: 'diffuseColor.rgb*=(.75+.5*fbm3(vWP*.4))*2.1;' });
  M.wax = std('wax', null, 1, { roughness: .5 });
  M.curtain = std('curtain', 'fabric', .25, { side: THREE.DoubleSide, roughness: .9 }, { color: 'diffuseColor.rgb*=vec3(.34,.060,.055);', emissive: 'totalEmissiveRadiance+=diffuseColor.rgb*vTint.w*roomW(vWP)*1.3;', fragPars: 'uniform float uRoom,uWaveR; ' + ROOMW });
  M.room = std('room', null, 1, { color: 0x5a3a1c, roughness: .9, envMapIntensity: .2 }, { fragPars: 'uniform float uRoom,uWaveR; ' + ROOMW, emissive: 'totalEmissiveRadiance+=vec3(1.,.40,.105)*vTint.w*roomW(vWP)*(.62+.62*n3(vWP*1.4));' });
  // leaded castle glazing: diamond quarries held in lead cames
  M.wglass = patch(new THREE.MeshPhysicalMaterial({ name: 'wglass', color: 0x9fb4bd, roughness: .10, metalness: 0, transparent: true, opacity: .34, depthWrite: true, envMapIntensity: 1.5 }), {
    baked: true, key: 'wglass', color: `diffuseColor.rgb*=.07; vec2 q=vec2(vUvW.x+vUvW.y*.62,vUvW.x-vUvW.y*.62)/.15; vec2 cell=floor(q), fq=abs(fract(q)-.5); float came=smoothstep(.435,.47,max(fq.x,fq.y)); float cid=h31(vec3(cell,3.)); diffuseColor.rgb*=.75+.5*cid; diffuseColor=mix(diffuseColor,vec4(.045,.047,.055,1.),came);`,
    rough: 'roughnessFactor=mix(roughnessFactor+.10*cid,.55,came);', normal: 'normal=normalize(normal+.055*vec3(cid-.5,h31(vec3(cell,7.))-.5,0.)*(1.-came));', vertPars: 'varying vec2 vUvW;', vert: 'vUvW=uv;', fragPars: 'varying vec2 vUvW;',
  });
  M.stained = patch(new THREE.MeshPhysicalMaterial({ name: 'stained', color: 0xffffff, roughness: .18, transparent: true, opacity: .82, envMapIntensity: 1.2 }), {
    baked: true, key: 'stained', vertPars: 'varying vec2 vUvW;', vert: 'vUvW=uv;', fragPars: 'varying vec2 vUvW; uniform float uRoom,uWaveR; vec3 vStCol; ' + ROOMW,
    color: `vec2 p=(vUvW-.5)*2.; float r=length(p), a=atan(p.y,p.x)/6.2831853; float ring=r<.20?0.:r<.44?1.:r<.70?2.:3.; float n=ring<.5?5.:ring<1.5?20.:ring<2.5?20.:40.; float k=floor(a*n), fa=abs(fract(a*n)-.5); float idc=h31(vec3(k,ring,2.)); float kk=mod(k+ring*3.,5.); vec3 pal=kk<1.?vec3(.90,.46,.14):kk<2.?vec3(.66,.13,.27):kk<3.?vec3(.27,.17,.60):kk<4.?vec3(.13,.40,.50):vec3(.74,.30,.42); if(ring<.5) pal=vec3(1.,.66,.26); float r0=ring<.5?0.:ring<1.5?.20:ring<2.5?.44:.70, r1=ring<.5?.20:ring<1.5?.44:ring<2.5?.70:1.; float mid=(r-r0)/(r1-r0); float vein=smoothstep(.035,.0,abs(fa-.12-.10*mid))*smoothstep(.1,.3,mid)*smoothstep(.95,.7,mid); pal=mix(pal*.72,pal+vec3(.16,.13,.09),smoothstep(.42,.05,fa)*smoothstep(.0,.45,mid)*smoothstep(1.,.55,mid))*(1.-.45*vein); float edge=max(smoothstep(.5-.018*n/6.28/max(r,.12)*.55,.5,fa),max(smoothstep(.012,.006,abs(r-.20)),max(smoothstep(.012,.006,abs(r-.44)),smoothstep(.012,.006,abs(r-.70))))); vStCol=pal*(.50+.7*idc)*(1.-edge); diffuseColor=vec4(vStCol*.06,.94);`,
    emissive: 'totalEmissiveRadiance+=vStCol*vStCol*roomW(vWP)*2.3*(1.-.35*r)*(.70+.6*n3(vWP*2.));',
  });
  M.leaf = std('leaf', 'leaf', 1, { side: THREE.DoubleSide, roughness: 1.0 }, { lamps: false, color: 'diffuseColor.rgb*=vec3(.62,.80,.52)*mix(1.,.42,smoothstep(.5,3.2,dot(vBk.rgb,vec3(.33))));', ...LEAF_LIGHT });
  M.glass = glass(tex, quality);
  M.lampglass = patch(new THREE.MeshPhysicalMaterial({ name: 'lampglass', color: 0xfff1da, roughness: .12, transparent: true, opacity: .16, envMapIntensity: 1.4, depthWrite: false, side: THREE.DoubleSide }), { baked: true, key: 'lampglass', color: 'diffuseColor.rgb*=.02;',
    emissive: '{ float g=0.; for(int i=0;i<8;i++){ float d=distance(uLampPos[i],vWP); if(d<.45) g+=lampI(i); } vec3 fl=vec3(0.); for(int i=0;i<8;i++){ float d=distance(uLampPos[i],vWP); if(d<.45){ vec3 V=normalize(vWP-cameraPosition), c=uLampPos[i]-cameraPosition; float m=length(c-V*dot(c,V)); fl+=mix(vec3(.95,.34,.07),vec3(1.,.62,.24),exp(-m*m/.010))*(.10+1.1*exp(-m*m/.0045))*lampI(i); } } totalEmissiveRadiance+=fl; diffuseColor.a=mix(diffuseColor.a,.40,clamp(g,0.,1.)); }' });
  // instanced foliage outside
  M.foliage = patch(new THREE.MeshStandardMaterial({ name: 'foliage', ...T('leaf', 1), roughness: 1, side: THREE.DoubleSide }), { key: 'foliage', orm: true, instProbe: true, vertPars: 'attribute vec4 iLight; varying vec4 vIL;', vert: 'vIL=iLight;', fragPars: 'varying vec4 vIL; float gInner=1.;',
    color: 'diffuseColor.rgb*=vec3(.66,.80,.52); gInner=.45+.55*smoothstep(0.,.7,length(vTint.rgb)); gAO=clamp(vIL.a*1.25,0.,1.)*gInner;', light: LEAF_LIGHT.light, normal: LEAF_LIGHT.normal });
  return M;
}
const LEAF_LIGHT = { normal: '', light: /* glsl */`
#if NUM_DIR_LIGHTS > 0
{ vec3 Ls=directionalLights[0].direction; float bt=max(0.,dot(-geometryNormal,Ls)); float sh=sunShade();
 reflectedLight.directDiffuse+=directionalLights[0].color*bt*sh*material.diffuseColor*vec3(.95,1.15,.45)*.24; }
#endif
` };
const TRIPLANAR = s => ({
  fragPars: `vec3 tpW(){ vec3 w=pow(abs(normalize(vWN)),vec3(4.)); return w/(w.x+w.y+w.z); }
vec4 tp(sampler2D t){ vec3 w=tpW(), q=vWP/${s.toFixed(1)}; return texture2D(t,q.zy)*w.x+texture2D(t,q.xz)*w.y+texture2D(t,q.xy)*w.z; }
vec4 tp2(sampler2D t){ vec3 w=tpW(), q=vWP/${(s * .31).toFixed(2)}; return texture2D(t,q.zy+.37)*w.x+texture2D(t,q.xz+.37)*w.y+texture2D(t,q.xy+.37)*w.z; }`,
  mapOverride: 'vec4 tA=tp(map), tB=tp2(map); diffuseColor*=vec4(tA.rgb*(.55+tB.rgb*1.35),1.);',
  normalOverride: true,
  normal: `{ vec3 w=tpW(), q=vWP/${s.toFixed(1)}, q2=vWP/${(s * .31).toFixed(2)}; vec3 a=texture2D(normalMap,q.zy).xyz*2.-1.+(texture2D(normalMap,q2.zy+.37).xyz*2.-1.)*.8, b=texture2D(normalMap,q.xz).xyz*2.-1.+(texture2D(normalMap,q2.xz+.37).xyz*2.-1.)*.8, c=texture2D(normalMap,q.xy).xyz*2.-1.+(texture2D(normalMap,q2.xy+.37).xyz*2.-1.)*.8;
 vec3 g=vec3(0.,a.y,a.x)*w.x+vec3(b.x,0.,b.y)*w.y+vec3(c.x,c.y,0.)*w.z; normal=normalize(normal+(viewMatrix*vec4(g*1.15,0.)).xyz); }`,
});

/** Hand-made sheet glass: refracts through the scene buffer, thin film of condensation along the putty lines. */
export function glass(tex, q) {
  const m = new THREE.MeshPhysicalMaterial({ name: 'glass', color: 0xffffff, roughness: .045, metalness: 0, transmission: 1, ior: 1.5, thickness: .018, attenuationColor: new THREE.Color(.84, .95, .93), attenuationDistance: 1.4, specularIntensity: 1, envMapIntensity: 1.05, depthWrite: false, normalMap: tex.glass_n, normalScale: new THREE.Vector2(.55, .55) });
  if (q.level < 2) Object.assign(m, { transmission: 0, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
  return patch(m, { key: 'glass', lamps: true, sharpGlass: true, uniforms: { uGl: { value: tex.glass_c } }, vertPars: 'varying vec2 vUvW;', vert: 'vUvW=uv;', fragPars: 'varying vec2 vUvW; uniform sampler2D uGl; float gEdge=0.;', noTint: false,
    color: `vec2 e=min(vUvW,1.-vUvW); vec3 gl=texture2D(uGl,vUvW*.5+vTint.w*vec2(7.,3.)).rgb; float ed=smoothstep(.13,.0,min(e.x,e.y)); gEdge=clamp(ed*(.30+gl.b*.7)+smoothstep(.26,.0,vUvW.y)*gl.g*.45,0.,1.)*mix(1.,.10,smoothstep(9.,30.,length(vViewPosition))); diffuseColor.rgb*=mix(vec3(1.),vec3(.80,.86,.80),gEdge*.6);`,
    rough: 'roughnessFactor=clamp(roughnessFactor+gEdge*.34,.03,1.);', light: '{ float far=smoothstep(16.,50.,length(vViewPosition)); vec3 cap=mix(vec3(.22,.15,.10),vec3(1.6,1.2,.8),far), g=reflectedLight.directSpecular*mix(.0003,.16,far); reflectedLight.directSpecular=cap*(1.-exp(-g/cap)); }',
  });
}
