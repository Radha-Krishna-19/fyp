import os
import sys, warnings, json, importlib; warnings.filterwarnings('ignore')
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(_H,'..','pipeline_walkthrough')); sys.path.insert(0,_H)
import mofwulff as new; import importlib.util as _u; _sp=_u.spec_from_file_location('mofwulff_v6', os.path.join(_H,'mofwulff_v6_original.py')); old=_u.module_from_spec(_sp); _sp.loader.exec_module(old)
B=os.path.join(_H,'..')+'/'
cifs={'ZIF-8':B+'steps1_8_check/input_cifs/ZIF-8.cif','HKUST-1':B+'chgnet_wulff/example_inputs/HKUST-1.cif','Mg-MOF-74':B+'steps1_8_check/input_cifs/MgMOF-74.cif','UiO-66':B+'steps1_8_check/input_cifs/UIO-66.cif'}
def summary(mw, cif):
    info=mw.standardize(cif); blocks,_=mw.building_blocks(info['prim'])
    fams=mw.face_families(info['conv'],info['rotations'],1,6,None,ops=info['ops'])
    out=dict(sg=info['space_group'], n_conv=info['n_atoms_conv'], n_prim=info['n_atoms_prim'], notes=info['notes'], blocks=mw.summarize_blocks(blocks), fams=[f['key'] for f in fams], slabs={})
    for f in fams:
        sl=mw.block_slabs(info['conv'],info['prim'],f['rep'])
        out['slabs'][f['key']]=[(len(x['structure']) if isinstance(x,dict) and 'structure' in x else str(type(x))) for x in sl] if isinstance(sl,list) else str(sl)[:80]
    return out
res={}
for k,c in (cifs.items() if __name__=='__main__' else []):
    a=summary(old,c); b=summary(new,c)
    res[k]=dict(identical=json.dumps(a,sort_keys=True,default=str)==json.dumps(b,sort_keys=True,default=str), old=a, new=b)
    print(k, 'IDENTICAL' if res[k]['identical'] else 'DIFFERENT', a['blocks'], a['fams'], {f:len(v) if isinstance(v,list) else v for f,v in a['slabs'].items()})
if __name__=='__main__':   # only when run as a script; importing summary() elsewhere must not touch the stored result
    json.dump(res,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','benchmark_compare.json'),'w'),indent=1,default=str)
