import * as THREE from 'three';
import { SKY, CLOUDTEX, COMMON } from './glsl.js';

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
    float H(vec2 p){ vec2 w=vec2(gn(p,6.,1.)+.5*gn(p,13.,2.),gn(p,6.,3.)+.5*gn(p,13.,4.))*.045; p+=w; float m=smoothstep(.25,.8,gn(p,3.,9.)); float h=bil(p,5.,11.)*.62; h+=bil(p+h*.02,12.,12.)*.27*(.5+h); h+=bil(p,29.,13.)*.115*(.4+h); h+=bil(p,67.,14.)*.050*(.4+h); h+=bil(p,150.,15.)*.020; return h*(.55+.6*m); }
    void main(){ float e=1./${size.toFixed(1)}; float h=H(v); gl_FragColor=vec4(h,(H(v+vec2(e,0.))-H(v-vec2(e,0.)))/(2.*e),(H(v+vec2(0.,e))-H(v-vec2(0.,e)))/(2.*e),bil(v,150.,15.)); }` });
  const sc = new THREE.Scene(); const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; sc.add(q);
  const old = renderer.getRenderTarget(); renderer.setRenderTarget(rt); renderer.render(sc, new THREE.Camera()); renderer.setRenderTarget(old); q.geometry.dispose(); m.dispose(); return rt.texture;
}

const CLOUD_FN = /* glsl */`
uniform sampler2D uHeight; uniform float uTime;
const float S1=1./230., S2=1./940.; 
vec2 dr1(){ return vec2(uTime*.00042,uTime*.00016); } vec2 dr2(){ return vec2(-uTime*.00007,uTime*.00005); }
float amp1(float r){ return 15.*(.55+.45*smoothstep(12.,70.,r)); }
float cloudH(vec2 x){ float r=length(x-vec2(0.,4.)); float a=textureLod(uHeight,x*S1+dr1(),0.).r*amp1(r), b=textureLod(uHeight,x*S2+dr2()+.31,1.).r*52.*smoothstep(60.,380.,r); return a+b-10.*smoothstep(80.,400.,r); }
`;
/** cloud sea: true displaced surface on a log-polar grid, lit with a horizon march through its own relief */
export function cloudSea(quality) {
  const nA = quality > 1 ? 512 : 320, nR = quality > 1 ? 300 : 180, P = [], I = [];
  for (let j = 0; j <= nR; j++) { const r = 9 * Math.pow(2300 / 9, Math.pow(j / nR, .92)); for (let i = 0; i < nA; i++) { const a = (i + (j % 2) * .5) / nA * Math.PI * 2; P.push(Math.sin(a) * r, 0, 4 + Math.cos(a) * r); } }
  for (let j = 0; j < nR; j++) for (let i = 0; i < nA; i++) { const a = j * nA + i, b = j * nA + (i + 1) % nA, c = a + nA, d = b + nA; I.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 3000);
  const m = new THREE.ShaderMaterial({ name: 'cloudsea', uniforms: { ...ENV }, toneMapped: false,
    vertexShader: /* glsl */`${CLOUD_FN} varying vec3 vW; void main(){ vec3 p=position; float r=length(p.xz-vec2(0.,4.)); p.y=${CLOUD_Y.toFixed(1)}+cloudH(p.xz)-r*r*.0000042; vW=p; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
    fragmentShader: /* glsl */`${COMMON}${SKY}${CLOUD_FN} varying vec3 vW;
    vec2 grad(vec2 x){ float r=length(x-vec2(0.,4.)); vec2 a=texture2D(uHeight,x*S1+dr1()).gb*S1*amp1(r), b=texture2D(uHeight,x*S2+dr2()+.31).gb*S2*52.*smoothstep(60.,380.,r); float k=exp(-distance(cameraPosition,vW)*.004); vec2 c=texture2D(uHeight,x*S1*4.7+dr1()*2.).gb*S1*4.7*1.6*k; return a+b+c; }
    void main(){ vec2 x=vW.xz; vec2 g=grad(x); vec3 n=normalize(vec3(-g.x,1.,-g.y)); vec3 V=normalize(cameraPosition-vW); float dist=distance(cameraPosition,vW);
      vec2 sd=normalize(uSun.xz); float sl=uSun.y/length(uSun.xz); float h0=vW.y-(${CLOUD_Y.toFixed(1)})+dot(vW.xz,vW.xz)*.0000042, sh=1.; float s=2.2;
      for(int i=0;i<9;i++){ float hh=cloudH(x+sd*s); sh=min(sh,1.-smoothstep(-1.2,3.2+s*.10,hh-(h0+s*sl))); s*=1.55; }
      float nl=dot(n,uSun), wrap=clamp((nl+.42)/1.42,0.,1.); wrap*=wrap; float h=clamp((h0)/16.,0.,1.3);
      float thin=pow(clamp(1.-dot(n,V),0.,1.),2.), fw=pow(max(0.,dot(-V,uSun)),5.);
      vec3 sun=vec3(3.6,2.05,.98);
      vec3 amb=mix(vec3(.17,.17,.36),vec3(.42,.34,.56),clamp(n.y*.5+.5,0.,1.))*(.50+.62*h);
      vec2 hd=normalize(uSun.xz); float az=dot(normalize(vW.xz),hd)*.5+.5; amb+=vec3(.36,.16,.10)*az*az*(.4+.6*h);
      vec3 c=sun*wrap*sh*.62+amb*.86+sun*(fw*thin*.85+.10*thin*sh)+sun*vec3(.9,.45,.5)*.10*(1.-sh)*h;
      vec3 d=-V; vec3 fogc=skyClear(normalize(vec3(d.x,max(d.y,.004)+.012,d.z)),0.); float f=1.-exp(-pow(dist/1050.,1.35)); c=mix(c,fogc,f);
      gl_FragColor=vec4(c,1.); }` });
  const o = new THREE.Mesh(g, m); o.name = 'cloudsea'; o.frustumCulled = false; return o;
}

export function mountains(geo) {
  const m = new THREE.ShaderMaterial({ name: 'mountain', uniforms: { ...ENV }, toneMapped: false,
    vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vW=position; vN=normal; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
    fragmentShader: /* glsl */`${COMMON}${SKY} varying vec3 vW; varying vec3 vN;
    void main(){ vec3 n=normalize(vN); float a=fbm3(vW*.021),b=fbm3(vW*.075+4.); n=normalize(n+vec3(a-.5,0.,b-.5)*1.1); float slope=n.y; float snow=smoothstep(.36,.60,slope+(b-.5)*.5+(vW.y-10.)*.0035); vec3 alb=mix(vec3(.17,.15,.18)*(.7+.7*b),vec3(.80,.82,.90),snow);
      float nl=max(0.,dot(n,uSun)); vec3 c=alb*(vec3(3.6,2.05,.98)*nl+vec3(.30,.28,.52)*(.6+.4*n.y));
      vec3 V=vW-cameraPosition; float d=length(V); V/=d; vec3 fogc=skyClear(normalize(vec3(V.x,max(V.y,.0)+.02,V.z)),0.); float f=1.-exp(-d/820.); float lo=smoothstep(40.,-60.,vW.y); f=clamp(f+lo*.55*(1.-f),0.,1.);
      gl_FragColor=vec4(mix(c,fogc,f),1.); }` });
  const o = new THREE.Mesh(geo, m); o.name = 'mountain'; o.frustumCulled = false; return o;
}

export function bakeEnvironment(renderer, dome) {
  const pm = new THREE.PMREMGenerator(renderer), sc = new THREE.Scene(); ENV.uGlow.value = .25; sc.add(dome);
  const low = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 16, 0, Math.PI * 2, Math.PI * .505, Math.PI * .495), new THREE.ShaderMaterial({ side: THREE.BackSide, toneMapped: false, uniforms: { ...ENV }, vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 vD; ${COMMON}${SKY} void main(){ vec3 d=normalize(vD); float az=dot(normalize(d.xz+1e-4),normalize(uSun.xz))*.5+.5; vec3 c=mix(vec3(.23,.21,.36),vec3(.66,.38,.31),pow(az,1.6))*(.75+.6*fbm3(vec3(d.xz/max(-d.y,.08)*2.2,1.))); c=mix(skyClear(vec3(d.x,.01,d.z),0.)*.9,c,smoothstep(0.,.22,-d.y)); gl_FragColor=vec4(c,1.); }` }));
  sc.add(low); const rt = pm.fromScene(sc, 0, .5, 3000); sc.remove(dome); low.geometry.dispose(); ENV.uGlow.value = 1; pm.dispose(); return rt.texture;
}
