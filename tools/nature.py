"""Cliff, plateau, far pinnacle, trees, distant ranges."""
from geo import *
from castle import PLAT, G0, jitter, star_solid
from greenhouse import leaf, look, rod, GREENS
rng=np.random.default_rng(99)

def rock_disp(P, s=1.0, seed=0):
    w=fbm(P/9.0,3,seed+3)[...,None]*2.2
    d=2.6*fbm(P/13.0,4,seed)
    f1,f2,c=worley((P+w)/np.array([4.2,10.0,4.2]),seed+5); e=np.clip((f2-f1)/.34,0,1); d=d+2.9*(c-.5)*e*e*(3-2*e)
    f1,f2,c=worley((P+w*.5)/np.array([1.5,3.4,1.5]),seed+6); e=np.clip((f2-f1)/.30,0,1); d=d+.95*(c-.5)*e*e*(3-2*e)
    f1,f2,c=worley((P)/np.array([.62,1.0,.62]),seed+7); d=d+.16*(c-.5)
    return d*s

def pinnacle(b, cx, cz, rx, rz, ytop, ybot, nA, nH, flare, seed, s=1.0):
    A=np.arange(nA)*TAU/nA; T=np.linspace(0,1,nH); Y=ytop+(ybot-ytop)*T
    Rf=1-.05*np.sin(np.minimum(1,T*4)*math.pi)+flare*T**1.5
    Tn_=T[:,None]; An=A[None]; lobe=lambda a0,w: np.exp(-(((An-math.radians(a0)+math.pi)%TAU-math.pi)/w)**2)
    rise=np.clip((Tn_-.035)/.10,0,1); rise=rise*rise*(3-2*rise); waist=rise*np.clip((.95-Tn_)/.55,0,1)
    under=waist*(.17+.13*lobe(-62,.55)+.11*lobe(118,.6)+.06*np.sin(An*3+1.1)); under=under-np.clip(Tn_*6,0,1)*waist*sum(k*lobe(a,w) for a,w,k in ((-18,.20,.16),(38,.24,.17),(82,.16,.12),(170,.26,.17),(-118,.22,.15)))       # hollows bitten under the rim, ribs that carry it
    ba=lobe(4,.42) if s>=1 else lobe(200,.6); under=under*(1-np.clip(1.5*ba,0,1)*np.clip((.42-Tn_)/.12,0,1))                       # the rock stays whole where the viaduct springs from it
    Rr=Rf[:,None]-under*(1.0 if s>=1 else .55)
    if s>=1: Rr=Rr+.062*lobe(106,.15)*np.clip((.34-Tn_)/.16,0,1)                                              # the rim carries the root of the eastern wall tower
    P=np.stack(np.broadcast_arrays(cx+rx*np.sin(A)[None]*Rr,Y[:,None],cz+rz*np.cos(A)[None]*Rr),-1)
    n=np.stack(np.broadcast_arrays(np.sin(A)[None]/rx,0*Y[:,None],np.cos(A)[None]/rz),-1); n=norm(n)
    d=rock_disp(P,s,seed); st=np.sin((P[...,1]+1.2*fbm(P/15,2,seed+9))*.9)                                      # bedding ledges
    d=d+.42*s*np.sign(st)*np.abs(st)**.35
    blend=np.clip(T*9,0,1)[:,None]; d=d*blend+(1-blend)*(.5*fbm(P/2.5,3,seed+2)); P=P+n*d[...,None]
    P[...,1]+=(.7*fbm(P/3,3,seed+11)*blend)
    F=grid_faces(nH,nA,True)[:, ::-1]
    if False: pass
    tone=.80+.24*fbm(P/6,3,seed+12); warm=fbm(P/14,2,seed+13); Tn=np.stack([tone*(1+.07*warm),tone,tone*(1-.07*warm)],-1).reshape(-1,3)
    import fast_simplification as fs
    V0=P.reshape(-1,3); F3=np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]]); top=F3[F3.min(1)<nA*6]; body=F3[F3.min(1)>=nA*2]          # rim rows stay exact so the turf stitches to them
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
    P,F,U=lathe([(.02,.35),(r*.62,.7),(r*.80,h*.28),(r*.62,h*.6),(.05,h*.93)],10); b.add('foliage',P,F,U*.05+.3,tint=(.24,.34,.26))
    for i in range(n):
        t=(i+.5)/n; t=t**1.15; a=i*2.39996; y=.35+t*(h-.35); rr=r*(math.sin(min(1,t*1.02+.10)*math.pi)**.6)*(1-.35*t)*(1+.16*math.sin(a*3+y*2.2)); rr*=rng.uniform(.78,1.06); d=np.array([math.sin(a),1.6+rng.uniform(-.3,.5),math.cos(a)]); l=rng.uniform(.22,.40); q,f,u=leaf(l,l*.30,.3,.25,1,2); sh=.45+.55*(rr/max(r,.01)); b.add('foliage',xf(q,look(norm(d)),(math.sin(a)*rr,y,math.cos(a)*rr)),f,u,tint=jitter(np.array((.50,.66,.48))*sh,.18),crease=80)

def bush(b, r=.7, n=420, col=(.52,.68,.44)):
    P,F=icosphere(2); b.add('foliage',P*[r*.82,r*.62,r*.82]+[0,r*.45,0],F,P[:,:2]*.05+P[:,[2]]*[.03,.02]+.3,tint=(.17,.26,.18),crease=80)
    for i in range(n):
        z=1-1.55*(i+.5)/n; a=i*2.39996; s=math.sqrt(max(0,1-z*z)); d=np.array([s*math.sin(a),z,s*math.cos(a)]); k=1+.18*math.sin(a*2.1+z*5); l=rng.uniform(.13,.22); q,f,u=leaf(l,l*.55,.4,.2,1,2); b.add('foliage',xf(q,look(norm(d+rng.normal(0,.6,3)+[0,.3,0])),d*[r,r*.78,r]*k*rng.uniform(.86,1.03)+[0,r*.45,0]),f,u,tint=jitter(col,.22),crease=80)

def shrub(b, n=520, col=(.52,.63,.38)):
    # ledge scrub: several uneven lobes on woody stems, spilling outward (+Z) over the rock edge
    L=[(np.array(c),np.array(e)) for c,e in (((0,.34,-.05),(.46,.36,.42)),((.42,.22,.12),(.34,.24,.30)),((-.40,.26,.05),(.36,.30,.30)),((.10,.06,.46),(.34,.20,.30)),((-.22,-.16,.62),(.22,.24,.16)),((.30,-.10,.58),(.18,.20,.14)))]
    from greenhouse import rod
    for c,e in L: rod(b,'bark',[(0,-.12,0),c*[.5,.7,.5]+[0,.03,0],c],.022,5,(.5,.42,.36))
    w=np.array([np.prod(e)**(2/3) for _,e in L]); w=(w/w.sum()*n).astype(int)
    for (c,e),m in zip(L,w):
        for i in range(m):
            z=1-1.8*(i+.5)/m; a=i*2.39996; s=math.sqrt(max(0,1-z*z)); d=np.array([s*math.sin(a),z,s*math.cos(a)]); k=rng.uniform(.62,1.0)*(1+.16*math.sin(a*3.1+z*6)); l=rng.uniform(.09,.17)
            q,f,u=leaf(l,l*.42,.4,.2,1,2); b.add('foliage',xf(q,look(norm(d+rng.normal(0,.7,3)+[0,.35,.15])),d*e*k+c),f,u,tint=jitter(col,.26)*(.55+.45*k),crease=80)

def tuft(b, n=16):
    for i in range(n):
        a=rng.uniform(0,TAU); h=rng.uniform(.10,.24); d=np.array([math.sin(a),0,math.cos(a)]); s=np.array([math.cos(a),0,-math.sin(a)])*.008; o=d*rng.uniform(0,.12); k=rng.uniform(.3,1.0)
        P=[o-s,o+s,o+d*h*k*.35+[0,h*.62,0]+s*.7,o+d*h*k*.35+[0,h*.62,0]-s*.7,o+d*h*k+[0,h,0]]; b.add('foliage',np.array(P),np.array([(0,1,2),(0,2,3),(3,2,4)]),np.array([(0,0),(1,0),(1,.6),(0,.6),(.5,1)]),tint=jitter((.55,.66,.36),.2),crease=80)

def ranges():
    """far summits rising through the cloud sea: polar heightfield, ridged"""
    b=Builder(); nA,nR=1080,84; A=np.arange(nA)*TAU/nA; r=np.geomspace(420,1900,nR); X=np.stack(np.broadcast_arrays(np.sin(A)[None]*r[:,None],0*r[:,None],np.cos(A)[None]*r[:,None]),-1)
    q=X/330; h=ridged(q+fbm(q*1.7,3,5)[...,None]*.28,6,41,.52); m=np.clip(fbm(X/800,2,8)*1.6+.35,0,1); u=np.clip((r-430)/500,0,1)[:,None]; H=-150+(np.clip(h,-.2,1)+.2)*260*m*u+40*u*fbm(q*3.1,4,9)
    X[...,1]=H; F=grid_faces(nR,nA,True); P=X.reshape(-1,3); n1=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); F=F if n1[1]>0 else F[:,::-1]
    keep=(P[F][:,:,1].max(1)>-75); b.add('mountain',P,F[keep],P[:,[0,2]],crease=180); return b

def build(b, meta):
    cx,cz,rx,rz=PLAT; P=pinnacle(b,cx,cz,rx,rz,G0-.15,-66,520,150,.42,1); cap(b,P[0],cx,cz,G0,26,.16,21)
    e=np.array(meta['bridge_end']); d=np.array(meta['bridge_dir']); c=e+d*5.2; Q=pinnacle(b,c[0],c[2],6.0,6.6,G0-.15,-66,240,120,.75,2,.75); cap(b,Q[0],c[0],c[2],G0,14,.12,22)
    # paved approach laid through the ward
    z0,z1=20.0,meta['gate_z']-1.4; P2=np.array([(x,G0+.19,z) for z in np.linspace(z0,z1,7) for x in (-1.7,-.6,.6,1.7)]); F2=grid_faces(7,4); n1=np.cross(P2[F2[0][1]]-P2[F2[0][0]],P2[F2[0][2]]-P2[F2[0][0]]); b.add('paving',P2,F2 if n1[1]>0 else F2[:,::-1],P2[:,[0,2]]); Pk,Fk,_=box((0,G0+.06,z1+.05),(3.44,.30,.16),.02); b.add('trim',Pk,Fk,tess=.8)            # stone kerb between the gate floor and the ward path
    # beyond the bridge the road opens into a small paved circle around a wayside star
    keepP=P; pv=c+d*.4; pv[1]=G0; A=np.linspace(0,TAU,37)[:-1]; rr=[0.01,.8,1.6,2.35]; P3=np.array([pv+[math.sin(t)*r,.10,math.cos(t)*r] for r in rr for t in A]); F3=grid_faces(4,36,True); n1=np.cross(P3[F3[40][1]]-P3[F3[40][0]],P3[F3[40][2]]-P3[F3[40][0]]); b.add('paving',P3,F3 if n1[1]>0 else F3[:,::-1],P3[:,[0,2]])
    kb=[pv+[math.sin(t)*2.40,.10,math.cos(t)*2.40] for t in A]; from greenhouse import rod; rod(b,'trim',kb,.10,8,closed=True)
    sd=np.cross(d,(0,1,0)); w0=e-d*.4; P4=np.array([w0*[1,0,1]+d*s+sd*q+[0,G0+.12,0] for s in np.linspace(0,np.linalg.norm((pv-w0)[[0,2]])-1.2,8) for q in (-1.35,-.45,.45,1.35)]); F4=grid_faces(8,4); n1=np.cross(P4[1]-P4[0],P4[4]-P4[0]); b.add('paving',P4,F4 if np.cross(P4[F4[0][1]]-P4[F4[0][0]],P4[F4[0][2]]-P4[F4[0][0]])[1]>0 else F4[:,::-1],np.array([(s*.9,q) for s in range(8) for q in (0,.9,1.8,2.7)]))
    for (r0,h0,h1) in ((.62,0,.22),(.46,.22,.42)): P,F,U=lathe([(r0,h0),(r0,h1-.04),(r0-.04,h1),(0,h1)],8); b.add('trim',P+pv+[0,.10,0],F,U,crease=20)
    P,F,U=lathe([(.24,.42),(.25,.52),(.17,.62),(.14,1.75),(.17,1.82),(.24,1.92),(.25,2.02),(0,2.04)],16,cum=True); b.add('trim',P+pv+[0,.10,0],F,U,crease=30)
    P,F=star_solid(.34,.15,.11); b.add('gold',P@roty(math.atan2(d[0],d[2])+math.pi).T+pv+[0,2.46,0],F,crease=5); P,F,U=lathe([(.05,2.02),(.06,2.08),(.03,2.14),(.03,2.32)],8); b.add('gold',P+pv+[0,.08,0],F,U)
    P=keepP; inst=[]; I=lambda k,p,s,a: inst.append(dict(k=k,p=[float(v) for v in p],s=float(s),a=float(a)))
    taken=[]
    def okay(x,z,g):
        if abs(x)<2.6 and z>8: return False
        if abs(x)<6.8+g*.4 and 6<z<20.5: return False
        if x>6.6 and x<16.8 and -3<z<7.4: return False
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
    J=[(i,j) for i in range(2,95) for j in range(520) if N[i,j,1]>.42]; rng.shuffle(J); outw=lambda p: math.atan2(p[0]-cx,p[2]-cz)
    QJ=np.array([P[i,j] for i,j in J])
    for (i,j) in J[:34]:                                                                                      # scrub grows in runs along a ledge, one big plant and smaller ones beside it
        p=P[i,j]; I('shrub',p-[0,.12,0],rng.uniform(.8,1.25),outw(p)+rng.uniform(-.3,.3)); dd=np.linalg.norm((QJ-p)*[1,2.2,1],axis=1); near=np.flatnonzero((dd>.5)&(dd<2.6))
        for q in rng.permutation(near)[:rng.integers(1,6)]: I('shrub',QJ[q]-[0,.10,0],rng.uniform(.28,.7),outw(QJ[q])+rng.uniform(-.5,.5))
        for q in rng.permutation(near)[:rng.integers(3,9)]: I('tuft',QJ[q]-[0,.02,0],rng.uniform(1.2,2.4),rng.uniform(0,TAU))
    for j in rng.choice(520,46,False): 
        p=P[0,j]*.96+np.array([cx,G0,cz])*.04; 
        if abs(p[0])>3.4 or p[2]<0: I('shrub',(p[0],G0-.06,p[2]),rng.uniform(.5,1.05),outw(p)+rng.uniform(-.6,.6))
    for j in rng.choice(520,520,False)[:260]: p=P[0,j]*.965+np.array([cx,G0,cz])*.035; I('tuft',(p[0],G0-.03,p[2]),rng.uniform(1,2),rng.uniform(0,TAU))
    back=math.atan2(-d[0],-d[2])
    for i in range(9): a=back+math.pi+rng.uniform(-2.2,2.2); r=rng.uniform(3.7,5.1); I('cypress' if i<4 else 'bush',c+[math.sin(a)*r,-.05-c[1]+G0,math.cos(a)*r],rng.uniform(.6,1.0),a)
    for i in range(110): a=back+math.pi+rng.uniform(-2.5,2.5); r=rng.uniform(3.2,5.6); I('tuft',c+[math.sin(a)*r,-.03-c[1]+G0,math.cos(a)*r],rng.uniform(1,2),a)
    protos={}
    for k,f in (('cypress',cypress),('bush',bush),('shrub',shrub),('tuft',tuft)): protos[k]=Builder(); f(protos[k])
    meta['inst']=inst; return protos
