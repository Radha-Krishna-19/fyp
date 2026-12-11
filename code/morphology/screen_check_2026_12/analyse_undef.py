import os
from common import *
import collections, json
EV=16.021766
COND={'liquid_298K':-0.5695,'vapour_298K_RH50':-0.5874,'vapour_400K_1bar':-0.6857}
def gam(s,dmu,key='gamma_relaxed_J_m2'):
    g=s[key]
    if g in ('','nan'): return None
    if key=='gamma_relaxed_J_m2' and s['converged']!='True': return None
    return float(g) + int(float(s['n_water'] or 0))/(2*float(s['area_A2']))*EV*(-dmu)
def fam_min(i,dmu,key='gamma_relaxed_J_m2'):
    best={}
    for s in slabs(i):
        g=gam(s,dmu,key)
        if g is None: continue
        f=s['family']
        if f not in best or g<best[f][0]: best[f]=(g,s)
    return best
und=[r for r in ROWS if r['habit'].startswith('undefined')]
rec=[]
for r in und:
    i=r['id']; liq=fam_min(i,COND['liquid_298K'])
    neg={f:v for f,v in liq.items() if v[0]<=0}
    kinds=set(); detail={}
    for f,(g,s) in neg.items():
        nw=int(float(s['n_water'] or 0))
        # find the driest standard condition at which the family's minimum becomes positive
        pos=[c for c,d in COND.items() if fam_min(i,d)[f][0]>0]
        st=fam_min(i,COND['liquid_298K'],'gamma_static_J_m2').get(f,(None,))[0]
        if nw==0 and abs(g)<0.003: k='zero: cut passes between weakly held layers'
        elif pos: k='positive in drier conditions'
        elif st is not None and st>0: k='negative only after relaxation'
        else: k='negative even unrelaxed'
        kinds.add(k); detail[f]=dict(gamma_liq=round(g,4), n_water=nw, status=s['status'][:30], positive_in=pos, static_liq=(round(st,4) if st is not None else None), kind=k)
    rec.append(dict(id=i,name=r['name'],metals=r['metals'],sg=r['space_group'],faces=detail,kinds=sorted(kinds)))
json.dump(rec,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','undefined_analysis.json'),'w'),indent=1,ensure_ascii=False)
print(collections.Counter(tuple(x['kinds']) for x in rec))
print(collections.Counter(k for x in rec for f in x['faces'].values() for k in [f['kind']]))
