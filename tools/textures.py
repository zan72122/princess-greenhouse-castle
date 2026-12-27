"""Tileable procedural PBR sets. colour is authored in OKLCH, normal/roughness/cavity come from one height field in metres."""
import numpy as np, cv2, sys, os, math, multiprocessing as mp
from PIL import Image
OUT=sys.argv[1] if len(sys.argv)>1 else 'public/assets/tex'; TAU=2*math.pi
def oklch(L,C,h):
    L,C,h=np.broadcast_arrays(np.asarray(L,np.float32),np.asarray(C,np.float32),np.asarray(h,np.float32)); a=C*np.cos(np.radians(h)); b=C*np.sin(np.radians(h))
    l=(L+.3963377774*a+.2158037573*b)**3; m=(L-.1055613458*a-.0638541728*b)**3; s=(L-.0894841775*a-1.2914855480*b)**3
    return np.stack([4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.7076147010*s],-1)
def srgb(x): x=np.clip(x,0,1); return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
def grid(n): y,x=np.meshgrid(np.arange(n)/n,np.arange(n)/n,indexing='ij'); return x.astype(np.float32),y.astype(np.float32)
def pn(x,y,fx,fy,seed):
    r=np.random.default_rng(seed); ang=r.random((fy,fx))*TAU; X=x*fx; Y=y*fy; i=np.floor(X).astype(int); j=np.floor(Y).astype(int); u=X-i; v=Y-j; f=lambda t:t*t*t*(t*(t*6-15)+10); su,sv=f(u),f(v)
    def g(di,dj): a=ang[(j+dj)%fy,(i+di)%fx]; return np.cos(a)*(u-di)+np.sin(a)*(v-dj)
    return ((g(0,0)*(1-su)+g(1,0)*su)*(1-sv)+(g(0,1)*(1-su)+g(1,1)*su)*sv)*1.5
def fbm(x,y,fx,fy,o,seed,gain=.5):
    s=0;a=1;t=0
    for k in range(o): s=s+a*pn(x,y,fx*2**k,fy*2**k,seed+k*7); t+=a; a*=gain
    return s/t
def wor(x,y,fx,fy,seed,jit=1.0):
    r=np.random.default_rng(seed); px=.5+(r.random((fy,fx))-.5)*jit; py=.5+(r.random((fy,fx))-.5)*jit; idv=r.random((fy,fx)); X=x*fx;Y=y*fy;i=np.floor(X).astype(int);j=np.floor(Y).astype(int);d1=np.full(x.shape,9.,np.float32);d2=d1.copy();c=np.zeros(x.shape,np.float32)
    for dj in(-1,0,1):
        for di in(-1,0,1):
            a,b=(j+dj)%fy,(i+di)%fx; d=np.hypot(i+di+px[a,b]-X,j+dj+py[a,b]-Y); n=d<d1; d2=np.where(n,d1,np.minimum(d2,d)); c=np.where(n,idv[a,b],c); d1=np.where(n,d,d1)
    return d1,d2,c
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def save(name,col,h,size_m,rough,metal=0.,cav=None,ns=1.0,q=90):
    n=h.shape[0]; px=size_m/n; gx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*px)*ns; gy=(np.roll(h,-1,0)-np.roll(h,1,0))/(2*px)*ns
    N=np.stack([-gx,-gy,np.ones_like(h)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)            # rows run with +v because textures are loaded with flipY=false
    if cav is None: b=cv2.GaussianBlur(cv2.copyMakeBorder(h.astype(np.float32),64,64,64,64,cv2.BORDER_WRAP),(0,0),max(1.5,.02/px))[64:-64,64:-64]; cav=np.clip(1+(h-b)/.006*.35,.35,1)
    im=lambda a,f,qq: Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{f}.webp',quality=qq,method=4)
    im(srgb(col),name+'_c',q); im(N*.5+.5,name+'_n',94); im(np.stack(np.broadcast_arrays(cav,np.clip(rough,.03,1),metal),-1).astype(np.float32),name+'_r',88)

def blocks(n,rows,seed,wmin,wmax,joint,size):
    """coursed masonry: per-pixel distance to the block edge (m) and block id"""
    r=np.random.default_rng(seed); x,y=grid(n); d=np.zeros((n,n),np.float32); ids=np.zeros((n,n),np.float32); ids2=ids.copy(); wob=fbm(x,y,14,14,3,seed+5)*.010/size; wob2=fbm(x,y,14,14,3,seed+6)*.010/size
    yy=(y+wob)%1; xx=(x+wob2)%1; row=np.minimum((yy*rows).astype(int),rows-1)
    for k in range(rows):
        cuts=[0]; 
        while cuts[-1]<1-wmin/size: cuts.append(cuts[-1]+r.uniform(wmin,wmax)/size)
        cuts=np.array(cuts); cuts=cuts/cuts[-1]; off=r.random(); m=row==k; X=(xx[m]+off)%1; i=np.clip(np.searchsorted(cuts,X,side='right')-1,0,len(cuts)-2); dx=np.minimum(X-cuts[i],cuts[i+1]-X)*size; fy=(yy[m]*rows)%1; dy=np.minimum(fy,1-fy)/rows*size
        cr=.018; q=np.where((dx<cr)&(dy<cr),cr-np.hypot(cr-dx,cr-dy),np.minimum(dx,dy)); d[m]=q-joint; t=r.random((len(cuts),2)); ids[m]=t[i,0]; ids2[m]=t[i,1]
    return x,y,d,ids,ids2
def ashlar():
    n=2048; S=4.0; x,y,d,a,b=blocks(n,10,3,.42,1.0,.006,S); f=fbm(x,y,8,8,6,11); g=fbm(x,y,64,64,4,12); chip=ss(.25,.6,fbm(x,y,40,40,3,13))*.022
    e=ss(0,.030,d-chip); face=e*.016+(a-.5)*.007*e; tool=np.sin((x*np.where(b>.5,1,0)+y*np.where(b>.5,.35,1))*S*TAU*22+f*6)*.0006*(b>.25); pit=-ss(.18,.0,wor(x,y,90,90,14)[0])*ss(.1,.5,f)*.004
    h=face+f*.0045+g*.0022+(tool+pit)*e-(1-e)*.006+(1-e)*g*.003
    L=.735+(a-.5)*.095+f*.09+g*.045; C=.040+(b-.5)*.015+f*.010; H=70+(a*7%1-.5)*17+f*13; odd=(a>.93); L=L-odd*.055; C=C+odd*.012
    stain=ss(.05,.55,fbm(x,y,5,3,5,21)); L=L-stain*.07; lich=ss(.32,.5,fbm(x,y,20,20,4,22)); L=L*(1-lich*.10); C=C+lich*.012; H=H+lich*24
    m=ss(.012,-.004,d-chip); L=L*(1-m)+(.60+g*.05)*m; C=C*(1-m)+.026*m
    save('ashlar',oklch(L,C,H),h,S,.80+g*.10-a*.06+(1-e)*.1,ns=1.15)
def trim():
    n=1024; S=1.6; x,y=grid(n); f=fbm(x,y,3,3,6,31); g=fbm(x,y,48,48,4,32); p=ss(.16,.02,wor(x,y,60,60,33)[0])*ss(0,.4,fbm(x,y,9,9,2,34)); sh=ss(.13,.03,np.abs(fbm(x,y,6,14,4,35)))*.4
    h=f*.0012+g*.0007-p*.0022; save('trim',oklch(.835+f*.055+g*.022-p*.10-sh*.04,.030+f*.008+sh*.012,78+f*16),h,S,.66+g*.12+p*.15-f*.06,ns=1.0)
def slate():
    # riven slate: broad cleft terraces that break along wandering edges, fine even grain, a little mineral bloom
    n=1024; S=1.0; x,y=grid(n); f=fbm(x,y,4,3,6,41); g=fbm(x,y,110,110,3,42); w=fbm(x,y,14,12,4,43); t=(f+.16*w)*7; fl=np.floor(t); e=ss(.0,.16,t-fl); h=(fl+e)*.00055+f*.0012+g*.00022; bl=ss(.12,.5,fbm(x,y,7,7,5,44))
    save('slate',oklch(.90+f*.07+g*.022+(e-1)*.05+bl*.03,.014+bl*.010,244-bl*60),h,S,.52+g*.10+bl*.14,ns=1.1)
def oak():
    n=1024; S=.8; x,y=grid(n); w=fbm(x,y,3,1,4,51)*.10; rg=np.abs(((x+w)*13+fbm(x,y,6,1,3,52)*1.1)%1-.5)*2; fine=fbm(x,y,180,5,3,53); pore=ss(.15,.45,fbm(x,y,150,9,2,54)); h=-rg**3*.0007+fine*.0005-pore*.0008
    save('oak',oklch(.75-.095*rg**2.2+fine*.05-pore*.07+.04*fbm(x,y,2,7,3,57),.056+rg*.010,64-rg*6+fine*4),h,S,.56+pore*.2+fine*.08,ns=1.2)
def iron():
    n=1024; S=1.0; x,y=grid(n); f=fbm(x,y,4,4,6,61); g=fbm(x,y,50,50,4,62); br=fbm(x,y,90,8,3,63); pat=ss(.12,.42,fbm(x,y,7,7,5,64)); cn=fbm(x,y,11,11,6,65); chip=ss(.47,.53,cn); halo=ss(.36,.47,cn)*(1-chip); h=g*.0003+br*.00015-chip*.0009+pat*.0002
    L=.90+f*.05-pat*.03; C=.012+pat*.035; H=165+pat*18; col=oklch(L,C,H); rust=oklch(.56+g*.14+f*.05,.088,47+g*22); col=col*(1-.55*halo[...,None])+oklch(.72+g*.05,.050,66)*(.55*halo[...,None]); col=col*(1-chip[...,None])+rust*chip[...,None]; save('iron',col,h,S,.42+g*.14+pat*.22+chip*.2,metal=np.zeros_like(h)+.25*(1-chip),ns=1.0)
def gold():
    n=1024; S=.6; x,y=grid(n); f=fbm(x,y,4,4,6,71); g=fbm(x,y,70,70,3,72); sm=ss(.0,.5,fbm(x,y,6,10,4,73)); h=g*.00008+f*.0002; save('gold',oklch(.86+f*.03-sm*.06,.115-sm*.01,84-sm*10),h,S,.24+sm*.22+g*.07,metal=np.ones_like(h),ns=1.0)
def paving():
    n=2048; S=4.0; x,y,d,a,b=blocks(n,5,83,.6,1.25,.005,S); f=fbm(x,y,6,6,6,81); g=fbm(x,y,70,70,4,82); e=ss(0,.026,d-ss(.3,.6,fbm(x,y,30,30,3,84))*.014); wear=ss(-.2,.5,f); h=e*.010+(a-.5)*.004*e+f*.003+g*.0012*(1-wear*.6)-(1-e)*.004
    L=.70+(a-.5)*.13+f*.05+g*.03; C=.030+(b-.5)*.022; H=68+(b-.5)*46; m=1-e; moss=m*ss(-.1,.4,fbm(x,y,9,9,4,85)); L=L*(1-m*.35); C=C+moss*.03; H=H*(1-moss)+118*moss; save('paving',oklch(L,C,H),h,S,.62+g*.12-wear*.20+m*.2,ns=1.1)
def floor():
    n=2048; x,y=grid(n); X=(x-.5)*2;Y=(y-.5)*2; r=np.hypot(X,Y); th=np.arctan2(X,Y); S=12.04; R=r*S/2; f=fbm(x,y,10,10,6,91); g=fbm(x,y,90,90,3,92); vein=ss(.045,.0,np.abs(fbm(x,y,9,9,5,93)+.12*fbm(x,y,40,40,3,94)))
    pid=np.zeros((n,n),np.float32); dist=np.full((n,n),9.,np.float32); kind=np.zeros((n,n),int)
    def band(r0,r1,N,ph,fn):
        nonlocal pid,dist,kind
        m=(R>=r0)&(R<r1); t=((th/TAU+ph/N)*N)%1; k=np.floor((th/TAU+ph/N)*N)%N; u=(R-r0)/(r1-r0); w=TAU*np.maximum(R,.1)/N; kk,dd,ii=fn(t,u,w,r1-r0,k); dr=np.minimum(R-r0,r1-R); kind=np.where(m,kk,kind); dist=np.where(m,np.minimum(dd,dr),dist); pid=np.where(m,(ii*.731+k*.377+r0)%1,pid)
    def plain(c): return lambda t,u,w,H,k:(np.full(t.shape,c),np.minimum(t,1-t)*w,np.zeros_like(t))
    def alt(c1,c2): return lambda t,u,w,H,k:(np.where(k%2==0,c1,c2),np.minimum(t,1-t)*w,np.zeros_like(t))
    def kite(t,u,w,H,k):                                                        # long star rays alternating with short ones
        s=np.abs(t-.5)*2; lim=np.where(u<.34,u/.34,(1-u)/.66)*.92; d=(lim-s)*w*.42; ins=d>0; half=t<.5; return np.where(ins,np.where(half,3,2),np.where(u<.5,1,0)),np.minimum(np.abs(d),np.where(ins,np.abs(t-.5)*w,np.minimum(t,1-t)*w+.02)),np.where(ins,half*1.,2.)
    def tri(t,u,w,H,k): d=(u-np.abs(t-.5)*2)*w*.4; return np.where(d>0,4,0),np.abs(d),(d>0)*1.
    band(0,1.9,24,0,plain(0)); band(1.9,2.30,72,0,alt(1,0)); band(2.30,2.36,1,0,plain(5)); band(2.36,2.62,64,0,tri); band(2.62,2.68,1,0,plain(5)); band(2.68,4.10,16,0,kite); band(4.10,4.16,1,0,plain(5)); band(4.16,4.42,96,0,tri); band(4.42,4.48,1,0,plain(5)); band(4.48,5.1,72,.5,alt(0,1)); band(5.1,6.3,60,0,plain(0))
    LCH=[(.84,.028,82),(.70,.050,48),(.62,.062,180),(.40,.070,275),(.52,.085,32),(.80,.115,84)]
    L=np.choose(kind,[c[0] for c in LCH]);C=np.choose(kind,[c[1] for c in LCH]);H=np.choose(kind,[c[2] for c in LCH]); br=kind==5; L=L+(pid-.5)*.09+f*.05-vein*np.where(kind==3,-.18,.10)*(~br); C=C*(1+(pid*3%1-.5)*.3)
    j=ss(.012,.004,dist)*(~br); L=L*(1-j)+.46*j; C=C*(1-j)+.02*j; e=1-j; h=e*.0022+(pid-.5)*.0007*e+f*.0005; wear=ss(-.3,.5,fbm(x,y,7,7,4,95)); save('floor',oklch(L,C,H),h,S,np.where(br,.28,.20+wear*.18+g*.05+j*.45),metal=br*1.0,ns=1.0,q=92)
def soil():
    n=1024; S=1.0; x,y=grid(n); d1,d2,c=wor(x,y,34,34,101); e1,_,c2=wor(x,y,110,110,102); f=fbm(x,y,6,6,5,103); h=(1-d1)*.012*(c>.3)+(1-e1)*.004+f*.008; pe=(c>.975)&(d1<.30); L=.36+f*.07+(c2-.5)*.10-(d1>.6)*.03+pe*.16; save('soil',oklch(L,.038-pe*.02,54+c2*16),h,S,.93-pe*.25,ns=.9)
def leaf():
    n=1024; x,y=grid(n); u=np.abs(x-.5)*2; f=fbm(x,y,5,5,5,111); g=fbm(x,y,60,60,3,112); mid=ss(.055,.0,u*(1.2-.6*y)); ph=(y*11-u*2.6); sd=np.abs(((ph)%1)-.5)*2; side=ss(.82,1.,sd)*ss(1.05,.2,u); t1,t2,_=wor(x,y,46,46,113); tert=ss(.12,.0,t2-t1)*.35; v=np.maximum(mid,side*.75); h=-v*.0012+(1-sd)*.0009*(1-u)+tert*-.0003+f*.0006
    L=.80+f*.07-u**3*.07+v*.12+g*.03; save('leaf',oklch(L,.085-v*.03+f*.015,128-v*12+f*14),h,.12,.44+g*.10+f*.08-v*.05,ns=.9)
def bark():
    n=1024; S=.5; x,y=grid(n); f=fbm(x,y,8,2,7,121); rd=np.abs(fbm(x+f*.035,y,22,2,5,122)); fi=ss(.10,.0,rd)*ss(-.30,.15,fbm(x,y,6,3,4,123)); g=fbm(x,y,120,14,4,124); h=-fi*.0035+f*.0016+g*.0006; save('bark',oklch(.64+f*.09-fi*.20+g*.05,.045,92+f*26),h,S,.80+f*.1+fi*.1)
def terracotta():
    n=1024; S=.5; x,y=grid(n); f=fbm(x,y,4,4,6,131); g=fbm(x,y,3,60,3,132); wh=ss(.15,.5,fbm(x,y,5,5,5,133)); h=g*.0004+f*.0004; save('terracotta',oklch(.66+f*.05+wh*.14+g*.02,.105-wh*.06,44+wh*18),h,S,.82+g*.08-f*.05)
def copper():
    n=1024; S=1.6; x,y=grid(n); f=fbm(x,y,4,4,6,141); dr=fbm(x,y,46,3,5,142); g=fbm(x,y,60,60,3,143); p=ss(-.25,.35,f+dr*.55); col=oklch(.72+dr*.09+g*.03,.068,176+f*14)*p[...,None]+oklch(.44+g*.06,.060,55)*(1-p[...,None]); h=p*.0004+g*.0003; seam=np.minimum((x*4)%1,1-(x*4)%1); h=h-ss(.02,0,seam)*.001; save('copper',col,h,S,.62+g*.12-(1-p)*.22,metal=(1-p)*.8,ns=1.0)
def rock():
    """weathered limestone: tilted beds of uneven thickness, broken faces, a few open joints (no cell network)"""
    n=2048; S=8.0; x,y=grid(n); f=fbm(x,y,4,4,8,155); w=fbm(x,y,2,2,5,151)*.055; g=fbm(x,y,70,70,4,156); m2=fbm(x,y,14,20,6,159)
    Y=(y+w+.012*fbm(x,y,9,5,4,150))%1; cuts=np.sort(np.r_[0,np.random.default_rng(154).uniform(.02,.98,15),1]); k=np.clip(np.searchsorted(cuts,Y,side='right')-1,0,15); t=(Y-cuts[k])/(cuts[k+1]-cuts[k]); th=(cuts[k+1]-cuts[k])*S; bed=np.random.default_rng(3).random(16)[k]
    face=np.clip(t/.10,0,1)*np.clip((1-t)/.28,0,1)**.5; rid=1-np.abs(fbm(x,y,7,6,6,160))*2.4; rid=np.clip(rid,0,1)**2
    R=np.random.default_rng(161); cn=np.clip(np.round(8/np.maximum(np.diff(cuts)*S*R.uniform(1.3,2.6,16),.6)),3,11)[k]; ju=(x+.010*fbm(x,y,5,9,4,162)+.022*(t-.5)*(R.random(16)[k]-.5))*cn+R.random(16)[k]+.32*fbm(x,y,4,3,2,166); jd=np.abs(ju%1-.5)/cn*S      # upright joints, each bed broken at its own spacing
    jt=ss(.050,.006,jd)*ss(-.10,.22,fbm(x,y,6,5,3,163)); pit=ss(.16,.02,wor(x,y,70,70,164)[0])*ss(.05,.4,f)
    h=face*np.minimum(th,.55)*.16*(.6+.8*bed)+f*.12+m2*.040+rid*.007+g*.010-jt*.045-pit*.008
    mo=ss(.12,.5,fbm(x,y,9,9,5,158)); fe=ss(.1,.5,fbm(x,y,3,12,5,165)); L=.60+f*.10+(bed-.5)*.09+m2*.09+g*.06-(1-face)*.05-jt*.08-pit*.05; save('rock',oklch(L,.026+fe*.030+mo*.010,60+(bed-.5)*26-fe*12+mo*38),h,S,.86+g*.08,ns=.95)
def ground():
    n=1024; S=3.0; x,y=grid(n); f=fbm(x,y,4,4,6,161); g=fbm(x,y,90,90,3,162); bl=fbm(x,y,120,40,3,163); d1,_,c=wor(x,y,44,44,164); gr=ss(-.25,.2,f); pb=(c>.86)&(d1<.36); L=(.50+bl*.13+g*.06)*gr+(.52+g*.08)*(1-gr); C=.075*gr+.036*(1-gr); H=(122+f*14)*gr+66*(1-gr); L=np.where(pb&(gr<.6),.68,L); C=np.where(pb&(gr<.6),.02,C); h=gr*(bl*.012+.01)+g*.004+pb*(1-gr)*.01; save('ground',oklch(L,C,H),h,S,.9,ns=.8)
def glassn():
    n=1024; x,y=grid(n); f=fbm(x,y,2,3,4,171,.42); r=fbm(x,y,3,7,3,172); h=f*.0030+r*.0006; sm=ss(-.1,.5,fbm(x,y,4,4,5,173)); drip=ss(.2,.6,fbm(x,y,34,3,4,174)); save('glass',np.stack([sm,drip,ss(.15,.55,fbm(x,y,12,12,5,175))],-1).astype(np.float32),h,.6,.05+sm*.05+drip*.05,ns=1.0)
def fabric():
    n=1024; S=.06; x,y=grid(n); a=np.sin(x*TAU*64); b=np.sin(y*TAU*64+np.pi*(np.floor(x*64)%2)); tw=np.sin((x*48+y*48)*TAU); f=fbm(x,y,6,6,4,181); h=(tw*.5+b*.25)*.00003+f*.00004; save('fabric',oklch(.95+tw*.02+f*.02,.004,60),h,S,.40+tw*.05+f*.05,ns=1.0)
def hair():
    n=1024; x,y=grid(n); s=fbm(x,y,90,1,4,191); c=fbm(x,y,24,1,3,192); k=fbm(x,y,200,2,2,193); h=s*.0009+c*.0011+k*.0003; save('hair',oklch(.80+s*.11+c*.10+k*.04,.05+c*.012,68+c*10),h,.10,.36+s*.10,ns=1.0)
JOBS=[ashlar,trim,slate,oak,iron,gold,paving,floor,soil,leaf,bark,terracotta,copper,rock,ground,glassn,fabric,hair]
def run(i): JOBS[i](); return JOBS[i].__name__
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); w=sys.argv[2:]; ix=[i for i,j in enumerate(JOBS) if not w or j.__name__ in w]
    with mp.get_context('fork').Pool(4) as p: print(p.map(run,ix,chunksize=1))
