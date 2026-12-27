"""Per-vertex light transport for the static world (embree gather + matrix radiosity).
bk0.rgb = sky irradiance + sun bounce (sqrt coded)  bk0.a = sky visibility (AO)
bk1, bk2 = irradiance of lamps 0-7                  bk3 = star flowers, castle rooms, gate lanterns, sun visibility"""
import sys, pickle, json, time, numpy as np, trimesh, math, multiprocessing as mp
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
W=sys.argv[1]; NR=int(sys.argv[2]) if len(sys.argv)>2 else 96
LT=json.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'../src/light.json'))); SUN=np.array(LT['sun']); SUN/=np.linalg.norm(SUN); SUNC=np.array(LT['sunColor'])
ALB=dict(ashlar=(.52,.45,.36),trim=(.62,.55,.45),slate=(.13,.16,.22),oak=(.25,.17,.11),iron_gh=(.34,.46,.42),gold=(.6,.42,.18),leaf=(.13,.22,.08),rock=(.27,.24,.21),ground=(.16,.18,.09),paving=(.47,.41,.34),room=(.75,.5,.28),curtain=(.45,.12,.10),soil=(.09,.06,.045),bark=(.2,.2,.12),terracotta=(.5,.24,.15),copper=(.24,.45,.40),floor_gh=(.48,.42,.36),iron_lamp=(.08,.1,.11),iron_dark=(.05,.05,.06),wax=(.8,.75,.65))
SKIP={'glass','lampglass','wglass','stained'}
def sky(d):
    """dusk dome radiance used by the bake: warm band toward the sun, violet zenith, cool opposite side, cloud bounce below"""
    V=lambda k: np.array(LT[k]); y=d[...,1]; h=np.array([SUN[0],SUN[2]]); h/=np.linalg.norm(h); az=(d[...,0]*h[0]+d[...,2]*h[1])/np.sqrt(np.maximum(1e-6,1-y*y)); w=np.clip(az*.5+.5,0,1)[...,None]**1.6; t=np.sqrt(np.maximum(y,0))[...,None]
    hor=(1-w)*V('horOpp')+w*V('horSun')+V('belt')*np.exp(-((y[...,None]-.16)/.10)**2)*(1-w); mid=(1-w)*V('midOpp')+w*V('midSun'); a=np.minimum(1,t*2.1); b=np.clip((t-.30)/.70,0,1)
    up=(hor*(1-a)+mid*a)*(1-b)+V('zenith')*b; g=np.maximum(0,d@SUN)[...,None]; up=up+V('glow')*(g**6*.30+g**40*.9); up=up*1.12                      # clouds in the dome add a little
    low=(1-w)*np.array(LT['below'][0])+w*np.array(LT['below'][1]); k=np.clip(-y*4,0,1)[...,None]; return np.where(y[...,None]>=0,up,hor*(1-k)*.9+low*k)
def hemi(n, N, rng):
    m=len(n); u1=(np.arange(N)[None]+rng.random((m,N)))/N; u2=(np.arange(N)[None]*.6180339887+rng.random((m,1)))%1
    r=np.sqrt(u1); ph=2*math.pi*u2; l=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(np.maximum(0,1-u1))],-1)
    a=np.where(np.abs(n[:,:1])>.8,np.array([[0,1.,0]]),np.array([[1.,0,0]])); t=np.cross(a,n); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(n,t)
    return l[...,:1]*t[:,None]+l[...,1:2]*b[:,None]+l[...,2:]*n[:,None]
def load():
    raw=pickle.load(open(f'{W}/raw.pkl','rb')); meta=json.load(open(f'{W}/meta.json')); P=[];N=[];T=[];F=[];A=[];E=[];S=[];o=0
    for m,x in raw['static'].items():
        n=len(x['P'])
        if m not in SKIP: 
            P.append(x['P']); N.append(x['N']); F.append(x['F']+o); A.append(np.array(ALB.get(m,(.4,.4,.4)))*np.clip(x['T'],0,1)); E.append(x['W'] if m in('room','curtain') else np.zeros(n)); S.append(('static',m,o,n)); o+=n
    P,N,F,A,E=map(np.concatenate,(P,N,F,A,E)); return raw,meta,P,N,F,A,E,S
def scene(P,F): s=rs.EmbreeScene(); TriangleMesh(s,P[F].astype(np.float32)); return s
def occl(s,o,d,far): return s.run(o.astype(np.float32),d.astype(np.float32),dists=far.astype(np.float32),query='OCCLUDED')
G={}
def gather(job):
    a,b,seed=job; P,N,F=G['src'][0],G['src'][1],G['F']; s=G['s']; rng=np.random.default_rng(seed); n=N[a:b]; o=P[a:b]+n*.012; m=b-a; d=hemi(n,NR,rng); O=np.repeat(o,NR,0); D=d.reshape(-1,3)
    r=s.run(O.astype(np.float32),D.astype(np.float32),query='INTERSECT',output=True); t=r['primID']; hit=t>=0; sk=np.zeros((m*NR,3)); sk[~hit]=sky(D[~hit]); 
    fn=G['FN'][t[hit]]; back=(fn*D[hit]).sum(1)>0.02; tf=np.where(hit,r['tfar'],1e9); vis=(~hit)|(tf>14)
    # vertex buried inside another solid sees back faces: weight those rays out instead of going black
    bad=np.zeros(m*NR,bool); bad[np.flatnonzero(hit)[back]]=True; leafy=np.zeros(m*NR,bool); leafy[hit]=G['leafy'][t[hit]]; bad&=~leafy
    w=(~bad).reshape(m,NR); wn=np.maximum(w.sum(1),1); sky_i=(sk*(~bad)[:,None]).reshape(m,NR,3).sum(1)/wn[:,None]; ao=((vis&~bad).reshape(m,NR).sum(1))/wn
    near=np.where(hit&~bad,np.exp(-tf/1.1),0).reshape(m,NR).sum(1)/wn
    # keep 1 in K hits for the bounce matrix, as vertex indices of the closest triangle corner
    tri=np.where(hit&~bad,t,-1).reshape(m,NR); u,v=r['u'],r['v']; c=np.where(1-u-v>=np.maximum(u,v),0,np.where(u>=v,1,2)).reshape(m,NR); vi=np.where(tri>=0,F[tri,c],-1).astype(np.int32)
    # sun visibility with a 1.2 degree disc, lamps as 6 cm spheres
    ns=6; sd=SUN+rng.normal(0,.018,(m,ns,3)); sd/=np.linalg.norm(sd,axis=-1,keepdims=True); cs=np.maximum(0,(n@SUN)); so=occl(s,np.repeat(o,ns,0),sd.reshape(-1,3),np.full(m*ns,1e4)); sv=(so.reshape(m,ns)<0).mean(1)
    L=[]
    for q,(lp,rad) in enumerate(G['lights']):
        k=4; tg=lp+rng.normal(0,rad,(m,k,3)); v2=tg-o[:,None]; dist=np.linalg.norm(v2,axis=-1); dd=v2/dist[...,None]; cs2=np.maximum(0,(dd*n[:,None]).sum(-1)); act=(cs2>0)&(dist<34); e=np.zeros((m,k)); ix=np.flatnonzero(act.reshape(-1))
        if len(ix): oc=occl(s,np.repeat(o,k,0)[ix],dd.reshape(-1,3)[ix],dist.reshape(-1)[ix]-.16); vv=np.zeros(m*k); vv[ix]=oc<0; e=vv.reshape(m,k)*cs2/np.maximum(dist**2,.05)
        L.append(e.mean(1))
    return sky_i,ao,vi,sv,sv*cs,np.stack(L,1),near,wn
def main():
    t0=time.time(); raw,meta,P,N,F,A,E,S=load(); n=len(P); C=P[F]; FN=np.cross(C[:,1]-C[:,0],C[:,2]-C[:,0]); FN/=np.linalg.norm(FN,axis=1,keepdims=True)+1e-12
    lf=np.zeros(n,bool)
    for g,m,o,k in S:
        if m=='leaf': lf[o:o+k]=True
    lights=[(np.array(l['flame']),.05) for l in meta['lamps']]
    fl=np.array([f['p'] for f in meta['flowers'] if math.hypot(f['p'][0],f['p'][2])<6 and (f['k']==0 or f['s']>.2)]); big=[np.array(f['p']) for f in meta['flowers'] if f['k']==1 and f['s']>.2]
    # star flowers act as clustered soft emitters
    from scipy.cluster.vq import kmeans2
    cen,_=kmeans2(fl,14,seed=3,minit='++'); nfl=len(cen)+len(big)
    star=[(c+np.array([0,.22,0]),.25) for c in cen]+[(c+np.array([0,.05,0]),.16) for c in big]
    gate=[np.array(g) for g in meta['gate_lanterns']]
    G.update(P=P,N=N,F=F,FN=FN,leafy=lf[F[:,0]],lights=lights+star+[(g,.05) for g in gate]); G['s']=scene(P,F); G['src']=(P,N); print('scene',n,'verts',round(time.time()-t0,1),flush=True)
    step=6000; jobs=[(i,min(n,i+step),i) for i in range(0,n,step)]
    with mp.get_context('fork').Pool(4) as pool: R=pool.map(gather,jobs,chunksize=1)
    sky_i=np.concatenate([r[0] for r in R]); ao=np.concatenate([r[1] for r in R]); vi=np.concatenate([r[2] for r in R]); sunE=np.concatenate([r[4] for r in R]); sv=np.concatenate([r[3] for r in R]); Ld=np.concatenate([r[5] for r in R]); near=np.concatenate([r[6] for r in R]); wn=np.concatenate([r[7] for r in R])
    from scipy.sparse import csr_matrix
    # a corner buried in a neighbouring solid sees nothing: look again from a point well inside its own faces
    bu=np.flatnonzero((wn<.35*NR)&~lf); ce=C.mean(1); cn=np.zeros(n); sm=np.zeros((n,3)); [np.add.at(cn,F[:,k],1) for k in range(3)]; [np.add.at(sm,F[:,k],ce) for k in range(3)]; cc=sm/np.maximum(cn,1)[:,None]
    for pull in (.45,.95):
        Q=P[bu]+(cc[bu]-P[bu])*pull; G['src']=(Q,N[bu]); jobs=[(i,min(len(bu),i+step),i+7) for i in range(0,len(bu),step)]
        with mp.get_context('fork').Pool(4) as pool: R=pool.map(gather,jobs,chunksize=1)
        q=[np.concatenate([r[k] for r in R]) for k in range(8)]; better=q[7]>wn[bu]; ix=bu[better]
        for X,k in ((sky_i,0),(ao,1),(vi,2),(sv,3),(sunE,4),(Ld,5),(near,6),(wn,7)): X[ix]=q[k][better]
        bu=np.flatnonzero((wn<.35*NR)&~lf)
    print('traced',round(time.time()-t0,1),'still buried',len(bu),flush=True)
    ok=vi>=0; rows=np.repeat(np.arange(n),NR)[ok.reshape(-1)]; M=csr_matrix((np.ones(len(rows),np.float32)/wn[rows],(rows,vi.reshape(-1)[ok.reshape(-1)])),shape=(n,n))
    lum=A@np.array([.3,.6,.1])
    # corners sunk into a neighbouring solid saw nothing: they borrow the light of the open vertices around them
    ed=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); AD=csr_matrix((np.ones(len(ed)*2,np.float32),(np.r_[ed[:,0],ed[:,1]],np.r_[ed[:,1],ed[:,0]])),shape=(n,n)); vw=np.clip((wn/NR-.30)/.35,0,1).astype(np.float32); vw[lf]=1
    def heal(X):
        X=X.reshape(n,-1).astype(np.float32); Y=X*vw[:,None]; W0=vw.copy()
        for _ in range(3): den=AD@W0; num=AD@Y; k=1-vw; good=den>1e-4; mean=np.where(good[:,None],num/np.maximum(den,1e-4)[:,None],0); Y=X*vw[:,None]+mean*k[:,None]*good[:,None]; W0=np.maximum(vw,good.astype(np.float32))
        return np.where((W0>1e-4)[:,None],Y,X)
    # static: sky + sun, three bounces, coloured
    direct=sunE[:,None]*SUNC; ind=np.zeros((n,3)); base=sky_i
    for _ in range(3): ind=M@((direct+base+ind)*A)
    stat=heal(base+ind)
    nl=len(lights); star_d=Ld[:,nl:nl+len(cen)].sum(1)*.16+Ld[:,nl+len(cen):nl+nfl].sum(1)*.55; gate_d=Ld[:,nl+nfl:].sum(1)
    chan=np.c_[Ld[:,:nl],star_d,np.zeros(n),gate_d]; em=np.zeros_like(chan); em[:,nl+1]=E*1.0; I=np.zeros_like(chan)
    for _ in range(3): I=M@((chan+I)*lum[:,None]+em)
    chan=heal(chan+I); ao=heal(ao)[:,0]; near=heal(near)[:,0]; print('radiosity',round(time.time()-t0,1),'static mean',stat.mean(0).round(3),'chan p99',np.percentile(chan,99,axis=0).round(2))
    ao2=np.clip(ao*(1-near*.55),0,1)
    enc=lambda x,s: np.round(np.sqrt(np.clip(x/s,0,1))*255).astype(np.uint8)
    SC=dict(stat=2.4,lamp=2.6,star=2.2,room=1.6,gate=2.6); bk={}
    b0=np.c_[enc(stat,SC['stat']),np.round(ao2*255).astype(np.uint8)]; b1=enc(chan[:,:4],SC['lamp']); b2=enc(chan[:,4:8],SC['lamp']); b3=np.c_[enc(chan[:,8],SC['star']),enc(chan[:,9],SC['room']),enc(chan[:,10],SC['gate']),np.round(sv*255).astype(np.uint8)]
    for g,m,o,k in S: bk[(g,m)]=dict(bk0=b0[o:o+k],bk1=b1[o:o+k],bk2=b2[o:o+k],bk3=b3[o:o+k])
    # probes: upward-hemisphere light at flower heads, shrubs, and a walkable grid for the princess
    def probe(Q):
        m=len(Q); acc=np.zeros((m,3+1+11)); 
        for nn in ((0,1,0),(.8,.2,0),(-.8,.2,0),(0,.2,.8),(0,.2,-.8)):
            nn=np.array(nn,float); nn/=np.linalg.norm(nn); G2=np.broadcast_to(nn,(m,3)).copy(); rng=np.random.default_rng(5); d=hemi(G2,64,rng); O=np.repeat(Q,64,0); D=d.reshape(-1,3); r=G['s'].run(O.astype(np.float32),D.astype(np.float32),query='INTERSECT',output=True); t=r['primID']; h=t>=0; v0=F[t[h],0]; rad=np.zeros((m*64,15)); rad[~h,:3]=sky(D[~h]); rad[~h,3]=1; rad[h,:3]=(stat[v0]+direct[v0])*A[v0]; rad[h,4:]=chan[v0]*lum[v0][:,None]; rad[h,4+nl+1]+=E[v0]; acc+=rad.reshape(m,64,15).mean(1)/5
        for q,(lp,_) in enumerate(G['lights']):
            v=lp-Q; dist=np.linalg.norm(v,axis=1); oc=occl(G['s'],Q,v/dist[:,None],dist-.2)<0; e=oc*.5/np.maximum(dist**2,.12); 
            if q<nl: acc[:,4+q]+=e
            elif q<nl+nfl: acc[:,4+nl]+=e*(.16 if q<nl+len(cen) else .55)
            else: acc[:,4+nl+2]+=e
        return acc
    bk[('probe','flowers')]=np.round(probe(np.array([f['p'] for f in meta['flowers']])+[0,.06,0])[:,:4],3)
    I0=probe(np.array([i['p'] for i in meta['inst']])+[0,.75,0]); bk[('probe','inst')]=np.round(np.c_[I0[:,:4],I0[:,14:15]],3)
    gx=np.linspace(-11,11,45); Q=np.array([(x,.9,z) for z in gx for x in gx]); GR=probe(Q); meta['grid']=dict(n=45,half=11.0,data=np.round(GR,3).tolist()); meta['bakeScale']=SC; meta['sun']=SUN.tolist()
    # ember visibility for the sun at the probe points is taken from the shadow map at runtime
    json.dump(meta,open(f'{W}/meta.json','w')); pickle.dump(bk,open(f'{W}/bake.pkl','wb')); print('done',round(time.time()-t0,1))
main()
