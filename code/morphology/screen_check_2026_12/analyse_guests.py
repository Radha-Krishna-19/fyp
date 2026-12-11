import os
import json, re, collections
from common import *
from pymatgen.core import Composition
SOLV = {Composition(f).reduced_formula for f in ['H2O','C4H8O','C3H7NO','CH4O','C2H6O','C3H6O','C2H3N','C4H9NO','C4H8O2','C2H6OS','C5H5N','CH2Cl2','CHCl3','C6H6','C7H8','C3H8O','C4H10O','C2H4O2','C6H12','NH3','C6H14','C5H9NO','C3H7NO2','C2H6O2']}
out={}
for r in ROWS:
    if r['status']!='ok': continue
    m=meta(r['id']); notes=' '.join(m['notes'])
    g=re.search(r"guests removed: (\{.*?\})", notes)
    frags=eval(g.group(1)) if g else {}
    nonsolv={k:v for k,v in frags.items() if Composition(k).reduced_formula not in SOLV}
    b=json.load(open(glob.glob(f'{ROOT}/*/**/cache/{r["id"]}/bulk_r800_f0.05.json',recursive=True)[0]))
    out[r['id']]=dict(name=r['name'],metals=r['metals'],natoms=int(r['natoms']),kept=b['n_atoms'],nonsolvent=nonsolv,solvent={k:v for k,v in frags.items() if k not in nonsolv},habit=r['habit'][:40])
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','guest_analysis.json'),'w'),indent=1)
aff={k:v for k,v in out.items() if v['nonsolvent']}
print('MOFs with non-solvent fragments removed:',len(aff),'of',len(out))
c=collections.Counter()
for v in aff.values():
    for k in v['nonsolvent']: c[k]+=1
print(c.most_common(40))
