"""raw.pkl (+ baked light) -> quantised binary. Layout described in world.json; meshopt packing happens in pack.mjs"""
import sys, json, pickle, numpy as np, os
def quant(x, bake=None, hiN=False):
    P=x['P']; lo,s=x['Q'] if 'Q' in x else (P.min(0),float(max((P.max(0)-P.min(0)).max(),1e-6))); n=len(P)
    A={}; q=np.zeros((n,4),np.uint16); q[:,:3]=np.round((P-lo)/s*65535); q[:,3]=np.round(np.clip(x['W'],0,1)*65535); A['pos']=q
    N=x['N']/(np.linalg.norm(x['N'],axis=1,keepdims=True)+1e-12)
    if hiN: m=np.zeros((n,4),np.int16); m[:,:3]=np.round(N*32767)
    else: m=np.zeros((n,4),np.int8); m[:,:3]=np.round(N*127)
    A['nrm']=m
    U=x['U']; ul=U.min(0); us=float(max((U.max(0)-ul).max(),1e-6)); A['uv']=np.round((U-ul)/us*65535).astype(np.uint16)
    t=np.zeros((n,4),np.uint8); t[:,:3]=np.round(np.clip(x['T'],0,1)*255); t[:,3]=np.round(np.clip(x['ao'],0,1)*255) if 'ao' in x else 255; A['col']=t
    if bake is not None:
        for k in bake: A[k]=bake[k]
    return A, dict(o=lo.tolist(),s=s,uo=ul.tolist(),us=us)
def split(x,bk):
    """cut a static mesh into spatial cells so the renderer can cull what is off screen: greenhouse level, four castle quadrants, cliffs"""
    F=x['F']; c=x['P'][F].mean(1); top=c[:,1]>-1.6; low=c[:,1]<-19.5; q=(c[:,0]>0).astype(int)+2*(c[:,2]>2).astype(int); r=np.where(top,0,np.where(low,5,1+q)); out=[]
    ids=np.unique(r); cnt=[int((r==i).sum()) for i in ids]
    if len(F)<6000 or len(ids)==1: return [(x,bk)]
    lo=x['P'].min(0); Q=(lo,float((x['P'].max(0)-lo).max()))                                              # one grid for all cells, so shared edges land on the same point
    for i in ids:
        f=F[r==i]; u,inv=np.unique(f,return_inverse=True); out.append(({**{k:x[k][u] for k in x if k!='F'},'F':inv.reshape(-1,3),'Q':Q},None if bk is None else {k:bk[k][u] for k in bk}))
    return out
def write(groups, path, hi=('glass','gold','copper','skin','lampglass','wglass','hair','eye','dress','sash','lash','gem')):
    blob=bytearray(); man=[]
    for g,name,x,bake in groups:
        A,info=quant(x,bake,name in hi); e=dict(g=g,m=name,nv=len(x['P']),**info,a={})
        F=x['F'].astype(np.uint32)
        for k,arr in list(A.items())+[('idx',F.reshape(-1))]:
            while len(blob)%8: blob.append(0)
            raw=arr.tobytes(); e['a'][k]=dict(off=len(blob),len=len(raw),t=str(arr.dtype),n=1 if arr.ndim==1 else arr.shape[1]); blob+=raw
        man.append(e)
    open(path+'.bin','wb').write(blob); return man
if __name__=='__main__':
    W,OUT=sys.argv[1:3]; raw=pickle.load(open(f'{W}/raw.pkl','rb')); meta=json.load(open(f'{W}/meta.json')); bk=pickle.load(open(f'{W}/bake.pkl','rb')) if os.path.exists(f'{W}/bake.pkl') else {}
    G=[('static',m,a,b) for m,x in raw['static'].items() for a,b in split(x,bk.get(('static',m)))]+[('far',m,x,None) for m,x in raw['far'].items()]
    for k,v in raw['protos'].items(): G+=[('proto:'+k,m,x,None) for m,x in v.items()]
    for k,v in raw['doors'].items(): G+=[('door:'+k,m,x,None) for m,x in v.items()]
    if os.path.exists(f'{W}/princess.pkl'):
        pr=pickle.load(open(f'{W}/princess.pkl','rb')); G+=[('princess:body',m,x,None) for m,x in pr['body'].items()]+[('princess:arm',m,x,None) for m,x in pr['arm'].items()]; meta['princess']=dict(tip=pr['tip'],shoulder=pr['shoulder'])
    os.makedirs(OUT,exist_ok=True); man=write(G,f'{OUT}/world'); meta['meshes']=man
    if ('probe','flowers') in bk: meta['flowerLight']=bk[('probe','flowers')].tolist(); meta['instLight']=bk[('probe','inst')].tolist()
    json.dump(meta,open(f'{OUT}/world.raw.json','w'),separators=(',',':')); print('bytes',os.path.getsize(f'{OUT}/world.bin')//1024,'KB')
