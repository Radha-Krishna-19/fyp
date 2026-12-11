import os
import glob, json, collections, warnings; warnings.filterwarnings('ignore')
from pymatgen.core import Structure, Element
from common import *
DON={'O','N','S','F','Cl'}
def metal(e): return Element(e).is_metal or e in ('Ge','Sb')
res={}
for r in ROWS:
    if r['status']!='ok': continue
    s=Structure.from_file(glob.glob(f'{ROOT}/*/**/structures/{r["id"]}/bulk_r800_f0.05.cif',recursive=True)[0])
    per=collections.defaultdict(lambda:[0,0])
    nb=s.get_all_neighbors(3.2)
    for k,site in enumerate(s):
        e=site.specie.symbol
        if not metal(e): continue
        inn=sum(1 for n in nb[k] if n.specie.symbol in DON and n.nn_distance<=2.55)
        out=sum(1 for n in nb[k] if n.specie.symbol in DON and 2.55<n.nn_distance<=3.2)
        if inn==0 and out>=2: per[e][0]+=1
        per[e][1]+=1
    res[r['id']]={e:v for e,v in per.items() if v[0]>0}
json.dump(res,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','unbonded_metals.json'),'w'),indent=1)
aff={k:v for k,v in res.items() if v}
print('MOFs with a metal that has no bond within 2.55 A but donors at 2.55-3.2 A:', len(aff))
print(collections.Counter(e for v in aff.values() for e in v).most_common())
