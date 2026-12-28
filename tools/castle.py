"""Castle masonry: keep, terrace, towers, great hall, curtain wall, gatehouse, bridge."""
from geo import *
rng = np.random.default_rng(20261228)
G0 = -18.0                     # ward ground level (terrace floor is y=0)

def jitter(c, a, n=None):
    c = np.asarray(c, float); return np.clip(c * (1 + rng.uniform(-a, a) + rng.uniform(-a*.4, a*.4, 3)), 0, 1)

# ---------------------------------------------------------------- windows: opening, reveal, surround, sill, frame, bars, glass, room
def window(b, W, cu, y0, w, h, kind='gothic', t=0.55, lit=1.0, surround=True, sill=True, bars=(1,3), room=True, tint=(1,1,1), scale=1.0):
    o = arch_outline(w, h, kind, 7, cu, y0)
    s = scale
    loop_sweep(b, 'trim', W, o, [(0.0,0.02),(0,-t)], crease=30, tint=tint)                                  # reveal
    if surround:
        loop_sweep(b, 'trim', W, o, [(.21*s,-.02),(.21*s,.05*s),(.17*s,.085*s),(.07*s,.085*s),(.03*s,.05*s),(0,.05*s),(0,0)], crease=30, tint=tint)
    if sill:
        wbox(b,'trim',W,cu,y0-.07*s,.06*s,w+.55*s,.15*s,.30*s,.025, tint=tint)
        for sx in (-1,1): wbox(b,'trim',W,cu+sx*(w/2+.08*s),y0-.23*s,.03*s,.13*s,.18*s,.16*s,.03, tint=tint)      # sill corbels
    fd = -t*.55                                                                                               # joinery plane
    fr = .055*s
    loop_sweep(b,'oak',W,o,[(0,fd-.04),(0,fd+.045),(-fr,fd+.045),(-fr,fd-.04)], crease=20)
    L = np.asarray(o)
    nv, nh = bars
    def top_at(u):                                                                                            # clip bars to the arch
        ys = np.linspace(y0, y0+h, 160); k = inside(np.c_[np.full(160,u), ys], L); return ys[k].max() if k.any() else y0
    def half_at(y):
        us = np.linspace(0, w/2, 80); k = inside(np.c_[cu+us*.999, np.full(80,y)], L); return us[k].max() if k.any() else 0
    for i in range(nv):
        u = cu - w/2 + w*(i+1)/(nv+1); yt = top_at(u); wbox(b,'oak',W,u,(y0+yt)/2,fd,.045*s,yt-y0,.05,.008)
    for j in range(nh):
        y = y0 + (h*.98)*(j+1)/(nh+1); hw = half_at(y)
        if hw > .08: wbox(b,'oak',W,cu,y,fd,2*hw,.035*s,.04,.006)
    P2,T = cdt([L], []); b.add('wglass', W(P2[:,0],P2[:,1],np.full(len(P2),fd-.005)), T, P2)
    if room:                                                                                                  # lit chamber behind the glass
        dp = 1.25; g = .16
        In = offset(L, g); n = len(L)
        ring0 = W(L[:,0],L[:,1],np.full(n,-t)); ring1 = W(In[:,0],In[:,1],np.full(n,-t-.02)); ring2 = W(In[:,0],In[:,1],np.full(n,-t-dp))
        F = grid_faces(3,n,True); y = np.concatenate([L[:,1],In[:,1],In[:,1]])
        shade = np.clip(1-(y-y0)/h*.25,0,1)
        b.add('room', np.vstack([ring0,ring1,ring2]), F, tint=np.c_[shade,shade,shade], w=.35*lit)
        P2,T = cdt([In], []); b.add('room', W(P2[:,0],P2[:,1],np.full(len(P2),-t-dp)), T, P2, w=1.0*lit)
        cw = w*.30                                                                                            # curtains hang just inside
        for sx in (-1,1):
            us = np.linspace(0,1,9); ys = np.array([y0-.05, y0+h*.45, y0+h*.86]); gather=np.array([1.0,.55,1.0])
            P=[]; 
            for yy,gt in zip(ys,gather):
                P.append(W(cu+sx*(w/2+.05-cw*gt*us), np.full(9,yy), -t-.16+.035*np.cos(us*math.pi*8)))
            b.add('curtain', np.vstack(P), grid_faces(3,9), w=.55*lit, crease=80)
    return o

def shingles(b, mat, S, rows, L_row, width, thick=.035, overlap=.45, color=None, scallop=True, seed=0):
    """S(v,row_frac,k)->(point,along,up,normal) : individually laid slates with lift, gaps and tone variation"""
    r = np.random.default_rng(seed); P=[]; F=[]; T=[]; U=[]; o=0
    for j in range(rows):
        n = S.count(j)
        for i in range(n):
            c, a, u, nn, wd = S.at(j, i + (.5 if j%2 else 0), n)
            wd *= .955; ln = L_row*(1+overlap); lift = thick*1.35 + r.uniform(0,.012); dy = r.uniform(-.012,.012)
            a2 = norm(a + nn*r.uniform(-.03,.03)); hw = wd/2
            prof = [(-hw,ln),( -hw,.10*wd),(-hw*.62,0),(hw*.62,0),(hw,.10*wd),(hw,ln)] if not scallop else [(-hw,ln),(-hw,.42*wd),(-hw*.72,.14*wd),(0,0),(hw*.72,.14*wd),(hw,.42*wd),(hw,ln)]
            m = len(prof); pts=[]
            for (x,y) in prof:
                k = 1-y/ln; pts.append(c + a2*x + u*(y+dy) + nn*(lift*k+.006))
            low = [p - nn*thick for p in pts]
            P += pts+low
            for q in range(1,m-1): F.append((o,o+q,o+q+1))
            for q in range(m-1): F += [(o+q,o+m+q,o+m+q+1),(o+q,o+m+q+1,o+q+1)]
            ct = S.color(j,i,r); T += [ct]*(2*m); ou=r.uniform(0,3,2); U += [(ou[0]+x,ou[1]+y) for (x,y) in prof]*2; o += 2*m
    P=np.array(P); F=np.array(F)
    # orient outward using slate normals: top faces should agree with nn, checked on the first tile of the course
    b.add(mat, P, F[:, ::-1] if S.flip else F, np.array(U), tint=np.array(T), crease=25)

SLATES = [(.30,.40,.52),(.26,.36,.50),(.34,.42,.55),(.24,.38,.47),(.38,.42,.55),(.30,.34,.48)]
class ConeRoof:
    flip = False
    def __init__(s, c, prof, L, tile): s.c=np.asarray(c,float); s.p=np.asarray(prof,float); s.L=L; s.tile=tile; s.d=np.r_[0,np.cumsum(np.hypot(*np.diff(s.p,axis=0).T))]
    def rad(s, q): return np.interp(q,s.d,s.p[:,0]), np.interp(q,s.d,s.p[:,1])
    def rows(s): return int((s.d[-1]-.25)/s.L)
    def count(s, j): return max(6,int(round(TAU*s.rad(j*s.L+.05)[0]/s.tile)))
    def at(s, j, i, n):
        q=j*s.L; r,y=s.rad(q); r2,y2=s.rad(q+s.L); a=TAU*i/n; u=norm([math.sin(a)*(r2-r),y2-y,math.cos(a)*(r2-r)])
        t=np.array([math.cos(a),0,-math.sin(a)]); nn=np.cross(u,t); nn = nn if nn[1]>=0 else -nn
        return s.c+[math.sin(a)*r,y,math.cos(a)*r], t, u, nn, TAU*r/n
    def color(s,j,i,r): c=np.array(SLATES[r.integers(len(SLATES))])*r.uniform(.8,1.2); return np.clip(c*1.35,0,1)

class PlaneRoof:
    def __init__(s, o, along, up, W, L, tile, flip, clip=None): s.o=np.asarray(o,float); s.a=norm(along); s.u=norm(up); s.W=W; s.L=L; s.tile=tile; s.flip=flip; n=np.cross(s.u,s.a); s.n=n if n[1]>0 else -n
    def count(s,j): return int(round(s.W/s.tile))
    def at(s,j,i,n): 
        w=s.W/n; return s.o+s.a*min(w*(i+.5),s.W-w*.4)+s.u*(j*s.L), s.a, s.u, s.n, w
    color=ConeRoof.color

def star_solid(R, r, t, n=5, rot=0):
    """faceted 3D star: raised centre, both sides"""
    P=[(0,0,t),(0,0,-t)]; 
    for i in range(2*n):
        a=math.pi/2+rot+i*math.pi/n; q=R if i%2==0 else r; P.append((math.cos(a)*q,math.sin(a)*q,0))
    F=[]
    for i in range(2*n): j=(i+1)%(2*n); F+=[(0,2+i,2+j),(1,2+j,2+i)]
    return np.array(P),np.array(F)

def finial(b, c, s=1.0, star=True):
    P,F,U=lathe([(0.0,-.05),(.16,0),(.17,.05),(.08,.12),(.06,.3),(.13,.36),(.14,.42),(.07,.48),(.045,.75),(.10,.80),(.155,.90),(.155,.96),(.10,1.06),(.035,1.12),(.025,1.5),(0,1.52)],14,cum=True); b.add('gold',P*s+np.asarray(c),F,U)
    if star:
        P,F=star_solid(.34,.15,.085); b.add('gold',P*s+np.asarray(c)+[0,1.72*s,0],F,crease=5)

def crenels(b, W, u0, u1, y, d, pitch=1.05, mw=.62, h=.62, th=.34, tint=(1,1,1)):
    n=max(1,int(round((u1-u0)/pitch))); p=(u1-u0)/n
    for i in range(n):
        u=u0+p*(i+.5); c=jitter((.98,.97,.95),.05); wbox(b,'ashlar',W,u,y+h/2,d,mw,h,th,.03,tint=c); wbox(b,'trim',W,u,y+h+.05,d,mw+.12,.11,th+.12,.035)
    wbox

def corbel_table(b, W, n, U, y, d0, d1, h=.8, w=.3, arches=True):
    """quarter-round corbels carrying a projecting course; the arches between them are cut openings, not painted"""
    p=U/n
    sec=[(0,0),(0,-h),(.10,-h),(.16*(d1/.5),-h*.72),(d1*.62,-h*.42),(d1*.72,-h*.36),(d1,-h*.12),(d1,0)]
    for i in range(n):
        u=p*i; Q=np.array(sec); k=len(Q); P=np.vstack([W(np.full(k,u-w/2),y+Q[:,1],d0+Q[:,0]),W(np.full(k,u+w/2),y+Q[:,1],d0+Q[:,0])])
        F=[]; 
        for a in range(k): c=(a+1)%k; F.append((a,c,c+k,a+k))
        t=tri_simple(Q)
        if any((tr[j]+1)%k==tr[(j+1)%3] for tr in t for j in range(3)): t=t[:,::-1]                                 # flanks must run against the band's edges, or they face inward
        F=np.vstack([np.vstack([np.array(F)[:,[0,1,2]],np.array(F)[:,[0,2,3]]]),t,t[:,::-1]+k])
        b.add('trim',P,orient(P,F),crease=35,tint=jitter((1,1,1),.05))
    if arches:
        r=(p-w)/2; hh=r+.16
        for i in range(n):
            u=p*(i+.5); ol=[(u-p/2,y),(u-p/2,y-hh)]+[(u-r*math.cos(a),y-hh+ r*math.sin(a)) for a in np.linspace(0,math.pi,8)]+[(u+p/2,y-hh),(u+p/2,y)]
            PP,FF,_=extrude([ol[::-1]],d0+d1-.18,d0+d1-.02); b.add('trim',W(PP[:,0],PP[:,1],PP[:,2]),FF,PP[:,:2],crease=20)
            ar=np.array([(u-r*math.cos(a),y-hh+r*math.sin(a)) for a in np.linspace(0,math.pi,8)]); m=len(ar)
            P=np.vstack([W(ar[:,0],ar[:,1],np.full(m,d0+d1-.02)),W(ar[:,0],ar[:,1],np.full(m,d0-.02))]); b.add('trim',P,grid_faces(2,m)[:, ::-1],crease=50)

def orient(P,F):
    """flip the whole closed part if its signed volume is negative"""
    c=P[F]; v=(c[:,0]*np.cross(c[:,1],c[:,2])).sum()
    c0=P.mean(0); c=c-c0; v=(c[:,0]*np.cross(c[:,1],c[:,2])).sum(); return F if v>0 else F[:,::-1]

def ring_course(b, c, r, y, prof, seg=64, mat='trim', a0=0, a1=TAU):
    P,F,U=lathe([(r+d,y+h) for (d,h) in prof],seg,a0,a1,cum=True); b.add(mat,P+np.asarray(c),F,U,crease=35,tess=.9)
STRING=[(-.02,-.14),(.05,-.12),(.14,-.02),(.16,.02),(.16,.08),(.05,.14),(-.02,.15)]
CORNICE=[(-.02,-.34),(.05,-.32),(.07,-.22),(.17,-.13),(.20,-.06),(.28,-.04),(.30,.05),(.30,.12),(.20,.17),(-.02,.19)]

# ---------------------------------------------------------------- tower
def tower(b, c, r, y0, y1, roof_h, wins=(), over=.32, crown=1.5, seed=0, flag=None, roof=True, courses=(), door=None, merl=False, seg=40, lit=1.0):
    c=np.asarray(c,float); W=cyl_map(c,r); per=TAU*r; k=max(1,round(per/4))*4/per
    holes=[]
    for (ang,y,w,h,kind) in wins: holes.append(window(b,W,(ang%TAU)*r if (ang%TAU)*r>.8 else (ang%TAU)*r+0,y,w,h,kind,t=.42,lit=lit*rng.uniform(.45,1.15),scale=.8))
    if door:
        a,y,w,h=door; o=arch_outline(w,h,'round',8,(a%TAU)*r,y); holes.append(o); plank_door(b,W,o,(a%TAU)*r,y,w,h,.42)
    us0=min([h[:,0].min() for h in holes]+[0])-.4 if holes and min(h[:,0].min() for h in holes)<.05 else 0
    if us0<0: holes=[h for h in holes]
    n0=len(b.parts.get('ashlar',[])); wall(b,'ashlar',W,us0,us0+per,y0,y1,holes,du=min(.55,r*.22),dy=.75)
    C,U,T,Ww,cr,te=b.parts['ashlar'][n0]; U=U.copy(); U[...,0]*=k; b.parts['ashlar'][n0]=(C,U,T,Ww,cr,te)
    P,F,U=lathe([(r+.42,y0-.6),(r+.42,y0+.55),(r+.36,y0+.7),(r+.10,y0+1.05),(r-.02,y0+1.12)],seg,uref=r); b.add('ashlar',P+c,F,U,crease=30,tess=.8)
    for y in courses: ring_course(b,c,r,y,STRING,seg)
    n=max(10,int(per/.62)); corbel_table(b,W,n,per,y1,0,over,h=.62,w=.2)
    ro=r+over; Wc=cyl_map(c,ro)
    ring_course(b,c,ro,y1,[(-.4,-.02),(.05,0),(.09,.05),(.09,.13),(0,.17)],seg)
    if roof:
        ha=[]; m=max(6,int(TAU*ro/1.35))                                                                     # small gallery lights under the eaves
        for i in range(m):
            o=arch_outline(.34,.8,'round',5,TAU*ro*(i+.5)/m,y1+.42); ha.append(o)
            loop_sweep(b,'trim',Wc,o,[(.09,0),(.09,.04),(0,.04),(0,-.3)],crease=30)
            uc=TAU*ro*(i+.5)/m; yo=y1+.42; Po,To=cdt([np.asarray(o)],[]); b.add('wglass',Wc(Po[:,0],Po[:,1],np.full(len(Po),-.135)),To,Po)
            wbox(b,'oak',Wc,uc,yo+.40,-.125,.028,.80,.03,.004)
            for q in (.27,.54): wbox(b,'oak',Wc,uc,yo+q,-.125,.34,.024,.028,.004)
        wall(b,'ashlar',Wc,0,TAU*ro,y1+.15,y1+crown,ha,du=.45,dy=.5)
        P,F,U=lathe([(ro-.3,y1+.1),(ro-.3,y1+crown)],seg); b.add('room',P+c,F,U,w=.42*lit)
        P,F,U=lathe([(0,y1+.2),(ro-.3,y1+.2)],seg); b.add('trim',P+c,F[:,::-1],None)
        ye=y1+crown; ring_course(b,c,ro,ye,CORNICE,seg)
        e=ro+.42; prof=[(e,ye+.10),(e*.80,ye+.10+roof_h*.10),(e*.55,ye+roof_h*.32),(e*.26,ye+roof_h*.68),(.10,ye+roof_h)]
        P,F,U=lathe([(e*.96,ye+.06)]+prof[1:],28); b.add('slate',P+c,F,U,tint=(.2,.26,.34))                       # sarking below the slates
        P,F,U=lathe([(ro-.1,ye+.0),(e*.96,ye+.06)],28); b.add('oak',P+c,F[:,::-1],U,tint=(.6,.55,.5))
        L=.30; cr=ConeRoof(c,prof,L,.30); shingles(b,'slate',cr,cr.rows(),L,.3,seed=seed)
        rr,yy=cr.rad(cr.rows()*L-.1); P,F,U=lathe([(rr+.15,yy-.20),(rr+.19,yy-.17),(rr+.17,yy-.08),(rr*.78+.09,yy+.18),(rr*.42+.06,yy+.42),(.10,ye+roof_h+.1)],20); b.add('gold',P+c,F,U,tint=(.55,.8,.75))
        finial(b,c+[0,ye+roof_h,0],.85)
    else:
        P,F,U=lathe([(0,y1+.35),(ro-.3,y1+.35)],seg); b.add('paving',P+c,F[:,::-1],None)
        P,F,U=lathe([(ro-.32,y1+.3),(ro-.32,y1+.75),(ro,y1+.75),(ro,y1+.1)],seg,uref=ro); b.add('ashlar',P+c,F[:,::-1],U,crease=20)
        crenels(b,Wc,0,TAU*ro,y1+.72,-.16,pitch=.95,mw=.55,h=.6,th=.32)

def plank_door(b,W,o,u,y,w,h,t):
    loop_sweep(b,'trim',W,o,[(.24,-.02),(.24,.07),(.18,.11),(.06,.11),(0,.05),(0,-t)],crease=30)
    n=max(4,int(w/.17)); L=np.asarray(o)
    for i in range(n):
        x=u-w/2+w*(i+.5)/n; ys=np.linspace(y,y+h,90); k=inside(np.c_[np.full(90,np.clip(x+np.sign(u-x)*(-w/n*.4),u-w/2+.01,u+w/2-.01)),ys],L); yt=ys[k].max() if k.any() else y+h*.6
        wbox(b,'oak',W,x,(y+yt)/2,-t*.7,w/n*.94,yt-y,.09,.012,tint=jitter((.9,.85,.8),.14))
    P2,T=cdt([L],[]); b.add('oak',W(P2[:,0],P2[:,1],np.full(len(P2),-t*.7-.03)),T,P2,tint=(.35,.3,.28))
    for yy in (y+h*.18,y+h*.62):
        us=np.linspace(0,w/2,80); k=inside(np.c_[u+us*.999,np.full(80,yy+.045)],L); hw=(us[k].max() if k.any() else w*.3)*.93                      # a strap ends where the arch does
        wbox(b,'iron_dark',W,u,yy,-t*.7+.055,2*hw,.075,.025,.008)
        for i in range(6): P,F,_=box((0,0,0),(.05,.05,.035),.012); x=u-hw*.91+hw*1.82*i/5; b.add('iron_dark',W(P[:,0]+x,P[:,1]+yy,P[:,2]-t*.7+.075),F)
    P,F,U=sweep([(math.cos(a)*.10,math.sin(a)*.10,0) for a in np.linspace(0,TAU,18)[:-1]],ring(.014,6),closed=True); b.add('iron_dark',W(P[:,0]+u+w*.2,P[:,1]+y+h*.42,P[:,2]-t*.7+.075),F,U)

# ---------------------------------------------------------------- keep and terrace
RK, RT = 9.6, 11.2
def keep(b, towers_at):
    W=cyl_map((0,0,0),RK); per=TAU*RK; holes=[]
    blocked=[(0,29)]+[(math.degrees(a),14) for a in towers_at]
    def free(d): return all(abs((d-c+180)%360-180)>w for c,w in blocked)
    for tier,(y,w,h,kind) in enumerate([(-15.2,.9,2.0,'gothic'),(-11.0,1.15,2.9,'gothic'),(-6.4,1.05,2.6,'gothic')]):
        for d in np.arange(0,360,15)+7.5:
            if not free(d) or (tier<2 and 46<d%360<104): continue                                             # the side wing stands against these bays
            holes.append(window(b,W,math.radians(d)*RK,y,w,h,kind,lit=rng.uniform(.35,1.2) if rng.random()<.75 else .06,bars=(1,3)))
    n0=len(b.parts['ashlar']); wall(b,'ashlar',W,0,per,G0,-1.55,holes,du=.62,dy=.8)
    C,U,T,Ww,cr,te=b.parts['ashlar'][n0]; U=U.copy(); U[...,0]*=round(per/4)*4/per; b.parts['ashlar'][n0]=(C,U,T,Ww,cr,te)
    for y in (-12.3,-7.6): ring_course(b,(0,0,0),RK,y,STRING,128)
    P,F,U=lathe([(RK+.7,G0-.6),(RK+.7,G0+.8),(RK+.62,G0+1.0),(RK+.2,G0+1.7),(RK-.02,G0+1.85)],128,uref=RK); b.add('ashlar',P,F,U,crease=30,tess=.8)
    for d in np.arange(0,360,15):                                                                             # pilaster buttresses carry the corbel table loads down
        if not free(d): continue
        u=math.radians(d)*RK
        wbox(b,'ashlar',W,u,(G0-13)/2+2.4,.24,.72,(-13+4.8-G0),.52,.05,tint=jitter((.98,.97,.95),.04))
        Q=np.array([(0,0),(0,.8),(.5,0)]); y=-8.2; P=np.vstack([W(np.full(3,u-.40),y+Q[:,1],Q[:,0]-.02),W(np.full(3,u+.40),y+Q[:,1],Q[:,0]-.02)]); b.add('trim',P,orient(P,np.array([(0,1,2),(3,5,4),(0,3,4),(0,4,1),(1,4,5),(1,5,2),(2,5,3),(2,3,0)])),crease=20)
    P,F,U=lathe([(RK,-3.0),(RK,-.98)],128,uref=RK); b.add('ashlar',P,F,U,crease=30,tess=.8)                  # the drum carries on up to the terrace soffit
    corbel_table(b,W,72,per,-1.0,0,RT-RK-.25,h=1.5,w=.34)

def terrace(b, gaps):
    P,F,U=lathe([(RK-.4,-1.02),(RT-.27,-1.02),(RT-.27,-.86),(RT-.16,-.78),(RT-.10,-.62),(RT+.02,-.5),(RT+.12,-.42),(RT+.16,-.36),(RT+.16,-.12),(RT+.10,-.04),(RT+.02,0.0)],160,cum=True); b.add('trim',P,F,U,crease=30,tess=.8)
    # radial flagstones: UV follows courses so the joints are concentric and radial
    rs=np.array([5.6,6.4,7.2,8.0,8.8,9.6,10.4,RT+.03]); n=192; A=np.linspace(0,TAU,n+1)
    P=np.stack([np.sin(A)[None]*rs[:,None],np.zeros((len(rs),n+1)),np.cos(A)[None]*rs[:,None]],-1).reshape(-1,3); UV=np.stack(np.broadcast_arrays((A/TAU*64)[None],(rs[:,None]-5.6)),-1).reshape(-1,2); b.add('paving',P,grid_faces(len(rs),n+1)[:, ::-1],UV)
    W=cyl_map((0,0,0),RT-.22)
    def ok(a): return all(abs((a-c+math.pi)%TAU-math.pi)>w for c,w in gaps)
    # runs of balustrade between towers; piers every 15 degrees
    base=[(-.17,0),(.17,0),(.17,.10),(.12,.16),(-.12,.16),(-.17,.10)]; rail=[(-.19,.82),(-.13,.78),(.13,.78),(.19,.82),(.20,.90),(.14,.95),(-.14,.95),(-.20,.90)]
    N=360; idx=[i for i in range(N) if ok(TAU*i/N)]; runs=[]; 
    for i in idx:
        if runs and i==runs[-1][-1]+1: runs[-1].append(i)
        else: runs.append([i])
    if len(runs)>1 and runs[0][0]==0 and runs[-1][-1]==N-1: runs[0]=[j-N for j in runs.pop()]+runs[0]
    r0=RT-.22; ends=[]
    for ru in runs:
        A=np.array([ru[0]-.5]+ru+[ru[-1]+.5])*TAU/N; ends.append((A[0],A[-1]))
        for sec in (base,rail):
            S=np.array(sec); k=len(S); P=np.array([[math.sin(a)*(r0+s[0]),s[1],math.cos(a)*(r0+s[0])] for a in A for s in S]); F=grid_faces(len(A),k,True)
            if signed(P,F)<0: F=F[:,::-1]
            t=tri_simple(S); o=(len(A)-1)*k; F=np.vstack([F[:,[0,1,2]],F[:,[0,2,3]],t,t+o]); U=np.array([(a*r0,q*.1) for a in A for q in range(k)]); b.add('trim',P,F,U,crease=40,tess=.7)
    bal=[(.075,.16),(.075,.20),(.05,.22),(.045,.25),(.085,.36),(.088,.42),(.05,.58),(.04,.66),(.065,.69),(.065,.72),(.075,.73),(.075,.79)]
    LP,LF,LU=lathe(bal,10,cum=True); piers=[]
    for (a0,a1) in ends:
        n=max(1,int(round((a1-a0)/(TAU/24)))); 
        for i in range(n+1):
            a=a0+(a1-a0)*i/n; piers.append(a)
            R=roty(a); c=polar(a,r0)
            for (y,h,s,bv) in ((.0,.18,.52,.02),(.18,.60,.40,.015),(.78,.09,.50,.025),(.87,.10,.58,.035)): P,F,_=box((0,y+h/2,0),(s,h,s),bv); b.add('trim',xf(P,R,c),F,tess=.5)
            for sg in (1,-1): P,F=extrude([rect(.24,.42)*[1,1]],0,.02,.012)[:2]; b.add('trim',xf(xf(P,None,(0,.48,.20)),R@roty(0 if sg>0 else math.pi),c),F)
            if i<n:
                a2=a0+(a1-a0)*(i+1)/n; m=int(round((a2-a)*r0/.235)); 
                for q in range(1,m): 
                    aa=a+(a2-a)*(q+.0)/m
                    if min(aa-a,a2-aa)*r0<.33: continue
                    b.add('trim',xf(LP,roty(aa),polar(aa,r0)),LF,LU,crease=50)
    return piers

def signed(P,F):
    F=np.asarray(F); F=np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]]) if F.shape[1]==4 else F; c=P[F]-P.mean(0); return (c[:,0]*np.cross(c[:,1],c[:,2])).sum()

def urn(b, c, s=1.0, ball=False):
    if ball: prof=[(0,0),(.16,0),(.16,.05),(.08,.09),(.07,.13),(.15,.2),(.2,.31),(.2,.38),(.15,.49),(.07,.55),(0,.57)]
    else: prof=[(0,0),(.17,0),(.17,.05),(.09,.10),(.07,.16),(.12,.21),(.24,.30),(.29,.42),(.28,.52),(.33,.56),(.33,.61),(.27,.61),(.25,.54),(0,.52)]
    P,F,U=lathe(prof,20,cum=True); b.add('trim',P*s+np.asarray(c),F,U,crease=42)

# ---------------------------------------------------------------- great hall with rose window
def gable_roof(b, x0,x1,z0,z1,ye,yr,axis='z',seed=0,over=.35):
    """two real slated planes over rafters; ridge runs along axis"""
    half=(x1-x0)/2; cx=(x0+x1)/2; Ls=.30; M = (lambda p: p) if axis=='z' else (lambda p: np.stack([p[...,2],p[...,1],-p[...,0]],-1))
    sl=math.hypot(half+over,(yr-ye)*(half+over)/half); drop=(yr-ye)*over/half
    for sg in (-1,1):
        P=np.array([[cx+sg*(half+over),ye-drop,z0],[cx+sg*(half+over),ye-drop,z1],[cx,yr,z1],[cx,yr,z0]]); F=np.array([[0,1,2,3]]); 
        n=np.cross(P[1]-P[0],P[2]-P[0]); F=F if n[1]>0 else F[:,::-1]
        b.add('slate',M(P),F,tint=(.2,.26,.34),tess=1.0); P2=P-[0,.14,0]; b.add('oak',M(P2),F[:,::-1],tint=(.6,.55,.5),tess=1.2)
        up=norm(np.array([-sg*(half+over),yr-ye+drop,0])); al=np.array([0,0,1.0]); o=np.array([cx+sg*(half+over),ye-drop,z0])
        S=PlaneRoof(M(o),M(al),M(up),z1-z0,Ls,.31,flip=(sg>0)); shingles(b,'slate',S,int((sl-.05)/Ls),Ls,.3,seed=seed+sg+5)
        P,F,_=box((cx+sg*(half+over+.02),ye-drop-.03,(z0+z1)/2),(.10,.16,z1-z0),.02); b.add('oak',M(P),F,tint=(.8,.75,.7))
    P,F,U=sweep([(cx,yr+.06,z0),(cx,yr+.06,z1)],ring(.11,10)); b.add('gold',M(P),F,U,tint=(.5,.78,.72))
    n=int((z1-z0)/.42)
    for i in range(n): P,F,U=lathe([(.035,0),(.05,.06),(.02,.12),(.055,.2),(0,.3)],6); b.add('gold',M(P+[cx,yr+.14,z0+(i+.5)*(z1-z0)/n]),F,U,tint=(.5,.78,.72))

def hall(b):
    w=4.7; z0,z1=8.4,17.6; ye=-9.4; yr=-3.9
    F0=flat_map((0,0,z1),(1,0,0))                                                                             # front gable, outward +z
    door=arch_outline(2.3,3.9,'gothic',9,0,G0+1.2); rose_c=(0,-9.0); rr=1.75
    rose=np.array([(rose_c[0]+rr*math.cos(a),rose_c[1]+rr*math.sin(a)) for a in np.linspace(0,TAU,49)[:-1]])
    lan=[window(b,F0,x,-14.7+1.0,.62,2.3,'gothic',lit=.95,bars=(1,3)) for x in (-3.1,3.1)]
    gab=[(-w,G0),(w,G0)]+[(w,y) for y in np.linspace(G0,ye,11)[1:]]+[(w*(1-t),ye+(yr-ye)*t) for t in np.linspace(0,1,9)[1:]]+[(-w*t,yr-(yr-ye)*t) for t in np.linspace(0,1,9)[1:]]+[(-w,y) for y in np.linspace(ye,G0,11)[1:-1]]
    wall(b,'ashlar',F0,-w,w,G0,yr,[door,rose]+lan,outer=gab)
    rose_window(b,F0,rose_c,rr,rose)
    portal(b,F0,door)
    # raked parapet, kneelers and gable cross
    for sg in (-1,1):
        p0=np.array([sg*(w+.25),ye-.25,z1-.12]); p1=np.array([0,yr+.28,z1-.12]); P,F,U=sweep([p0+(p1-p0)*t for t in np.linspace(0,1,8)],rect(.62,.30,.05),up=(0,0,1)); b.add('trim',P,F,U,tess=.8)
        P,F,_=box((sg*(w+.12),ye-.30,z1-.12),(.75,.6,.72),.06); b.add('trim',P,F)
        for i in range(1,7): q=p0+(p1-p0)*i/7; P,F,U=lathe([(.05,.1),(.13,.2),(.06,.3),(.12,.38),(0,.5)],8); b.add('trim',P+q,F,U)
    finial(b,(0,yr+.35,z1-.12),.9)
    for sg in (-1,1):                                                                                         # side walls
        Fs=flat_map((sg*w,0,(z0+z1)/2),(0,0,-sg)); L=(z1-z0)/2; hs=[window(b,Fs,u,-15.4,1.05,3.7,'gothic',lit=.9) for u in (-2.9,0,2.9)]
        wall(b,'ashlar',Fs,-L,L,G0,ye,hs)
        for u in (-4.45,-1.45,1.45,4.45):                                                                     # stepped buttresses with sloped offsets
            for (y0,y1,d) in ((G0-.4,-14.2,.95),(-14.2,-11.3,.6)):
                wbox(b,'ashlar',Fs,u,(y0+y1)/2,d/2,.6,y1-y0,d,.04,tint=jitter((.97,.96,.94),.04))
                Q=np.array([(0,0),(d+.04,0),(d+.04,.08),(0,.62)]); P=np.vstack([Fs(np.full(4,u-.34),y1+Q[:,1],Q[:,0]),Fs(np.full(4,u+.34),y1+Q[:,1],Q[:,0])]); fc=[(0,1,2),(0,2,3),(4,6,5),(4,7,6)]+[f for i in range(4) for f in ((i,i+4,(i+1)%4+4),(i,(i+1)%4+4,(i+1)%4))]; b.add('trim',P,orient(P,np.array(fc)),crease=20)
        for (y,pr) in ((G0+.7,STRING),(ye-.2,CORNICE)):
            S=np.array(pr)[::-1]; zz=np.linspace(z0,z1,12); P=np.array([[sg*(w+s[0]),y+s[1],z] for z in zz for s in S]); F=grid_faces(len(zz),len(S)); n=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); F=F if n[0]*sg+n[1]*0>0 else F[:,::-1]; b.add('trim',P,F,crease=35)
    gable_roof(b,-w,w,z0-.6,z1-.45,ye,yr,seed=3)
    for sg in (-1,1): tower(b,(sg*(w+.55),0,z1-.25),1.12,G0,-9.6,3.6,wins=[(math.radians(sg*38),-13.4,.4,1.5,'gothic'),(math.radians(sg*38),-16.6,.4,1.4,'gothic')],over=.2,crown=1.05,seed=31+sg,courses=(-14.4,),seg=28)
    # entrance steps, each a solid block bearing on the one below
    for i in range(6): P,F,_=box((0,G0+.1+.2*i,z1+2.0-.18*i-.2),(4.6-.3*i,.2,3.6-.36*i*1.0),.025); b.add('trim',P,F,tess=.7,tint=jitter((.95,.94,.92),.05))

def rose_window(b,W,c,R,outline):
    loop_sweep(b,'trim',W,outline,[(.34,-.02),(.34,.08),(.26,.15),(.12,.15),(.05,.07),(0,.05),(0,-.6)],crease=30)
    n=10; holes=[]
    def P(r,a): return (c[0]+r*math.cos(a),c[1]+r*math.sin(a))
    hub=[P(R*.17,a) for a in np.linspace(0,TAU,21)[:-1]]; holes.append(hub)
    for i in range(n):
        a=TAU*i/n+math.pi/2; da=TAU/n/2
        pet=[P(R*.26,a)]+[P(R*(.26+.34*t),a-da*.74*math.sin(math.pi*min(1,t*.62))) for t in np.linspace(.12,1,7)]+[P(R*.66,a)]+[P(R*(.26+.34*t),a+da*.74*math.sin(math.pi*min(1,t*.62))) for t in np.linspace(1,.12,7)]
        holes.append(pet); cc=P(R*.80,a+da); q=R*.135; holes.append([(cc[0]+q*math.cos(t),cc[1]+q*math.sin(t)) for t in np.linspace(0,TAU,15)[:-1]])
        cc=P(R*.80,a); q=R*.075; holes.append([(cc[0]+q*math.cos(t),cc[1]+q*math.sin(t)) for t in np.linspace(0,TAU,11)[:-1]])
    out=[P(R*1.002,a) for a in np.linspace(0,TAU,61)[:-1]]
    PP,F,_=extrude([out]+holes,-.36,-.16,.03); b.add('trim',W(PP[:,0],PP[:,1],PP[:,2]),F,crease=25)
    P2,T=cdt([out],[]); b.add('stained',W(P2[:,0],P2[:,1],np.full(len(P2),-.28)),T,(P2-np.asarray(c))/R*.5+.5)
    P3=W(P2[:,0]*1.0,P2[:,1],np.full(len(P2),-1.6)); b.add('room',P3,T,w=1.25)
    o=np.array(out); k=len(o); Q=np.vstack([W(o[:,0],o[:,1],np.full(k,-.55)),W(o[:,0],o[:,1],np.full(k,-1.6))]); b.add('room',Q,grid_faces(2,k,True),w=.6)

def portal(b,W,o):
    for i,(g,d) in enumerate(((0,-.62),(.24,-.40),(.48,-.18),(.72,.04))):                                     # stepped archivolts in receding orders
        loop_sweep(b,'trim',W,o,[(g+.24,d+.0),(g+.24,d+.22),(g+.20,d+.27),(g+.12,d+.30),(g+.03,d+.26),(g,d+.2),(g,d)],crease=40)
    L=np.asarray(o); u=0; y=L[:,1].min(); h=L[:,1].max()-y; w=2.3
    for sg in (-1,1):
        n=7
        for i in range(n):
            x=sg*(.02+w/2*(i+.5)/n); ys=np.linspace(y,y+h,120); k=inside(np.c_[np.full(120,x+sg*.05),ys],L); yt=ys[k].max() if k.any() else y+2.4
            wbox(b,'oak',W,x,(y+yt)/2,-.66,w/2/n*.95,yt-y,.1,.012,tint=jitter((.92,.85,.8),.14))
        for yy in (y+.5,y+1.5,y+2.4): 
            wbox(b,'iron_dark',W,sg*(w/4+.05),yy,-.595,w/2*.85,.09,.03,.01); 
            for i in range(5): P,F,_=box((0,0,0),(.06,.06,.05),.02); b.add('iron_dark',W(P[:,0]+sg*(.2+i*.2),P[:,1]+yy,P[:,2]-.575),F)
        P,F,U=sweep([(math.cos(a)*.13,math.sin(a)*.13,0) for a in np.linspace(0,TAU,20)[:-1]],ring(.018,6),closed=True); b.add('gold',W(P[:,0]+sg*.22,P[:,1]+y+1.35,P[:,2]-.56),F,U)
        for i in range(3):                                                                                    # nook shafts with capital and base
            x=sg*(w/2+.12+.24*i); d=-.40+.22*i+.05; Pp,F,U=lathe([(.12,0),(.12,.12),(.07,.2),(.06,.26),(.06,2.02),(.075,2.05),(.07,2.1),(.13,2.3),(.14,2.4)],12,cum=True); b.add('trim',W(Pp[:,0]+x,Pp[:,1]+y,Pp[:,2]+d+.03),F,U,crease=40)

# ---------------------------------------------------------------- outer ward
PLAT=(0.0,4.0,20.5,23.5)                                                                                     # plateau ellipse cx,cz,rx,rz
def ward(b):
    cx,cz,rx,rz=PLAT; k=.875; N=12; pts=[]; 
    for i in range(N): a=TAU*(i+.5)/N; pts.append(np.array([cx+rx*k*math.sin(a),0,cz+rz*k*math.cos(a)]))
    top=G0+4.0
    for i in range(N):
        p,q=pts[i],pts[(i+1)%N]; L=np.linalg.norm(q-p); u=(q-p)/L; out=np.cross((0,1,0),u); mid=(p+q)/2
        if np.dot(out,mid-[cx,0,cz])<0: u=-u
        W=flat_map(mid,u); gate=(i==N-1)
        if gate: gx=1.75; spans=[(-L/2,-gx-1.3),(gx+1.3,L/2)]
        else: spans=[(-L/2,L/2)]
        for (a,c) in spans:
            hs=[]
            if not gate:
                for x in np.arange(a+1.6,c-1.2,2.4): o=arch_outline(.14,1.0,'rect',1,x,G0+1.7); hs.append(o); loop_sweep(b,'trim',W,o,[(.1,0),(.1,.02),(0,0),(-.0,-.5)],crease=20)
            wall(b,'ashlar',W,a,c,G0-1.6,top,hs,du=.75,dy=.8); W2=flat_map(mid-np.cross(u,(0,1,0))*0,u)
            P=np.vstack([W(np.array([a,c,c,a]),np.array([top]*4),np.array([-.7,-.7,0,0]))]); b.add('trim',P,orient_up(P,[[0,1,2,3]]),tess=.8)
            P=W(np.array([a,c,c,a]),np.array([G0-.5,G0-.5,top,top]),np.array([-.7]*4)); b.add('ashlar',P,np.array([[1,0,3,2]]),tess=.9)
            wbox(b,'trim',W,(a+c)/2,top-.05,.04,c-a,.16,.2,.04,tess=.9)
            crenels(b,W,a,c,top+.0,-.14,pitch=1.15,mw=.68,h=.7,th=.36)
    for i in (1,3,5,6,8,10): tower(b,pts[i],1.55,G0-1.4,top+.5,3.4,over=.28,crown=1.2,seed=60+i,seg=30,roof=(i in (1,5,6,10)),wins=[(math.atan2(pts[i][0]-cx,pts[i][2]-cz)+s,G0+1.7,.26,1.1,'rect') for s in (-.6,.6)],lit=.8)
    for i in range(N):                                                                                        # solid octagonal piers close the plain corners of the wall
        if i in (1,3,5,6,8,10): continue
        P,F,U=lathe([(1.12,G0-1.6),(1.12,G0+.5),(.92,G0+.8),(.92,top+.55),(1.06,top+.62),(1.06,top+.80),(.95,top+.86),(.0,top+1.35)],8); b.add('ashlar',P+pts[i],F,U,crease=20,tess=.9)
        P,F,U=lathe([(.0,0),(.16,0),(.16,.06),(.08,.1),(.07,.15),(.17,.26),(.21,.38),(.17,.52),(.07,.6),(0,.62)],14); b.add('trim',P+pts[i]+[0,top+1.3,0],F,U)
    gz=(pts[N-1][2]+pts[0][2])/2; gatehouse(b,gz); return gz

def orient_up(P,F):
    F=np.asarray(F); n=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); return F if n[1]>0 else F[:,::-1]

def gatehouse(b,z):
    W=flat_map((0,0,z+.9),(1,0,0)); o=arch_outline(2.5,3.5,'gothic',9,0,G0-.0); top=G0+6.4; w=3.0
    ws=[window(b,W,x,G0+4.5,.42,1.15,'gothic',lit=1.0,scale=.7,bars=(0,2),t=.4) for x in (-.55,.55)]
    wall(b,'ashlar',W,-w,w,G0-1.6,top,[o]+ws); loop_sweep(b,'trim',W,o,[(.42,-.02),(.42,.10),(.34,.18),(.18,.18),(.08,.10),(.02,.10),(0,.03),(0,-2.4)],crease=30)
    Wb=flat_map((0,0,z-1.5),(-1,0,0)); wall(b,'ashlar',Wb,-w,w,G0-.4,top,[o]); 
    for sg in (-1,1): Ws=flat_map((sg*w,0,z-.3),(0,0,-sg)); wall(b,'ashlar',Ws,-1.2,1.2,G0-1.4,top)
    P=np.array([[-w,top,z-1.5],[w,top,z-1.5],[w,top,z+.9],[-w,top,z+.9]]); b.add('paving',P,orient_up(P,[[0,1,2,3]]),tess=.8)
    for (M,a,c) in ((W,-w,w),(Wb,-w,w),(flat_map((w,0,z-.3),(0,0,-1)),-1.2,1.2),(flat_map((-w,0,z-.3),(0,0,1)),-1.2,1.2)):
        corbel_table(b,shift(M,a),int((c-a)/.5),c-a,top+.02,0,.26,h=.5,w=.16); wbox(b,'trim',M,(a+c)/2,top+.1,.1,c-a+.3,.18,.34,.04); crenels(b,M,a,c,top+.18,.10,pitch=.85,mw=.5,h=.6,th=.3)
    gate_head(b,z)
    # portcullis: bars run in side grooves, chain to a winch slot above
    for i in range(9):
        x=-1.1+2.2*i/8; e=i in (0,8); P,F,U=sweep([(x,G0+(2.47 if e else 2.35),z+.35),(x,G0+5.4,z+.35)],ring(.035,6)); b.add('iron_dark',P,F,U)
        if not e: P,F,U=lathe([(0,-.22),(.05,0),(.04,.035),(0,.05)],6); b.add('iron_dark',P+[x,G0+2.345,z+.35],F,U)              # the outer bars run in the grooves and carry no spike
    for y in (2.5,2.85,3.2): P,F,_=box((0,G0+y,z+.35),(2.66,.06,.05),.01); b.add('iron_dark',P,F)
    for dz in (-.15,.15):                                                                                     # the grille drops through a slot between two ribs of the vault
        rib=[(p[0]*.985,p[1]-.02,z+.35+dz) for p in arch_outline(2.5,3.5,'gothic',9,0,G0)[1:]]+[(-1.25*.985,G0,z+.35+dz)]; P,F,U=sweep(rib,rect_ring(.085,.055) if 'rect_ring' in globals() else ring(.075,6)); b.add('trim',P,F,U)
    for sg in (-1,1):                                                                                         # stone guides on the jambs: the grille slides between them
        for dz in (-.09,.09): P,F,_=box((sg*1.215,G0+1.75,z+.35+dz),(.10,3.5,.09),.015); b.add('trim',P,F)
    for sg in (-1,1):
        tower(b,(sg*(w+.75),0,z+.35),1.3,G0-1.4,top+.2,3.7,over=.24,crown=1.15,seed=80+sg,seg=30,wins=[(math.radians(sg*12),G0+1.6,.3,1.2,'rect'),(math.radians(sg*12),G0+4.4,.34,1.2,'gothic')],courses=(G0+3.6,))
        # gate leaf standing open against the passage wall
        for i in range(6): P,F,_=box((sg*1.082,G0+1.01,z-.35-.2*i),(.09,1.92,.19),.012); b.add('oak',P,F,tint=jitter((.9,.84,.78),.14))             # square-headed leaves, low enough to swing under the spring of the vault
        for y in (.45,1.6):
            P,F,_=box((sg*1.024,G0+y,z-.85),(.03,.09,1.15),.01); b.add('iron_dark',P,F)
            P,F,U=lathe([(.0,-.09),(.026,-.09),(.026,.09),(.0,.09)],10); b.add('iron_dark',P+[sg*1.075,G0+y,z-.235],F,U); P,F,_=box((sg*1.17,G0+y,z-.235),(.20,.05,.05),.008); b.add('iron_dark',P,F); P,F,_=box((sg*1.04,G0+y,z-.262),(.05,.09,.06),.006); b.add('iron_dark',P,F)      # pintle let into the jamb, strap end wrapped round it
def gate_head(b,z):
    """oak transom across the passage and the fixed iron grating that fills the vault above it; the square leaves close against its underside"""
    P,F,_=box((0,G0+2.09,z-.19),(2.42,.17,.15),.015); b.add('oak',P,F,tint=(.86,.80,.74),tess=.4)
    for x in np.linspace(-.84,.84,7): y=1.264+math.sqrt(2.625**2-(abs(x)+1.375)**2); P,F,U=sweep([(x,G0+2.14,z-.19),(x,G0+y+.03,z-.19)],ring(.017,6)); b.add('iron_dark',P,F,U)
    y=2.62; w=-1.375+math.sqrt(2.625**2-(y-1.264)**2); P,F,_=box((0,G0+y,z-.19),(2*w+.06,.05,.02),.004); b.add('iron_dark',P,F)
def shift(M,a): 
    f=lambda U,Y,D: M(np.asarray(U)+a+.25,Y,D); f.R=M.R; return f

def bridge(b, p0, p1, y, w=3.3, n=3):
    """stone viaduct: voussoir arches spring from cutwater piers that go down to the rock"""
    p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); u=(p1-p0)/L; side=np.cross(u,(0,1,0)); mid=(p0+p1)/2
    pw=1.5; span=(L-pw*(n-1))/n; ybot=y-26; prof=[]; holes=[]
    outer=[(0,ybot+20)]; x=0
    ol=[(0.0,y+.0)]
    for i in range(n):
        a,c=x,x+span; r=span/2; ys=y-1.0-r
        arc=[(a+r-r*math.cos(t),ys+r*math.sin(t)) for t in np.linspace(0,math.pi,17)]
        if i==0: ol+=[(0,ys)]+arc[1:]
        else: ol+=arc
        if i<n-1: ol+=[(c,ybot),(c+pw,ybot)]
        x=c+pw
    ol+=[(L,y)]; ol=np.array(ol); 
    for sg in (1,-1):
        W=flat_map((p0+side*sg*w/2)*[1,0,1],u*(1 if sg>0 else -1))
        q=ol if sg>0 else ol*[-1,1]; q=np.array(q); ar=.5*np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]); q=q if ar>0 else q[::-1]
        gx=np.arange(.6,L,.9); g=np.array([(xx*(1 if sg>0 else -1),yy) for xx in gx for yy in np.arange(ybot+1,y,.9)]); g=g[inside(g,offset(q,-.2))]
        P2,T=cdt([q],g); b.add('ashlar',W(P2[:,0],P2[:,1],np.zeros(len(P2))),T,P2)
        x=0
        for i in range(n):                                                                                    # raised voussoir ring
            r=span/2; ys=y-1.0-r; m=17
            for k in range(m):
                t0,t1=math.pi*k/m+.006,math.pi*(k+1)/m-.006; ri,ro=r-.01,r+.5+(.12 if k==m//2 else 0); Q=np.array([(x+r-ri*math.cos(t0),ys+ri*math.sin(t0)),(x+r-ro*math.cos(t0),ys+ro*math.sin(t0)),(x+r-ro*math.cos(t1),ys+ro*math.sin(t1)),(x+r-ri*math.cos(t1),ys+ri*math.sin(t1))])
                Q=Q*[1 if sg>0 else -1,1]; Q=Q if tri_area(Q)>0 else Q[::-1]; P,F,_=extrude([Q],-.05,.07 if k!=m//2 else .13,.02); b.add('trim',W(P[:,0],P[:,1],P[:,2]),F,tint=jitter((.97,.96,.94),.07))
            x+=span+pw
        for (yy,h,d,sd) in ((y+.02,.22,.08,.36),): wbox(b,'trim',W,sgn(sg)*L/2,yy,d,L,h,sd,.05,tess=.8)
        wbox(b,'ashlar',W,sgn(sg)*L/2,y+.52,-.10,L,.8,.30,.02,tess=.8); wbox(b,'trim',W,sgn(sg)*L/2,y+.98,-.10,L,.14,.42,.04,tess=.8)
    x=0; H=lambda s,yy: p0+u*s+np.array([0,yy-p0[1],0])
    for i in range(n):                                                                                        # intrados
        r=span/2; ys=y-1.0-r; A=np.linspace(0,math.pi,17); P=np.array([H(x+r-r*math.cos(t),ys+r*math.sin(t))+side*s for t in A for s in (-w/2,0,w/2)]); F=grid_faces(17,3); n1=np.cross(P[F[16][1]]-P[F[16][0]],P[F[16][2]]-P[F[16][0]]); b.add('ashlar',P,F if n1[1]<0 else F[:,::-1],np.array([(s,r*t) for t in A for s in (0,w/2,w)]))
        if i<n-1:
            for s,sg in ((x+span,-1),(x+span+pw,1)):
                P=np.array([H(s,yy)+side*q for yy in np.linspace(ybot,ys,16) for q in (-w/2,0,w/2)]); F=grid_faces(16,3); n1=np.cross(P[F[0][1]]-P[F[0][0]],P[F[0][2]]-P[F[0][0]]); b.add('ashlar',P,F if np.dot(n1,u*sg)>0 else F[:,::-1])
            for sg in (-1,1):
                c=H(x+span+pw/2,0)+side*sg*w/2; Q=np.array([(-pw/2,0),(pw/2,0),(0,.9)]); 
                P=np.vstack([[H(x+span+pw/2+q[0],yy)+side*sg*(w/2+q[1]) for q in Q] for yy in list(np.linspace(ybot,ys-.8,14))]); F=grid_faces(14,3,True); 
                if signed(P,F)<0: F=F[:,::-1]
                b.add('ashlar',P,F,crease=20)
                top=np.vstack([P[-3:],[H(x+span+pw/2,ys+.7)+side*sg*w/2]]); b.add('trim',top,orient(top,np.array([(0,1,2),(0,1,3),(1,2,3),(2,0,3)])),crease=10)
        x+=span+pw
    P=np.array([H(s,y+.01)+side*q for s in np.linspace(0,L,24) for q in (-w/2,-w/6,w/6,w/2)]); b.add('paving',P,orient_up(P,grid_faces(24,4)),np.array([(s,q) for s in np.linspace(0,L,24) for q in (0,w/3,2*w/3,w)]))
def sgn(s): return 1 if s>0 else -1
def tri_area(Q): return .5*np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1])

TOWERS=dict(C=(-105,11.4,2.2,4.2,5.6),B=(100,11.3,1.85,2.0,5.0),D=(174,11.25,1.65,1.7,4.3))                  # angle, dist, r, wall top, roof height
def build(b):
    R=math.radians; meta={}
    for k,(a,d,r,yt,rh) in TOWERS.items():
        c=polar(R(a),d); out=R(a); ws=[]
        for y in (-14.6,-10.6,-6.4): ws+=[(out+s,y,.62,1.9,'gothic') for s in (-.75,.0,.75)]
        ws+=[(out+s,yt-2.6,.55,1.6,'gothic') for s in (-1.0,0,1.0)]
        if k=='C': ws+=[(out+math.pi+s,yt-2.4,.55,1.6,'gothic') for s in (-.55,.55)]
        tower(b,c,r,G0,yt,rh,ws,seed=ord(k),courses=(-12.0,-8.0,-3.6,.35),door=(out+math.pi,.0,.95,2.05) if k!='C' else (out+math.pi,.0,.95,2.05))
    keep(b,[R(v[0]) for v in TOWERS.values()])
    for (a,d,r,yt,rh) in TOWERS.values():                                                                    # each stair tower is bonded to the drum by a solid web of masonry
        c=V(math.sin(R(a)),0,math.cos(R(a))); t=np.cross((0,1,0),c); q0,q1=RK-.6,d; hw=.74*r
        for sg in (-1,1): Wb=flat_map(c*(q0+q1)/2+t*sg*hw,c*sg*-1 if np.dot(np.cross(c*sg*-1,(0,1,0)),t*sg)>0 else c*sg); wall(b,'ashlar',Wb,-(q1-q0)/2,(q1-q0)/2,G0-.2,-1.0,du=.3,dy=.8)
    gaps=[(R(a),math.asin(r/RT)+.035) for (a,d,r,yt,rh) in TOWERS.values()]
    piers=terrace(b,gaps); hall(b); gz=ward(b)
    # side wing on the right with its own slated roof
    w0=flat_map((13.2,0,2.0),(1,0,0)); 
    z0,z1=-1.6,6.0; x0,x1=7.0,15.6; ye,yr=-12.2,-8.6
    for sg,zz in ((1,z1),(-1,z0)):
        W=flat_map(((x0+x1)/2,0,zz),(sg,0,0)); hs=[window(b,W,u*sg,-16.2,.8,1.9,'round',lit=.9) for u in (-.2,2.2)]; wall(b,'ashlar',W,-(x1-x0)/2,(x1-x0)/2,G0,ye,hs)
    W=flat_map((x1,0,(z0+z1)/2),(0,0,-1)); L=(z1-z0)/2; gab=[(-L,G0),(L,G0),(L,-15),(L,ye),(L/2,(ye+yr)/2),(0,yr),(-L/2,(ye+yr)/2),(-L,ye),(-L,-15)]
    hs=[window(b,W,u,-16.2,.8,1.9,'round',lit=.9) for u in (-2.0,2.0)]+[window(b,W,0,-12.4,.8,1.7,'round',lit=1.1)]; wall(b,'ashlar',W,-L,L,G0,yr,hs,outer=gab)
    gable_roof(b,-z1,-z0,x0,x1+.3,ye,yr,axis='x',seed=9)
    zz=np.linspace(z0+.05,z1-.05,30); rod_l=[(math.sqrt(RK*RK-z*z)+.05,yr-(yr-ye)*abs(z-(z0+z1)/2)/((z1-z0)/2)+.16,z) for z in zz]                  # lead flashing where the roofs meet the drum
    P,F,U=sweep(np.array(rod_l),ring(.075,8)); b.add('copper',P,F,U,tint=(.42,.46,.52))
    xx=np.linspace(-4.75,4.75,40); P,F,U=sweep(np.array([(x,-3.9-(5.5)*abs(x)/4.7+.16,math.sqrt(RK*RK-x*x)+.05) for x in xx]),ring(.075,8)); b.add('copper',P,F,U,tint=(.42,.46,.52))
    P,F,_=box((13.2,-9.4,.6),(.9,3.6,.9),.04); b.add('ashlar',P,F,tess=.7); P,F,_=box((13.2,-7.55,.6),(1.15,.22,1.15),.05); b.add('trim',P,F)
    for dx in (-.2,.2): P,F,U=lathe([(.13,0),(.15,.1),(.12,.5),(.14,.55),(.14,.6),(.1,.6)],12); b.add('terracotta',P+[13.2+dx,-7.45,.6],F,U)
    d=norm(V(.36,0,1)); p0=V(0,G0,gz+1.0); bridge(b,p0,p0+d*22.0,G0)
    meta.update(gate_z=float(gz),bridge_end=(p0+d*22).tolist(),bridge_dir=d.tolist(),piers=[float(p) for p in piers])
    return meta
