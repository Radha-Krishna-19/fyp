"""
make_rescoring_notebook.py - writes rescoring_kaggle.ipynb, the notebook the team runs on Kaggle.

Re-run after editing:  python code/morphology/rescoring/make_rescoring_notebook.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))


def md(t):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': t.strip('\n').splitlines(True)}


def code(t):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': t.strip('\n').splitlines(True)}


cells = [
    md(r"""
# Second-model check of the QMOF-200 screen (team G070)

**Purpose.** Every surface energy, and so every shape, of our screen comes from one model, CHGNet. This notebook tests
whether the results hinge on that choice, in two parts, and saves everything to files as proof of the run.

**Part A: how close are the models to DFT on our own MOFs?** The uMOF data set (2026) contains DFT calculations
(r2SCAN-D4) on slightly shaken copies of 188 of our 199 MOFs. For every one of those copies we compute the energy and
the forces with CHGNet 0.3.0 (the version our screen used), CHGNet + D3 dispersion, MACE-MP-0 and uMOF-MH, and compare
with DFT. No DFT is run by us.

**Part B: do the shapes change with a different model?** For each of the 194 finished MOFs, the slabs CHGNet relaxed
are re-scored, unchanged, by uMOF-MH and MACE-MP-0, and by CHGNet itself as a control. Surface energies are computed
with the screen's own formula and water reference, and the shape is rebuilt with the screen's own Wulff code.
A MOF whose shape or cheapest face changes between models is flagged: those are where DFT on small pieces is worth
running next.

**Why these models**
- **CHGNet 0.3.0**: the model of the screen. Re-scoring with it is the control: it must give back the stored values.
- **uMOF-MH**: trained on MOF data (r2SCAN-D4 DFT, which includes dispersion). Built and trained independently of
  CHGNet, so agreement means something.
- **MACE-MP-0**: a different architecture trained on the same kind of data as CHGNet (Materials Project, PBE). If it
  agrees with CHGNet but uMOF-MH does not, the shared training data is the likely cause.
- **CHGNet + D3** (Part A only): tests our explanation that CHGNet misses the attraction between chains and layers.

**Before you run it**
1. Add Input → Your Datasets → **umof-for-fyp** (already uploaded).
2. Add Input → Your Datasets → **g070-rescoring-input** (upload `g070_rescoring_input.zip` from Radha Krishna as a new
   private dataset with that name first).
3. Settings → Accelerator **GPU T4 x2**, Internet **On**.
4. **Save Version → Save & Run All (Commit)**. Expected time: about 2 to 4 hours. If the session stops, run it again
   with the previous version's output added as input: finished MOFs are skipped.
5. When it shows Complete: Output → download **`g070_rescoring_results.zip`** and send it to Radha Krishna.

**Limits, stated in advance.** Part A compares bulk crystals, not surfaces. In Part B the second models score
geometries relaxed by CHGNet (single points, no new relaxation), so this tests the energy ranking, not the structure.
uMOF-MH was trained on most of the uMOF copies of our MOFs; Part A therefore reports it separately on the copies it
did not train on (the uMOF test and validation splits).
"""),
    code(r"""
# 1. Install and find the inputs
import subprocess, sys, os, glob, json, time, math, csv, collections, warnings
warnings.filterwarnings('ignore')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'chgnet', 'mace-torch', 'pymatgen', 'torch-dftd', 'scipy'], check=False)
import numpy as np, torch
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
print('device', DEV, torch.cuda.get_device_name(0) if DEV == 'cuda' else '')

def find(pattern):
    hits = sorted(glob.glob(pattern, recursive=True))
    return hits

UMOF_FILES = [f for f in find('/kaggle/input/**/qmof_r2scan_gaussian_noise_*.extxyz') if 'checkpoint' not in f] or \
             [f for f in find('**/qmof_r2scan_gaussian_noise_*.extxyz') if 'checkpoint' not in f]
UMOF_MH = (find('/kaggle/input/**/uMOF-MH.model') or find('**/uMOF-MH.model') or [None])[0]
IDX = (find('/kaggle/input/**/rescoring_input/index.json') or find('**/rescoring_input/index.json') or [None])[0]
print('uMOF data files:', [os.path.basename(f) for f in UMOF_FILES])
print('uMOF-MH model:', UMOF_MH)
print('rescoring input:', IDX)
if not (UMOF_FILES and UMOF_MH and IDX):
    raise SystemExit('An input is missing: add the datasets umof-for-fyp and g070-rescoring-input, then run again.')
ROOT = os.path.dirname(IDX)
INDEX = json.load(open(IDX))['mofs']
OUR = set(INDEX) | set(json.load(open(IDX)).get('extra_ids', []))
OUT = '/kaggle/working/g070_rescoring_results' if os.path.isdir('/kaggle/working') else 'g070_rescoring_results'
os.makedirs(OUT, exist_ok=True)
# finished MOFs from an earlier version of this notebook (added as input) are skipped
for f in find('/kaggle/input/**/g070_rescoring_results/partB/*.json'):
    dst = os.path.join(OUT, 'partB', os.path.basename(f)); os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        import shutil; shutil.copy(f, dst)
print(len(INDEX), 'MOFs to re-score')
"""),
    code(r"""
# 2. The four models, each as an ASE calculator
from chgnet.model import CHGNet
from chgnet.model.dynamics import CHGNetCalculator
from mace.calculators import mace_mp, MACECalculator
from torch_dftd.torch_dftd3_calculator import TorchDFTD3Calculator
from ase.calculators.mixing import SumCalculator
import importlib.metadata as md_
MODELS = {
    'CHGNet 0.3.0': CHGNetCalculator(model=CHGNet.load(model_name='0.3.0'), use_device=DEV),
    'MACE-MP-0': mace_mp(model='medium', device=DEV, default_dtype='float32'),
    'uMOF-MH': MACECalculator(model_paths=UMOF_MH, device=DEV, default_dtype='float32', head='r2scan+d4'),
}
VERSIONS = {k: md_.version(k) for k in ('chgnet', 'mace-torch', 'torch', 'ase', 'pymatgen')}
print(VERSIONS)
def d3():
    return TorchDFTD3Calculator(damping='bj', xc='pbe', device=DEV, cutoff=20.0, cnthr=20.0)
"""),
    md(r"""
## Part A: the models against uMOF's DFT on our own MOFs
"""),
    code(r"""
from ase.io import iread
def split_of(f):
    return 'train' if 'train' in f else ('valid' if 'valid' in f else 'test')
frames = []
for f in UMOF_FILES:
    for a in iread(f, index=':'):
        if a.info.get('struct_name') in OUR:
            a.info['split'] = split_of(f)
            frames.append(a)
print(len(frames), 'uMOF frames of our MOFs,', len({a.info['struct_name'] for a in frames}), 'MOFs;',
      collections.Counter(a.info['split'] for a in frames))

rows = []
for k, a in enumerate(frames):
    ref_e = float(a.info['dft_energy']); ref_f = np.asarray(a.arrays['dft_forces'])
    rec = dict(mof=a.info['struct_name'], split=a.info['split'], natoms=len(a), dft_energy_eV=ref_e)
    for name, calc in list(MODELS.items()) + [('CHGNet 0.3.0 + D3', 'chgnet+d3')]:
        b = a.copy()
        try:
            if calc == 'chgnet+d3':
                b.calc = SumCalculator([MODELS['CHGNet 0.3.0'], d3()])
            else:
                b.calc = calc
            e = float(b.get_potential_energy()); fo = b.get_forces()
            rec[f'{name} energy_eV'] = e
            rec[f'{name} force_MAE_eV_A'] = float(np.mean(np.abs(fo - ref_f)))
            rec[f'{name} force_R'] = float(np.corrcoef(fo.ravel(), ref_f.ravel())[0, 1])
        except Exception as ex:
            rec[f'{name} error'] = f'{type(ex).__name__}: {str(ex)[:120]}'
    rows.append(rec)
    if k % 50 == 0:
        print(k, '/', len(frames), flush=True)
os.makedirs(f'{OUT}/partA', exist_ok=True)
with open(f'{OUT}/partA/frames.csv', 'w', newline='') as fh:
    keys = sorted({k for r in rows for k in r}); w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)

# Summary. Forces: compared directly. Energies: only differences between copies of the SAME MOF are compared
# (per atom), because different methods put the zero of energy in different places.
def summary(sel):
    out = {}
    for name in list(MODELS) + ['CHGNet 0.3.0 + D3']:
        fm = [r[f'{name} force_MAE_eV_A'] for r in sel if f'{name} force_MAE_eV_A' in r]
        fr = [r[f'{name} force_R'] for r in sel if f'{name} force_R' in r]
        de = []
        by = collections.defaultdict(list)
        for r in sel:
            if f'{name} energy_eV' in r:
                by[r['mof']].append(r)
        for m, rs in by.items():
            for i in range(len(rs)):
                for j in range(i + 1, len(rs)):
                    dd = (rs[i]['dft_energy_eV'] - rs[j]['dft_energy_eV']) / rs[i]['natoms']
                    dm = (rs[i][f'{name} energy_eV'] - rs[j][f'{name} energy_eV']) / rs[i]['natoms']
                    de.append(abs(dm - dd) * 1000)
        out[name] = dict(frames=len(fm), force_MAE_eV_A=round(float(np.mean(fm)), 4) if fm else None,
                         force_R_median=round(float(np.median(fr)), 4) if fr else None,
                         energy_difference_MAE_meV_atom=round(float(np.mean(de)), 2) if de else None, pairs=len(de))
    return out
A = dict(all_frames=summary(rows), not_trained_on_by_uMOF_MH=summary([r for r in rows if r['split'] != 'train']),
         mofs=len({r['mof'] for r in rows}), frames=len(rows))
json.dump(A, open(f'{OUT}/partA/summary.json', 'w'), indent=1)
print(json.dumps(A, indent=1))
"""),
    md(r"""
## Part B: the same slabs, re-scored by each model, and the shapes rebuilt
"""),
    code(r"""
sys.path.insert(0, ROOT)
import mofwulff as mw
from ase.io import read
from ase.optimize import BFGS
from ase import Atoms
from pymatgen.core import Lattice
DMU = mw.WATER_DMU_EV['liquid_298K']          # -0.5695 eV, the screen's water reference
EV_A2 = mw.EV_A2_TO_J_M2
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')

def water_energy(calc):
    # the screen's engine.water(): an isolated molecule in a 15 A box, relaxed to 0.02 eV/A, at most 300 steps
    w = Atoms('OH2', positions=[[0, 0, 0], [0.757, 0.586, 0], [-0.757, 0.586, 0]], cell=[15, 15, 15], pbc=True)
    w.center(); w.calc = calc
    BFGS(w, logfile=None).run(fmax=0.02, steps=300)
    return float(w.get_potential_energy())
E_WATER = {name: water_energy(calc) for name, calc in MODELS.items()}
print('water energies', E_WATER)

def recs_from(rows):
    num = lambda v: float(v) if v not in ('', 'nan', None) else None
    return [dict(family=s['family'], face=s['face'], cap=s['cap'], status=s['status'], termination=s['termination'],
                 gamma_static_J_m2=num(s['gamma_static_J_m2']), gamma_relaxed_J_m2=num(s['gamma_relaxed_J_m2']),
                 converged=s.get('converged') == 'True', n_water=int(float(s.get('n_water') or 0)),
                 area_A2=float(s['area_A2']), relaxed_cif=s.get('relaxed_cif', ''), n_slab_atoms=s['n_slab_atoms']) for s in rows]

def with_members(m):
    Rinv = [np.round(np.linalg.inv(np.array(R))).astype(int) for R in m['_rotations']]
    return [f if f.get('members') else dict(f, members=sorted(
        {t for R in Rinv for hp in [tuple(int(x) for x in np.array(f['rep']) @ R)] for t in (hp, tuple(-x for x in hp))}))
        for f in m['families']]

def shape(m, recs):
    # the screen's own step 7-8 (mofwulff.wulff_report), exactly as screen_shapes.py rebuilds the stored shapes
    row, w = mw.wulff_report(m, with_members(m), recs, '/tmp/wulff_out', 'water')
    names = {f['key']: f.get('name', f['key']) for f in m['families']}
    gam = {names.get(k[6:], k[6:]): v for k, v in row.items()
           if k.startswith('gamma_') and not k.startswith('gamma0K') and k != 'gamma_source'}
    return row.get('habit', ''), gam

def spearman(a, b):
    keys = [k for k in a if k in b]
    if len(keys) < 2:
        return None
    ra = {k: r for r, k in enumerate(sorted(keys, key=lambda k: a[k]))}
    rb = {k: r for r, k in enumerate(sorted(keys, key=lambda k: b[k]))}
    n = len(keys); d2 = sum((ra[k] - rb[k]) ** 2 for k in keys)
    return round(1 - 6 * d2 / (n * (n * n - 1)), 3)
"""),
    code(r"""
os.makedirs(f'{OUT}/partB', exist_ok=True); os.makedirs('/tmp/wulff_out', exist_ok=True)
t_all = time.time()
for n_done, (mof, info) in enumerate(sorted(INDEX.items())):
    dest = f'{OUT}/partB/{mof}.json'
    if os.path.exists(dest):
        continue
    t0 = time.time()
    res = dict(mof=mof, table_shape=info['habit'], table_class=info['shape_class'], result_from=info['result_from'])
    try:
        m = json.load(open(os.path.join(ROOT, mof, 'meta.json')))
        rows = list(csv.DictReader(open(os.path.join(ROOT, mof, 'slabs.csv'), encoding='utf-8')))
        stored = recs_from(rows)
        bulk = read(os.path.join(ROOT, mof, 'bulk.cif'))
        res['stored'] = dict(zip(('habit', 'gamma'), shape(m, stored)))
        for name, calc in MODELS.items():
            b = bulk.copy(); b.calc = calc
            e_bulk_atom = float(b.get_potential_energy()) / len(b)
            recs, slab_out = [], []
            for r in stored:
                r2 = dict(r)
                if r['cap'] == 'water' and r['gamma_relaxed_J_m2'] is not None and r['relaxed_cif']:
                    s = read(os.path.join(ROOT, mof, r['relaxed_cif'])); s.calc = calc
                    nw = r['n_water']; n_slab = int(float(r['n_slab_atoms']))
                    g0 = (float(s.get_potential_energy()) - n_slab * e_bulk_atom - nw * E_WATER[name]) / (2 * r['area_A2']) * EV_A2
                    r2['gamma_relaxed_J_m2'] = g0
                    slab_out.append(dict(family=r['family'], termination=r['termination'], stored_gamma0=r['gamma_relaxed_J_m2'], gamma0=round(g0, 5)))
                recs.append(r2)
            habit, gam = shape(m, recs)
            res[name] = dict(habit=habit, gamma=gam, slabs=slab_out)
        sg = res['stored']['gamma']
        for name in MODELS:
            g = res[name]['gamma']
            res[name]['class'] = res[name]['habit'].split(':')[0].strip()
            res[name]['same_class_as_table'] = res[name]['class'] == info['shape_class']
            res[name]['rank_vs_stored'] = spearman(sg, g)
            res[name]['cheapest_face'] = min(g, key=g.get) if g else None
        res['stored_cheapest_face'] = min(sg, key=sg.get) if sg else None
        ctrl = res['CHGNet 0.3.0']['slabs']
        res['control_max_abs_diff_J_m2'] = round(max((abs(x['gamma0'] - x['stored_gamma0']) for x in ctrl), default=0.0), 5)
    except Exception as ex:
        res['error'] = f'{type(ex).__name__}: {str(ex)[:300]}'
    res['seconds'] = round(time.time() - t0, 1)
    json.dump(res, open(dest, 'w'), indent=1)
    print(f"{n_done + 1:3d}/{len(INDEX)} {mof} {res.get('error', '')[:60]} "
          + ' | '.join(f"{k}: {res[k]['class'] if k in res else '-'}" for k in MODELS) + f" ({res['seconds']} s)", flush=True)
print('Part B done in', round((time.time() - t_all) / 60, 1), 'min')
"""),
    code(r"""
# Summary of Part B, and the flagged MOFs
R = [json.load(open(f)) for f in sorted(glob.glob(f'{OUT}/partB/*.json'))]
ok = [r for r in R if 'error' not in r]
S = dict(mofs=len(R), errors=[(r['mof'], r['error']) for r in R if 'error' in r],
         control_CHGNet_max_abs_diff_J_m2=max((r['control_max_abs_diff_J_m2'] for r in ok), default=None),
         control_CHGNet_same_class=sum(r['CHGNet 0.3.0']['same_class_as_table'] for r in ok))
for name in ('uMOF-MH', 'MACE-MP-0'):
    S[name] = dict(same_class_as_table=sum(r[name]['same_class_as_table'] for r in ok),
                   same_cheapest_face=sum(r[name]['cheapest_face'] == r['stored_cheapest_face'] for r in ok),
                   median_rank_vs_CHGNet=float(np.median([r[name]['rank_vs_stored'] for r in ok if r[name]['rank_vs_stored'] is not None])),
                   undefined_in_table_now_named=sum(r['table_class'] == 'undefined' and r[name]['class'] in NAMED for r in ok),
                   class_changes=dict(collections.Counter(f"{r['table_class']} -> {r[name]['class']}" for r in ok if not r[name]['same_class_as_table'])))
flag = [dict(mof=r['mof'], table=r['table_class'], uMOF_MH=r['uMOF-MH']['class'], MACE=r['MACE-MP-0']['class'],
             cheapest_face_stored=r['stored_cheapest_face'], cheapest_face_uMOF_MH=r['uMOF-MH']['cheapest_face'])
        for r in ok if not r['uMOF-MH']['same_class_as_table'] or r['uMOF-MH']['cheapest_face'] != r['stored_cheapest_face']]
S['flagged_for_DFT_check'] = len(flag)
json.dump(S, open(f'{OUT}/partB_summary.json', 'w'), indent=1)
with open(f'{OUT}/flagged_for_DFT_check.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(flag[0].keys()) if flag else ['mof']); w.writeheader(); w.writerows(flag)
json.dump(dict(versions=VERSIONS, device=DEV, water_energies_eV=E_WATER, dmu_eV=DMU,
               finished=time.strftime('%Y-%m-%d %H:%M:%S')), open(f'{OUT}/run_info.json', 'w'), indent=1)
print(json.dumps(S, indent=1)[:3000])
import shutil
print('Saved', shutil.make_archive(OUT, 'zip', os.path.dirname(OUT), os.path.basename(OUT)))
"""),
]
nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                   'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
out = os.path.join(HERE, 'rescoring_kaggle.ipynb')
json.dump(nb, open(out, 'w', encoding='utf-8'), indent=1)
print('wrote', out)
