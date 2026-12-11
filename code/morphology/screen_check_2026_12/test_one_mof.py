import sys, glob, warnings, time, json; warnings.filterwarnings('ignore')
import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','pipeline_walkthrough')); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mofwulff as mw
from common import ROOT
i=sys.argv[1]; out=f'test_out_{i}'
cif=glob.glob(f'{ROOT}/*/**/structures/{i}/bulk_r800_f0.05.cif',recursive=True)[0]
t=time.time(); eng=mw.Engine(device='cpu')
res=mw.run_mof(eng, i, cif, out, n_families=4, relax_steps=int(sys.argv[2]), relax_top_k=2, cap='water', max_terms=8)
meta, fams, recs = res[0], res[1], res[2]
print('families', [f['name'] for f in fams])
row=mw.wulff_report(meta, fams, recs, out, 'water', dmu=-0.5695)
print('REPORT', row if not isinstance(row,tuple) else row[0])
print('secs', round(time.time()-t))
