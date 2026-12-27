"""Cliff, plateau, far pinnacle, trees, distant ranges."""
from geo import *
from castle import PLAT, G0, jitter
from greenhouse import leaf, look, rod, GREENS
rng=np.random.default_rng(99)

def rock_disp(P, s=1.0, seed=0):
    w=fbm(P/9.0,3,seed+3)[...,None]*2.2
    d=2.6*fbm(P/13.0,4,seed)
    f1,f2,c=worley((P+w)/np.array([4.2,10.0,4.2]),seed+5); d=d+2.5*(c-.5)-.12*np.exp(-((f2-f1)/.16)**2)
    f1,f2,c=worley((P+w*.5)/np.array([1.5,3.4,1.5]),seed+6); d=d+.80*(c-.5)-.03*np.exp(-((f2-f1)/.16)**2)
    f1,f2,c=worley((P)/np.array([.62,1.0,.62]),seed+7); d=d+.16*(c-.5)
    return d*s

def pinnacle(b, cx, cz, rx, rz, ytop, ybot, nA, nH, flare, seed, s=1.0):
    A=np.arange(nA)*TAU/nA; T=np.linspace(0,1,nH); Y=ytop+(ybot-ytop)*T
    Rf=1-.05*np.sin(np.minimum(1,T*4)*math.pi)+flare*T**1.5
    P=np.stack(np.broadcast_arrays(cx+rx*np.sin(A)[None]*Rf[:,None],Y[:,None],cz+rz*np.cos(A)[None]*Rf[:,None]),-1)
    n=np.stack(np.broadcast_arrays(np.sin(A)[None]/rx,0*Y[:,None],np.cos(A)[None]/rz),-1); n=norm(n)
    d=rock_disp(P,s,seed); st=np.sin((P[...,1]+1.2*fbm(P/15,2,seed+9))*.9)                                      # bedding ledges
    d=d+.42*s*np.sign(st)*np.abs(st)**.35
    blend=np.clip(T*9,0,1)[:,None]; d=d*blend+(1-blend)*(.5*fbm(P/2.5,3,seed+2)); P=P+n*d[...,None]
    P[...,1]+=(.7*fbm(P/3,3,seed+11)*blend)
    F=grid_faces(nH,nA,True)[:, ::-1]
    if False: pass
    tone=.80+.24*fbm(P/6,3,seed+12); warm=fbm(P/14,2,seed+13); Tn=np.stack([tone*(1+.07*warm),tone,tone*(1-.07*warm)],-1).reshape(-1,3)
    import fast_simplification as fs
    V0=P.reshape(-1,3); F3=np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]]); top=F3[(F3<nA*3).any(1)]; body=F3[~(F3<nA*3).any(1)]          # rim rows stay exact so the turf stitches to them
    V1,F1=fs.simplify(V0.astype(np.float32),body.astype(np.int32),target_reduction=.62,agg=4)
    from scipy.spatial import cKDTree
    tn=np.clip(Tn,0,1); _,ix=cKDTree(V0).query(V1); uv=np.stack(np.broadcast_arrays(A[None]*rx,Y[:,None]),-1).reshape(-1,2)
    b.add('rock',V0,top,uv,tint=tn,crease=46); b.add('rock',np.asarray(V1,float),F1,uv[ix],tint=tn[ix],crease=46)
    return P

def cap(b, ring, cx, cz, y, nr, bump, seed, mat='ground'):
    """turf and rock top stitched to the exact first row of the cliff"""
    n=len(ring); t=np.linspace(0,1,nr); c=np.array([cx,y,cz]); P=c+(ring-c)[None]*t[:,None,None]; k=np.clip((1-t)*5,0,1)[:,None]
    P[...,1]=ring[None,:,1]*(1-k)+k*(y+bump*fbm(P/3.2,3,seed)); F=grid_faces(nr,n,True); P2=P.reshape(-1,3); n1=np.cross(P2[F[-1][1]]-P2[F[-1][0]],P2[F[-1][2]]-P2[F[-1][0]]); F=F if n1[1]>0 else F[:,::-1]
    g=.85+.3*fbm(P2/2.2,3,seed+4); b.add(mat,P2,F,P2[:,[0,2]],tint=np.clip(np.stack([g,g,g],-1),0,1),crease=60); return P

def cypress(b, h=6.0, r=.62, n=1900):
    rod(b,'bark',[(0,-.4,0),(0,h*.35,0)],.10,7)
    P,F,U=lathe([(.02,.35),(r*.62,.7),(r*.80,h*.28),(r*.62,h*.6),(.05,h*.93)],10); b.add('foliage',P,F,U*0+.3,tint=(.10,.17,.13))
    for i in range(n):
        t=(i+.5)/n; t=t**1.15; a=i*2.39996; y=.35+t*(h-.35); rr=r*(math.sin(min(1,t*1.02+.10)*math.pi)**.6)*(1-.35*t)*(1+.16*math.sin(a*3+y*2.2)); rr*=rng.uniform(.78,1.06); d=np.array([math.sin(a),1.6+rng.uniform(-.3,.5),math.cos(a)]); l=rng.uniform(.22,.40); q,f,u=leaf(l,l*.30,.3,.25,1,2); sh=.45+.55*(rr/max(r,.01)); b.add('foliage',xf(q,look(norm(d)),(math.sin(a)*rr,y,math.cos(a)*rr)),f,u,tint=jitter(np.array((.30,.46,.34))*sh,.18),crease=80)

def bush(b, r=.7, n=420, col=(.40,.56,.34)):
    P,F=icosphere(2); b.add('foliage',P*[r*.82,r*.62,r*.82]+[0,r*.45,0],F,np.zeros((len(P),2))+.3,tint=(.10,.17,.11),crease=80)
    for i in range(n):
        z=1-1.55*(i+.5)/n; a=i*2.39996; s=math.sqrt(max(0,1-z*z)); d=np.array([s*math.sin(a),z,s*math.cos(a)]); k=1+.18*math.sin(a*2.1+z*5); l=rng.uniform(.13,.22); q,f,u=leaf(l,l*.55,.4,.2,1,2); b.add('foliage',xf(q,look(norm(d+rng.normal(0,.6,3)+[0,.3,0])),d*[r,r*.78,r]*k*rng.uniform(.86,1.03)+[0,r*.45,0]),f,u,tint=jitter(col,.22),crease=80)

def tuft(b, n=16):
    for i in range(n):
        a=rng.uniform(0,TAU); h=rng.uniform(.10,.24); d=np.array([math.sin(a),0,math.cos(a)]); s=np.array([math.cos(a),0,-math.sin(a)])*.008; o=d*rng.uniform(0,.12); k=rng.uniform(.3,1.0)
        P=[o-s,o+s,o+d*h*k*.35+[0,h*.62,0]+s*.7,o+d*h*k*.35+[0,h*.62,0]-s*.7,o+d*h*k+[0,h,0]]; b.add('foliage',np.array(P),np.array([(0,1,2),(0,2,3),(3,2,4)]),np.array([(0,0),(1,0),(1,.6),(0,.6),(.5,1)]),tint=jitter((.55,.66,.36),.2),crease=80)

def ranges():
    """far summits rising through the cloud sea: polar heightfield, ridged"""
    b=Builder(); nA,nR=720,46; A=np.arange(nA)*TAU/nA; r=np.geomspace(420,1900,nR); X=np.stack(np.broadcast_arrays(np.sin(A)[None]*r[:,None],0*r[:,None],np.cos(A)[None]*r[:,None]),-1)
    q=X/330; h=ridged(q+fbm(q*1.7,3,5)[...,None]*.28,6,41,.52); m=np.clip(fbm(X/800,2,8)*1.6+.35,0,1); u=np.clip((r-430)/500,0,1)[:,None]; H=-150+(np.clip(h,-.2,1)+.2)*260*m*u+40*u*fbm(q*3.1,4,9)
    X[...,1]=H; F=grid_faces(nR,nA,True); P=X.reshape(-1,3); n1=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); F=F if n1[1]>0 else F[:,::-1]
    keep=(P[F][:,:,1].max(1)>-75); b.add('mountain',P,F[keep],P[:,[0,2]],crease=180); return b

def build(b, meta):
    cx,cz,rx,rz=PLAT; P=pinnacle(b,cx,cz,rx,rz,G0-.15,-66,520,150,.42,1); cap(b,P[0],cx,cz,G0,26,.16,21)
    e=np.array(meta['bridge_end']); d=np.array(meta['bridge_dir']); c=e+d*5.2; Q=pinnacle(b,c[0],c[2],6.0,6.6,G0-.15,-66,240,120,.75,2,.75); cap(b,Q[0],c[0],c[2],G0,14,.12,22)
    # paved approach laid through the ward
    z0,z1=20.0,meta['gate_z']-1.4; P2=np.array([(x,G0+.19,z) for z in np.linspace(z0,z1,7) for x in (-1.7,-.6,.6,1.7)]); b.add('paving',P2,grid_faces(7,4)[:, ::-1] if np.cross(P2[1]-P2[0],P2[5]-P2[0])[1]>0 else grid_faces(7,4),P2[:,[0,2]])
    inst=[]; I=lambda k,p,s,a: inst.append(dict(k=k,p=[float(v) for v in p],s=float(s),a=float(a)))
    taken=[]
    def okay(x,z,g):
        if abs(x)<2.6 and z>8: return False
        if abs(x)<6.8+g*.4 and 6<z<20.5: return False
        if x>8 and x<16.8 and -3<z<7.4: return False
        if math.hypot(x,z)<10.6+g*.5: return False
        for (a,dd) in ((-105,11.4),(100,11.3),(174,11.25)): 
            if math.hypot(x-math.sin(math.radians(a))*dd,z-math.cos(math.radians(a))*dd)<2.7+g*.4: return False
        return math.hypot((x-cx)/(rx*.875),(z-cz)/(rz*.875))<.90
    for (k,n,g,s0,s1) in (('cypress',16,.8,.62,1.05),('bush',44,.5,.6,1.35)):
        m=0
        for _ in range(9000):
            if m>=n: break
            x,z=rng.uniform(-18,18),rng.uniform(-17,25)
            if okay(x,z,g) and all(math.hypot(x-a,z-c)>g+h for a,c,h in taken): taken.append((x,z,g)); I(k,(x,G0-.02,z),rng.uniform(s0,s1),rng.uniform(0,TAU)); m+=1
    m=0
    for _ in range(9000):
        x,z=rng.uniform(-19,19),rng.uniform(-18,26)
        if okay(x,z,.0): I('tuft',(x,G0-.02,z),rng.uniform(.8,1.7),rng.uniform(0,TAU)); m+=1
        if m>=900: break
    # outside the wall and on ledges: shrubs and wind-bent cypress rooted on real cliff vertices
    N=np.cross(np.roll(P,-1,1)-P, np.roll(P,-1,0)-P); N=norm(N); N=np.where((N*norm(P-[cx,0,cz])).sum(-1,keepdims=True)<0,-N,N)
    J=[(i,j) for i in range(2,95) for j in range(520) if N[i,j,1]>.42]; rng.shuffle(J)
    for (i,j) in J[:95]: I('bush',P[i,j]-[0,.18,0],rng.uniform(.45,1.1),rng.uniform(0,TAU))
    for j in rng.choice(520,46,False): 
        p=P[0,j]*.96+np.array([cx,G0,cz])*.04; 
        if abs(p[0])>3.4 or p[2]<0: I('bush',(p[0],G0-.1,p[2]),rng.uniform(.4,.85),rng.uniform(0,TAU))
    for j in rng.choice(520,520,False)[:260]: p=P[0,j]*.965+np.array([cx,G0,cz])*.035; I('tuft',(p[0],G0-.03,p[2]),rng.uniform(1,2),rng.uniform(0,TAU))
    for i in range(7): a=rng.uniform(0,TAU); r=rng.uniform(2.6,5.0); I('cypress' if i<3 else 'bush',c+[math.sin(a)*r,-.05-c[1]+G0,math.cos(a)*r],rng.uniform(.6,1.0),a)
    for i in range(90): a=rng.uniform(0,TAU); r=rng.uniform(.5,5.6); I('tuft',c+[math.sin(a)*r,-.03-c[1]+G0,math.cos(a)*r],rng.uniform(1,2),a)
    protos={}
    for k,f in (('cypress',cypress),('bush',bush),('tuft',tuft)): protos[k]=Builder(); f(protos[k])
    meta['inst']=inst; return protos
