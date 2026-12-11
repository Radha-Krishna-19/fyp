import os
import sys, warnings, json, glob; warnings.filterwarnings('ignore')
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(_H,'..','pipeline_walkthrough')); sys.path.insert(0,_H)
import mofwulff as new; import importlib.util as _u; _sp=_u.spec_from_file_location('mofwulff_v6', os.path.join(_H,'mofwulff_v6_original.py')); old=_u.module_from_spec(_sp); _sp.loader.exec_module(old)
from pymatgen.core import Structure
from common import *
M=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','unbonded_metals.json')))
ch=[]
for r in ROWS:
    if r['status']!='ok': continue
    i=r['id']
    s=Structure.from_file(glob.glob(f'{ROOT}/*/**/structures/{i}/bulk_r800_f0.05.cif',recursive=True)[0])
    a=old.summarize_blocks(old.building_blocks(s)[0]); b=new.summarize_blocks(new.building_blocks(s)[0])
    if a!=b: ch.append(dict(id=i, metals=r['metals'], in_unbonded=bool(M.get(i)), old=a, new=b))
json.dump(ch,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','blocks_changed.json'),'w'),indent=1)
print('blocks changed:', len(ch), '| of which unbonded-metal MOFs:', sum(c['in_unbonded'] for c in ch))
for c in ch:
    if not c['in_unbonded']: print(c['id'], c['metals'], c['old']['blocks'], '->', c['new']['blocks'])
