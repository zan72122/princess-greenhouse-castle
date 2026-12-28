"""Glass conservatory: plinth, sockets, ribs, purlins, individually set panes, porch, cupola, beds, staging, lamps."""
from geo import *
from castle import star_solid, urn, jitter, finial, signed, orient_up
rng = np.random.default_rng(777)
R = 6.2; NB = 16; SUB = 4; ND = NB*SUB
Y0, Y1, Y2 = .55, 3.30, 3.62                     # plinth top, wall head, dome springing
RL = 1.35; HD = 6.35; PM = 1.352                 # lantern radius, dome rise, end angle
def rib_ang(i): return (i+.5)*TAU/NB
def dome(t):
    p = t*PM; return R*np.cos(p)**.92, Y2 + HD*np.sin(p)
def dome_eq(n, k=400):
    t=np.linspace(0,1,k); r,y=dome(t); d=np.r_[0,np.cumsum(np.hypot(np.diff(r),np.diff(y)))]; return np.interp(np.linspace(0,d[-1],n),d,t)
T_ROWS = dome_eq(12)
IS = lambda w,d: np.array([(-w/2,-d/2),(w/2,-d/2),(w/2,-d/2+.022),(.013,-d/2+.034),(.013,d/2-.034),(w/2,d/2-.022),(w/2,d/2),(-w/2,d/2),(-w/2,d/2-.022),(-.013,d/2-.034),(-.013,-d/2+.034),(-w/2,-d/2+.022)])   # rolled I-section
GREEN=(.62,.86,.78)

def rod(b, mat, pts, r, n=8, tint=(1,1,1), closed=False, scale=None, crease=60, w=0.0):
    P,F,U=sweep(np.asarray(pts,float),ring(r,n),closed=closed,scale=scale); b.add(mat,P,F,U,tint=tint,crease=crease,w=w)
def bezier(p, n=16):
    p=[np.asarray(q,float) for q in p]; t=np.linspace(0,1,n)[:,None]
    while len(p)>1: p=[a*(1-t)+c*t for a,c in zip(p[:-1],p[1:])]
    return p[0]
def spiral(c, x, y, r0, r1, a0, turns, n=26):
    a=np.linspace(0,1,n); r=r0+(r1-r0)*a**.8; th=a0+turns*TAU*a
    return np.asarray(c)+np.outer(r*np.cos(th),x)+np.outer(r*np.sin(th),y)

def pane(b, q, seed_tint, th=.008, n=1, mat='glass', gap=.012, tilt=.006):
    """one sheet of glass: closed slab, slightly out of plane like hand-puttied glazing. q = 4 corners CCW from outside"""
    q=np.asarray(q,float); c=q.mean(0); e1=norm(q[1]-q[0]); nn=norm(np.cross(q[1]-q[0],q[3]-q[0])); e2=np.cross(nn,e1)
    q=q+norm(c-q)*gap; tl=rng.normal(0,tilt,2); q=q+nn[None]*(((q-c)@e1)*tl[0]+((q-c)@e2)*tl[1])[:,None]
    P=np.vstack([q,q-nn*th]); uv=np.array([(0,0),(1,0),(1,1),(0,1)]*2,float)
    F=np.array([(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]); b.add(mat,P,F,uv,tint=seed_tint,crease=10,w=float(rng.random()))
def ptint(): return tuple(np.clip(np.array([.94,.985,.965])+rng.uniform(-.035,.02,3),0,1))

DOOR_BAY = 0                                      # bay between rib NB-1 and rib 0 faces the front
def shell(b):
    # plinth with moulded base and cap, interrupted at the door
    g=rib_ang(0); A=np.linspace(g,TAU-g,180)
    sec=np.array([(-.22,0),(.30,0),(.30,.10),(.24,.16),(.24,.42),(.30,.46),(.30,.53),(.26,.55),(-.24,.55),(-.24,.48),(-.20,.44)]); k=len(sec)
    P=np.array([[math.sin(a)*(R+s[0]),s[1],math.cos(a)*(R+s[0])] for a in A for s in sec]); F=grid_faces(len(A),k,True); F=F if signed(P,F)>0 else F[:,::-1]
    t=tri_simple(sec); o=(len(A)-1)*k; F=np.vstack([F[:,[0,1,2]],F[:,[0,2,3]],t,t[:,::-1]+o]); b.add('trim',P,F,np.array([(a*R,s[1]) for a in A for s in sec]),crease=30,tess=.7)
    # cast sockets carry each rib foot; the rib is one bent member from socket to cupola ring
    tt=np.r_[T_ROWS]; tt=np.unique(np.r_[np.linspace(0,1,34)]); rr,yy=dome(tt)
    for i in range(NB):
        a=rib_ang(i); M=roty(a); 
        P,F,_=box((0,Y0+.05,R+.01),(.30,.10,.34),.02); b.add('iron_gh',P@M.T,F,tint=GREEN); P,F,U=lathe([(.13,0),(.14,.04),(.095,.10),(.085,.26),(.11,.29),(.11,.33),(.08,.36)],12); b.add('iron_gh',xf(P,M,polar(a,R,Y0+.1)),F,U,tint=GREEN)
        for (dx,dz) in ((-.11,-.12),(.11,-.12),(-.11,.12),(.11,.12)): P,F,U=lathe([(.02,0),(.02,.02),(0,.024)],6); b.add('iron_gh',xf(P+[dx,Y0+.1,R+.01+dz],M),F,U,tint=GREEN)
        path=[(0,y,R) for y in np.linspace(Y0+.1,Y2-.05,8)]+[(0,y,r) for r,y in zip(rr,yy)]; path=np.array(path)@M.T
        up=norm(np.array([math.cos(a),0,-math.sin(a)])); P,F,U=sweep(path,IS(.075,.17)[:, ::-1]*[1,1],up=up); F=F if signed(P,F)>0 else F[:,::-1]; b.add('iron_gh',P,F,U,crease=25,tint=GREEN)
        for y in (1.9,): P,F,U=lathe([(.05,-.06),(.115,-.04),(.125,0),(.115,.04),(.05,.06)],12); b.add('gold',xf(P,M,polar(a,R,y)),F,U)
        # spandrel scroll bracket inside, tying post to purlin
        rb=R-.062; at=lambda s,y: polar(a+s/rb,rb,Y1+y)                                                       # quadrant brackets in the plane of the wall: post flange to ring-beam soffit
        for sg in (-1,1):
            q=[at(sg*(.03+.50*(1-math.cos(t))),-.56+.57*math.sin(t)) for t in np.linspace(0,math.pi/2,14)]; rod(b,'iron_gh',q,.017,6,GREEN)
            w=[at(sg*(.165+ (.095*(1-k/22)+.012)*math.cos(.9+k*.36)),-.135+(.095*(1-k/22)+.012)*math.sin(.9+k*.36)) for k in range(22)]; rod(b,'iron_gh',w,.011,6,GREEN)
            for (s0,y0) in ((.035,-.50),(.50,.0)): P,F=icosphere(1); b.add('gold',P*.026+at(sg*s0,y0-.01),F,None)
        P,F=star_solid(.075,.034,.03); b.add('gold',xf(P,roty(a),polar(a,R+.10,Y1+.16)),F,crease=5)
    # ring beam with moulded gutter and cresting
    P,F,U=lathe([(R-.10,Y1),(R+.09,Y1),(R+.11,Y1+.05),(R+.10,Y1+.20),(R+.22,Y1+.27),(R+.25,Y1+.36),(R+.215,Y1+.36),(R+.19,Y1+.29),(R+.04,Y1+.27),(R+.02,Y2+.02),(R-.10,Y2+.02),(R-.10,Y1)],128,cum=True); b.add('iron_gh',P,F,U,crease=28,tint=GREEN)
    for i in range(ND*2):
        a=TAU*(i+.5)/(ND*2); c=polar(a,R+.225,Y1+.36); big=i%4==1
        P,F,U=lathe([(.012,0),(.012,.05),(.03,.075),(.012,.10),(.010,.13),(.026,.17),(0,.24 if not big else .30)],6); b.add('gold' if big else 'iron_gh',P*(1.25 if big else 1)+c,F,U,tint=(1,1,1) if big else GREEN)
    # wall glazing: 4 lights per bay, transom, fanlight tracery above
    yt=2.50; rows=[Y0+.10,1.22,1.86,yt]
    for bay in range(NB):
        if bay==DOOR_BAY: continue
        a0=rib_ang(bay-1); da=TAU/ND; W=cyl_map((0,0,0),R)
        for s in range(SUB+1):
            if 0<s<SUB: a=a0+da*s; P,F,_=box((0,(Y0+Y1)/2,R),(.035,Y1-Y0,.06),.006); b.add('iron_gh',P@roty(a).T,F,tint=GREEN)
        for y,h in ((Y0+.05,.10),(1.22,.03),(1.86,.03),(yt,.075),(Y1-.02,.05)): 
            for s in range(SUB):
                a=a0+da*(s+.5); ch=2*R*math.sin(da/2); P,F,_=box((0,y,R*math.cos(da/2)),(ch,h,.05 if h<.07 else .075),.006); b.add('iron_gh',P@roty(a).T,F,tint=GREEN)
        for s in range(SUB):
            A,B2=polar(a0+da*s,R),polar(a0+da*(s+1),R)
            for lo,hi in zip(rows[:-1],rows[1:]): pane(b,[A+[0,lo,0],B2+[0,lo,0],B2+[0,hi,0],A+[0,hi,0]],ptint())
            pane(b,[A+[0,yt+.03,0],B2+[0,yt+.03,0],B2+[0,Y1-.03,0],A+[0,Y1-.03,0]],ptint())
        u0=a0*R; ub=TAU/NB*R; cu=u0+ub/2                                                                      # fanlight: half-round with radial bars
        for rad in (ub*.46,ub*.26): rod(b,'iron_gh',W(cu+rad*np.cos(np.linspace(0,math.pi,17)),yt+.02+np.linspace(0,1,17)*0+np.sin(np.linspace(0,math.pi,17))*min(rad,.70)*(1 if rad>.9 else .72),np.full(17,.0)),.014,6,GREEN)
        for th in np.linspace(0,math.pi,7)[1:-1]: 
            r1=ub*.26; P0=W(np.array([cu+.035*math.cos(th),cu+r1*math.cos(th)]),np.array([yt+.03+.035*math.sin(th),yt+.02+r1*.72*math.sin(th)]),np.zeros(2)); rod(b,'iron_gh',P0,.009,5,GREEN)
        P,F=star_solid(.07,.032,.025); a=cu/R; b.add('gold',xf(P,roty(a),polar(a,R+.03,yt+.055)),F,crease=5)
    # dome glazing bars, purlins, tie rods
    tb=np.linspace(0,1,30); rb,yb=dome(tb)
    for i in range(ND):
        if i%SUB==SUB//2: continue
        a=TAU*i/ND; rq,yq=dome(np.linspace(0,1 if i%2==0 else T_ROWS[-2],30)+(np.linspace(0,.006,30) if i%2 else 0)); pts=np.array([(0,y,r) for r,y in zip(rq,yq)])@roty(a).T; P,F,U=sweep(pts,rect(.028,.05),up=norm(np.array([math.cos(a),0,-math.sin(a)]))); F=F if signed(P,F)>0 else F[:,::-1]; b.add('iron_gh',P,F,U,crease=20,tint=GREEN)
    for j,t in enumerate(T_ROWS[1:-1],1):
        r,y=dome(t); main=j in (3,6,9)
        rod(b,'iron_gh',[(math.sin(a)*(r-.02),y,math.cos(a)*(r-.02)) for a in np.linspace(0,TAU,ND+1)[:-1]],.034 if main or j==len(T_ROWS)-2 else .015,8 if main else 5,GREEN,closed=True)
    # panes of the dome; two sit ajar as ridge vents
    vents={(10,9),(38,9),(54,9)}
    for i in range(ND):
        a0,a1=TAU*i/ND,TAU*(i+1)/ND
        for j in range(len(T_ROWS)-1):
            if j==len(T_ROWS)-2 and i%2==1: continue
            aa1=TAU*(i+2)/ND if j==len(T_ROWS)-2 else a1
            (r0,y0),(r1,y1)=dome(T_ROWS[j]),dome(T_ROWS[j+1]); q=np.array([polar(a0,r0,y0),polar(aa1,r0,y0),polar(aa1,r1,y1),polar(a0,r1,y1)])
            if (i,j) in vents:
                hinge=(q[2]+q[3])/2; ax=norm(q[2]-q[3]); ang=-.5; K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); Rm=np.eye(3)+math.sin(ang)*K+(1-math.cos(ang))*K@K
                old=(q[0]+q[1])/2; q=(q-hinge)@Rm.T+hinge; new=(q[0]+q[1])/2
                if np.dot(new-old,polar((a0+aa1)/2,1))<0: q=(q-hinge)@Rm@Rm+hinge; new=(q[0]+q[1])/2
                rod(b,'iron_gh',[old,new],.010,6,GREEN); 
                for m,n in ((0,1),(1,2),(2,3),(3,0)): rod(b,'iron_gh',[q[m],q[n]],.016,6,GREEN)
            pane(b,q,ptint())
    # cupola: ring, posts, glazed drum, scaled ogee cap, finial
    rl,yl=dome(1.0); yc=yl-.02
    P,F,U=lathe([(RL-.14,yc-.10),(RL+.02,yc-.12),(RL+.14,yc-.04),(RL+.16,yc+.06),(RL+.05,yc+.12),(RL+.04,yc+.26),(RL-.10,yc+.26),(RL-.14,yc-.10)],48,cum=True); b.add('iron_gh',P,F,U,crease=28,tint=GREEN)
    n=8; yd=yc+1.32
    for i in range(n):
        a=TAU*(i+.5)/n; P,F,U=lathe([(.055,0),(.06,.05),(.038,.09),(.034,.9),(.06,.97),(.06,1.06)],10); b.add('iron_gh',P+polar(a,RL-.03,yc+.26),F,U,tint=GREEN)
        A,B2=polar(a,RL-.03),polar(a+TAU/n,RL-.03); m=(A+B2)/2
        for q0,q1 in ((A,m),(m,B2)): pane(b,[q0+[0,yc+.28,0],q1+[0,yc+.28,0],q1+[0,yd-.06,0],q0+[0,yd-.06,0]],ptint())
        rod(b,'iron_gh',[m+[0,yc+.26,0],m+[0,yd,0]],.014,6,GREEN); rod(b,'iron_gh',[A+[0,yc+.98,0],B2+[0,yc+.98,0]],.012,6,GREEN)
    P,F,U=lathe([(RL-.16,yd-.04),(RL+.02,yd-.05),(RL+.10,yd+.02),(RL+.24,yd+.10),(RL+.26,yd+.17),(RL+.12,yd+.20)],48,cum=True); b.add('iron_gh',P,F,U,crease=28,tint=GREEN)
    og=[(RL+.14,yd+.18),(RL*.98,yd+.34),(RL*.86,yd+.62),(RL*.66,yd+.88),(RL*.42,yd+1.08),(RL*.22,yd+1.26),(RL*.12,yd+1.46),(.09,yd+1.72)]
    ob=np.array(og); tq=np.linspace(0,1,24); s=np.linspace(0,1,len(og)); prof=np.c_[np.interp(tq,s,ob[:,0]),np.interp(tq,s,ob[:,1])]
    prof[1:-1]=(prof[:-2]+prof[1:-1]*2+prof[2:])/4
    P,F,U=lathe(prof,40,cum=True); b.add('copper',P,F,U,crease=60); b.add('copper',P*[.97,1,.97]-[0,.02,0],F[:,::-1],U,crease=60)
    for i in range(16): a=TAU*(i+.5)/16; rod(b,'gold' if i%2==0 else 'copper',[polar(a,r+.012,y+.01) for r,y in prof[1:]],.024 if i%2==0 else .014,6)
    finial(b,(0,yd+1.70,0),.98); return float(yd+1.70)

# ---------------------------------------------------------------- porch and doors
ZP=8.05; WD=2.42; HW=2.62
def door_frame_arch(): return arch_outline(2.10,2.95,'round',12,0,0)
def porch(b):
    x=WD/2; zi=R*math.cos(rib_ang(0)); F0=flat_map((0,0,ZP),(1,0,0)); rv=x; ys=HW
    for sg in (-1,1):                                                                                         # low walls, posts, side lights
        P,F,_=box((sg*(x+.04),.275,(zi+ZP)/2+.1),(.34,.55,ZP-zi-.02),.03); b.add('trim',P,F,tess=.6); P,F,_=box((sg*(x+.04),.53,(zi+ZP)/2+.1),(.44,.08,ZP-zi+.06),.02); b.add('trim',P,F,tess=.6)
        for z in (ZP,): 
            P,F,_=box((sg*x,(ys+.55)/2+.1,z),(.12,ys-.55+.2,.14),.015); b.add('iron_gh',P,F,tint=GREEN); P,F,U=lathe([(.12,0),(.13,.05),(.09,.1),(.085,.24),(.11,.28)],12); b.add('iron_gh',P+[sg*x,.55,z],F,U,tint=GREEN)
            P,F,U=lathe([(.07,0),(.12,.03),(.12,.07),(.06,.10),(.05,.16),(.10,.24),(.105,.31),(.05,.40),(.02,.46),(0,.62)],12,cum=True); b.add('gold',P+[sg*x,ys+.18,z+.0],F,U)
        zs=np.linspace(zi+.03,ZP-.06,4)
        for z in zs[1:-1]: P,F,_=box((sg*x,(ys+.55)/2,z),(.05,ys-.55,.035),.006); b.add('iron_gh',P,F,tint=GREEN)
        for y,h in ((.60,.08),(1.22,.03),(1.86,.03),(2.5,.06),(ys,.12)): P,F,_=box((sg*x,y,(zi+ZP)/2),(.07,h,ZP-zi),.008); b.add('iron_gh',P,F,tint=GREEN)
        for z0,z1 in zip(zs[:-1],zs[1:]):
            for lo,hi in ((.62,1.22),(1.22,1.86),(1.86,2.5),(2.52,ys-.04)):
                q=[(sg*x,lo,z1),(sg*x,lo,z0),(sg*x,hi,z0),(sg*x,hi,z1)]; pane(b,q if sg>0 else [q[1],q[0],q[3],q[2]],ptint())
    A=np.linspace(0,math.pi,13); vz=np.linspace(zi-.62,ZP,5)                                                  # barrel vault: hoops, bars, curved run of panes
    for z in vz[1:]: rod(b,'iron_gh',[(rv*math.cos(a),ys+rv*math.sin(a)*.92,z) for a in A],.035 if z in (vz[-1],) else .02,8,GREEN)
    def zcut(a):                                                                                              # vault dies into the dome where it meets it
        y=ys+rv*math.sin(a)*.92; xx=rv*math.cos(a); 
        rr=R if y<Y2 else dome(min(1,math.asin(min(1,(y-Y2)/HD))/PM))[0]; return math.sqrt(max(rr*rr-xx*xx,0))
    for a in A[1:-1]: rod(b,'iron_gh',[(rv*math.cos(a),ys+rv*math.sin(a)*.92,zcut(a)-.02),(rv*math.cos(a),ys+rv*math.sin(a)*.92,ZP)],.012,6,GREEN)
    for a0,a1 in zip(A[:-1],A[1:]):
        for k in range(3):
            f=lambda a,t: np.array([rv*math.cos(a),ys+rv*math.sin(a)*.92,zcut(a)+(ZP-zcut(a))*t]); pane(b,[f(a0,(k+1)/3),f(a0,k/3),f(a1,k/3),f(a1,(k+1)/3)][::1],ptint(),gap=.008)
    P,F,U=lathe([(.03,0),(.05,.05),(.02,.12),(.05,.2),(0,.34)],8); 
    for z in np.linspace(zi+.5,ZP-.1,5): b.add('gold',P+[0,ys+rv*.92+.02,z],F,U)
    # front arch: door frame, tympanum with star tracery
    da=2.10; o=door_frame_arch(); L=np.array(o); hs=np.array([(x+.02)*math.cos(t) for t in A]),np.array([ys+(rv+.02)*math.sin(t)*.92 for t in A])
    outer=np.vstack([[(-x-.02,0.0),(-da/2-.0,0.0)],L[2:][::-1][:0],]) if False else None
    for sg in (-1,1): P,F,_=box((sg*(da/2+.05),(2.95-1.05)/2,ZP),(.09,2.95-1.05,.13),.012); b.add('iron_gh',P,F,tint=GREEN)
    arc=[(da/2*math.cos(t)*1.045,1.90+da/2*math.sin(t)*1.045,ZP) for t in np.linspace(0,math.pi,25)]; P,F,U=sweep(arc,rect(.13,.09,.012),up=(0,0,1)); F=F if signed(P,F)>0 else F[:,::-1]; b.add('iron_gh',P,F,U,crease=25,tint=GREEN)
    for t in np.linspace(0,math.pi,13)[1:-1]:
        r0=da/2*1.09; c,s=math.cos(t),math.sin(t); p=np.array([r0*c,1.90+r0*s]); 
        k=1.0
        while (k*c*r0/rv)**2+(max(0,1.90+k*r0*s-ys)/(.92*rv))**2<1 and k<3 and abs(k*c*r0)<rv: k+=.01
        if k>1.03: rod(b,'iron_gh',[(p[0],p[1],ZP),(k*c*r0,1.90+k*r0*s,ZP)],.011,5,GREEN)
    out=[( rv*.985*math.cos(t),ys+rv*.985*math.sin(t)*.92) for t in np.linspace(0,math.pi,25)]; ip=[(da/2*1.05*math.cos(t),1.90+da/2*1.05*math.sin(t)) for t in np.linspace(0,math.pi,25)]
    P=np.array([(p[0],p[1],ZP+.002) for p in out]+[(p[0],p[1],ZP+.002) for p in ip]); F=np.array([(i,i+1,25+i+1,25+i) for i in range(24)]); n1=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); F=F if n1[2]>0 else F[:,::-1]
    uv=np.array([(i/2%1.0001,1.) for i in range(25)]+[(i/2%1.0001,0.) for i in range(25)]); b.add('glass',P,F,uv*.6+.2,tint=(.93,.98,.96),crease=60,w=.3); b.add('glass',P-[0,0,.008],F[:,::-1],uv*.6+.2,tint=(.93,.98,.96),crease=60,w=.3)
    P,F=star_solid(.24,.105,.07); b.add('gold',P+[0,3.27,ZP+.06],F,crease=5); rod(b,'gold',[(0,3.27,ZP),(0,3.27,ZP+.05)],.05,8)
    P,F,_=box((0,.012,ZP),(da+.1,.03,.24),.008); b.add('gold',P,F,tint=(.85,.8,.75))                           # worn brass threshold
    P,F,_=box((0,-.03,ZP+.42),(3.3,.10,.95),.02); b.add('trim',P,F)

def door_leaf(b, sg):
    """leaf modelled around its hinge line (x=0), closing toward x=-sg*1.05 ; sg=+1 right leaf"""
    w=1.035; m=-sg; o=arch_outline(2.07,2.92,'round',14,0,.03); L=np.array(o); half=[p for p in L if p[0]*m<=1e-6]   # half arch in door space
    X=lambda x: x                                                                                              # door space x in [-1.035,1.035]; hinge at sg*1.035
    prof=lambda y: math.sqrt(max(0,1.035**2-max(0,y-(.03+2.92-1.035))**2))
    ys=1.915; T=(lambda P: np.asarray(P,float)-[sg*1.035,0,0])
    def stile(x,y0,y1,sx=.07,sz=.05): P,F,_=box((x,(y0+y1)/2,0),(sx,y1-y0,sz),.008); b.add('iron_gh',T(P),F,tint=GREEN)
    stile(sg*1.0,.03,ys); stile(sg*.035,.03,2.93)
    arc=[(1.0*math.cos(t)*sg,ys+1.0*math.sin(t),0) for t in np.linspace(0,math.pi/2-.03,14)]; P,F,U=sweep(arc,rect(.05,.07,.008),up=(0,0,1)); F=F if signed(P,F)>0 else F[:,::-1]; b.add('iron_gh',T(P),F,U,crease=25,tint=GREEN)
    def rail(y,h): x1=prof(y); P,F,_=box((sg*x1/2,y,0),(x1,h,.045),.006); b.add('iron_gh',T(P),F,tint=GREEN)
    for y,h in ((.10,.14),(.62,.07),(1.27,.03),(1.92,.05)): rail(y,h)
    P,F,_=box((sg*.52,.36,0),(.92,.46,.018),.004); b.add('iron_gh',T(P),F,tint=GREEN)
    for z in (.02,-.02): P,F,_=box((sg*.52,.36,z),(.70,.28,.018),.012); b.add('iron_gh',T(P),F,tint=GREEN)
    P=[]; stile(sg*.52,.62,1.92,.03,.035)
    for (x0,x1) in ((.07,.505),(.535,.965)):
        for (y0,y1) in ((.655,1.255),(1.285,1.895)): 
            a,c=(x0,x1) if sg>0 else (-x1,-x0); pane(b,T([(a,y0,.004),(c,y0,.004),(c,y1,.004),(a,y1,.004)]),ptint(),mat='glass')
    q=[(.07,1.945)]+[(prof(y)-.07,y) for y in np.linspace(1.945,2.80,9)]+[(.07,2.85)]; q=np.array(q)*[sg,1]; q=q if .5*np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1])>0 else q[::-1]
    P,F,_=extrude([q],-.004,.004); b.add('glass',T(P),F,np.clip((P[:,:2]*[sg,1]-[0,1.9]),0,1),tint=(.94,.98,.96),crease=10,w=.6)
    for t in (.55,1.05): rod(b,'iron_gh',T([(0.04*sg,ys+.02,0),(sg*.95*math.cos(t),ys+.95*math.sin(t),0)]),.010,5,GREEN)
    P,F=star_solid(.10,.045,.035); 
    for z in (.03,-.03): b.add('gold',T(P+[sg*.52,1.27,z]),F,crease=5)
    for z,s2 in ((.055,1),(-.055,-1)):                                                                        # lever handles on both faces
        P,F,_=box((sg*.085,1.05,z*.55),(.045,.22,.012),.004); b.add('gold',T(P),F); rod(b,'gold',T([(sg*.085,1.08,z*.5),(sg*.085,1.08,z),(sg*.10,1.08,z*1.12),(sg*.20,1.075,z*1.12)]),.011,8)
    for y in (.32,1.10,1.75): rod(b,'gold',T([(sg*1.035,y-.06,.025),(sg*1.035,y+.06,.025)]),.018,10); 

# ---------------------------------------------------------------- lamps
def lamp(b, c, a, s=1.0, hang=False):
    M=roty(a); c=np.asarray(c,float); D=(.42,.52,.56)
    def ad(mat,P,F,U=None,**k): b.add(mat,xf(np.asarray(P)*s,M,c),F,U,**k)
    P,F,_=box((0,.04,0),(.42,.08,.42),.015); ad('trim',P,F)
    P,F,U=lathe([(.17,.08),(.18,.13),(.13,.17),(.12,.21),(.155,.28),(.15,.36),(.08,.46),(.06,.52),(.075,.55),(.05,.59),(.043,.62),(.036,1.52),(.06,1.55),(.068,1.59),(.045,1.63),(.04,1.70),(.085,1.76),(.10,1.80),(.02,1.82)],14,cum=True); ad('iron_lamp',P,F,U,tint=D)
    for i in range(6): t=TAU*i/6; rod(b,'iron_lamp',xf(np.array([(math.sin(t)*.040,.64,math.cos(t)*.040),(math.sin(t)*.034,1.50,math.cos(t)*.034)])*s,M,c),.008*s,5,D)
    rod(b,'iron_lamp',xf(np.array([(-.22,1.47,0),(.22,1.47,0)])*s,M,c),.011*s,8,D)
    for sg in (-1,1): 
        P,F,U=lathe([(0,-.03),(.024,0),(0,.03)],8); ad('gold',P+[sg*.23,1.47,0],F,U); rod(b,'iron_lamp',xf(spiral((sg*.10,1.40,0),(sg,0,0),(0,-1,0),.075,.015,2.6,-1.2,18)*s,M,c),.008*s,5,D)
    lantern(b,c,M,s,D)
    return (c+np.array([0,2.07,0])*s).tolist()

def lantern(b,c,M,s,D):
    def ad(mat,P,F,U=None,**k): b.add(mat,xf(np.asarray(P)*s,M,c),F,U,**k)
    # hexagonal lantern: glazed tapered cage standing on the capital, vented roof
    y0,y1=1.84,2.24; r0,r1=.115,.175; H=[TAU*i/6 for i in range(6)]
    P,F,U=lathe([(.05,1.80),(.13,1.82),(.135,1.845),(.0,1.85)],6); ad('iron_lamp',P,F,U,crease=20,tint=D)
    for t0 in H:
        t1=t0+TAU/6; p=lambda t,r,y: np.array([math.sin(t)*r,y,math.cos(t)*r]); rod(b,'iron_lamp',xf(np.array([p(t0,r0+.006,y0),p(t0,r1+.006,y1)])*s,M,c),.010*s,6,D); rod(b,'iron_lamp',xf(np.array([p(t0,r1+.006,y1),p(t1,r1+.006,y1)])*s,M,c),.012*s,6,D); rod(b,'iron_lamp',xf(np.array([p(t0,r0+.006,y0+.005),p(t1,r0+.006,y0+.005)])*s,M,c),.010*s,6,D)
        q=np.array([p(t0,r0,y0),p(t1,r0,y0),p(t1,r1,y1),p(t0,r1,y1)]); ad('lampglass',np.vstack([q,q*[.97,1,.97]]),np.array([(0,1,2,3),(7,6,5,4)]),np.array([(0,0),(1,0),(1,1),(0,1)]*2),crease=10)
    P,F,U=lathe([(.15,2.23),(.225,2.245),(.225,2.265),(.14,2.37),(.075,2.42),(.075,2.46),(.10,2.475),(.05,2.53),(.018,2.56),(0,2.62)],6,cum=True); ad('iron_lamp',P,F,U,crease=20,tint=D)
    P,F=star_solid(.055,.025,.02); ad('gold',P+[0,2.665,0],F,crease=5)
    P,F,U=lathe([(.045,1.85),(.045,1.88),(.028,1.89),(.026,1.99),(0,1.995)],12); ad('wax',P,F,U); rod(b,'iron_dark',xf(np.array([(0,1.99,0),(.003,2.02,0)])*s,M,c),.004*s,4)

def wall_lantern(b, c, out, s=1.25):
    """wrought bracket bolted to masonry, lantern hung from its eye"""
    c=np.asarray(c,float); o=norm(out); D=(.42,.52,.56); reach=.38*s; wallp=c-o*reach; side=np.cross((0,1,0),o); top=c+[0,.42*s,0]
    P,F,_=box((0,.30*s,0),(.12*s,.62*s,.03*s),.008); b.add('iron_lamp',xf(P,look(o),wallp),F,tint=D)
    rod(b,'iron_lamp',bezier([wallp+[0,.05*s,0],wallp+o*.10*s+[0,.45*s,0],top+o*.02+[0,.16*s,0],top],16),.016*s,7,D); rod(b,'iron_lamp',spiral(wallp+o*.15*s+[0,.24*s,0],o,np.array([0,1.,0]),.12*s,.02*s,-2.4,1.3),.010*s,6,D)
    lantern(b,c-np.array([0,2.07,0])*s,np.eye(3),s,D); rod(b,'iron_lamp',[c+[0,.55*s,0]-[0,0,0],top],.008*s,6,D)

# ---------------------------------------------------------------- planting
def leaf(L, Wd, bend=.5, fold=.25, nx=2, ny=4, tip=1.6, wave=0.0):
    """curved leaf blade: midrib along +z, up +y"""
    P=[];U=[]
    for j in range(ny+1):
        t=j/ny; w=Wd*(math.sin(math.pi*min(1,(t*.93+.05))**.8)**.9)*(1-.15*t)*(1 if j<ny else .05); ang=-bend*t; zz=L*(math.sin(bend*t)/bend if bend else t); yy=-L*(1-math.cos(bend*t))/bend if bend else 0
        for i in range(nx+1): s=i/nx*2-1; P.append((s*w/2,yy+abs(s)*w*fold+wave*math.sin(t*9+s*2)*w,zz)); U.append((i/nx,t))
    P=np.array(P); F=grid_faces(ny+1,nx+1); n=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][3]]-P[F[0][0]]); F=F if n[1]>0 else F[:,::-1]; return P,F,np.array(U)
def look(d, up=(0,1,0)):
    z=norm(d); x=np.cross(up,z); x=norm(x) if np.linalg.norm(x)>1e-5 else np.array([1.,0,0]); return np.stack([x,np.cross(z,x),z],1)
GREENS=[(.55,.78,.42),(.45,.70,.40),(.62,.84,.46),(.40,.64,.42),(.52,.74,.52)]

def star_plant(b, FL, c, h=.42, heads=4, spread=.22, s=1.0):
    c=np.asarray(c,float); g=np.array(GREENS[rng.integers(5)]); ph=rng.uniform(0,TAU)
    for i in range(rng.integers(6,9)):
        a=ph+i*2.399; L=rng.uniform(.17,.30)*s; P,F,U=leaf(L,L*.42,rng.uniform(.6,1.2),.22,2,4); M=roty(a)@rotx(-rng.uniform(.25,.8)); b.add('leaf',xf(P,M,c+[0,.015,0]),F,U,tint=jitter(g,.12),crease=80)
    for k in range(heads):
        a=ph+k*TAU/heads+rng.uniform(-.4,.4); hh=h*rng.uniform(.72,1.15)*s; r=spread*rng.uniform(.4,1)*s; tip=c+[math.sin(a)*r,hh,math.cos(a)*r]; pts=bezier([c,c+[math.sin(a)*r*.15,hh*.6,math.cos(a)*r*.15],tip],8)
        rod(b,'leaf',pts,.0065*s,5,tint=jitter(g*.85,.05),scale=np.linspace(1.25,.75,8))
        for t in (3,5): q=pts[t]; aa=a+rng.uniform(-2,2); P,F,U=leaf(.11*s,.045*s,.8,.2,2,3); b.add('leaf',xf(P,roty(aa)@rotx(-.5),q),F,U,tint=jitter(g,.12),crease=80)
        d=norm(np.array([math.sin(a)*.75,rng.uniform(.45,1.1),math.cos(a)*.75])); FL.append(dict(p=tip.tolist(),d=d.tolist(),s=float(rng.uniform(.085,.125)*s),r=float(rng.random()),k=0))

def fern(b,c,s=1.0,n=9):
    c=np.asarray(c,float)
    for i in range(n):
        a=i*2.399+rng.uniform(-.3,.3); L=s*rng.uniform(.75,1.1); d=np.array([math.sin(a),0,math.cos(a)]); pts=bezier([c,c+d*L*.35+[0,L*.55,0],c+d*L*.95+[0,L*rng.uniform(.05,.35),0]],10); rod(b,'leaf',pts,.006*s,4,tint=(.45,.6,.3),scale=np.linspace(1,.3,10)); side=np.cross(d,(0,1,0)); g=jitter(GREENS[rng.integers(5)],.1)
        for j in range(1,10):
            for sg in (-1,1): t=norm(pts[min(9,j)]-pts[j-1]); l=.17*s*math.sin(math.pi*(j/10*.85+.12)); P,F,U=leaf(l,l*.32,.5,.1,1,2); b.add('leaf',xf(P,look(side*sg+t*.55-[0,.15,0]),pts[j]),F,U,tint=g,crease=80)

def ivy(b,pts,every=.09,size=.075,mat='leaf',out=None,spread=.05,gs=GREENS):
    pts=np.asarray(pts,float); rod(b,mat,pts,.008,5,tint=(.55,.45,.35),scale=np.linspace(1.2,.4,len(pts))); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    for q in np.arange(.05,d[-1],every):
        p=np.array([np.interp(q,d,pts[:,k]) for k in range(3)]); o=norm(rng.normal(0,1,3)*[1,.5,1]+(np.asarray(out)*1.4 if out is not None else 0)); s=size*rng.uniform(.6,1.25); P,F,U=leaf(s,s*.85,.5,.18,2,2); q2=p+o*spread*(.25+.75*rng.random()); b.add(mat,xf(P,look(norm(o+[0,-.5,0]),(0,1,0)),q2),F,U,tint=jitter(gs[rng.integers(len(gs))],.15),crease=80); rod(b,mat,[p,q2+(q2-p)*.1],.0022,3,tint=(.5,.6,.35))

def pot(b,c,r=.11,h=.17,mat='terracotta',tint=(1,1,1)):
    P,F,U=lathe([(0,0),(r*.68,0),(r*.92,h*.78),(r*1.02,h*.78),(r*1.06,h*.82),(r*1.06,h),(r*.93,h),(r*.90,h*.86),(0,h*.86)],16,cum=True); b.add(mat,P+np.asarray(c),F[:-16] if False else F,U,crease=32,tint=tint)
    P,F,U=lathe([(r*.91,h*.88),(0,h*.90)],12); b.add('soil',P+np.asarray(c)+[0,.004,0],F,None)

def bed(b, r0, r1, a0, a1, h, seg, coping=.09):
    """raised stone bed: walls with thickness, coping stones, soil 6cm below the rim"""
    full=abs(a1-a0-TAU)<1e-6; t=.12
    P,F,U=lathe([(r1,-.02),(r1,h-.07)],seg,a0,a1); b.add('trim',P,F,U,tess=.5)
    P,F,U=lathe([(r1-t-.02,h-.07),(r1+.035,h-.07),(r1+.05,h-.05),(r1+.05,h-.015),(r1+.03,h),(r1-t,h),(r1-t-.02,h-.02),(r1-t-.02,h-.10)],seg,a0,a1,cum=True); b.add('trim',P,F,U,crease=30,tess=.5)
    if r0>.05:
        P,F,U=lathe([(r0,-.02),(r0,h-.07)],seg,a0,a1); b.add('trim',P,F[:,::-1],U,tess=.5)
        P,F,U=lathe([(r0+t+.02,h-.07),(r0-.035,h-.07),(r0-.05,h-.05),(r0-.05,h-.015),(r0-.03,h),(r0+t,h),(r0+t+.02,h-.02),(r0+t+.02,h-.10)],seg,a0,a1,cum=True); b.add('trim',P,F[:,::-1],U,crease=30,tess=.5)
    if not full:
        for a,sg in ((a0,-1),(a1,1)):
            c=polar(a,(r0+r1)/2,h/2-.01); P,F,_=box((0,0,0),(t,h,r1-r0+.06),.02); b.add('trim',xf(P,roty(a),c),F,tess=.5)
    rs=np.linspace(r0+(t if r0>.05 else 0),r1-t,5); A=np.linspace(a0,a1,seg+1); P=np.array([polar(a,r,h-.07) for r in rs for a in A]); P[:,1]+=fbm(P*[5,1,5],3,5)*.03+.01; F=grid_faces(5,seg+1); b.add('soil',P,orient_up(P,F),crease=60)

def interior(b, FL):
    rs=np.linspace(0,R-.18,14); n=96; A=np.linspace(0,TAU,n+1); P=np.array([polar(a,r,.02) for r in rs for a in A]); F=grid_faces(14,n+1); b.add('floor_gh',P,orient_up(P,F[n:]) if False else F[:, ::-1],P[:,[0,2]]/(2*(R-.18))+.5)
    bed(b,.0,2.05,0,TAU,.42,64); bed(b,.0,1.12,0,TAU,.86,48)
    g=math.radians; arcs=[(g(17),g(72)),(g(108),g(160)),(g(200),g(252)),(g(288),g(343))]
    for a0,a1 in arcs: bed(b,4.72,R-.24,a0,a1,.42,30)
    for (a0,a1) in arcs:                                                                                      # drifts of star flowers with ferns behind
        for i in range(24):
            for _ in range(20):
                a=rng.uniform(a0+.05,a1-.05); r=rng.uniform(4.95,5.75); p=polar(a,r,.37)
                if all(np.linalg.norm(p-q)>.30 for q in used): break
            used.append(p); star_plant(b,FL,p,h=.36+.28*(r-4.9),heads=int(rng.integers(3,6)),s=rng.uniform(.9,1.2))
        for i in range(3): a=a0+(a1-a0)*(i+.5)/3+rng.uniform(-.06,.06); fern(b,polar(a,5.72,.36),rng.uniform(.6,.85))
    for i in range(20): a=TAU*i/20+rng.uniform(-.1,.1); star_plant(b,FL,polar(a,rng.uniform(1.38,1.78),.37),h=.36,heads=4,s=1.05)
    mother(b,FL); staging(b,FL,math.radians(90)); staging(b,FL,math.radians(270)); bench(b,FL)
    # hanging baskets on chains from the ribs
    for i in range(0,NB,2):
        a=rib_ang(i)+TAU/NB; t=.36; r,y=dome(t); eye=polar(a,r-.150,y); rod(b,'iron_dark',[polar(a,r-.03,y),polar(a,r-.128,y)],.010,6)
        rod(b,'iron_dark',[eye+polar(a,math.cos(q)*.024)+[0,math.sin(q)*.024,0] for q in np.linspace(0,TAU,13)[:-1]],.0065,6,closed=True); top=eye-[0,.030,0]; c=np.array([top[0],2.95 if i%4 else 3.25,top[2]]); 
        P,F,U=lathe([(0,-.17),(.10,-.15),(.18,-.08),(.215,0),(.225,.02),(.20,.02),(.19,-.02),(0,-.03)],16,cum=True); b.add('terracotta',P+c,F,U,tint=(.9,.85,.8))
        for k in range(3): q=c+polar(TAU*k/3,.21,.02); chain(b,q,c+[0,.62,0])
        chain(b,c+[0,.62,0],top); star_plant(b,FL,c+[0,-.02,0],h=.17,heads=4,spread=.2,s=.8)
        for k in range(6): d=polar(TAU*k/6+.3,1); L=rng.uniform(.5,1.0); ivy(b,bezier([c+d*.18,c+d*.34+[0,.05,0],c+d*.36-[0,L,0]],10),.055,.055,out=d)
    for i in (1,2,5,6,9,10,13,14):                                                                            # climbers trained up some ribs
        a=rib_ang(i); n=26; tt=np.linspace(0,1,n); hgt=rng.uniform(3.6,6.4); pts=[]
        for t in tt:
            y=.40+hgt*t; r=R if y<Y2 else dome(math.asin(min(1,(y-Y2)/HD))/PM)[0]; pts.append(polar(a+.10*math.sin(t*15+i)/max(r,1)*1.1,r-.13-.04*math.cos(t*15+i),y))
        ivy(b,pts,.045,.10,out=polar(a,-1),spread=.10)
        for q in range(5): p=pts[rng.integers(8,n)]; FL.append(dict(p=(p-polar(a,.10)).tolist(),d=norm(polar(a,-1)+[0,.2,0]).tolist(),s=.075,r=float(rng.random()),k=0))
used=[]
def chain(b,p,q):
    p,q=np.asarray(p,float),np.asarray(q,float); L=np.linalg.norm(q-p); n=max(2,int(L/.05)); d=(q-p)/L; M=look(d,(1,0,0))
    for i in range(n): c=p+d*L*(i+.5)/n; e=np.array([(math.cos(t)*.012,0,math.sin(t)*.030) for t in np.linspace(0,TAU,9)[:-1]]); P,F,U=sweep(e@rotz(math.pi/2*(i%2)).T,ring(.0035,4),closed=True); b.add('iron_dark',xf(P,M,c),F,U,crease=80)

def mother_(b,FL):
    """the eldest star-flower: braided stems from the upper bed, seven great blooms"""
    base=np.array([0,.80,0]); 
    for k in range(3):
        t=np.linspace(0,1,18); pts=np.c_[np.sin(t*5+k*TAU/3)*.10*(1-t*.6),.78+t*1.55,np.cos(t*5+k*TAU/3)*.10*(1-t*.6)]; rod(b,'bark',pts,.055,9,scale=np.linspace(1.35,.55,18),tint=(.85,.95,.8))
    heads=[]
    for i in range(9):
        a=TAU*i/9*1.0+.2; tier=i%3; h=[2.75,3.25,2.25][tier]+rng.uniform(-.1,.1); r=[.95,.55,1.15][tier]
        s=np.array([math.sin(a)*.05,1.55+.22*tier,math.cos(a)*.05]); tip=polar(a,r,h); pts=bezier([s,s+[0,(h-s[1])*.7,0],polar(a,r*.75,h+.28),tip],16); rod(b,'bark',pts,.026,7,scale=np.linspace(1.3,.6,16),tint=(.75,.95,.7)); heads.append((tip,a,pts))
        for q in range(4):
            p=pts[3+q*3]; aa=a+rng.uniform(-1.6,1.6); L=rng.uniform(.30,.46); P,F,U=leaf(L,L*.45,.9,.2,2,5); b.add('leaf',xf(P,roty(aa)@rotx(-.2),p),F,U,tint=jitter(GREENS[q%5],.1),crease=80)
        FL.append(dict(p=tip.tolist(),d=norm(polar(a,.8)+[0,.55,0]).tolist(),s=[.30,.34,.26][tier],r=float(rng.random()),k=1))
        for q,j in enumerate((8,11,14)):                                                                       # trailing sprays, the mark of the eldest plant: strings of small stars hang from every bough
            p=pts[j]; aa=a+(q-1)*.55+rng.uniform(-.15,.15); L=rng.uniform(.50,.82)*(1 if tier<2 else .72); o=polar(aa,.10+.05*q); S_=bezier([p,p+o+[0,.05,0],p+o*1.6-[0,L*.55,0],p+o*1.45-[0,L,0]],12); rod(b,'bark',S_,.0065,5,scale=np.linspace(1.2,.4,12),tint=(.62,.95,.60))
            for n_ in range(7):
                u=(n_+1.2)/8; c=S_[min(11,int(u*11))]; ab=aa+n_*2.4; dd=norm(polar(ab,1.0)+[0,-.25+.30*(n_%2),0]); FL.append(dict(p=(c+dd*.012).tolist(),d=dd.tolist(),s=float(.105-.050*u),r=float(rng.random()),k=1))
    FL.append(dict(p=[0,3.72,0],d=[0.0,.92,.38],s=.42,r=.5,k=1)); rod(b,'bark',bezier([(0,1.9,0),(.05,2.8,0),(0,3.72,-.02)],14),.03,8,scale=np.linspace(1.4,.7,14),tint=(.75,.95,.7))
    for i in range(16): a=i*2.399; L=rng.uniform(.4,.6); P,F,U=leaf(L,L*.45,1.0,.2,2,5); b.add('leaf',xf(P,roty(a)@rotx(-rng.uniform(.2,.9)),(math.sin(a)*.12,.82,math.cos(a)*.12)),F,U,tint=jitter(GREENS[i%5],.1),crease=80)

def mother(b,FL,g=1.28):
    """grown about the crown of the upper bed so that it fills the dome and reads from the bridge"""
    t=Builder(); fl=[]; mother_(t,fl); o=np.array([0,.80,0])
    for mat,parts in t.parts.items():
        for (C,U,T,Ww,cr,te) in parts: b.parts.setdefault(mat,[]).append((o+(C-o)*g,U,T,Ww,cr,te))
    for f in fl: f['p']=(o+(np.array(f['p'])-o)*g).tolist(); f['s']=float(f['s']*(g if f['s']>.2 else 1.25)); FL.append(f)

def staging(b,FL,a):
    """three-step plant stand: cast legs, slatted shelves resting on brackets"""
    M=roty(a); O=np.zeros(3); T=lambda P: np.asarray(P,float)@M.T
    steps=[(4.95,.42),(5.32,.80),(5.68,1.18)]; Lh=1.42
    for x in (-Lh+.1,0,Lh-.1):
        rod(b,'iron_gh',T([(x,0,4.80),(x,.40,4.80),(x,.40,5.12),(x,.78,5.14),(x,.78,5.50),(x,1.16,5.52),(x,1.16,5.84)]),.016,6,GREEN,crease=20); rod(b,'iron_gh',T([(x,0,5.84),(x,1.16,5.84)]),.016,6,GREEN); rod(b,'iron_gh',T([(x,.0,5.14),(x,.42,5.14)]),.012,6,GREEN); rod(b,'iron_gh',T([(x,0,5.5),(x,.80,5.5)]),.012,6,GREEN)
        for z in (4.8,5.84): P,F,U=lathe([(.045,.02),(.03,.05),(.018,.08)],8); b.add('iron_gh',T(P+[x,0,z]),F,U,tint=GREEN)
    for (z,y) in steps:
        for k in range(4): P,F,_=box((0,y+.012,z-.12+.085*k),(2*Lh,.024,.072),.005); b.add('oak',T(P),F,tint=jitter((1.25,1.15,1.0),.10),tess=.6)
        x=-Lh+.18
        while x<Lh-.12:
            r=rng.uniform(.075,.115); p=T([(x,y+.024,z+rng.uniform(-.02,.03))])[0]; tnt=jitter([(1,1,1),(.9,.8,.75),(1.05,.95,.85)][rng.integers(3)],.1); pot(b,p,r,r*1.6,tint=tnt); kind=rng.random(); q=p+[0,r*1.6*.86,0]
            if kind<.62: star_plant(b,FL,q,h=.24,heads=3,spread=.12,s=.75)
            elif kind<.85: fern(b,q,.30,7)
            else: 
                for i in range(12): aa=i*2.4; P,F,U=leaf(.14,.05,.4,.3,2,3); b.add('leaf',xf(P,roty(aa)@rotx(-1.0+.05*i),q),F,U,tint=jitter((.7,.8,.75),.1),crease=80)
            x+=r*2+rng.uniform(.05,.14)

def bench(b,FL):
    """potting table at the back with the princess's tools"""
    M=roty(math.pi); T=lambda P: np.asarray(P,float)@M.T; y=.86
    for k in range(5): P,F,_=box((0,y,4.86+.145*k),(1.9,.045,.138),.008); b.add('oak',T(P),F,tint=jitter((1.2,1.1,.95),.12),tess=.5)
    for x in (-.85,.85):
        for z in (4.87,5.42): P,F,U=lathe([(.035,.02),(.045,.10),(.03,.2),(.045,.45),(.03,.62),(.045,.70),(.045,y-.02)],10); b.add('oak',T(P+[x,0,z]),F,U,tint=(1.1,1,.9))
        P,F,_=box((x,y-.08,5.145),(.05,.10,.55),.008); b.add('oak',T(P),F,tint=(1.1,1,.9))
    for z in (4.87,5.42): P,F,_=box((0,y-.08,z),(1.66,.10,.04),.008); b.add('oak',T(P),F,tint=(1.1,1,.9))
    P,F,_=box((0,.22,5.145),(1.7,.03,.5),.006); b.add('oak',T(P),F,tint=(1.0,.95,.85))
    watering_can(b,T([(.52,y+.024,5.05)])[0],M@roty(2.4)); pot(b,T([(-.62,y+.024,5.2)])[0],.12,.18); star_plant(b,FL,T([(-.62,y+.18,5.2)])[0],h=.22,heads=3,spread=.1,s=.8)
    for i in range(3): pot(b,T([(-.25,y+.024+.055*i,5.33)])[0],.075,.12,tint=(1,.92,.85))
    for i,(c,w) in enumerate((((.45,.25,.30),.26),((.25,.38,.42),.23),((.62,.50,.26),.21))):
        Rb=roty(.12*i-.1); q0=np.array([.02,y+.045+.04*i,5.02])
        for (o,sz) in (((0,.0165,0),(w,.004,w*.72)),((0,-.0165,0),(w,.004,w*.72)),((0,0,-w*.36+.003),(w,.036,.006))): P,F,_=box(o,sz,.0012); b.add('curtain',T(P@Rb.T+q0),F,tint=c)                    # two boards and a spine
        for k in range(9): P,F,_=box((0,-.0125+.0031*k,.004),(w*.955-.0022*(k%2),.0026,w*.685-.0026*(k%3)),.0); b.add('wax',T(P@Rb.T+q0),F,tint=(.86,.80,.68))            # leaves of the page block
        for zz in (-.30,.30): P,F,_=box((w*zz,.0,-w*.362),(.006,.037,.004),.0008); b.add('gold',T(P@Rb.T+q0),F)
        P,F,_=box((0,.0,-w*.362),(w*.26,.018,.003),.0006); b.add('gold',T(P@Rb.T+q0),F,tint=(.8,.7,.6))
    for x,h in ((.18,.26),): rod(b,'gold',T([(x,y+.033,4.9),(x+.14,y+.033,4.94)]),.008,6); rod(b,'iron_dark',T([(x+.12,y+.033,4.934),(x+.15,y+.036,4.943),(x+.185,y+.047,4.951)]),.0045,6); P,F,U=leaf(.13,.06,.3,.35,2,4); b.add('iron_dark',T(xf(P,roty(1.3),(x+.14,y+.045,4.94))),np.vstack([F,F[:,::-1]]))
    for i in range(3): P,F,U=lathe([(0,0),(.022,0),(.022,.08),(.009,.11),(.009,.13),(.013,.135),(0,.135)],10); b.add('lampglass',T(P+[.86-.07*i,y+.024,5.38]),F,U)
    # stool
    P,F,U=lathe([(0,.46),(.17,.46),(.18,.475),(.17,.495),(0,.50)],20); b.add('oak',T(P+[-.45,0,4.42]),F[:,:],U,tint=(1.15,1.05,.9))
    for i in range(3): a=TAU*i/3; rod(b,'oak',T([(-.45+math.sin(a)*.10,.46,4.42+math.cos(a)*.10),(-.45+math.sin(a)*.17,.02,4.42+math.cos(a)*.17)]),.016,7,tint=(1.1,1,.9))

def watering_can(b,c,M,s=1.0):
    T=lambda P: xf(np.asarray(P,float)*s,M,c); P,F,U=lathe([(0,0),(.10,0),(.105,.01),(.105,.19),(.10,.20),(.085,.21),(.085,.205),(.095,.18),(0,.17)],20,cum=True); b.add('gold',T(P),F,U,crease=30,tint=(.95,.72,.62))
    rod(b,'gold',T(bezier([(.09,.04,0),(.20,.08,0),(.26,.22,0),(.34,.29,0)],12)),.016*s,8,(.95,.72,.62),scale=np.linspace(1.3,.7,12)); P,F,U=lathe([(.012,0),(.045,.04),(.045,.05),(0,.055)],14); b.add('gold',T(xf(P,rotz(-.9),(.335,.285,0))),F,U,tint=(.95,.72,.62)); rod(b,'gold',T(bezier([(-.10,.05,0),(-.26,.08,0),(-.24,.34,0),(.02,.36,0),(.08,.20,0)],16)),.009*s,6,(.95,.72,.62))

# ---------------------------------------------------------------- terrace furniture
def terrace_props(b,FL,piers):
    for i,a in enumerate(piers):
        if i%2==0: urn(b,polar(a,11.2-.22,.97),.72); c=polar(a,10.98,.97+.37); star_plant(b,FL,c,h=.26,heads=4,spread=.16,s=.85); 
        else: urn(b,polar(a,10.98,.97),.72,ball=True)
        if i%2==0:
            for k in range(4): d=polar(TAU*k/4+a,1); ivy(b,bezier([c+d*.05-[0,.03,0],c+d*.14+[0,.13,0],c+d*.36+[0,.09,0],c+d*.27-[0,rng.uniform(.3,.7),0]],14),.055,.055,out=d)
    for a in (math.radians(17),math.radians(-17)):                                                            # clipped trees in square tubs beside the door
        c=polar(a,8.9); 
        for (dx,dz,wx,wz) in ((0,.265,.56,.03),(0,-.265,.56,.03),(.265,0,.03,.50),(-.265,0,.03,.50)):                # open box: four boarded sides, soil a hand below the rim
            for q in range(3): P,F,_=box(c+[dx,.095+.15*q,dz],(wx,.144,wz),.006); b.add('oak',P,F,tint=np.array((1.15,1.2,1.2))*rng.uniform(.82,1.06),tess=.14)
        P,F,_=box(c+[0,.05,0],(.50,.04,.50),0); b.add('oak',P,F)
        for (dx,dz) in ((-1,-1),(1,-1),(-1,1),(1,1)): P,F,U=lathe([(.045,0),(.045,.50),(.06,.53),(.05,.60),(0,.64)],8); b.add('gold',P+c+[dx*.28,.0,dz*.28],F,U)
        P=c+np.array([(x*.125,.395+.02*math.cos(x*.8)*math.cos(z*.8),z*.125) for z in range(-2,3) for x in range(-2,3)]); F=grid_faces(5,5); n1=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); b.add('soil',P,F if n1[1]>0 else F[:,::-1],None); rod(b,'bark',[c+[0,.4,0],c+[.02,.9,0],c+[0,1.25,.01]],.032,8)
        for (y,r) in ((1.55,.42),(2.22,.27)):
            m=int(2300*(r/.42)**2); 
            for i in range(m): z=1-2*(i+.5)/m; th=i*2.39996; d=np.array([math.sqrt(1-z*z)*math.sin(th),z,math.sqrt(1-z*z)*math.cos(th)]); sh=rng.uniform(0,1); P,F,U=leaf(.060,.036,.4,.2,1,2); b.add('leaf',xf(P,look(norm(d*.55+norm(np.cross(d,rng.normal(0,1,3)))*.85-np.array([0,.30,0]))),c+[0,y,0]+d*r*(.84+.16*sh**.6+.018*math.sin(d[0]*9)*math.sin(d[2]*8+d[1]*7))),F,U,tint=jitter(np.array((.44,.62,.36))*(.55+.45*sh),.16),crease=80)
            P,F=icosphere(2); b.add('leaf',P*r*.78+c+[0,y,0],F,P[:,:2]*.05+P[:,[2]]*[.03,.02]+.3,tint=(.055,.09,.045),crease=80)           # a real if tiny uv span: a single point leaves the normal map without a frame
        rod(b,'bark',[c+[0,1.9,0],c+[0,2.1,0]],.022,8)
    for a in (math.radians(58),math.radians(-52),math.radians(140),math.radians(-150)): stone_bench(b,polar(a,10.0),a)
    telescope(b,polar(math.radians(-38),9.7),math.radians(-38))
def stone_bench(b,c,a):
    M=roty(a); 
    A=np.linspace(-.10,.10,9)
    for sg in (-1,1): P,F=extrude([np.array([(-.2,0),(.2,0),(.17,.05),(.10,.12),(.09,.26),(.15,.36),(.18,.42),(-.18,.42),(-.15,.36),(-.09,.26),(-.10,.12),(-.17,.05)])],-.05,.05,.01)[:2]; b.add('trim',xf(xf(P,roty(math.pi/2),(sg*.52,0,0)),M,c),F,crease=30)
    P,F,_=box((0,.46,0),(1.45,.09,.46),.025); b.add('trim',xf(P,M,c),F,tess=.4)
def telescope(b,c,a):
    M=roty(a); T=lambda P: xf(P,M,c); hub=np.array([0,1.18,0])
    for i in range(3): t=TAU*i/3+.5; f=np.array([math.sin(t)*.42,.01,math.cos(t)*.42]); rod(b,'oak',T([hub-[0,.05,0]+norm(f)*.04,f]),.02,7,scale=[1.2,.8],tint=(1.1,.9,.7)); m=(hub*.45+f*.55); rod(b,'gold',T([m,[0,m[1]+.05,0]]),.007,5); P,F,U=lathe([(.028,-.0),(.022,.05),(0,.06)],8); b.add('gold',T(P+f),F,U)
    rod(b,'gold',T([(0,.62,0),(0,1.2,0)]),.022,10); d=norm(np.array([0,.42,1.0])); L=look(d); prof=[(.0,-.50),(.030,-.50),(.036,-.48),(.030,-.45),(.024,-.42),(.024,-.30),(.034,-.29),(.034,-.05),(.040,-.04),(.040,.0),(.046,.01),(.046,.44),(.058,.46),(.058,.56),(.052,.56),(.050,.50),(0,.50)]
    P,F,U=lathe(prof,18,cum=True); Q=np.stack([P[:,0],-P[:,2],P[:,1]],1); b.add('gold',T(Q@L.T+hub+[0,.06,0]),F,U,crease=30); P,F,U=lathe([(.03,-.04),(.055,-.02),(.055,.03),(.02,.05)],12); b.add('gold',T(P+hub),F,U)

LAMPS=[('ext',29,9.55),('ext',78,9.75),('ext',-74,9.6),('ext',-24,9.75),('int',-36,4.45),('int',38,4.45),('int',142,4.45),('int',-142,4.45)]
def build(b,piers,meta0):
    FL=[]; meta={}; meta['apex']=shell(b); porch(b); interior(b,FL); terrace_props(b,FL,piers)
    lamps=[]
    for (k,a,r) in LAMPS: a=math.radians(a); p=polar(a,r); lamps.append(dict(base=p.tolist(),flame=lamp(b,p,a,1.0 if k=='ext' else .92),kind=k))
    gz=meta0['gate_z']; G=[((sx*1.78,-15.0,gz+1.28),(0,0,1)) for sx in (-1,1)]+[((sx*2.55,-13.9,17.98),(0,0,1)) for sx in (-1,1)]+[((12.3,-14.6,6.48),(0,0,1)),((9.35,-14.9,6.48),(0,0,1)),*[((sx*(9.6+.50+.475)*math.sin(math.pi/4),-13.6,(9.6+.50+.475)*math.cos(math.pi/4)),(sx*math.sin(math.pi/4),0,math.cos(math.pi/4))) for sx in (-1,1)]]
    for c,o in G: wall_lantern(b,c,o)
    meta['gate_lanterns']=[list(map(float,c)) for c,o in G]
    doors={}
    for n,sg in (('doorR',1),('doorL',-1)): d=Builder(); door_leaf(d,sg); doors[n]=(d,[sg*1.035,0.0,ZP])
    meta.update(lamps=lamps,flowers=FL,R=R,ZP=ZP); return meta,doors
