import * as THREE from 'three';
import { SKY, COMMON, SUNCOL } from './glsl.js';
import { ENV, CLOUD_Y, CLOUD_FN, cloudNoise } from './env.js';
import { U } from './materials.js';
const BAYER = 'float bay(vec2 p){ vec2 q=mod(floor(p),4.); vec2 a=mod(q,2.), b=floor(q*.5); float f1=a.x+a.y*2.-4.*a.x*a.y*.5*0.; float m1=mod(a.x*2.+a.y*3.,4.), m2=mod(b.x*2.+b.y*3.,4.); return (m1*4.+m2+.5)/16.; }';

const VS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
/** HDR chain: MSAA scene + depth -> contact occlusion (blue-violet) + aerial haze + shafts -> bloom pyramid -> ACES, OKLCH grade */
export class Post {
  constructor(renderer, q) {
    this.r = renderer; this.q = q; this.cam = new THREE.Camera(); this.sc = new THREE.Scene(); this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.sc.add(this.quad);
    const mk = (fs, u, o = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, toneMapped: false, ...o });
    const v = x => ({ value: x }); this.oA = v(new THREE.Vector2()); this.oV = v(new THREE.Vector2());                         // a coarse pixel's centre falls on a corner of four depth texels when the divisor is even: step half a texel aside, or rounding paints stripes
    this.ao = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tD; uniform mat4 uPI,uP; uniform vec2 uPx; uniform float uRad; ${BAYER}
      uniform vec2 uO; float ld(vec2 u){ return textureLod(tD,u+uO,0.).x; }
      vec3 vp(vec2 u){ float d=ld(u); vec4 p=uPI*vec4(vec3(u+uO,d)*2.-1.,1.); return p.xyz/p.w; }
      void main(){ float d0=ld(vUv); if(d0>=1.){ gl_FragColor=vec4(1.); return; } vec3 p=vp(vUv);
        vec3 l=vp(vUv-vec2(uPx.x,0.)),r=vp(vUv+vec2(uPx.x,0.)),b=vp(vUv-vec2(0.,uPx.y)),t=vp(vUv+vec2(0.,uPx.y));
        vec3 dx=abs(l.z-p.z)<abs(r.z-p.z)?p-l:r-p, dy=abs(b.z-p.z)<abs(t.z-p.z)?p-b:t-p; vec3 n=normalize(cross(dx,dy)); 
        float R=uRad*clamp(-p.z*.045,1.,5.), sr=R*uP[1][1]*.5/-p.z; sr=min(sr,.16); if(sr<uPx.y*1.5){ gl_FragColor=vec4(1.,0.,0.,1.); return; }
        float ph=bay(gl_FragCoord.xy)*6.2831853, o=0.; float asp=uPx.x/uPx.y;
        for(int i=0;i<12;i++){ float k=(float(i)+.5)/12.; float a=ph+float(i)*2.399963; vec2 u=vUv+vec2(cos(a)*asp,sin(a))*sr*k*k*1.0+0.; vec3 q=vp(u)-p; float L=length(q); float c=dot(q,n)/max(L,1e-4); o+=max(0.,c-.10-.0010*-p.z)*smoothstep(1.,.2,L/R); }
        gl_FragColor=vec4(clamp(1.-o/12.*2.5,0.,1.),0.,0.,1.); }`, { uO: this.oA, tD: v(null), uPI: v(new THREE.Matrix4()), uP: v(new THREE.Matrix4()), uPx: v(new THREE.Vector2()), uRad: v(.34) });
    this.shaft = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tD; uniform mat4 uPI,uCW,uShM; uniform highp sampler2D tSh; uniform vec3 uCam; ${SKY}${BAYER}
      float unpackD(vec4 c){ return dot(c,vec4(1.,1./256.,1./65536.,1./16777216.)*(255./256.)); }
      uniform vec2 uO; void main(){ vec2 U=vUv+uO; float d=textureLod(tD,U,0.).x; vec4 p=uPI*vec4(vec3(U,d)*2.-1.,1.); vec3 w=(uCW*vec4(p.xyz/p.w,1.)).xyz, v=w-uCam; float L=min(length(v),95.); v=normalize(v); float j=bay(gl_FragCoord.xy), s=0.; const int N=32; float st=1./float(N);
        for(int i=0;i<N;i++){ float x0=float(i)*st, x1=x0+st, xj=x0+j*st; vec3 q=uCam+v*(xj*xj*L); float sl=(x1*x1-x0*x0)*L; vec4 c=uShM*vec4(q,1.); c.xyz/=c.w; float lit=1.; if(all(greaterThan(c.xyz,vec3(0.)))&&all(lessThan(c.xyz,vec3(1.)))) lit=step(c.z-.0015,unpackD(textureLod(tSh,c.xy,0.))); { vec3 g=q-vec3(0.,3.5,1.); float al=clamp(dot(g,-uSun),0.,26.); float dc=length(g+uSun*al); lit=mix(.62,lit,smoothstep(6.4,7.6,dc)); }            /* hairline bars are thinner than the sun's penumbra: their shade is an even veil */ float den=.22+1.1*exp(-max(0.,q.y+40.)*.06)+(length(q.xz)<6.1&&q.y>0.&&q.y<10.?.8:0.); s+=lit*den*sl; }
        gl_FragColor=vec4(s,0.,0.,1.); }`, { uO: this.oA, tD: v(null), uPI: v(new THREE.Matrix4()), uCW: v(new THREE.Matrix4()), uShM: v(new THREE.Matrix4()), tSh: v(null), uCam: v(new THREE.Vector3()), uSun: ENV.uSun });
    this.blur = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tA,tS,tD; uniform vec2 uDir; uniform float uN,uF; uniform vec2 uO; float lz(vec2 u){ float d=textureLod(tD,u+uO,0.).x; return uN*uF/(uF-d*(uF-uN)); }
      void main(){ float z=lz(vUv),w=0.; vec2 s=vec2(0.); for(int i=-2;i<2;i++){ vec2 u=vUv+uDir*float(i); float k=exp(-max(0.,abs(lz(u)-z)-z*.012)/(z*.02+.03))+1e-4; s+=vec2(textureLod(tA,u,0.).r,textureLod(tS,u,0.).r)*k; w+=k; } gl_FragColor=vec4(s/w,0.,1.); }`, { uO: this.oA, tA: v(null), tS: v(null), tD: v(null), uDir: v(new THREE.Vector2()), uN: v(.1), uF: v(3000) });
    this.blur2 = mk(this.blur.fragmentShader.replace('textureLod(tS,u,0.).r', 'textureLod(tA,u,0.).g'), { ...THREE.UniformsUtils.clone(this.blur.uniforms), uO: this.oA });
    const lo = q.level < 2, NS = lo ? 46 : 72, SK = lo ? 1.55 : 1; this.vd = lo ? 3 : 2;                                  // every device gets the same cloud; light ones march coarser at a third of the resolution
    this.vol = mk(/* glsl */`precision highp sampler3D; varying vec2 vUv; uniform sampler2D tD; uniform sampler3D tN; uniform mat4 uPI,uCW; uniform vec3 uCam,uStarCol; uniform float uStar; ${COMMON}${SKY}${CLOUD_FN}
      const float CY=${CLOUD_Y.toFixed(1)};
      float topY(vec2 x){ return CY+cloudH(x)-dot(x,x)*.0000042; }
      float depthIn(vec3 p,float top,float far){ vec3 q=p*vec3(.030,.040,.030)+vec3(uTime*.0016,0.,uTime*.0007); float a=texture(tN,q).r; float b=texture(tN,q*3.3+.37).g; return top-p.y+(a-.40)*9.5*(1.-far*.5)+(b-.36)*3.4*(1.-far); }
      uniform vec2 uO; void main(){ vec2 U=vUv+uO; float dz=textureLod(tD,U,0.).x; vec4 vp=uPI*vec4(vec3(U,dz)*2.-1.,1.); vec3 w=(uCW*vec4(vp.xyz/vp.w,1.)).xyz, v=w-uCam; float L=length(v); v/=L; L=min(L,900.); gl_FragColor=vec4(0.);
        float ceilY=CY+30.+clamp(L*.09,0.,44.); float t=0.; if(uCam.y>ceilY){ if(v.y>-.002) return; t=(ceilY-uCam.y)/v.y; } if(t>L) return;
        vec2 g3=mod(floor(gl_FragCoord.xy),3.); float j=(mod(g3.x*4.+g3.y*7.,9.)+.5)/9.;
        bool on=false; float T=1.; vec3 C=vec3(0.); float mu=dot(v,uSun); float ph=.62+.95*pow(max(0.,mu),3.)+1.5*pow(max(0.,mu),18.); vec2 sd=normalize(uSun.xz); float sl=uSun.y/length(uSun.xz); vec3 sun=${SUNCOL}; float az=dot(normalize(v.xz+1e-4),sd)*.5+.5;
        float st=(1.2+t*.008)*${SK.toFixed(2)}; t+=st*j;
        for(int i=0;i<${NS};i++){ if(t>L||T<.02) break; vec3 p=uCam+v*t; float top=topY(p.xz); float gap=p.y-top; if(gap>6.5){ on=false; t+=max(st,(gap-6.)*.55/max(.25,abs(v.y)+.18)); continue; }
          if(!on){ on=true; st=(.95+t*.0085)*${SK.toFixed(2)}; t+=st*j; p=uCam+v*t; top=topY(p.xz); } float far=smoothstep(260.,900.,t); float d=depthIn(p,top,far); st=${SK.toFixed(2)}*(.95+t*.0085+max(0.,t-300.)*.012)*(d<-1.5?1.35:1.);
          if(d>0.){ float dn=min(1.,d*.30)*(1.-smoothstep(700.,890.,t)); float s1=max(0.,depthIn(p+uSun*2.6,topY(p.xz+uSun.xz*2.6),far)), s2=max(0.,depthIn(p+uSun*8.,topY(p.xz+uSun.xz*8.),far)); float occ=min(s1,6.)*.24+min(s2,9.)*.17; float hz=1.,s=17.; for(int k=0;k<4;k++){ hz=min(hz,1.-smoothstep(-2.5,6.5+s*.12,topY(p.xz+sd*s)-(p.y+s*sl))); s*=1.9; }
            float sunT=(.74*exp(-occ)+.26*exp(-occ*.24))*mix(.10,1.,hz); float up=exp(-d*.17), hgt=clamp((p.y-CY)/24.,0.,1.2);
            vec3 amb=mix(vec3(.070,.066,.185),vec3(.285,.225,.43),up)*(.55+.55*hgt)+vec3(.24,.085,.075)*az*az*up*(.35+.65*hgt);
            vec3 e=sun*sunT*ph*.46+amb; { float rr=length(p.xz); e+=uStarCol*(uStar*up*(.4+.6*sunT)*.34*smoothstep(28.,72.,rr)/(1.+rr*rr*.00013)); }                 /* the dome's own light skims the billows beyond the terrace's shadow */ float a=1.-exp(-dn*st*.42); C+=T*a*e; T*=1.-a; }
          t+=st; }
        float al=1.-T; if(al<.003) return; al=min(1.,al*1.02); float dist=min(t,L); vec3 fogc=skyClear(normalize(vec3(v.x,max(v.y,.004)+.012,v.z)),0.); float f=1.-exp(-pow(dist/1250.,1.5)); C=mix(C,fogc*(1.-T),f); gl_FragColor=vec4(C,al); }`, { uStar: U.uStar, uStarCol: U.uStarCol, uO: this.oV, tD: v(null), tN: v(cloudNoise()), uPI: v(new THREE.Matrix4()), uCW: v(new THREE.Matrix4()), uCam: v(new THREE.Vector3()), uSun: ENV.uSun, uHeight: ENV.uHeight, uTime: ENV.uTime });
    // the march is dithered over a 3x3 tile: an even average of nine neighbours at the same depth cancels the tile exactly
    this.even = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tV,tD; uniform vec2 uHp,uO; uniform float uN,uF; float lz(vec2 u){ float d=textureLod(tD,u+uO,0.).x; return uN*uF/(uF-d*(uF-uN)); }
      void main(){ float z=lz(vUv),w=0.; vec4 s=vec4(0.); for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 u=vUv+vec2(x,y)*uHp; float q=lz(u), k=smoothstep(.10,.03,abs(q-z)/z)+(q>700.&&z>700.?1.:0.); k=min(k,1.)+(x==0&&y==0?1e-3:0.); s+=textureLod(tV,u,0.)*k; w+=k; } gl_FragColor=s/w; }`, { uO: this.oV, tV: v(null), tD: v(null), uHp: v(new THREE.Vector2()), uN: v(.1), uF: v(3000) });
    this.comp = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tC,tA,tD; uniform mat4 uPI,uCW; uniform vec3 uCam; uniform float uAO,uVol,uN,uF,uStar; uniform vec3 uNight,uStarCol; uniform sampler2D tV; uniform vec2 uHp,uO; ${COMMON}${SKY}
      float lz(float d){ return uN*uF/(uF-d*(uF-uN)); }
      void main(){ vec4 c=texture2D(tC,vUv); float d=textureLod(tD,vUv,0.).x; vec2 as=textureLod(tA,vUv,0.).rg; vec3 col=min(c.rgb,vec3(26.)); vec4 p=uPI*vec4(vec3(vUv,d)*2.-1.,1.); vec3 w=(uCW*vec4(p.xyz/p.w,1.)).xyz, v=w-uCam; float L=length(v); v/=L;
        if(d<1.&&L<420.){ float a=mix(1.,as.x,uAO); float lum=dot(col,vec3(.3,.6,.1)); a=mix(a,1.,smoothstep(.9,3.5,lum)); col*=mix(vec3(.27,.25,.46),vec3(1.),a);                    // contact shade leans blue-violet
          float y0=${(CLOUD_Y + 7).toFixed(1)}, H=5.5; float a0=exp(-clamp((uCam.y-y0)/H,-4.,30.)), a1=exp(-clamp((w.y-y0)/H,-4.,30.)); float dy=w.y-uCam.y; float hf=abs(dy)>.05?H*abs(a0-a1)/abs(dy):a0; float od=L*(.00042+.030*hf);
          vec3 fd=normalize(vec3(v.x,.03+max(v.y,0.),v.z)); vec3 fc=skyClear(fd,0.)*.92; float f=1.-exp(-od); col=mix(col,fc,f); }
        float mu=max(0.,dot(v,uSun)); float ph=.35+1.9*pow(mu,5.); col+=${SUNCOL}*as.y*.00020*ph;
        float znr=1.;
        if(uVol>.5){ float z=lz(d), cov=clamp(c.a,0.,1.); vec3 bg=col;                              // alpha = share of the pixel that stands in front of the clouds (a bright reflection on a pane counts)
          if(cov>.02&&cov<.985){ float m=cov; vec2 px=1./vec2(textureSize(tC,0)); for(int i=0;i<8;i++){ float t=float(i)*.7854; vec4 q=textureLod(tC,vUv+vec2(cos(t),sin(t))*px*(i%2==0?1.5:2.5),0.); if(q.a<m){ m=q.a; bg=min(q.rgb,vec3(26.)); } } }
          vec2 b=(floor(vUv/uHp)+.5)*uHp; vec4 V[9]; float Z[9], G[9], zf=0., zn=z;
          for(int i=0;i<9;i++){ vec2 u=b+vec2(float(i%3)-1.,float(i/3)-1.)*uHp; vec2 dq=(vUv-u)/uHp; V[i]=textureLod(tV,u,0.); Z[i]=lz(textureLod(tD,u+uO,0.).x); G[i]=dot(dq,dq)*1.15; zf=max(zf,Z[i]); zn=min(zn,Z[i]); }
          if(cov<.02) zf=zn=z; else if(cov>.985) zn=z;                                                                                                                  // nothing near here: the cloud belongs to this very depth
          znr=zn/max(z,1e-3);
          vec4 sn=vec4(0.), sf=vec4(0.); float yn=uCam.y+v.y*L*zn/max(z,1e-3), wn=zn<400.?mix(1e-6,4e-3,smoothstep(-32.,-20.,yn)):cov>.02?1e6:1e-6, wf=1e-6;                                                                  // a near thing whose neighbours all lie far off has no cloud in front of it
          for(int i=0;i<9;i++){ float k=exp(-min(12.,abs(Z[i]-zn)/(zn*.03+.05))-G[i])+1e-6; sn+=V[i]*k; wn+=k; k=exp(-min(12.,abs(Z[i]-zf)/(zf*.03+.05))-G[i])+1e-6; sf+=V[i]*k; wf+=k; }
          sn/=wn; sf/=wf;
          vec3 br=min((1.-cov)*bg,col), nr=col-br; col=br*(1.-sf.a)+nr*(1.-sn.a)+(1.-cov)*sf.rgb+cov*sn.rgb; }
        col*=uNight;
        if(uStar>.003){ vec3 o=uCam-vec3(0.,3.0,0.); float far=smoothstep(10.,46.,length(o)), cv=clamp(c.a,0.,1.); vec2 LN=cv>.985?vec2(d<1.?L:4000.):vec2(4000.,uVol>.5?L*znr:(d<1.?L:4000.));       // an edge pixel holds a bar and the sky behind it: each gets the haze of its own distance
          vec3 rs=vec3(1./6.2,1./9.2,1./6.2), oo=o*rs, vv=v*rs, hc=vec3(0.); float A=length(vv); vv/=A; float B=-dot(oo,vv), s2=1.-(dot(oo,oo)-B*B), tm=-dot(o,v), a5=sqrt(dot(o,o)-tm*tm+30.);                     // the lit greenhouse seen through its own moist air, and the halo it lends the evening around it
          if(cv>.985&&far>.02){ float ex=max(1.,tm+10.), zq=lz(d), m=min(LN.y,ex)*.4; vec2 px=1./vec2(textureSize(tD,0)); for(int i=0;i<4;i++){ vec2 e=vec2(i<2?float(i)*2.-1.:0.,i>1?float(i)*2.-5.:0.); m+=.15*min(ex,L*lz(textureLod(tD,vUv+e*px,0.).x)/zq); } LN.y=m; }                 // depth has one sample a pixel: soften it where a bar crosses the lit floor
          for(int k=0;k<2;k++){ float len=LN[k], wt=k==0?1.-cv:cv, hz=0., hm=0.; if(cv>.985){ if(k==0) continue; wt=1.; }
            if(s2>0.){ float s1=sqrt(s2), t0=max(-B,-s1), t1=min(len*A-B,s1); if(v.y<-1e-4) t1=min(t1,(.05-uCam.y)/v.y*A-B); else if(uCam.y<0.) t0=max(t0,(.05-uCam.y)/max(v.y,1e-4)*A-B);                  // density (1-r2)^2 dies away at the glass, so no edge shows
              if(t1>t0){ vec2 q=vec2(t0,t1), q3=q*q*q, f=s2*s2*q-.6667*s2*q3+.2*q3*q*q; hz=(f.y-f.x)/A; hm=clamp((uCam.y+v.y*(B+clamp(0.,t0,t1))/A)/8.,0.,1.); } }
            float hl=max(0.,(atan((len-tm)/a5)+atan(tm/a5))/a5-.045);
            hc+=wt*(mix(.10,1.,far)*hz*.110*mix(vec3(1.12,.62,.27),uStarCol*1.05,smoothstep(.05,.75,hm))+far*hl*.17*mix(vec3(1.,.66,.40),uStarCol,.55)); }
          col+=uStar*hc; }
        gl_FragColor=vec4(col,1.); }`, { uStar: U.uStar, uNight: U.uNight, uStarCol: U.uStarCol, uO: this.oV, tV: v(null), uHp: v(new THREE.Vector2()), uVol: v(0), uN: v(.1), uF: v(3000), tC: v(null), tA: v(null), tD: v(null), uPI: v(new THREE.Matrix4()), uCW: v(new THREE.Matrix4()), uCam: v(new THREE.Vector3()), uAO: v(1), uSun: ENV.uSun });
    this.down = mk(/* glsl */`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float uFirst; vec3 s(vec2 o){ vec3 c=texture2D(t,vUv+o*px).rgb; if(uFirst>.5){ float l=max(c.r,max(c.g,c.b)); c*=max(0.,l-1.15)/max(l,1e-4); c=c/(1.+l*.16);} return c; }
      void main(){ vec3 c=s(vec2(0.))*.125+(s(vec2(-2,2))+s(vec2(2,2))+s(vec2(-2,-2))+s(vec2(2,-2)))*.03125+(s(vec2(0,2))+s(vec2(-2,0))+s(vec2(2,0))+s(vec2(0,-2)))*.0625+(s(vec2(-1,1))+s(vec2(1,1))+s(vec2(-1,-1))+s(vec2(1,-1)))*.125; gl_FragColor=vec4(c,1.); }`, { t: v(null), px: v(new THREE.Vector2()), uFirst: v(0) });
    this.up = mk(/* glsl */`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float k; void main(){ vec3 c=texture2D(t,vUv).rgb*4.; for(int i=0;i<4;i++){ vec2 o=i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1); c+=texture2D(t,vUv+o*px).rgb*2.; vec2 e=vec2(o.x+o.y,o.x-o.y); c+=texture2D(t,vUv+e*px).rgb; } gl_FragColor=vec4(c/16.*k,1.); }`, { t: v(null), px: v(new THREE.Vector2()), k: v(1) }, { blending: THREE.AdditiveBlending, transparent: true });
    this.fin = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tC,tB; uniform float uBloom,uExp,uT; uniform vec2 uRes; ${COMMON}
      vec3 RRT(vec3 v){ vec3 a=v*(v+.0245786)-.000090537, b=v*(.983729*v+.4329510)+.238081; return a/b; }
      vec3 aces(vec3 c){ const mat3 I=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777), O=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); return clamp(O*RRT(I*(c/.6)),0.,1.); }
      vec3 toLab(vec3 c){ vec3 l=pow(max(vec3(0.),mat3(.4122214708,.2119034982,.0883024619,.5363325363,.6806995451,.2817188376,.0514459929,.1073969566,.6299787005)*c),vec3(1./3.)); return mat3(.2104542553,1.9779984951,.0259040371,.7936177850,-2.4285922050,.7827717662,-.0040720468,.4505937099,-.8086757660)*l; }
      vec3 toRgb(vec3 c){ vec3 l=mat3(1.,1.,1.,.3963377774,-.1055613458,-.0894841775,.2158037573,-.0638541728,-1.2914855480)*c; l=l*l*l; return mat3(4.0767416621,-1.2684380046,-.0041960863,-3.3077115913,2.6097574011,-.7034186147,.2309699292,-.3413193965,1.7076147010)*l; }
      void main(){ vec3 c=texture2D(tC,vUv).rgb+texture2D(tB,vUv).rgb*uBloom; vec2 q=vUv-.5; c*=1.-dot(q,q)*.42; c=aces(c*uExp);
        vec3 o=toLab(c); float sh=smoothstep(.55,.05,o.x), hi=smoothstep(.62,.95,o.x); o.yz+=sh*vec2(.004,-.016)+hi*vec2(.003,.012); float C=length(o.yz); o.yz*=1.+.10*smoothstep(.0,.08,C)*(1.-smoothstep(.16,.26,C)); o.x=o.x+.022*sin((o.x-.5)*3.14159*1.6)*1.; o.x=max(o.x,.035+.03*sh*0.);
        c=clamp(toRgb(o),0.,1.); c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); c+=(h31(vec3(gl_FragCoord.xy,uT))-.5)/255.; gl_FragColor=vec4(c,1.); }`, { tC: v(null), tB: v(null), uBloom: v(.20), uExp: v(.46), uT: v(0), uRes: v(new THREE.Vector2()) });
  }
  size(w, h) {
    for (const k of ['rt', 'c', 'a', 'a2', 's', 'v', 'v2']) if (this[k]) { this[k].depthTexture?.dispose(); this[k].dispose(); } (this.mips || []).forEach(m => m.dispose());
    this.w = w; this.h = h; const H = THREE.HalfFloatType, o = { type: H, depthBuffer: false };
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: H, samples: this.q.msaa, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) });
    this.c = new THREE.WebGLRenderTarget(w, h, o); const hw = Math.ceil(w / this.q.aoDiv), hh = Math.ceil(h / this.q.aoDiv);
    this.a = new THREE.WebGLRenderTarget(hw, hh, o); this.a2 = new THREE.WebGLRenderTarget(hw, hh, o); this.s = new THREE.WebGLRenderTarget(hw, hh, o); this.v = new THREE.WebGLRenderTarget(Math.ceil(w / this.vd), Math.ceil(h / this.vd), o); this.v2 = new THREE.WebGLRenderTarget(this.v.width, this.v.height, o);
    this.oA.value.set(this.q.aoDiv % 2 ? 0 : .5 / w, this.q.aoDiv % 2 ? 0 : .5 / h); this.oV.value.set(this.vd % 2 ? 0 : .5 / w, this.vd % 2 ? 0 : .5 / h);
    this.mips = []; let mw = w, mh = h; for (let i = 0; i < 7 && Math.min(mw, mh) > 12; i++) { mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1); this.mips.push(new THREE.WebGLRenderTarget(mw, mh, o)); }
  }
  pass(m, t, clear = true) { this.quad.material = m; this.r.setRenderTarget(t); const a = this.r.autoClear; this.r.autoClear = clear; this.r.render(this.sc, this.cam); this.r.autoClear = a; }
  render(scene, cam, sun, time, out = null) {
    const r = this.r, u = (m, o) => { for (const k in o) { const x = m.uniforms[k]; if (x.value?.copy && !x.value.isTexture) x.value.copy(o[k]); else x.value = o[k]; } };
    r.setRenderTarget(this.rt); r.clear(); r.render(scene, cam); const D = this.rt.depthTexture, PI = cam.projectionMatrixInverse, CW = cam.matrixWorld, px = new THREE.Vector2(1 / this.w, 1 / this.h), hp = new THREE.Vector2(1 / this.a.width, 1 / this.a.height);
    u(this.ao, { tD: D, uPI: PI, uP: cam.projectionMatrix, uPx: hp }); this.pass(this.ao, this.a);
    if (sun?.shadow?.map) { u(this.shaft, { tD: D, uPI: PI, uCW: CW, uShM: sun.shadow.matrix, tSh: sun.shadow.map.texture, uCam: cam.position }); this.pass(this.shaft, this.s); }
    u(this.blur, { tA: this.a.texture, tS: this.s.texture, tD: D, uDir: new THREE.Vector2(hp.x, 0), uN: cam.near, uF: cam.far }); this.pass(this.blur, this.a2);
    u(this.blur2, { tA: this.a2.texture, tD: D, uDir: new THREE.Vector2(0, hp.y), uN: cam.near, uF: cam.far }); this.pass(this.blur2, this.a);
    if (this.vol) { u(this.vol, { tD: D, uPI: PI, uCW: CW, uCam: cam.position }); this.pass(this.vol, this.v); u(this.even, { tV: this.v.texture, tD: D, uHp: new THREE.Vector2(1 / this.v.width, 1 / this.v.height), uN: cam.near, uF: cam.far }); this.pass(this.even, this.v2); }
    u(this.comp, { tV: this.vol ? this.v2.texture : null, uVol: this.vol ? 1 : 0, uHp: new THREE.Vector2(1 / this.v.width, 1 / this.v.height), uN: cam.near, uF: cam.far, tC: this.rt.texture, tA: this.a.texture, tD: D, uPI: PI, uCW: CW, uCam: cam.position }); this.pass(this.comp, this.c);
    let src = this.c; this.mips.forEach((m, i) => { u(this.down, { t: src.texture, px: new THREE.Vector2(1 / src.width, 1 / src.height), uFirst: i ? 0 : 1 }); this.pass(this.down, m); src = m; });
    for (let i = this.mips.length - 1; i > 0; i--) { const m = this.mips[i]; u(this.up, { t: m.texture, px: new THREE.Vector2(1 / m.width, 1 / m.height), k: .82 }); this.pass(this.up, this.mips[i - 1], false); }
    u(this.fin, { tC: this.c.texture, tB: this.mips[0].texture, uT: time % 10 }); this.pass(this.fin, out); r.setRenderTarget(null);
  }
}
