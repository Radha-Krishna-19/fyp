import os
import sys, warnings, json, glob; warnings.filterwarnings('ignore')
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(_H,'..','pipeline_walkthrough')); sys.path.insert(0,_H)
import mofwulff as new; import importlib.util as _u; _sp=_u.spec_from_file_location('mofwulff_v6', os.path.join(_H,'mofwulff_v6_original.py')); old=_u.module_from_spec(_sp); _sp.loader.exec_module(old)
from common import *
ch=[]; still_open=[]
for r in ROWS:
    if r['status']!='ok': continue
    i=r['id']; m=meta(i)
    f=glob.glob(f'{ROOT}/*/**/structures/{i}/bulk_r800_f0.05.cif',recursive=True)[0]
    info=old.standardize(f, symprec=0.1)
    a=old.face_families(info['conv'],info['rotations'],1,4,None,ops=info['ops'])
    b=new.face_families(info['conv'],info['rotations'],1,4,None,ops=info['ops'])
    if [x['key'] for x in a]!=[x['key'] for x in b]:
        w=new.wulff(info['conv'],b,{x['key']:1/x['d_eff'] for x in b},info['rotations'])
        ch.append((i,[x['name'] for x in b][-1],w['bounded']))
print('families changed:',len(ch),'| all BFDH shapes closed after fix:',all(c[2] for c in ch))
print(ch)
