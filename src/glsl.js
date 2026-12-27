import L from './light.json';
const v3 = a => `vec3(${a.map(x => x.toFixed(4)).join(',')})`;
export const LIGHT = L, SUNCOL = v3(L.sunColor), BELOW = L.below.map(v3);
export const COMMON = /* glsl */`
float h31(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float n3(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm3(vec3 p){ return n3(p)*.5+n3(p*2.03+7.1)*.27+n3(p*4.1+3.3)*.15+n3(p*8.3)*.08; }
`;
/** Clear dusk sky. light.json is the single source for the dome, the image based light, the fog and the baked light. */
export const SKY = /* glsl */`
uniform vec3 uSun;
vec3 skyClear(vec3 d, float glow){
  vec2 h=normalize(uSun.xz); float az=dot(normalize(d.xz+1e-5),h)*.5+.5, w=pow(az,1.6), y=max(d.y,0.), t=sqrt(y);
  vec3 hor=mix(${v3(L.horOpp)},${v3(L.horSun)},w)+${v3(L.belt)}*exp(-pow((d.y-.16)/.10,2.))*(1.-w);
  vec3 mid=mix(${v3(L.midOpp)},${v3(L.midSun)},w), zen=${v3(L.zenith)};
  float a=min(1.,t*2.1), b=clamp((t-.30)/.70,0.,1.);
  vec3 c=mix(mix(hor,mid,a),zen,b);
  float g=max(0.,dot(d,uSun)); c+=${v3(L.glow)}*(pow(g,6.)*.30+pow(g,40.)*.9+pow(g,400.)*2.6*glow);
  return c;
}
`;
export const CLOUDTEX = /* glsl */`
uniform sampler2D uClouds;
vec4 cloudLayer(vec3 d){ vec2 uv=vec2(atan(d.x,d.z)/6.2831853+.5,(90.-degrees(asin(clamp(d.y,-1.,1.))))/102.);
  vec2 gx=vec2(dFdx(uv.x),dFdy(uv.x)); if(abs(gx.x)>.5) gx.x-=sign(gx.x); if(abs(gx.y)>.5) gx.y-=sign(gx.y);
  vec4 s=textureGrad(uClouds,uv,vec2(gx.x,dFdx(uv.y)),vec2(gx.y,dFdy(uv.y))); return vec4(pow(s.rgb,vec3(2.2))*4.,s.a); }
`;
