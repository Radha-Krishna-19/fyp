"""Rod label check: rebuild the Wulff report of the 4 MOFs whose closing faces could not be cut, from the
stored slab results, with the corrected wulff_report (families read back from meta.json, as a re-report would)."""
import sys, os, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline_walkthrough'))
import mofwulff as mw
from common import *
def recs_of(i):
    num = lambda v: float(v) if v not in ('', 'nan') else None
    return [dict(family=s['family'], face=s['face'], cap=s['cap'], status=s['status'], termination=s['termination'],
                 gamma_static_J_m2=num(s['gamma_static_J_m2']), gamma_relaxed_J_m2=num(s['gamma_relaxed_J_m2']),
                 converged=s['converged'] == 'True', n_water=int(float(s['n_water'] or 0)), area_A2=float(s['area_A2']))
            for s in slabs(i)]
for i in ['qmof-691b73e', 'qmof-fe2bc2d', 'qmof-5c218b6', 'qmof-e33a82c']:
    m = meta(i)
    row, w = mw.wulff_report(m, m['families'], recs_of(i), '/tmp', 'water', dmu=-0.5695)
    print(i, BYID[i]['space_group'], '|', row['habit'])
