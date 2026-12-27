"""Dusk sky: ray-marched cumulus + cirrus, stored as a tone-compressed equirect strip (elevation -12..90 deg)."""
import numpy as np, numba as nb, math, sys, os, time
from PIL import Image
OUT=sys.argv[1]; WID=int(sys.argv[2]) if len(sys.argv)>2 else 2048
import json; LT=json.load(open(os.path.join(os.path.dirname(__file__),'../src/light.json'))); SUN=np.array(LT['sun']); SUN/=np.linalg.norm(SUN); E0,E1=-12.0,90.0; HEI=int(WID*(E1-E0)/360)
@nb.njit(inline='always')
def h3(i,j,k):
    n=(i*374761393+j*668265263+k*1440662683)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/16777215.0
@nb.njit(fastmath=True)
def vn(x,y,z):
    i=math.floor(x);j=math.floor(y);k=math.floor(z);u=x-i;v=y-j;w=z-k;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);i=int(i);j=int(j);k=int(k)
    a=h3(i,j,k)*(1-u)+h3(i+1,j,k)*u;b=h3(i,j+1,k)*(1-u)+h3(i+1,j+1,k)*u;c=h3(i,j,k+1)*(1-u)+h3(i+1,j,k+1)*u;d=h3(i,j+1,k+1)*(1-u)+h3(i+1,j+1,k+1)*u
    return (a*(1-v)+b*v)*(1-w)+(c*(1-v)+d*v)*w
@nb.njit(fastmath=True)
def fb(x,y,z,o):
    a=.5;s=0.;t=0.
    for _ in range(o): s+=a*vn(x,y,z);t+=a;a*=.5;x=x*2.03+11.3;y=y*2.03+5.7;z=z*2.03+3.1
    return s/t
@nb.njit(fastmath=True)
def fd(x,y,z,o):
    """billow detail: the first two octaves shape the heads, finer ones are turned so no lattice shows and folded so the rim curls"""
    a=.5;s=0.;t=0.
    for i in range(o):
        n=vn(x,y,z)
        if i>1: n=.5+.62*(.62-abs(2*n-1))
        s+=a*n;t+=a;a*=.56 if i>0 else .5
        if i<1: x=x*2.03+11.3;y=y*2.03+5.7;z=z*2.03+3.1
        else: x,y,z=(.36*x+.48*y-.80*z)*2.03+11.3,(-.80*x+.60*y)*2.03+5.7,(.48*x+.64*y+.60*z)*2.03+3.1
    return s/t
B0,B1=900.,3300.
@nb.njit(fastmath=True)
def dens(x,y,z,o):
    h=(y-B0)/(B1-B0)
    if h<0 or h>1: return 0.
    cov=fb(x/5200.+3.1,.5,z/5200.+9.2,3); ang=math.atan2(x,z); da=ang+2.62; da=da-2*math.pi*math.floor((da+math.pi)/(2*math.pi)); dd=math.hypot(x,z); cov=(cov-.485)*3.6+.42*math.exp(-(da/.75)**2)*math.exp(-((dd-13000.)/7000.)**2)-.10-1.5*math.exp(-(dd/6200.)**2)                      # islands of cumulus with open sky between
    top=min(1.,max(0.,cov)*1.5); 
    if cov<=0 or h>top: return 0.
    b=fd(x/950.,y/800.,z/950.,o); prof=min(1.,h*9.)*(1-(h/top)**2.2); d=cov*1.25*prof+(b-.60)*1.55*(1-.25*prof)-.10
    return max(0.,d)*.016
@nb.njit(parallel=True,fastmath=True)
def render(W,H,S,K,seed):
    out=np.zeros((H,W,3),np.float32); cl=np.zeros((H,W,4),np.float32); hl=math.hypot(S[0],S[2]); hx,hz=S[0]/hl,S[2]/hl
    for r in nb.prange(H):
        el=math.radians(90.0-(r+.5)/H*102.0); ce=math.cos(el); dy=math.sin(el)
        for c in range(W):
            ph=(c+.5)/W*2*math.pi-math.pi; dx=math.sin(ph)*ce; dz=math.cos(ph)*ce; mu=dx*S[0]+dy*S[1]+dz*S[2]; az=(math.sin(ph)*hx+math.cos(ph)*hz)*.5+.5
            w=az**1.6; t=max(dy,0.)**.5
            # clear sky: gold->rose->violet toward the sun, belt of Venus opposite
            hr=w*K[1,0]+(1-w)*K[0,0]; hg=w*K[1,1]+(1-w)*K[0,1]; hb=w*K[1,2]+(1-w)*K[0,2]
            q=math.exp(-((dy-.16)/.10)**2)*(1-w); hr+=q*K[2,0]; hg+=q*K[2,1]; hb+=q*K[2,2]
            mr=w*K[4,0]+(1-w)*K[3,0]; mg=w*K[4,1]+(1-w)*K[3,1]; mb=w*K[4,2]+(1-w)*K[3,2]; zr,zg,zb=K[5,0],K[5,1],K[5,2]
            a=min(1.,t*2.1); b=max(0.,min(1.,(t-.30)/.70)); cr=(hr*(1-a)+mr*a)*(1-b)+zr*b; cg=(hg*(1-a)+mg*a)*(1-b)+zg*b; cb=(hb*(1-a)+mb*a)*(1-b)+zb*b
            cL0=cL1=cL2=0.;cT=1.
            g=max(0.,mu); gl=g**6*.35+g**40*.9+g**400*2.2; cr+=gl*K[6,0]; cg+=gl*K[6,1]; cb+=gl*K[6,2]
            if dy>.02:                                                            # cirrus combed by high wind, lit from beneath
                k=7000./(dy+.06); x=dx*k; z=dz*k; wx=fb(x/9000.,1.,z/9000.,3)*5200.; u=(x*.80+z*.60+wx)/6200.; v=(-x*.60+z*.80)/1500.; f=fb(u,v*.55,2.2,6); m=fb(x/14000.+4.,3.,z/14000.,3); ci=max(0.,f-.50)*3.4*max(0.,min(1.,(m-.40)*4.5)); ci=min(.80,ci)*min(1.,dy*6)*(.35+.65*(1-dy))
                lr=w*1.75+(1-w)*.58; lg=w*.66+(1-w)*.27; lb=w*.42+(1-w)*.40; cL0,cL1,cL2,cT=lr*ci,lg*ci,lb*ci,1-ci; cr=cr*(1-ci)+lr*ci; cg=cg*(1-ci)+lg*ci; cb=cb*(1-ci)+lb*ci
            if dy>.012:
                t0=B0/dy; t1=min(B1/dy,52000.)
                if t1>t0:
                    n=int(120+150*min(1.,(t1-t0)/16000.)); ds=(t1-t0)/n; T=1.; Lr=Lg=Lb=0.; jt=h3(r*7+seed,c*13,5); dist=0.;wt=0.
                    for i in range(n):
                        s=t0+(i+jt)*ds; x,y,z=dx*s,dy*s,dz*s; d=dens(x,y,z,8)
                        if d>0:
                            od=0.;ls=70.
                            for q2 in range(5): xx=ls*(1.35**q2-0.35); od+=dens(x+S[0]*xx*1.6,y+S[1]*xx*1.6,z+S[2]*xx*1.6,4 if q2<3 else 3)*ls*(1.6+.5*q2)
                            hh=(y-B0)/(B1-B0); ph1=.30+.9*g**5+.5*g**24+1.7*g**9*math.exp(-od*2.2); be=math.exp(-od*.9)+.38*math.exp(-od*.22); pw=1-math.exp(-d*380.)
                            sr=(5.4*be*pw*ph1+.08*w+.115+.10*hh); sg=(2.25*be*pw*ph1+.03*w+.095+.09*hh); sb=(1.05*be*pw*ph1+.03*w+.225+.14*hh)
                            a2=1-math.exp(-d*ds); Lr+=T*a2*sr;Lg+=T*a2*sg;Lb+=T*a2*sb; dist+=T*a2*s; wt+=T*a2; T*=1-a2
                            if T<.01: break
                    if wt>0:
                        hz2=1-math.exp(-(dist/wt)/26000.); hz2=min(.93,hz2*1.05); Te=T+(1-T)*hz2; cL0=cL0*Te+Lr*(1-hz2); cL1=cL1*Te+Lg*(1-hz2); cL2=cL2*Te+Lb*(1-hz2); cT*=Te; cr0=cr*(1-T);cg0=cg*(1-T);cb0=cb*(1-T); cr=cr*T+Lr*(1-hz2)+cr0*hz2; cg=cg*T+Lg*(1-hz2)+cg0*hz2; cb=cb*T+Lb*(1-hz2)+cb0*hz2
            out[r,c,0]=cr;out[r,c,1]=cg;out[r,c,2]=cb; cl[r,c,0]=cL0;cl[r,c,1]=cL1;cl[r,c,2]=cL2;cl[r,c,3]=cT
    return out,cl
t=time.time(); im,cl=render(WID,HEI,SUN,np.array([LT[k] for k in ('horOpp','horSun','belt','midOpp','midSun','zenith','glow')]),int(1)); print(im.shape,round(time.time()-t,1),'s max',im.max((0,1)),'cloud max',cl.max((0,1)))
k=np.clip(cl[...,:3]/4.0,0,1)**(1/2.2); rgba=np.concatenate([k,1-cl[...,3:]],-1); Image.fromarray((np.clip(rgba,0,1)*255+.5).astype(np.uint8),'RGBA').save(OUT+'/clouds.webp',quality=90,alpha_quality=95,method=4,exact=True); print(os.path.getsize(OUT+'/clouds.webp')//1024,'KB')
if len(sys.argv)>3: Image.fromarray((np.clip(1-np.exp(-im*1.0),0,1)**(1/2.2)*255).astype(np.uint8)).resize((1600,int(1600*HEI/WID))).save(sys.argv[3],quality=88)
