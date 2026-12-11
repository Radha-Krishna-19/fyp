import os
import sys, glob, json, warnings, time
warnings.filterwarnings("ignore")
import os; _H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(_H,'..','pipeline_walkthrough')); sys.path.insert(0,_H)
import mofwulff as mw, numpy as np
from common import *
from fix_faces import close_families, spans_3d
out = []
t0 = time.time()
for r in ROWS:
    if r['status'] != 'ok': continue
    i = r['id']; m = meta(i)
    f = glob.glob(f'{ROOT}/*/**/structures/{i}/bulk_r800_f0.05.cif', recursive=True)
    if not f: out.append(dict(id=i, err='no bulk cif')); continue
    try:
        info = mw.standardize(f[0], symprec=m['config']['symprec'])
        allf = mw.face_families(info['conv'], info['rotations'], 1, 999, None, ops=info['ops'])
        n = int(m['config']['n_families'])
        old = allf[:n]
        same = [x['key'] for x in old] == [x['key'] for x in m['families']]
        new, added = close_families(info['conv'], allf, n)
        def bf(fams):
            w = mw.wulff(info['conv'], fams, {x['key']: 1.0 / x['d_eff'] for x in fams}, info['rotations'])
            return mw.name_habit(w, fams, info['crystal_system'], info['conv'])
        rec = dict(id=i, name=r['name'], sg=info['space_group'], reproduced=same, spans_old=spans_3d(info['conv'], old),
                   added=(added['name'] if added else None), added_d_eff=(round(added['d_eff'], 3) if added else None),
                   habit=r['habit'], bfdh_old=bf(old), bfdh_new=(bf(new) if added else None))
    except Exception as e:
        rec = dict(id=i, err=repr(e)[:200])
    out.append(rec)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results','open_analysis.json'), 'w'), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print(len(out), 'MOFs', round(time.time() - t0), 's')
