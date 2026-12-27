"""Princess: skin from one blended distance field, eyes under real lids, hair as swept locks, layered satin gown.
Local space: feet at y=0, facing +Z, height about 1.68 m with the tiara."""
import bpy, sys, os; sys.path.insert(0,os.path.dirname(__file__))
from geo import *
from castle import star_solid
from greenhouse import rod, bezier, spiral, leaf, look
import fast_simplification as fs
from skimage.measure import marching_cubes
rng=np.random.default_rng(12)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def ell(p,c,r): r=np.asarray(r,float); q=(p-np.asarray(c))/r; k0=np.linalg.norm(q,axis=-1); k1=np.linalg.norm(q/r,axis=-1); return k0*(k0-1)/np.maximum(k1,1e-9)
def cap(p,a,b,ra,rb=None):
    a=np.asarray(a,float);b=np.asarray(b,float);rb=ra if rb is None else rb; ba=b-a; t=np.clip(((p-a)@ba)/(ba@ba),0,1); return np.linalg.norm(p-a-t[...,None]*ba,axis=-1)-(ra+(rb-ra)*t)
def mir(p): q=p.copy(); q[...,0]=np.abs(q[...,0]); return q
HL0,HL1=-.005,.285                                                                        # hairline height over the forehead: constant + slope toward the front
SC=np.array([0,1.527,-.014])
EY=np.array([.0335,1.4800,.0600]); ER=.0240                                              # eyeball centre / radius
EW=.0208
def lidu(x): return .0092*(1-np.abs(np.clip((x+.0010)/EW,-1,1))**2.4)
def lidd(x): return -.0093*(1-np.abs(np.clip((x-.0025)/EW,-1,1))**2.3)
def almond(q):
    """signed distance-like value of the lid opening in the front plane; outer corner lifts slightly"""
    x=(q[...,0]-EY[0]); y=(q[...,1]-EY[1])-.085*x; w=EW; up=lidu(x); dn=lidd(x); return np.maximum(np.maximum(y-up,dn-y),np.abs(x)-w)
def head(p):
    m=mir(p); d=ell(p,(0,1.527,-.014),(.0770,.0850,.0955)); d=smin(d,ell(p,(0,1.487,.018),(.0660,.0830,.0680)),.03); d=smin(d,ell(p,(0,1.538,.032),(.0560,.0460,.0470)),.03)
    d=smin(d,ell(m,(.0310,1.4500,.0430),(.0258,.0270,.0305)),.028)                      # cheeks
    d=smin(d,cap(m,(.0385,1.4520,.008),(.0060,1.4075,.0560),.0125,.0105),.044); d=smin(d,ell(p,(0,1.4075,.0655),(.0120,.0112,.0118)),.026)  # jaw line, chin
    d=smax(d,-ell(m,(.0345,1.4850,.1110),(.0250,.0170,.0250)),.024)                      # orbit
    lid=np.linalg.norm(m-EY,axis=-1)-(ER+.0014); d=smin(d,lid,.0065)
    d=smin(d,cap(p,(0,1.4920,.0775),(0,1.4625,.0890),.0040,.0044),.0150); d=smin(d,ell(p,(0,1.4575,.0912),(.0058,.0054,.0064)),.0090); d=smin(d,ell(m,(.0066,1.4550,.0846),(.0040,.0040,.0056)),.0060)
    d=smin(d,ell(p,(0,1.4290,.0735),(.0205,.0125,.0125)),.012)                           # muzzle under the lips
    crv=1.4290+.0052*np.clip(m[...,0]/.0195,0,1.3)**2                                    # smiling lip line
    pu=np.stack([m[...,0],p[...,1]-crv,p[...,2]],-1)
    d=smin(d,ell(pu,(.0058,.0032,.0824),(.0148,.0038,.0060)),.0028); d=smin(d,ell(pu,(0,-.0046,.0828),(.0138,.0048,.0066)),.0030)
    gro=np.maximum(np.hypot(pu[...,1],np.maximum(0,.0850-p[...,2])*.5)-.0006,pu[...,0]-.0180); d=smax(d,-gro,.0030)
    d=smin(d,ear(m),.006)
    return d
def ear(m): q=m-np.array([.0760,1.4770,-.0060]); a=-.35; c,s=math.cos(a),math.sin(a); x=q[...,0]*c-q[...,2]*s; z=q[...,0]*s+q[...,2]*c; e=np.stack([x,q[...,1],z],-1); d=ell(e,(0,0,0),(.0060,.0270,.0165)); return smax(d,-ell(e,(.0065,.003,.002),(.0050,.0180,.0095)),.004)
def torso(p):
    m=mir(p); d=cap(p,(0,1.430,-.019),(0,1.300,-.029),.0288,.0325); d=smin(d,cap(m,(.018,1.322,-.036),(.135,1.262,-.028),.026,.038),.050); d=smin(d,ell(p,(0,1.180,-.022),(.128,.145,.080)),.05); d=smin(d,ell(m,(.150,1.255,-.026),(.043,.040,.042)),.04)
    d=smin(d,cap(m,(.014,1.289,.018),(.128,1.281,.002),.0062,.0075),.022)               # collar bones
    d=smax(d,-ell(p,(0,1.300,.040),(.0110,.0100,.0120)),.020); d=smin(d,cap(m,(.0125,1.292,.012),(.0400,1.428,-.026),.0058,.0090),.013)
    d=smin(d,ell(m,(.055,1.160,.036),(.052,.050,.046)),.035); return d
def finger(p,a,dirs,lens,r0,r1):
    d=None; q=np.asarray(a,float); n=len(lens)
    for i,(v,l) in enumerate(zip(dirs,lens)): e=q+norm(v)*l; c=cap(p,q,e,r0+(r1-r0)*i/n,r0+(r1-r0)*(i+1)/n); d=c if d is None else smin(d,c,.003); q=e
    return d
def arm(p,sh,el,wr,pd,pn,curl,thumb=1,s=1.0,grip=False):
    """sh, el, wr joints; pd palm direction, pn palm normal (toward the held object)"""
    sh,el,wr=map(lambda v:np.asarray(v,float),(sh,el,wr)); pd=norm(pd); pn=norm(pn-np.dot(pn,pd)*pd); sd=np.cross(pd,pn)*thumb
    d=cap(p,sh,el,.0355,.0262); d=smin(d,cap(p,el,wr,.0262,.0182),.010); d=smin(d,cap(p,el*.80+wr*.20,el*.45+wr*.55,.0272,.0225),.020)
    pc=wr+pd*.045; Mx=np.stack([sd,pd,pn],1); q=(p-pc)@Mx; d=smin(d,ell(q,(0,0,0),(.0310,.0440,.0135)),.018)
    for i,(o,l) in enumerate(zip((.0215,.0075,-.0070,-.0205),(.92,1.02,.96,.78))):
        a=wr+pd*(.080-abs(i-1.2)*.004)+sd*o; d=smin(d,ell((p-a+pn*.0045)@Mx,(0,0,0),(.0070,.0085,.0062)),.0050); c=curl[i]; D=[pd*math.cos(c*k)+pn*math.sin(c*k)+sd*o*(.9-.5*k*.5) for k in (.45,1.25,2.0)]; d=smin(d,finger(p,a,D,[.034*l,.023*l,.019*l],.0082,.0062),.006)
    a=wr+pd*.022+sd*.024; D=[pd*.72+sd*.62+pn*.30,pd*.86+sd*(.05 if grip else .25)+pn*(.65 if grip else .30),pd*.80-sd*.15+pn*.75]; d=smin(d,finger(p,a,D,[.036,.027,.022],.0098,.0072),.010); return d
def nails(b,wr,pd,pn,curl,thumb=1):
    wr=np.asarray(wr,float); pd=norm(pd); pn=norm(np.asarray(pn,float)-np.dot(pn,pd)*pd); sd=np.cross(pd,pn)*thumb
    for i,(o,l) in enumerate(zip((.0215,.0075,-.0070,-.0205),(.92,1.02,.96,.78))):
        q=wr+pd*(.080-abs(i-1.2)*.004)+sd*o
        for k,L in zip((.45,1.25,2.0),(.034*l,.023*l,.019*l)): c=curl[i]*k; e=norm(pd*math.cos(c)+pn*math.sin(c)+sd*o*(.9-.5*k*.5)); q=q+e*L
        bk=norm(pd*math.sin(c)-pn*math.cos(c)); s=norm(np.cross(e,bk)); P,F=icosphere(2); V=P*[.0043,.0066,.0013]; b.add('skin',V@np.stack([s,e,bk])+q-e*.0012+bk*.0054,F if np.dot(np.cross(s,e),bk)>0 else F[:,::-1],tint=(.90,.56,.55),crease=60)
# pose: the right hand offers the lamplighter's wand, the left lifts away from the skirt
SR=np.array([-.150,1.252,-.026]); ELR=np.array([-.262,1.030,.050]); WRR=np.array([-.205,1.075,.262]); PDR=norm([.22,.20,.95]); PNR=norm([.80,.18,-.20])
SL=np.array([.150,1.252,-.026]); ELL=np.array([.262,1.018,-.045]); WRL=np.array([.375,.868,.085]); PDL=norm([.62,-.42,.52]); PNL=norm([-.30,-.90,-.15])
armR=lambda p: arm(p,SR,ELR,WRR,PDR,PNR,(1.05,1.15,1.25,1.30),thumb=1,grip=True)
armL=lambda p: arm(p,SL,ELL,WRL,PDL,PNL,(.10,.22,.34,.46),thumb=1)
def body(p): d=smin(head(p),torso(p),.024); return d
def grad(f,p,e=.0006): return norm(np.stack([f(p+np.eye(3)[i]*e)-f(p-np.eye(3)[i]*e) for i in range(3)],-1))
def mesh(f,lo,hi,h,target,cut=None):
    lo=np.asarray(lo,float); hi=np.asarray(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1; ax=[lo[i]+np.arange(n[i])*h for i in range(3)]; D=np.empty(n,np.float32)
    for i in range(0,n[0],24): g=np.stack(np.meshgrid(ax[0][i:i+24],ax[1],ax[2],indexing='ij'),-1); D[i:i+24]=f(g)
    V,F,_,_=marching_cubes(D,0.0,spacing=(h,h,h)); V=V+lo
    for _ in range(2): g=grad(f,V); V=V-g*f(V)[:,None]*.9
    if target and len(F)>target: V,F=fs.simplify(V.astype(np.float32),F.astype(np.int32),target_count=int(target),agg=3); V=np.asarray(V,float); g=grad(f,V); V=V-g*np.clip(f(V),-.002,.002)[:,None]
    N=grad(f,V); c=V[F]; fl=(np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0])*N[F].mean(1)).sum(1)<0
    if fl.mean()>.5: F=F[:,::-1]
    return V,F,N
def okl(L,C,h): a=C*math.cos(math.radians(h)); b=C*math.sin(math.radians(h)); l=(L+.3963377774*a+.2158037573*b)**3; m=(L-.1055613458*a-.0638541728*b)**3; s=(L-.0894841775*a-1.2914855480*b)**3; return np.clip(np.array([4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.7076147010*s]),0,1)
sm=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def skin_color(P):
    m=mir(P); base=okl(.865,.045,50); C=np.tile(base,(len(P),1)); mixc=lambda c,w: C*(1-w[:,None])+np.asarray(c)*w[:,None]
    front=sm(.02,.06,P[:,2])*sm(1.36,1.39,P[:,1]); ck=np.exp(-(((m[:,0]-.043)/.019)**2+((P[:,1]-1.4475)/.0125)**2))*front; C=mixc(okl(.745,.115,22),ck*.55)
    nt=np.exp(-((P[:,0]/.012)**2+((P[:,1]-1.455)/.010)**2))*front; C=mixc(okl(.77,.09,34),nt*.35)
    crv=1.4290+.0052*np.clip(m[:,0]/.0195,0,1.3)**2; yy=P[:,1]-crv; q_=np.clip(m[:,0]/.0205,0,1); bow=.0072*(1-q_**2.2)-.0014*np.exp(-(m[:,0]/.0028)**2); low=-.0096*(1-np.clip(m[:,0]/.0188,0,1)**2.2); w=sm(-.0012,.0010,np.minimum(bow-yy,yy-low))*sm(.0212,.0185,m[:,0])*front; C=mixc(okl(.615,.140,17),w*.88); C=mixc(okl(.42,.10,20),np.exp(-(yy/.0010)**2)*sm(.0205,.015,m[:,0])*front*.62); ns=np.exp(-(((m[:,0]-.0040)/.0020)**2+((P[:,1]-1.4518)/.0011)**2))*front; C=mixc(okl(.52,.08,30),ns*.6); lc=np.exp(-((almond(np.stack([m[:,0],P[:,1]-.0040,P[:,2]],-1)))/.0007)**2)*front*(P[:,1]>EY[1]+.004); C=mixc(okl(.60,.07,30),lc*.55)
    a=almond(np.stack([m[:,0],P[:,1],P[:,2]],-1)); sh=np.exp(-((np.maximum(a,0))/.0050)**2)*front*(P[:,1]>EY[1]-.002); C=mixc(okl(.62,.085,28),sh*.48); lin=np.exp(-((a)/.0011)**2)*front*(P[:,1]>EY[1]+.0008); C=mixc(okl(.24,.04,30),lin*.85)
    vd=norm(P-SC); hh=vd[:,1]-(HL0+HL1*vd[:,2]-.55*np.abs(vd[:,0])**2.2); C=mixc(okl(.56,.085,42),np.exp(-(np.maximum(0,-hh)/.085)**2)*sm(1.47,1.50,P[:,1])*(vd[:,2]>0)*.40)
    C=mixc(okl(.70,.115,28),sm(.0735,.0800,m[:,0])*sm(1.44,1.45,P[:,1])*sm(1.515,1.505,P[:,1])*.45); C=mixc(okl(.66,.085,32),sm(1.405,1.392,P[:,1])*sm(1.335,1.375,P[:,1])*sm(.070,.050,P[:,2])*sm(-.03,.02,P[:,2])*.42)
    return np.clip(C,0,1)

def add_mesh(b,mat,V,F,N,tint,w=0.0,UV=None):
    """keeps analytic normals by registering the finished arrays directly"""
    b.ready.setdefault(mat,[]).append(dict(P=V,N=N,U=UV if UV is not None else np.c_[V[:,0],V[:,1]],T=np.broadcast_to(tint,(len(V),3)).copy(),W=np.broadcast_to(np.asarray(w,float),len(V)).copy(),F=F))

# ------------------------------------------------------------------ face furniture
def eyes(b):
    for sg in (-1,1):
        c=EY*[sg,1,1]; P,F=icosphere(4); d=norm(np.array([sg*.05,-.015,1])); M=look(d); Q=P@M.T; t=P[:,2]; bulge=.0011*sm(.86,.95,t); V=c+Q*(ER+bulge)[:,None]; UV=np.c_[P[:,0],P[:,1]]; add_mesh(b,'eye',V,F,norm(Q),(1,1,1),0,UV)
        # upper lash band and individual lashes rooted on the lid margin
        x=np.linspace(-1,1,22); w=EW; up=lidu(x*w); ex=EY[0]+x*w; ey=EY[1]+up+.085*x*w; ez=EY[2]+np.sqrt(np.maximum((ER+.0016)**2-(ex-EY[0])**2-(ey-EY[1])**2,1e-9)); L=np.c_[ex*sg,ey,ez]
        rod(b,'lash',L+[0,.0003,.0006],.00105,6,scale=np.r_[.3,np.linspace(.6,1.45,20),.5])
        for i in range(4,22):
            k=(i-3)/18; p=L[i]; j=.5+.5*math.sin(i*2.4); o=norm(np.array([sg*(x[i]*.55+.20+.25*k),.40+.12*k,1.0-.35*k])); l=(.0030+.0056*k)*(.75+.45*j); rod(b,'lash',bezier([p,p+o*l*.65-[0,l*.16,0],p+o*l*.85+[sg*l*.12,l*.55,0]],7),.00062,5,scale=np.linspace(1.35,.12,7))
        x=np.linspace(-.75,.95,14); dn=lidd(x*w); ex=EY[0]+x*w; ey=EY[1]+dn+.085*x*w; ez=EY[2]+np.sqrt((ER+.0014)**2-(ex-EY[0])**2-(ey-EY[1])**2); L2=np.c_[ex*sg,ey,ez]
        rod(b,'lash',L2,.00030,5,scale=np.linspace(.4,1.2,14),tint=(1.6,1.2,1.1))
        for i in range(5,14,1): p=L2[i]; o=norm(np.array([sg*x[i]*.6,-.75,.6])); rod(b,'lash',[p,p+o*.0021],.00026,4,scale=[1,.2],tint=(1.5,1.2,1.1))
        # brows: fine hairs laid along an arch, on the skin
        n=46
        for i in range(n):
            if i: break
            t=i/(n-1); bx=.0130+.0390*t; by=1.5045+.0068*math.sin(min(1,t*1.15)*math.pi*.60)-.0060*max(0,t-.60)/.40; p=np.array([bx,by+rng.uniform(-.0014,.0014)*(1-t*.55)*.8*min(1,.35+t*4),.12]); p=project(p,(0,0,-1)); a=.52-.85*t; d=norm(np.array([math.cos(a),math.sin(a),-.35*t])); l=.0056-.0016*t; q=np.array([p,p+d*l*.5+[0,0,.0006],p+d*l]); q[1:]=[project(v+[0,0,.02],(0,0,-1))+[0,0,.0004] for v in q[1:]]; rod(b,'lash',q*[sg,1,1],.00085,4,scale=[.7,1.1,.2],tint=(3.4,2.5,1.8))
def brow(b):
    for sg in (-1,1):
        Q=[]
        for t in np.linspace(0,1,22): Q.append(project(np.array([.0135+.0375*t,1.5050+.0072*math.sin(min(1,t*1.12)*math.pi*.60)-.0066*max(0,t-.60)/.40,.12]),(0,0,-1))+[0,0,.0003])
        Q=np.array(Q); lock(b,Q*[sg,1,1],.0021,.0005,mat='lash',tint=(7.6,5.2,3.5),taper=(.35,.95,1.0,.80,.50,.06),n=8,flat=np.tile([sg*.25,0.,1.],(22,1)))
        for i in range(38): t=i/37; k=min(20,int(t*20)); a=t*20-k; p=Q[k]*(1-a)+Q[k+1]*a+[0,rng.uniform(-.0013,.0013)*(1-.6*t),0]; tg=norm(Q[k+1]-Q[k]); d=norm(tg+np.array([0,.95*(1-t)**1.5-.10,0])); q=np.array([p-d*.0014,p+d*.0012,p+d*.0034]); q=np.array([project(v+[0,0,.02],(0,0,-1))+[0,0,.0006] for v in q]); rod(b,'lash',q*[sg,1,1],.00030,4,scale=[.8,1,.12],tint=tuple(np.array((6.2,4.0,2.6))*rng.uniform(.75,1.2)))
def project(p,d,f=None):
    f=f or head; q=np.asarray(p,float).copy(); d=np.asarray(d,float)
    for _ in range(40): v=float(f(q[None])[0]); q=q+d*v*.8
    return q

# ------------------------------------------------------------------ hair
SC=np.array([0,1.527,-.014]); SR3=np.array([.0785,.0900,.0960])
def skull(p):
    d=ell(p,(0,1.527,-.014),(.0770,.0850,.0955)); d=smin(d,ell(p,(0,1.487,.018),(.0660,.0830,.0680)),.03); return smin(d,ell(p,(0,1.538,.032),(.0560,.0460,.0470)),.03)
def onhead(d,off):
    d=norm(d); one=d.ndim==1; D=np.atleast_2d(d); t=np.full(len(D),.13)
    for _ in range(14): t=t-skull(SC+D*t[:,None])*.95
    P=SC+D*(t[:,None]+off); return P[0] if one else P
def lock(b,pts,w,t,mat='hair',tint=(1,1,1),taper=(.55,1,1,.8,.08),n=8,flat=None):
    pts=np.asarray(pts,float); k=len(pts); s=np.interp(np.linspace(0,1,k),np.linspace(0,1,len(taper)),taper); T=norm(np.gradient(pts,axis=0)); out=pts-SC*[1,1,1] if flat is None else flat; out=out-(out*T).sum(1)[:,None]*T; out=norm(out); x=np.cross(out,T)
    for i in range(1,k): x[i]=norm(x[i]*.65+x[i-1]*.35)
    out=np.cross(T,x); a=np.arange(n+1)*TAU/n; ca,sa=np.cos(a),np.sin(a); sa=np.sign(sa)*np.abs(sa)**.8
    P=pts[:,None]+x[:,None]*(ca[None,:,None]*(w*s)[:,None,None])+out[:,None]*(sa[None,:,None]*(t*s**.7)[:,None,None]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; u0=rng.random()*3; UV=np.stack(np.broadcast_arrays(u0+a[None]/TAU*w*18,L[:,None]*2.2),-1).reshape(-1,2); F=grid_faces(k,n+1); V=P.reshape(-1,3)
    c=V[F[len(F)//2]]; 
    if np.dot(np.cross(c[1]-c[0],c[2]-c[0]),c.mean(0)-pts[k//2])<0: F=F[:,::-1]
    b.add(mat,V,F,UV,tint=tint,crease=80,w=np.repeat(np.linspace(0,1,k),n+1))
def tone(): return np.clip(np.array([.92,.80,.66])*rng.uniform(.62,1.08)+rng.normal(0,.02,3),0,1.0)
def hair(b):
    # scalp shell so no skin shows between locks
    P,F=icosphere(4); hl=lambda v: np.where(v[:,2]>0, HL0+HL1*v[:,2]-.55*np.abs(v[:,0])**2.2, -1.0)      # hairline height over the forehead
    lev=lambda v: np.minimum(v[:,1]-hl(v),np.maximum(np.maximum(.10-v[:,2],.55-np.abs(v[:,0])),v[:,1]-.15))
    P,F=icosphere(5); g=lev(P); keep=g>0; fk=keep[F].any(1)&(P[F][:,:,2].max(1)>-2); V0=P.copy(); acc=np.zeros_like(P); cnt=np.zeros(len(P))    # rim corners are pulled back on to the hairline, so the edge is a clean curve
    for a,c in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)):
        ia,ic=F[:,a],F[:,c]; m=keep[ia]&~keep[ic]; lo,hi=P[ia[m]].copy(),P[ic[m]].copy()
        for _ in range(12): mid=norm((lo+hi)/2); k=(lev(mid)>0)[:,None]; lo=np.where(k,mid,lo); hi=np.where(k,hi,mid)
        np.add.at(acc,ic[m],lo); np.add.at(cnt,ic[m],1)
    rim=cnt>0; V0[rim]=norm(acc[rim]/cnt[rim][:,None]); P=V0; V=onhead(P,np.where(rim|~keep,.0002,.0026)[:,None] if False else .0002)+norm(P)*(.0024*np.clip(np.where(keep,g,0)/.10,0,1))[:,None]
    b.add('hair',V,F[fk],np.c_[P[:,0]*2,P[:,1]*2],tint=(.46,.42,.40),crease=80)
    # swept-back layers: roots on the hairline and parting, gathered low behind the head, then falling in waves
    part=.012
    def strand(root,exit_,end,w,t,off0,off1,wave,ph,amp,tnt,n1=12,n2=22):
        a=norm(root); e=norm(exit_); s=np.linspace(0,1,n1); D=norm(a[None]*(1-s[:,None])+e[None]*s[:,None]+np.array([0,.34,0])*np.sin(s*math.pi)[:,None]*.35); A=onhead(D,off0+(off1-off0)*s[:,None]); p0=A[-1]; v=norm(A[-1]-A[-2]); u=np.linspace(0,1,n2)[1:,None]; end=np.asarray(end,float); ln=np.linalg.norm(end-p0); B=(1-u)**3*p0+3*(1-u)**2*u*(p0+v*ln*.26)+3*(1-u)*u**2*(end+[0,ln*.45,-.012])+u**3*end
        wv=np.sin(u*wave*TAU+ph)*amp*u**.7; B=B+np.array([1.,0,0])*wv+np.array([0,0,1.])*np.cos(u*wave*TAU+ph)*amp*.55*u**.7; lock(b,np.vstack([A,B]),w,t,tint=tnt,taper=(.30,.85,1.05,1.1,1.05,.85,.12))
    def hairline(a):
        y=.2
        for _ in range(12): c=math.sqrt(max(0,1-y*y)); z=c*math.cos(a); x=c*math.sin(a); y=.5*y+.5*(max(HL0+HL1*z-.55*abs(x)**2.2,-.62) if z>0 else -.30+.5*z)
        c=math.sqrt(1-y*y); return np.array([c*math.sin(a),y,c*math.cos(a)])
    for layer in range(3):
        n=(24,16,12)[layer]
        for i in range(n):
            for sg in (-1,1):
                f=(i+.35+.3*rng.random())/n; r0=hairline(sg*(.05+f*2.0)); r0=norm(r0+np.array([0,.005+.05*rng.random()+.42*layer*(1-.5*f),-.36*layer*(1-f)])); ex=np.array([sg*(.10+.62*f),-.42-.18*rng.random(),-.86+.12*f]); xe=sg*(.02+.150*f)+rng.uniform(-.014,.014); ye=1.02-.05*layer-.10*(1-f)+rng.uniform(-.05,.03); end=(xe,ye,-.150-.010*layer+.040*f*f); strand(r0,ex,end,rng.uniform(.0110,.0155),rng.uniform(.0042,.0060),-.0012+.002*layer,.013+.006*(2-layer),1.6+rng.uniform(-.1,.1),sg*(1.2+f*1.5)+layer,.011,tone()*(1-.08*layer))
    # fine short hairs along the hairline soften the step from skin to lock
    for sg in (-1,1):
        for i in range(230):
            f=(i+rng.random())/230; r0=hairline(sg*(.02+f*1.75)); r0=norm(r0+[0,rng.uniform(-.040,.014)*(1 if i%3 else 1.5),0]); d1=norm(r0+np.array([sg*(.05+.05*f),.16-.10*f,-.20-.10*f])*rng.uniform(.7,1.3)); d2=norm(r0+np.array([sg*(.09+.09*f),.24-.22*f,-.44-.16*f])*rng.uniform(.8,1.2))
            lock(b,catmull([onhead(r0,.0001),onhead(norm(r0+d1),.0016),onhead(d1,.0030),onhead(d2,.0050)],9),rng.uniform(.0005,.0013),.0006,tint=tone()*1.05,taper=(.08,.7,1,.9,.4),n=4)
    # curtain fringe: parted just off centre, sweeps over the forehead, lifts away at the cheekbone
    for sg in (-1,1):
        for i in range(12):
            f=i/11; q=rng.uniform(-.02,.02); long_=.5+.5*math.sin(i*1.9+sg); r=onhead(np.array([.05+sg*(.02+.10*f),.80-.05*f,.62-.10*f]),.004); a1=onhead(np.array([sg*(.15+.19*f)+q,.50+.13*f,.84]),.0115-.003*f); a2=onhead(np.array([sg*(.44+.22*f),.13+.25*f+q,.86-.14*f]),.0118-.002*f); a3=onhead(np.array([sg*(.84+.05*f),-.10+.14*f+q,.52-.06*f]),.0118); tip=a3+np.array([sg*(.001+.004*long_),-.036-.030*long_,-.006-.010*f]); tip2=tip+np.array([sg*.003,-.030-.018*long_,-.004]); lock(b,catmull([r,a1,a2,a3,tip,tip2],28),.0088+.0022*rng.random(),.0040,tint=tone(),taper=(.45,1,1.05,1,.8,.42,.03))
        # long face-framing locks fall in front of the shoulders
        for j,(rx,ry,w,L) in enumerate(((.62,.60,.0135,.330),(.80,.44,.0140,.400),(.72,.52,.0120,.290))):
            r=onhead(np.array([sg*rx*.75,ry,.62]),.004); p=[r,onhead(np.array([sg*.92,.22,.36]),.0125+.002*j),onhead(np.array([sg*.97,-.30,.24]),.0145+.002*j),np.array([sg*(.084+.004*j),1.40,.018-.006*j]),np.array([sg*(.088+.006*j),1.335,.038-.010*j]),np.array([sg*(.092+.007*j),1.27,.070-.010*j]),np.array([sg*(.080+.012*j),1.27-(L-.17)*.5,.104-.008*j]),np.array([sg*(.090+.010*j),1.27-(L-.17),.112-.010*j])]; q=catmull(p,40); u=np.linspace(0,1,40); q[:,0]+=sg*np.sin(u*13+j)*.0085*u; q[:,2]+=np.cos(u*13+j)*.0075*u; lock(b,q,w,.0055,tint=tone(),taper=(.40,.9,1,1.05,1.1,1.0,.65,.06))
    # crown braid: three real strands crossing, pinned from ear to ear behind the tiara
    A=np.linspace(-1.42,1.42,150); 
    for k in range(3):
        ph=k*TAU/3; q=[]
        for a in A: d=norm(np.array([math.sin(a),math.cos(a)*.93,-.10-.10*math.cos(a)])); s=math.sin(a*8.5*1.0+ph); c=math.sin(2*(a*8.5)+2*ph); q.append(onhead(d,.0250+.0052*c)+np.array([0,.10,1])*s*.0095)
        lock(b,q,.0088,.0070,tint=tone()*1.05,taper=(.35,.9,1,1,1,.9,.35),n=9)
def catmull(p,n):
    p=[np.asarray(v,float) for v in p]; p=[p[0]*2-p[1]]+p+[p[-1]*2-p[-2]]; m=len(p)-3; out=[]
    for t in np.linspace(0,m-1e-6,n): i=int(t); u=t-i; a,b_,c,d=p[i:i+4]; out.append(.5*((2*b_)+(-a+c)*u+(2*a-5*b_+4*c-d)*u*u+(-a+3*b_-3*c+d)*u**3))
    return np.array(out)

def tiara(b):
    A=np.linspace(-1.05,1.05,60); band=[onhead(norm(np.array([math.sin(a)*.98,.78+.05*math.cos(a),math.cos(a)*.56])),.0240) for a in A]; rod(b,'gold',band,.0019,8); band2=[p+norm(p-SC)*.0045+[0,.0035,0] for p in band]; rod(b,'gold',band2,.0011,6)
    for i,a in enumerate(np.linspace(-.78,.78,9)):
        d=norm(np.array([math.sin(a)*.98,.78+.05*math.cos(a),math.cos(a)*.56])); p=onhead(d,.0255); h=.030*math.exp(-(a/.42)**2)+.012; up=norm(np.array([d[0]*.35,1,d[2]*.10])); rod(b,'gold',[p,p+up*h*.6],.0010,6)
        big=(i==4); s=.0125 if big else (.0072 if i%2==0 else .0050); P,F=star_solid(s,s*.45,s*.34); M=look(norm(np.array([d[0],.12,d[2]]))); b.add('gold' if not big else 'gem',xf(P,M,p+up*(h*.6+s*.9)),F,crease=5,tint=(1,1,1))
        if i<8:
            a2=a+.0975; d2=norm(np.array([math.sin(a2)*.98,.78+.05*math.cos(a2),math.cos(a2)*.56])); p2=onhead(d2,.0270); P,F,U=lathe([(0,-.0026),(.0022,-.0012),(.0022,.0012),(0,.0026)],8); b.add('gem',P+p2+[0,.005,0],F,U,crease=10)

# ------------------------------------------------------------------ gown
WY=1.022
def torso_r(th,y):
    """elliptic bodice sections: waist, ribs, bust, back"""
    ks=[(.985,.120,.098,.0),(1.022,.104,.082,.0),(1.065,.108,.084,.004),(1.11,.121,.092,.010),(1.155,.133,.096,.018),(1.19,.136,.092,.016),(1.225,.137,.086,.008),(1.255,.140,.078,.0)]; Y=[k[0] for k in ks]; a=np.interp(y,Y,[k[1] for k in ks]); c=np.interp(y,Y,[k[2] for k in ks]); z0=np.interp(y,Y,[k[3] for k in ks])
    x=np.sin(th)*a; z=np.cos(th)*c+z0-.018; bust=np.exp(-((np.abs(x)-.056)/.040)**2-((y-1.158)/.040)**2)*np.clip(np.cos(th),0,1)**.7*.020; return x,z+bust
def skirt_r(th,v,seed,vol=1.0,front=0.0):
    """v 0 waist .. 1 hem. folds are gathered at the waist, wander, and open toward the hem"""
    r0=.106; prof=np.interp(v,[0,.04,.12,.25,.45,.7,.9,1],[0,.045,.135,.245,.365,.475,.535,.555])*vol; r=r0+prof; r_=np.random.default_rng(seed); f=0
    for n,a in ((9,.42),(14,.55),(23,.34),(37,.13)): p=r_.uniform(0,TAU); q=r_.uniform(-.35,.35); s=np.sin(n*th+p+q*np.sin(v*2.2+p)*3); f=f+a*(1-np.abs(s)**.75*1.35)*(1 if n<30 else np.exp(-v*3))
    r=r+f*(.004+.052*v**.85)*np.minimum(1,v*14+.25); return r
def gown(b):
    n=288; m=84; th=np.linspace(0,TAU,n+1); v=np.linspace(0,1,m)**.92; T,Vv=np.meshgrid(th,v); r=skirt_r(T,Vv,3); y=WY-(WY-.012)*Vv; sq=1-.10*np.exp(-Vv*6); P=np.stack([np.sin(T)*r,y,np.cos(T)*r*sq-.018-.075*Vv**2*(np.cos(T)<0)*np.abs(np.cos(T))],-1); P[...,1]+=.010*np.sin(T*7+1)*Vv**6*0
    UV=np.stack([T/TAU,Vv*.42],-1); F=grid_faces(m,n+1)[:, ::-1]; b.add('dress',P.reshape(-1,3),F,UV.reshape(-1,2),crease=180,w=Vv.reshape(-1))
    Pi=P*[.985,1,.985]; b.add('dress',Pi.reshape(-1,3)[(m-12)*(n+1):],grid_faces(12,n+1),np.tile([.5,.02],((12)*(n+1),1)),crease=180,w=np.repeat(v[m-12:],n+1),tint=(.55,.5,.6))
    # petticoat ruffle peeks under the hem
    t2=np.linspace(0,TAU,433); rows=[]; 
    for k,(yy,am) in enumerate(((.10,.0),(.055,.010),(.006,.022))): rr=skirt_r(t2,np.full_like(t2,.93),3)-.018+am*np.sin(t2*54+k*.4); rows.append(np.stack([np.sin(t2)*rr,np.full_like(t2,yy)+.0,np.cos(t2)*rr-.018-.065*(np.cos(t2)<0)*np.abs(np.cos(t2))],-1))
    b.add('chemise',np.concatenate(rows),grid_faces(3,433)[:, ::-1],crease=80,w=.95)
    # open-fronted overskirt, turned hem edged in gold cord
    a0=.40; t=np.linspace(a0,TAU-a0,241); m2=64; vv=np.linspace(0,1,m2); TT,VV=np.meshgrid(t,vv); dist=np.minimum(TT-a0,TAU-a0-TT); lift=np.exp(-dist/.55)*.30; ev=VV*(.90-lift*.55); flare=np.exp(-dist/.10)*.018*VV; r=skirt_r(TT,ev,3)+.010+.016*VV+flare+.012*np.sin(TT*11+VV*2)*VV; y=WY+.004-(WY-.012)*ev; bk=(np.cos(TT)<0)*np.abs(np.cos(TT)); P2=np.stack([np.sin(TT)*r,y,np.cos(TT)*r*(1-.10*np.exp(-ev*6))-.018-.090*ev**2*bk],-1)
    F2=grid_faces(m2,241)[:, ::-1]; U2=np.stack([(TT-a0)/(TAU-2*a0),.44+VV*.42],-1); b.add('dress',P2.reshape(-1,3),F2,U2.reshape(-1,2),crease=180,w=ev.reshape(-1)); N2=norm(np.cross(np.gradient(P2,axis=1),np.gradient(P2,axis=0))); 
    if (N2[30,120]*[0,0,-1]).sum()<0: N2=-N2
    b.add('dress',(P2-N2*.0035).reshape(-1,3),F2[:, ::-1],np.tile([.5,.47],(m2*241,1)),crease=180,w=ev.reshape(-1),tint=(.75,.7,.8))
    edge=np.vstack([P2[:,0],P2[-1,1:-1],P2[::-1,-1]]); ew=np.r_[ev[:,0],ev[-1,1:-1],ev[::-1,-1]]; rod_w(b,'gold',edge,.0042,6,ew)
    # bodice, neckline, waist sash
    neck=lambda t: 1.200+.024*np.exp(-((np.abs(np.sin(t))-.40)/.20)**2)*(np.cos(t)>0)+.012*np.abs(np.sin(t))**3+.004*(np.cos(t)<0)+.0*t-.018*np.exp(-(np.sin(t)/.13)**2)*(np.cos(t)>0)
    t=np.linspace(0,TAU,145); vv=np.linspace(0,1,34); TT,VV=np.meshgrid(t,vv); ytop=neck(TT); yy=.990+(ytop-.990)*VV; X,Z=torso_r(TT,yy); X=X*1.045+np.sign(X)*.002; Z=(Z+.018)*1.05-.018; Pb=np.stack([X,yy,Z],-1); b.add('dress',Pb.reshape(-1,3),grid_faces(34,145),np.stack([TT/TAU,.88+(1-VV)*.11],-1).reshape(-1,2),crease=180,w=0,tint=(1,1,1)); top=Pb[-1]
    inn=top*[.955,1,.95]-[0,.012,0]; b.add('dress',np.vstack([top,inn]),grid_faces(2,145),np.tile([.5,.02],(290,1)),crease=180); rod(b,'gold',top[:-1]+[0,.001,0],.0030,7,closed=True)
    for k in range(-3,4):                                                                # boned seams
        a=k*.33; yy=np.linspace(1.0,float(neck(np.array(a)))-.004,16); X,Z=torso_r(np.full(16,a),yy); rod(b,'gold' if k==0 else 'dress_seam',np.c_[X*1.05,yy,(Z+.018)*1.055-.018],.0013,5)
    lace=[]; tl=np.linspace(0,TAU,289); 
    for k,(dy,o) in enumerate(((.0,.000),(.007,.0035),(.015+.0,.0045))): yy=neck(tl); X,Z=torso_r(tl,yy); s=np.abs(np.sin(tl*22)) if k==2 else 0; q=np.c_[X*1.055,yy+dy*(.55+.45*s),(Z+.018)*1.06-.018]; q[:,[0,2]]+=norm(q[:,[0,2]])*o; lace.append(q)
    b.add('chemise',np.concatenate(lace),grid_faces(3,289),crease=80)
    ts=np.linspace(0,TAU,97); rows=[]
    for (dy,o) in ((-.024,.004),(-.020,.010),(-.004,.008),(.006,.012),(.020,.009),(.024,.003)): X,Z=torso_r(ts,np.full(97,WY+dy)); rows.append(np.c_[X*1.05+np.sin(ts)*o,np.full(97,WY+dy)-.012*np.cos(ts)*(np.cos(ts)>0),(Z+.018)*1.05-.018+np.cos(ts)*o])
    b.add('sash',np.concatenate(rows),grid_faces(6,97),np.stack(np.broadcast_arrays(ts[None]*.6,np.linspace(0,.05,6)[:,None]),-1).reshape(-1,2),crease=60)
    P,F=star_solid(.021,.0095,.008); b.add('gold',P+[0,WY-.010,.088],F,crease=5); P,F,U=lathe([(.0,.0095),(.0058,.0078),(.0070,.0045),(.0065,.002)],12); b.add('gem',xf(P,rotx(math.pi/2),(0,WY-.010,.0885)),F[:, ::-1],U,crease=12)
    bow(b)
    for sg in (-1,1): puff(b,sg)
    P,F=star_solid(.0095,.0042,.0036); ch=[np.array([0,1.262,.0455])]; Q=catmull([(-.046,1.330,-.030),(-.040,1.312,.012),(-.018,1.283,.036),(0,1.268,.0445),(.018,1.283,.036),(.040,1.312,.012),(.046,1.330,-.030),(.0,1.334,-.071),(-.046,1.330,-.030)],72)[:-1]
    Q=np.array([project(q+norm(q-np.array([0,q[1],-.02]))*.02,-norm(q-np.array([0,q[1],-.02])),body)+norm(q-np.array([0,q[1],-.02]))*.0012 for q in Q]); rod(b,'gold',Q,.0011,6,closed=True); pz=Q[np.argmin(Q[:,1])]; b.add('gem',P+pz+[0,-.011,.0015],F,crease=5)
def rod_w(b,mat,pts,r,n,w):
    P,F,U=sweep(np.asarray(pts,float),ring(r,n),caps=False); b.add(mat,P,F,U,crease=60,w=np.repeat(w,n+1))
def puff(b,sg):
    """gathered off-shoulder sleeve: elastic at both edges, volume between"""
    c0=np.array([sg*.146,1.245,-.024]); e=(ELR if sg<0 else ELL); ax=norm(e-c0); x=norm(np.cross(ax,(0,0,1))); y=np.cross(ax,x); th=np.linspace(0,TAU,97); s=np.linspace(0,1,18); P=[]
    for q in s: r=.040+.040*math.sin(math.pi*min(1,q*.96+.04))**.75; f=1+.085*np.sin(th*15+q*1.5)*math.sin(math.pi*q)**.6+.03*np.sin(th*27); rr=r*f; P.append(c0+ax*(-.022+.118*q)+x[None]*(np.cos(th)*rr)[:,None]+y[None]*(np.sin(th)*rr)[:,None]+np.array([0,.012*math.sin(math.pi*q),0]))
    P=np.array(P); F=grid_faces(18,97); c=P.reshape(-1,3)[F[800]]; o=c.mean(0)-(c0+ax*.04); F=F if np.dot(np.cross(c[1]-c[0],c[2]-c[0]),o)>0 else F[:,::-1]; b.add('dress',P.reshape(-1,3),F,np.stack(np.broadcast_arrays(th[None]/TAU,np.full((18,1),.03)),-1).reshape(-1,2),crease=180)
    for q,r in ((.985,.0415),(.02,.044)): a=th[:-1:3]; rod(b,'gold',c0+ax*(-.022+.118*q)+x[None]*(np.cos(a)*r)[:,None]+y[None]*(np.sin(a)*r)[:,None],.0022,6,closed=True)
    t3=np.linspace(0,TAU,193); R=[]
    for k,(dq,r,am) in enumerate(((.095,.0405,0),(.110,.050,.003),(.124,.058,.006))): rr=r+am*np.sin(t3*24); R.append(c0+ax*dq+x[None]*(np.cos(t3)*rr)[:,None]+y[None]*(np.sin(t3)*rr)[:,None])
    F=grid_faces(3,193); Q=np.concatenate(R); c=Q[F[100]]; F=F if np.dot(np.cross(c[1]-c[0],c[2]-c[0]),c.mean(0)-(c0+ax*.11))>0 else F[:,::-1]; b.add('chemise',Q,F,crease=80)
def bow(b):
    """sash bow at the back: two padded loops, knot, long tails"""
    c=np.array([0,WY-.002,-.122])
    for sg in (-1,1):
        q=catmull([c,c+[sg*.055,.038,-.022],c+[sg*.120,.030,-.026],c+[sg*.128,-.016,-.022],c+[sg*.060,-.020,-.020],c+[0,-.004,-.004]],26); lock(b,q,.026,.0035,mat='sash',taper=(.30,.9,1.1,1.1,.9,.30),n=10,flat=np.tile([0.,.15,-1.],(26,1))+np.c_[np.linspace(-1,1,26)*sg*.6,np.zeros(26),np.zeros(26)])
        t=catmull([c,c+[sg*.030,-.10,-.050],c+[sg*.055,-.26,-.140],c+[sg*.085,-.46,-.235]],24); lock(b,t,.027,.0022,mat='sash',taper=(.35,.9,1,1.1,1.15),n=8,flat=np.tile([0.,.45,-1.],(24,1)))
    P,F=icosphere(2); b.add('sash',P*[.017,.020,.014]+c+[0,0,-.012],F,crease=80)

def wand(b,hold,d):
    """lamplighter's wand: turned pearwood handle, brass ferrule, star with a wick cup"""
    d=norm(d); M=np.stack([norm(np.cross(d,(0,1,0))),d,np.cross(norm(np.cross(d,(0,1,0))),d)],1); P,F,U=lathe([(0,-.10),(.0075,-.098),(.0085,-.09),(.0055,-.08),(.0062,-.04),(.0068,.02),(.0052,.07),(.0045,.30)],10,cum=True); b.add('oak',xf(P,M,hold),F,U,tint=(1.1,.8,.6)); P,F,U=lathe([(.0060,.285),(.0070,.29),(.0055,.31),(.0040,.40),(.0065,.415),(.0080,.43),(.0060,.44),(.0,.445)],10,cum=True); b.add('gold',xf(P,M,hold),F,U)
    P,F=star_solid(.030,.013,.010); tip=hold+d*.468; b.add('gold',xf(P,look(norm(np.array([.35,.1,1]))),tip),F,crease=5); return (tip).tolist()

def headcut(p): m=mir(p); d=body(p); return smax(d,-smax(np.maximum(almond(m),EY[2]+.002-p[...,2]),np.linalg.norm(m-EY,axis=-1)-(ER+.010),.001),.0009)
def skin_part(i):
    if i==0: return mesh(headcut,(-.092,1.3350,-.125),(.092,1.640,.120),.00125,52000)
    if i==1: return mesh(lambda p: smin(body(p),smin(armL(p),armR(p),.001),.03),(-.21,1.095,-.115),(.21,1.340,.10),.0024,17000)
    if i==2: return mesh(armL,(.10,.76,-.10),(.52,1.30,.24),.0021,20000)
    return mesh(armR,(-.31,.99,-.09),(-.09,1.30,.42),.0021,20000)

def smooth(a,F,P,it=5):
    from scipy.sparse import csr_matrix
    q=np.unique(np.round(P,5),axis=0,return_inverse=True)[1].reshape(-1); n=q.max()+1; f=q[F]; i=np.r_[f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]]; j=np.r_[f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]]; M=csr_matrix((np.ones(len(i)),(i,j)),shape=(n,n)); d=np.asarray(M.sum(1)).ravel()+1e-9; v=np.bincount(q,a,n)/np.maximum(1,np.bincount(q,minlength=n))
    for _ in range(it): v=.35*v+.65*(M@v)/d
    return v[q]
def main(out):
    import pickle,time; t0=time.time(); b=Builder(); b.ready={}; arm_b=Builder(); arm_b.ready={}
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool: (head_,should_,la,ra)=pool.map(skin_part,range(4),chunksize=1)
    for (V,F,N),B_ in ((head_,b),(should_,b),(la,b),(ra,arm_b)): add_mesh(B_,'skin',V,F,N,skin_color(V))
    print('skin',round(time.time()-t0,1))
    eyes(b); brow(b); nails(b,WRL,PDL,PNL,(.10,.22,.34,.46)); nails(arm_b,WRR,PDR,PNR,(1.05,1.15,1.25,1.30)); hair(b); tiara(b); gown(b); hold=WRR+PDR*.062+PNR*.017; sd=np.cross(PDR,PNR); tip=wand(arm_b,hold,norm(np.array([.10,.93,.36]))); print('dressed',round(time.time()-t0,1))
    def fin(B):
        o={}
        for m in set(B.parts)|set(B.ready):
            L=list(B.ready.get(m,[])); 
            if m in B.parts: L.append(B.finalize(m))
            off=0; fs_=[]
            for x in L: fs_.append(x['F']+off); off+=len(x['P'])
            o[m]={k:np.concatenate([x[k] for x in L]) for k in 'PNUTW'}; o[m]['F']=np.concatenate(fs_)
        return o
    B=fin(b); A=fin(arm_b); 
    for n,g in (('body',B),('arm',A)): print(n,{k:len(v['F']) for k,v in g.items()})
    # self occlusion so cloth, hair and chin shade one another
    import trimesh; from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    allP=[];allF=[];o=0
    for g in (B,A):
        for m,x in g.items(): allP.append(x['P']);allF.append(x['F']+o);o+=len(x['P'])
    allP.append(np.array([[-6,0,-6],[6,0,-6],[6,0,6],[-6,0,6]]));allF.append(np.array([[0,1,2],[0,2,3]])+o); PP=np.concatenate(allP);FF=np.concatenate(allF); s=rs.EmbreeScene(); TriangleMesh(s,PP[FF].astype(np.float32)); r=np.random.default_rng(1); K=64
    for g in (B,A):
        for m,x in g.items():
            n=x['N']/(np.linalg.norm(x['N'],axis=1,keepdims=True)+1e-9); k=len(n); d=r.normal(size=(k,K,3)); d/=np.linalg.norm(d,axis=-1,keepdims=True); d=d+n[:,None]*1.001; d/=np.linalg.norm(d,axis=-1,keepdims=True); oo=np.repeat(x['P']+n*.0022,K,0); h=s.run(oo.astype(np.float32),d.reshape(-1,3).astype(np.float32),dists=np.full(k*K,.55,np.float32),query='OCCLUDED')<0; ao=h.reshape(k,K).mean(1); x['ao']=smooth(ao,x['F'],x['P'])
    pickle.dump(dict(body=B,arm=A,tip=tip,shoulder=SR.tolist()),open(out,'wb')); print('done',round(time.time()-t0,1))
if __name__=='__main__': main(sys.argv[1])
