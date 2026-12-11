import csv,glob,json,numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__))
REPO=os.path.abspath(os.path.join(HERE,'..','..','..'))
ROOT=os.environ.get('FYP_RESULT_ZIPS', os.path.join(HERE,'zips'))   # the team's unzipped result folders
ROWS=list(csv.DictReader(open(os.path.join(REPO,'data','qmof_screen','QMOF200_results_all.csv'))))
BYID={r['id']:r for r in ROWS}
def meta(i):
    f=glob.glob(f'{ROOT}/*/**/cache/{i}/meta.json',recursive=True); return json.load(open(f[0])) if f else None
def members(m, rep):
    rots=[np.array(R) for R in m['_rotations']]
    return {tuple(int(x) for x in np.array(rep)@R) for R in rots} | {tuple(-int(x) for x in np.array(rep)@R) for R in rots}
def normals(m, keys=None):
    L=np.array(m['conv_lattice']); Rr=np.linalg.inv(L).T
    out=[]
    for f in m['families']:
        if keys is not None and f['key'] not in keys: continue
        for h in members(m,f['rep']): out.append(np.array(h)@Rr)
    return np.array(out)
def rank(N): return 0 if len(N)==0 else int(np.linalg.matrix_rank(N,tol=1e-6*abs(N).max()))
SLABS=[]
_seen=set()
for f in glob.glob(f'{ROOT}/*/**/tierA_slabs*.csv',recursive=True):
    for r in csv.DictReader(open(f)):
        k=(r['mof'],r['family'],r['termination'],r['z0_A'])
        if k in _seen: continue
        _seen.add(k); SLABS.append(r)
def slabs(i): return [s for s in SLABS if s['mof']==i]
def fgam(i, key='gamma_relaxed_J_m2'):
    out={}
    for s in slabs(i):
        v=s.get(key) or ''
        if v not in ('','nan'):
            g=float(v); out[s['family']]=min(out.get(s['family'],1e9),g)
    return out
