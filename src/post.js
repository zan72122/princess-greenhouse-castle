import * as THREE from 'three';
import { SKY, COMMON } from './glsl.js';
import { ENV, CLOUD_Y } from './env.js';

const VS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
/** HDR chain: MSAA scene + depth -> contact occlusion (blue-violet) + aerial haze + shafts -> bloom pyramid -> ACES, OKLCH grade */
export class Post {
  constructor(renderer, q) {
    this.r = renderer; this.q = q; this.cam = new THREE.Camera(); this.sc = new THREE.Scene(); this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.sc.add(this.quad);
    const mk = (fs, u, o = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, toneMapped: false, ...o });
    const v = x => ({ value: x });
    this.ao = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tD; uniform mat4 uPI,uP; uniform vec2 uPx; uniform float uRad;
      float ld(vec2 u){ return textureLod(tD,u,0.).x; }
      vec3 vp(vec2 u){ float d=ld(u); vec4 p=uPI*vec4(vec3(u,d)*2.-1.,1.); return p.xyz/p.w; }
      void main(){ float d0=ld(vUv); if(d0>=1.){ gl_FragColor=vec4(1.); return; } vec3 p=vp(vUv);
        vec3 l=vp(vUv-vec2(uPx.x,0.)),r=vp(vUv+vec2(uPx.x,0.)),b=vp(vUv-vec2(0.,uPx.y)),t=vp(vUv+vec2(0.,uPx.y));
        vec3 dx=abs(l.z-p.z)<abs(r.z-p.z)?p-l:r-p, dy=abs(b.z-p.z)<abs(t.z-p.z)?p-b:t-p; vec3 n=normalize(cross(dx,dy)); 
        float R=uRad*clamp(-p.z*.045,1.,5.), sr=R*uP[1][1]*.5/-p.z; sr=min(sr,.16); if(sr<uPx.y*1.5){ gl_FragColor=vec4(1.,0.,0.,1.); return; }
        float ph=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.2831853, o=0.; float asp=uPx.x/uPx.y;
        for(int i=0;i<12;i++){ float k=(float(i)+.5)/12.; float a=ph+float(i)*2.399963; vec2 u=vUv+vec2(cos(a)*asp,sin(a))*sr*k*k*1.0+0.; vec3 q=vp(u)-p; float L=length(q); float c=dot(q,n)/max(L,1e-4); o+=max(0.,c-.10-.0010*-p.z)*smoothstep(1.,.2,L/R); }
        gl_FragColor=vec4(clamp(1.-o/12.*2.5,0.,1.),0.,0.,1.); }`, { tD: v(null), uPI: v(new THREE.Matrix4()), uP: v(new THREE.Matrix4()), uPx: v(new THREE.Vector2()), uRad: v(.34) });
    this.shaft = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tD; uniform mat4 uPI,uCW,uShM; uniform highp sampler2D tSh; uniform vec3 uCam; ${SKY}
      float unpackD(vec4 c){ return dot(c,vec4(1.,1./256.,1./65536.,1./16777216.)*(255./256.)); }
      void main(){ float d=textureLod(tD,vUv,0.).x; vec4 p=uPI*vec4(vec3(vUv,d)*2.-1.,1.); vec3 w=(uCW*vec4(p.xyz/p.w,1.)).xyz, v=w-uCam; float L=min(length(v),95.); v=normalize(v); float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))), s=0.; const int N=28; float st=L/float(N);
        for(int i=0;i<N;i++){ vec3 q=uCam+v*(float(i)+j)*st; vec4 c=uShM*vec4(q,1.); c.xyz/=c.w; float lit=1.; if(all(greaterThan(c.xyz,vec3(0.)))&&all(lessThan(c.xyz,vec3(1.)))) lit=step(c.z-.0015,unpackD(textureLod(tSh,c.xy,0.))); float den=.30+1.5*exp(-max(0.,q.y+40.)*.05)+(length(q.xz)<6.1&&q.y>0.&&q.y<10.?1.7:0.); s+=lit*den*st; }
        gl_FragColor=vec4(s,0.,0.,1.); }`, { tD: v(null), uPI: v(new THREE.Matrix4()), uCW: v(new THREE.Matrix4()), uShM: v(new THREE.Matrix4()), tSh: v(null), uCam: v(new THREE.Vector3()), uSun: ENV.uSun });
    this.blur = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tA,tS,tD; uniform vec2 uDir; uniform float uN,uF; float lz(vec2 u){ float d=textureLod(tD,u,0.).x; return uN*uF/(uF-d*(uF-uN)); }
      void main(){ float z=lz(vUv),w=0.; vec2 s=vec2(0.); for(int i=-3;i<=3;i++){ vec2 u=vUv+uDir*float(i); float k=exp(-float(i*i)*.16)*exp(-abs(lz(u)-z)/(z*.012+.02)); s+=vec2(textureLod(tA,u,0.).r,textureLod(tS,u,0.).r)*k; w+=k; } gl_FragColor=vec4(s/w,0.,1.); }`, { tA: v(null), tS: v(null), tD: v(null), uDir: v(new THREE.Vector2()), uN: v(.1), uF: v(3000) });
    this.blur2 = mk(this.blur.fragmentShader.replace('textureLod(tS,u,0.).r', 'textureLod(tA,u,0.).g'), { ...THREE.UniformsUtils.clone(this.blur.uniforms) });
    this.comp = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tC,tA,tD; uniform mat4 uPI,uCW; uniform vec3 uCam; uniform float uAO; ${COMMON}${SKY}
      void main(){ vec4 c=texture2D(tC,vUv); float d=textureLod(tD,vUv,0.).x; vec2 as=textureLod(tA,vUv,0.).rg; vec3 col=min(c.rgb,vec3(60.)); vec4 p=uPI*vec4(vec3(vUv,d)*2.-1.,1.); vec3 w=(uCW*vec4(p.xyz/p.w,1.)).xyz, v=w-uCam; float L=length(v); v/=L;
        if(d<1.&&L<420.){ float a=mix(1.,as.x,uAO); float lum=dot(col,vec3(.3,.6,.1)); a=mix(a,1.,smoothstep(.9,3.5,lum)); col*=mix(vec3(.27,.25,.46),vec3(1.),a);                    // contact shade leans blue-violet
          float y0=${(CLOUD_Y + 7).toFixed(1)}, H=5.5; float a0=exp(-clamp((uCam.y-y0)/H,-4.,30.)), a1=exp(-clamp((w.y-y0)/H,-4.,30.)); float dy=w.y-uCam.y; float hf=abs(dy)>.05?H*abs(a0-a1)/abs(dy):a0; float od=L*(.00085+.055*hf);
          vec3 fd=normalize(vec3(v.x,.03+max(v.y,0.),v.z)); vec3 fc=skyClear(fd,0.)*.92; float f=1.-exp(-od); col=mix(col,fc,f); }
        float mu=max(0.,dot(v,uSun)); float ph=.35+1.9*pow(mu,5.); col+=vec3(3.6,2.05,.98)*as.y*.00072*ph;
        gl_FragColor=vec4(col,1.); }`, { tC: v(null), tA: v(null), tD: v(null), uPI: v(new THREE.Matrix4()), uCW: v(new THREE.Matrix4()), uCam: v(new THREE.Vector3()), uAO: v(1), uSun: ENV.uSun });
    this.down = mk(/* glsl */`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float uFirst; vec3 s(vec2 o){ vec3 c=texture2D(t,vUv+o*px).rgb; if(uFirst>.5){ float l=max(c.r,max(c.g,c.b)); c*=max(0.,l-1.15)/max(l,1e-4); c=c/(1.+l*.06);} return c; }
      void main(){ vec3 c=s(vec2(0.))*.125+(s(vec2(-2,2))+s(vec2(2,2))+s(vec2(-2,-2))+s(vec2(2,-2)))*.03125+(s(vec2(0,2))+s(vec2(-2,0))+s(vec2(2,0))+s(vec2(0,-2)))*.0625+(s(vec2(-1,1))+s(vec2(1,1))+s(vec2(-1,-1))+s(vec2(1,-1)))*.125; gl_FragColor=vec4(c,1.); }`, { t: v(null), px: v(new THREE.Vector2()), uFirst: v(0) });
    this.up = mk(/* glsl */`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float k; void main(){ vec3 c=texture2D(t,vUv).rgb*4.; for(int i=0;i<4;i++){ vec2 o=i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1); c+=texture2D(t,vUv+o*px).rgb*2.; vec2 e=vec2(o.x+o.y,o.x-o.y); c+=texture2D(t,vUv+e*px).rgb; } gl_FragColor=vec4(c/16.*k,1.); }`, { t: v(null), px: v(new THREE.Vector2()), k: v(1) }, { blending: THREE.AdditiveBlending, transparent: true });
    this.fin = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tC,tB; uniform float uBloom,uExp,uT; uniform vec2 uRes; ${COMMON}
      vec3 RRT(vec3 v){ vec3 a=v*(v+.0245786)-.000090537, b=v*(.983729*v+.4329510)+.238081; return a/b; }
      vec3 aces(vec3 c){ const mat3 I=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777), O=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); return clamp(O*RRT(I*(c/.6)),0.,1.); }
      vec3 toLab(vec3 c){ vec3 l=pow(max(vec3(0.),mat3(.4122214708,.2119034982,.0883024619,.5363325363,.6806995451,.2817188376,.0514459929,.1073969566,.6299787005)*c),vec3(1./3.)); return mat3(.2104542553,1.9779984951,.0259040371,.7936177850,-2.4285922050,.7827717662,-.0040720468,.4505937099,-.8086757660)*l; }
      vec3 toRgb(vec3 c){ vec3 l=mat3(1.,1.,1.,.3963377774,-.1055613458,-.0894841775,.2158037573,-.0638541728,-1.2914855480)*c; l=l*l*l; return mat3(4.0767416621,-1.2684380046,-.0041960863,-3.3077115913,2.6097574011,-.7034186147,.2309699292,-.3413193965,1.7076147010)*l; }
      void main(){ vec3 c=texture2D(tC,vUv).rgb+texture2D(tB,vUv).rgb*uBloom; vec2 q=vUv-.5; c*=1.-dot(q,q)*.42; c=aces(c*uExp);
        vec3 o=toLab(c); float sh=smoothstep(.55,.05,o.x), hi=smoothstep(.62,.95,o.x); o.yz+=sh*vec2(.004,-.016)+hi*vec2(.003,.012); float C=length(o.yz); o.yz*=1.+.10*smoothstep(.0,.08,C)*(1.-smoothstep(.16,.26,C)); o.x=o.x+.022*sin((o.x-.5)*3.14159*1.6)*1.; o.x=max(o.x,.035+.03*sh*0.);
        c=clamp(toRgb(o),0.,1.); c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); c+=(h31(vec3(gl_FragCoord.xy,uT))-.5)/255.; gl_FragColor=vec4(c,1.); }`, { tC: v(null), tB: v(null), uBloom: v(.55), uExp: v(.62), uT: v(0), uRes: v(new THREE.Vector2()) });
  }
  size(w, h) {
    for (const k of ['rt', 'c', 'a', 'a2', 's']) if (this[k]) { this[k].depthTexture?.dispose(); this[k].dispose(); } (this.mips || []).forEach(m => m.dispose());
    this.w = w; this.h = h; const H = THREE.HalfFloatType, o = { type: H, depthBuffer: false };
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: H, samples: this.q.msaa, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) });
    this.c = new THREE.WebGLRenderTarget(w, h, o); const hw = Math.ceil(w / this.q.aoDiv), hh = Math.ceil(h / this.q.aoDiv);
    this.a = new THREE.WebGLRenderTarget(hw, hh, o); this.a2 = new THREE.WebGLRenderTarget(hw, hh, o); this.s = new THREE.WebGLRenderTarget(hw, hh, o);
    this.mips = []; let mw = w, mh = h; for (let i = 0; i < 7 && Math.min(mw, mh) > 12; i++) { mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1); this.mips.push(new THREE.WebGLRenderTarget(mw, mh, o)); }
  }
  pass(m, t, clear = true) { this.quad.material = m; this.r.setRenderTarget(t); const a = this.r.autoClear; this.r.autoClear = clear; this.r.render(this.sc, this.cam); this.r.autoClear = a; }
  render(scene, cam, sun, time, out = null) {
    const r = this.r, u = (m, o) => { for (const k in o) { const x = m.uniforms[k]; if (x.value && x.value.copy && o[k].copy) x.value.copy(o[k]); else x.value = o[k]; } };
    r.setRenderTarget(this.rt); r.clear(); r.render(scene, cam); const D = this.rt.depthTexture, PI = cam.projectionMatrixInverse, CW = cam.matrixWorld, px = new THREE.Vector2(1 / this.w, 1 / this.h), hp = new THREE.Vector2(1 / this.a.width, 1 / this.a.height);
    u(this.ao, { tD: D, uPI: PI, uP: cam.projectionMatrix, uPx: hp }); this.pass(this.ao, this.a);
    if (sun?.shadow?.map) { u(this.shaft, { tD: D, uPI: PI, uCW: CW, uShM: sun.shadow.matrix, tSh: sun.shadow.map.texture, uCam: cam.position }); this.pass(this.shaft, this.s); }
    u(this.blur, { tA: this.a.texture, tS: this.s.texture, tD: D, uDir: new THREE.Vector2(hp.x, 0), uN: cam.near, uF: cam.far }); this.pass(this.blur, this.a2);
    u(this.blur2, { tA: this.a2.texture, tD: D, uDir: new THREE.Vector2(0, hp.y), uN: cam.near, uF: cam.far }); this.pass(this.blur2, this.a);
    u(this.comp, { tC: this.rt.texture, tA: this.a.texture, tD: D, uPI: PI, uCW: CW, uCam: cam.position }); this.pass(this.comp, this.c);
    let src = this.c; this.mips.forEach((m, i) => { u(this.down, { t: src.texture, px: new THREE.Vector2(1 / src.width, 1 / src.height), uFirst: i ? 0 : 1 }); this.pass(this.down, m); src = m; });
    for (let i = this.mips.length - 1; i > 0; i--) { const m = this.mips[i]; u(this.up, { t: m.texture, px: new THREE.Vector2(1 / m.width, 1 / m.height), k: .82 }); this.pass(this.up, this.mips[i - 1], false); }
    u(this.fin, { tC: this.c.texture, tB: this.mips[0].texture, uT: time % 10 }); this.pass(this.fin, out); r.setRenderTarget(null);
  }
}
