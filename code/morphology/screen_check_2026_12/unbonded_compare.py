import os
import sys, warnings, json, glob; warnings.filterwarnings('ignore')
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(_H,'..','pipeline_walkthrough')); sys.path.insert(0,_H)
import mofwulff as new; import importlib.util as _u; _sp=_u.spec_from_file_location('mofwulff_v6', os.path.join(_H,'mofwulff_v6_original.py')); old=_u.module_from_spec(_sp); _sp.loader.exec_module(old)
from pymatgen.core import Structure
from common import *
M=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','unbonded_metals.json')))
res={}
for i,v in M.items():
    if not v: continue
    s=Structure.from_file(glob.glob(f'{ROOT}/*/**/structures/{i}/bulk_r800_f0.05.cif',recursive=True)[0])
    def free_metals(mw):
        nbs=s.get_all_neighbors(getattr(mw,"BOND_REACH",mw.OUT_REACH)); lig=mw.ligand_donors(s,nbs); sym=[x.specie.symbol for x in s]
        n=0
        for k in range(len(s)):
            if not mw.is_metal(sym[k]): continue
            if not any(mw.bond_kind(sym[k],sym[x.index],x.nn_distance,k in lig,x.index in lig,**({'long_contacts':True} if mw is new else {})) for x in nbs[k]): n+=1
        return n
    bo,_=old.building_blocks(s); bn,_=new.building_blocks(s)
    res[i]=dict(metals=BYID[i]['metals'], free_old=free_metals(old), free_new=free_metals(new), blocks_old=old.summarize_blocks(bo)['blocks'], blocks_new=new.summarize_blocks(bn)['blocks'])
    print(i, res[i]['metals'], res[i]['free_old'],'->',res[i]['free_new'], len(res[i]['blocks_old']),'->',len(res[i]['blocks_new']))
json.dump(res,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','unbonded_compare.json'),'w'),indent=1)
