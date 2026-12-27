import bpy, sys, os, json, time, pickle; sys.path.insert(0,os.path.dirname(__file__))
from geo import *
import castle, greenhouse, nature
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); t0=time.time()
b=Builder(); meta=castle.build(b); print('castle',round(time.time()-t0,1))
m2,doors=greenhouse.build(b,meta['piers'],meta); meta.update(m2); print('greenhouse',round(time.time()-t0,1))
protos=nature.build(b,meta); rg=nature.ranges(); print('nature',round(time.time()-t0,1))
TESS=dict(ashlar=.95,paving=.75,floor_gh=.5,room=.6,soil=.5,curtain=.7,rock=None)
out={'static':{},'protos':{},'doors':{},'far':{}}
for m in b.parts: out['static'][m]=b.finalize(m,TESS.get(m))
for k,p in protos.items(): out['protos'][k]={m:p.finalize(m) for m in p.parts}
for k,(d,o) in doors.items(): out['doors'][k]={m:d.finalize(m) for m in d.parts}; meta.setdefault('doors',{})[k]=[float(x) for x in o]
out['far']={m:rg.finalize(m) for m in rg.parts}
tot=0
for g in ('static','far'):
    for m,x in out[g].items(): print(f"{g}/{m:10s} v={len(x['P']):7d} t={len(x['F']):7d}"); tot+=len(x['F'])
for k,v in out['protos'].items(): c=sum(1 for i in meta['inst'] if i['k']==k); t=sum(len(x['F']) for x in v.values()); print('proto',k,t,'x',c); tot+=t*c
print('total tris',tot,'flowers',len(meta['flowers']),'time',round(time.time()-t0,1))
pickle.dump(out,open(f'{OUT}/raw.pkl','wb')); json.dump(meta,open(f'{OUT}/meta.json','w'))
