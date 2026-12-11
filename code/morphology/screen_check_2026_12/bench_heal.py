import os
import sys, warnings; warnings.filterwarnings('ignore')
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(_H,'..','pipeline_walkthrough')); sys.path.insert(0,_H)
import mofwulff as new; import importlib.util as _u; _sp=_u.spec_from_file_location('mofwulff_v6', os.path.join(_H,'mofwulff_v6_original.py')); old=_u.module_from_spec(_sp); _sp.loader.exec_module(old)
from bench_compare import cifs
def run(mw,c):
    info=mw.standardize(c); out=[]
    for f in mw.face_families(info['conv'],info['rotations'],1,6,None,ops=info['ops']):
        for sl in mw.block_slabs(info['conv'],info['prim'],f['rep']):
            miss,tot=mw.broken_bonds(sl)
            st,m_side,status=mw.heal(sl,miss)
            out.append((f['key'],len(sl['slab']),dict(tot),len(st),status))
    return out
for k,c in cifs.items():
    a=run(old,c); b=run(new,c); print(k, 'IDENTICAL' if a==b else 'DIFFERENT', a[:2])
