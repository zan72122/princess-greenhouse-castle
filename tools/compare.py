#!/usr/bin/env python3
"""Before/After table from eye.py + eye_extra.py reports. usage: compare.py > table.md   (reads eye_before/, eye_after/)"""
import json, os, sys
D=dict(before='',after=(sys.argv[1].rstrip('/')+'/') if len(sys.argv)>1 else '')
V=['hero','front','back','side','high','low','inside','princess']
def rep(s,v): return json.load(open(f'{D[s]}eye_{s}/report.json' if v=='hero' else f'{D[s]}eye_{s}/views/{v}/report.json'))
X={s:json.load(open(f'{D[s]}eye_{s}/extra.json')) for s in ('before','after')}
def cell(r): c=[(x['lap_var'],i,j) for i,row in enumerate(r['grid_3x3']) for j,x in enumerate(row)]; m=min(c); return m[0],'上中下'[m[1]]+'左中右'[m[2]]
def f(x): return f'{x:g}'
def row(v):
    a,b=rep('before',v),rep('after',v); o=[]
    def add(n,p,q,d=True): o.append(f'| {n} | {f(p)} | {f(q)} | {(q-p):+.3g}'+(f' ({(q/p-1)*100:+.0f}%)' if d and p else '')+' |')
    for k in ('1440','720','360'): add(f'laplacian_var {k}px',a['laplacian_var_by_scale'][k],b['laplacian_var_by_scale'][k])
    add('micro_detail_ratio (1440/360)',a['micro_detail_ratio_1440_over_360'],b['micro_detail_ratio_1440_over_360'])
    for k in ('p1','p50','p99','highlight_ratio_ge250','shadow_ratio_le10'): add('brightness '+k,a['brightness'][k],b['brightness'][k],False)
    add('lab a 平均',a['lab_ab_mean']['a_mean_signed'],b['lab_ab_mean']['a_mean_signed'],False); add('lab b 平均',a['lab_ab_mean']['b_mean_signed'],b['lab_ab_mean']['b_mean_signed'],False)
    add('lr_gradient_index',a['light_left_right']['lr_gradient_index'],b['light_left_right']['lr_gradient_index'],False)
    ca,cb=cell(a),cell(b); o.append(f'| grid_3x3 最小セル lap_var | {f(ca[0])}（{ca[1]}） | {f(cb[0])}（{cb[1]}） | {cb[0]-ca[0]:+.3g} |'); g=lambda r: r['grid_3x3'][2][2]['lap_var']; add('grid_3x3 右下セル lap_var',g(a),g(b))
    add('symmetry_error_mean_abs',a['symmetry_error_mean_abs'],b['symmetry_error_mean_abs'],False)
    for k,n in (('band','補助 band（横縞）'),('blown_white_ratio','補助 blown_white'),('dark_ratio_le12','補助 dark_le12'),('chroma_mean','補助 chroma 平均')): add(n,X['before'][v][k],X['after'][v][k],False)
    if v=='hero': o.append('| depth | reliable=%s（%s） | reliable=%s（%s） | |'%(str(a['depth']['reliable']).lower(),a['depth']['note'],str(b['depth']['reliable']).lower(),b['depth']['note']))
    return o
if __name__=='__main__':
    for v in V: print(f'### {v}\n\n| 指標 | Before | After | 差 |\n|---|---|---|---|'); print('\n'.join(row(v))+'\n')
    if os.path.exists(D['after']+'eye_after/regions/report.json'):
        R={s:json.load(open(f'{D[s]}eye_{s}/regions/report.json')) for s in X}; print('### hero の領域別\n'); print(json.dumps({k:type(x).__name__ for k,x in R['before'].items()})[:0])
        A,B=[r.get('regions',r) for r in (R['before'],R['after'])]; L=lambda q: {i['name']:i for i in q} if isinstance(q,list) else q; A,B=L(A),L(B); print('| 領域 | lap_var | 平均の明るさ | p99 | ≥250 |\n|---|---|---|---|---|')
        for k in A:
            p,q=A[k],B[k]; w=lambda *n: next((f"{f(p[m])} → {f(q[m])}" for m in n if m in p),'—'); print(f"| {k} | {w('lap_var','laplacian_var')} | {w('mean_brightness','mean')} | {w('p99_brightness','p99')} | {w('highlight_ratio_ge250','ge250')} |")
