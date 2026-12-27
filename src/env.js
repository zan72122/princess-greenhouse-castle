import * as THREE from 'three';
import { SKY, CLOUDTEX, COMMON, SUNCOL, BELOW } from './glsl.js';

export const ENV = { uSun: { value: new THREE.Vector3() }, uClouds: { value: null }, uHeight: { value: null }, uTime: { value: 0 }, uGlow: { value: 1 } };
export const CLOUD_Y = -45;

export function skyDome() {
  const g = new THREE.SphereGeometry(2600, 96, 64);
  const m = new THREE.ShaderMaterial({
    name: 'sky', side: THREE.BackSide, depthWrite: false, depthTest: true, toneMapped: false, uniforms: { ...ENV },
    vertexShader: 'varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }',
    fragmentShader: /* glsl */`varying vec3 vD; uniform float uGlow; ${COMMON}${SKY}${CLOUDTEX}
    void main(){ vec3 d=normalize(vD); vec3 c=skyClear(d,uGlow);
      if(d.y>.12){ vec3 q=d*190.; vec3 i=floor(q); float h=h31(i); if(h>.9935){ vec3 f=fract(q)-.5; float s=smoothstep(.16,.0,length(f)); c+=vec3(.85,.9,1.)*s*smoothstep(.12,.6,d.y)*(h-.9935)*150.*(1.-smoothstep(-.2,.75,dot(d,uSun)))*.8; } }
      if(d.y>-.20){ vec4 k=cloudLayer(d); c=c*(1.-k.a)+k.rgb; }
      if(d.y<0.) c*=mix(1.,.9,clamp(-d.y*6.,0.,1.));
      gl_FragColor=vec4(c,1.); }`,
  });
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = -10; o.name = 'sky'; o.userData.noDepth = true; o.castShadow = o.receiveShadow = false; return o;
}

/** tileable billow relief for the cloud sea, computed once on the GPU: r height, gb gradient, a fine detail */
export function cloudRelief(renderer, size = 1024) {
  const rt = new THREE.WebGLRenderTarget(size, size, { type: THREE.HalfFloatType, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false });
  const m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: /* glsl */`varying vec2 v;
    vec2 h2(vec2 p,float n,float s){ p=mod(p,n); vec3 a=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)+s*.137); a+=dot(a,a.yzx+33.33); return fract((a.xx+a.yz)*a.zy); }
    float gn(vec2 p,float n,float s){ p*=n; vec2 i=floor(p),f=fract(p),u=f*f*(3.-2.*f); float a=h2(i,n,s).x,b=h2(i+vec2(1,0),n,s).x,c=h2(i+vec2(0,1),n,s).x,d=h2(i+1.,n,s).x; return mix(mix(a,b,u.x),mix(c,d,u.x),u.y); }
    float bil(vec2 p,float n,float s){ p*=n; vec2 i=floor(p),f=fract(p); float h=0.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 o=vec2(x,y); vec2 r=h2(i+o,n,s); vec2 q=o+r-f; float R=.62+.42*h2(i+o,n,s+3.).y; float k=1.-dot(q,q)/(R*R); if(k>0.) h=max(h,sqrt(k)*R);} return h; }
    float H(vec2 p){ vec2 w=vec2(gn(p,5.,1.)+.5*gn(p,11.,2.),gn(p,5.,3.)+.5*gn(p,11.,4.))*.060; p+=w; float m=smoothstep(.30,.78,gn(p,3.,9.)); float h=bil(p,4.,11.)*.70*(.35+.65*m); float k=smoothstep(.08,.55,h); float pf=smoothstep(.35,.72,gn(p,6.,21.)*.6+gn(p,13.,22.)*.4); h+=bil(p+h*.03,10.,12.)*.34*k*(.55+.45*pf); h+=bil(p-h*.02,23.,13.)*.150*k*(.25+.75*pf); h+=bil(p+h*.011,52.,14.)*.066*k*(.10+.90*pf); h+=bil(p,118.,15.)*.026*k*pf; h+=gn(p,16.,5.)*.03+gn(p,7.,6.)*.06; return h; }
    void main(){ float e=1./${size.toFixed(1)}; float h=H(v); gl_FragColor=vec4(h,(H(v+vec2(e,0.))-H(v-vec2(e,0.)))/(2.*e),(H(v+vec2(0.,e))-H(v-vec2(0.,e)))/(2.*e),bil(v,150.,15.)); }` });
  const sc = new THREE.Scene(); const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; sc.add(q);
  const old = renderer.getRenderTarget(); renderer.setRenderTarget(rt); renderer.render(sc, new THREE.Camera()); renderer.setRenderTarget(old); q.geometry.dispose(); m.dispose(); return rt.texture;
}

export const CLOUD_FN = /* glsl */`
uniform sampler2D uHeight; uniform float uTime;
const float S1=1./250., S2=1./1150.; 
vec2 dr1(){ return vec2(uTime*.00042,uTime*.00016); } vec2 dr2(){ return vec2(-uTime*.00007,uTime*.00005); }
float amp1(float r){ return 19.*(.50+.50*smoothstep(12.,70.,r)); }
float cloudH(vec2 x){ float r=length(x-vec2(0.,4.)); float a=textureLod(uHeight,x*S1+dr1(),1.6).r*amp1(r), b=textureLod(uHeight,x*S2+dr2()+.31,1.).r*52.*smoothstep(60.,380.,r); return a+b-10.*smoothstep(80.,400.,r); }
`;
/** cloud sea: true displaced surface on a log-polar grid, lit with a horizon march through its own relief */
export function cloudSea(quality) {
  const nA = quality > 1 ? 512 : 320, nR = quality > 1 ? 300 : 180, P = [], I = [];
  for (let j = 0; j <= nR; j++) { const r = 9 * Math.pow(2300 / 9, Math.pow(j / nR, .92)); for (let i = 0; i < nA; i++) { const a = (i + (j % 2) * .5) / nA * Math.PI * 2; P.push(Math.sin(a) * r, 0, 4 + Math.cos(a) * r); } }
  for (let j = 0; j < nR; j++) for (let i = 0; i < nA; i++) { const a = j * nA + i, b = j * nA + (i + 1) % nA, c = a + nA, d = b + nA; I.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 3000);
  const m = new THREE.ShaderMaterial({ name: 'cloudsea', uniforms: { ...ENV, uDrop: { value: 5.5 } }, toneMapped: false,
    vertexShader: /* glsl */`${CLOUD_FN} varying vec3 vW; uniform float uDrop; void main(){ vec3 p=position; float r=length(p.xz-vec2(0.,4.)); p.y=${CLOUD_Y.toFixed(1)}+cloudH(p.xz)-r*r*.0000042; vW=p; p.y-=uDrop*(1.-smoothstep(600.,860.,distance(cameraPosition,p))); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
    fragmentShader: /* glsl */`${COMMON}${SKY}${CLOUD_FN} varying vec3 vW;
    vec2 grad(vec2 x){ float r=length(x-vec2(0.,4.)); vec2 a=(texture2D(uHeight,x*S1+dr1(),2.6).gb*.62+texture2D(uHeight,x*S1+dr1()).gb*.38)*S1*amp1(r), b=texture2D(uHeight,x*S2+dr2()+.31).gb*S2*52.*smoothstep(60.,380.,r); float k=exp(-distance(cameraPosition,vW)*.004); vec2 c=texture2D(uHeight,x*S1*4.7+dr1()*2.).gb*S1*4.7*.9*k; return a+b+c; }
    void main(){ vec2 x=vW.xz; vec2 g=grad(x); vec3 n=normalize(vec3(-g.x,1.,-g.y)); vec3 V=normalize(cameraPosition-vW); float dist=distance(cameraPosition,vW); n=normalize(mix(n,vec3(0.,1.,0.),.70*smoothstep(420.,900.,dist)));
      vec2 sd=normalize(uSun.xz); float sl=uSun.y/length(uSun.xz); float h0=vW.y-(${CLOUD_Y.toFixed(1)})+dot(vW.xz,vW.xz)*.0000042, sh=1.; float s=2.2;
      for(int i=0;i<9;i++){ float hh=cloudH(x+sd*s); sh=min(sh,1.-smoothstep(-1.2,3.2+s*.10,hh-(h0+s*sl))); s*=1.55; }
      float nl=dot(n,uSun), wrap=clamp((nl+.42)/1.42,0.,1.); wrap*=wrap; float h=clamp((h0)/16.,0.,1.3);
      float thin=pow(clamp(1.-dot(n,V),0.,1.),2.), fw=pow(max(0.,dot(-V,uSun)),5.);
      vec3 sun=${SUNCOL};
      float cr=textureLod(uHeight,x*S1+dr1(),0.).r-textureLod(uHeight,x*S1+dr1(),5.2).r, cs=textureLod(uHeight,x*S1+dr1(),0.).r-textureLod(uHeight,x*S1+dr1(),3.4).r; float cav=clamp(.66+cr*1.3+cs*1.0,.18,1.40);
      vec3 amb=mix(vec3(.095,.095,.24),vec3(.27,.225,.43),clamp(n.y*.5+.5,0.,1.))*(.42+.70*h)*cav;
      vec2 hd=normalize(uSun.xz); float az=dot(normalize(vW.xz),hd)*.5+.5; amb+=vec3(.20,.075,.06)*az*az*(.35+.65*h);
      vec3 c=sun*wrap*sh*.50*mix(.55,1.12,clamp(cav,0.,1.))+amb+sun*(fw*thin*.60+.05*thin*sh)+sun*vec3(.9,.40,.5)*.035*(1.-sh)*h;
      vec3 d=-V; vec3 fogc=skyClear(normalize(vec3(d.x,max(d.y,.004)+.012,d.z)),0.); float f=1.-exp(-pow(dist/1250.,1.5)); float val=smoothstep(9.,-3.,h0)*(.30+.42*smoothstep(20.,260.,dist)); f=1.-(1.-f)*(1.-val); c=mix(c,fogc,f);
      gl_FragColor=vec4(c,1.); }` });
  const o = new THREE.Mesh(g, m); o.name = 'cloudsea'; o.frustumCulled = false; return o;
}

export function mountains(geo) {
  const m = new THREE.ShaderMaterial({ name: 'mountain', uniforms: { ...ENV }, toneMapped: false,
    vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vW=position; vN=normal; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
    fragmentShader: /* glsl */`${COMMON}${SKY} varying vec3 vW; varying vec3 vN;
    float rg(vec3 p){ float s=0.,a=.5,w=1.; for(int i=0;i<5;i++){ float r=1.-abs(n3(p)*2.-1.); r*=r*w; w=clamp(r*1.8,0.,1.); s+=r*a; p=p*2.07+11.3; a*=.5; } return s; }
    float hf(vec3 q){ q+=vec3(n3(q*.012+3.),0.,n3(q*.012+9.))*16.; return rg(q*vec3(.0105,.0052,.0105))*26.+rg(q*vec3(.043,.021,.043)+5.)*8.5+rg(q*vec3(.17,.085,.17)+2.)*1.7; }
    void main(){ vec3 n=normalize(vN); float e=1.6; float h0=hf(vW); vec3 g=vec3(hf(vW+vec3(e,0.,0.))-h0,hf(vW+vec3(0.,e,0.))-h0,hf(vW+vec3(0.,0.,e))-h0)/e; g-=n*dot(g,n); n=normalize(n-g*.95);          // arete and gully relief
      float b=fbm3(vW*.075+4.), b2=fbm3(vW*vec3(.42,.20,.42)+1.7); float slope=n.y*.62+normalize(vN).y*.38; float snow=smoothstep(.40,.54,slope+(b-.5)*.30+(b2-.5)*.34+(vW.y-60.)*.0020); vec3 alb=mix(vec3(.17,.145,.165)*(.45+.7*b+.5*b2),vec3(.80,.82,.90)*(.90+.2*b2),snow);
      float cav=clamp(.35+h0*.034,.35,1.1); float nl=max(0.,dot(n,uSun)); vec3 c=alb*(${SUNCOL}*nl*1.15+vec3(.20,.19,.40)*(.55+.45*n.y))*cav;
      vec3 V=vW-cameraPosition; float d=length(V); V/=d; vec3 fogc=skyClear(normalize(vec3(V.x,max(V.y,.0)+.02,V.z)),0.); float f=1.-exp(-d/1150.); float lo=smoothstep(30.,-55.,vW.y); f=clamp(f+lo*.55*(1.-f),0.,1.);
      gl_FragColor=vec4(mix(c,fogc,f),1.); }` });
  const o = new THREE.Mesh(geo, m); o.name = 'mountain'; o.frustumCulled = false; return o;
}

export function bakeEnvironment(renderer, dome) {
  const pm = new THREE.PMREMGenerator(renderer), sc = new THREE.Scene(); ENV.uGlow.value = .25; sc.add(dome);
  const low = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 16, 0, Math.PI * 2, Math.PI * .505, Math.PI * .495), new THREE.ShaderMaterial({ side: THREE.BackSide, toneMapped: false, uniforms: { ...ENV }, vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 vD; ${COMMON}${SKY} void main(){ vec3 d=normalize(vD); float az=dot(normalize(d.xz+1e-4),normalize(uSun.xz))*.5+.5; vec3 c=mix(${BELOW[0]},${BELOW[1]},pow(az,1.6))*(.75+.6*fbm3(vec3(d.xz/max(-d.y,.08)*2.2,1.))); c=mix(skyClear(vec3(d.x,.01,d.z),0.)*.9,c,smoothstep(0.,.22,-d.y)); gl_FragColor=vec4(c,1.); }` }));
  sc.add(low); const rt = pm.fromScene(sc, 0, .5, 3000); sc.remove(dome); low.geometry.dispose(); ENV.uGlow.value = 1; pm.dispose(); return rt.texture;
}

/** tiling 3D noise that frays the edge of the cloud volume: r large billows, g fine curls */
export function cloudNoise(n = 64) {
  const d = new Uint8Array(n * n * n * 2), H = (x, y, z, s) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 2147483647) ^ Math.imul(s, 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  const wor = f => { const c = n / f, o = new Float32Array(n * n * n), P = []; for (let z = 0; z < f; z++) for (let y = 0; y < f; y++) for (let x = 0; x < f; x++) P.push([H(x, y, z, f) + x, H(x, y, z, f + 1) + y, H(x, y, z, f + 2) + z]); let i = 0; for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, i++) { const X = x / c, Y = y / c, Z = z / c, a = X | 0, b = Y | 0, e = Z | 0; let m = 9; for (let k = -1; k < 2; k++) for (let j = -1; j < 2; j++) for (let q = -1; q < 2; q++) { const u = a + q, v = b + j, w = e + k, p = P[((w + f) % f) * f * f + ((v + f) % f) * f + (u + f) % f], dx = p[0] + (u < 0 ? -f : u >= f ? f : 0) - X, dy = p[1] + (v < 0 ? -f : v >= f ? f : 0) - Y, dz = p[2] + (w < 0 ? -f : w >= f ? f : 0) - Z, D = dx * dx + dy * dy + dz * dz; if (D < m) m = D; } o[i] = 1 - Math.min(1, Math.sqrt(m)); } return o; };
  const a = wor(4), b = wor(8), c = wor(16); for (let i = 0; i < a.length; i++) { d[i * 2] = 255 * Math.min(1, a[i] * .58 + b[i] * .30 + c[i] * .14); d[i * 2 + 1] = 255 * Math.min(1, b[i] * .55 + c[i] * .48); }
  const t = new THREE.Data3DTexture(d, n, n, n); t.format = THREE.RGFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
