"""
make_umof_inspect_notebook.py - writes umof_inspect_kaggle.ipynb.

Purpose of the notebook: a short first look at the uMOF release (figshare 10.6084/m9.figshare.33311829, CC BY 4.0)
before anything is built on it. It answers three questions and saves the answers to files:
  1. What is inside umof_data.zip, umof_models.zip and umof_benchmark.zip (folders, file types, sizes, the keys
     and a few sample records of each data file)?
  2. Which of the team's 199 QMOF-200 screen MOFs appear in the uMOF data (by QMOF id), and how many
     calculations each has?
  3. Does the uMOF-MH model load with MACE and give an energy and forces for the ZIF-8 crystal of the project?
The next notebook (the real comparison) is written from this report, not from guesses about the file format.

Re-run after editing:  python code/umof/make_umof_inspect_notebook.py
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
IDS = [r['id'] for r in csv.DictReader(open(os.path.join(REPO, 'data', 'qmof_screen', 'QMOF200_results_all.csv')))]
CIF = open(os.path.join(REPO, 'code', 'morphology', 'steps1_8_check', 'input_cifs', 'ZIF-8.cif'), encoding='utf-8').read()


def md(t):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': t.strip('\n').splitlines(True)}


def code(t):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': t.strip('\n').splitlines(True)}


cells = [
    md("""
# uMOF: first look (inspection run)

**Purpose.** Before we use the uMOF release (figshare doi 10.6084/m9.figshare.33311829, licence CC BY 4.0) we check
what is actually in it. This run answers three questions and saves the answers to files:

1. What is inside `umof_data.zip`, `umof_models.zip` and `umof_benchmark.zip`?
2. Which of our 199 QMOF-200 screen MOFs are in the uMOF data, and with how many calculations each?
3. Does the uMOF-MH model load and give an energy and forces for our ZIF-8 crystal?

Nothing here changes any result of the project. It only reads.

**Before you run it**
1. Download these three files in your browser from https://doi.org/10.6084/m9.figshare.33311829 :
   `umof_data.zip` (350 MB), `umof_models.zip` (106 MB), `umof_benchmark.zip` (7.5 MB).
   (Not `mofgen_2025_train_full_unsplit.zip`: we do not need it.)
2. On Kaggle: **Datasets -> New Dataset**, upload the three zips, name it `umof`, create.
3. Open this notebook on Kaggle: **Add Input -> Your Datasets -> umof**.
4. **Settings -> Accelerator -> GPU T4 x2**, **Internet -> On**. Then **Save Version -> Save & Run All (Commit)**.
5. When it shows *Complete*: **Output** -> download **`umof_inspect.zip`** and send it to Radha Krishna.

It should take about 10 to 20 minutes, most of it installing MACE and unpacking.
"""),
    code(r"""
# 1. Find the uMOF files wherever Kaggle put them (it may unpack zips on upload, or keep them as zips)
import os, glob, json, zipfile, time, re, collections, sys, subprocess
OUT = '/kaggle/working/umof_inspect' if os.path.isdir('/kaggle/working') else 'umof_inspect'
WORK = '/kaggle/working/umof_unpacked' if os.path.isdir('/kaggle/working') else 'umof_unpacked'
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
REPORT = {'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'inputs': [], 'errors': []}
roots = [p for p in ['/kaggle/input', '.'] if os.path.isdir(p)]
found = []
for r in roots:
    for dp, dn, fn in os.walk(r):
        if '/umof_unpacked' in dp or '/umof_inspect' in dp:
            continue
        for f in fn:
            if 'umof' in f.lower() or 'umof' in dp.lower():
                found.append(os.path.join(dp, f))
REPORT['inputs'] = sorted(found)[:200]
print(len(found), 'uMOF files found under', roots)
for f in sorted(found)[:30]:
    print(' ', f, os.path.getsize(f))
if not found:
    raise SystemExit('No uMOF files found. Add the "umof" dataset with Add Input, then run again.')
"""),
    code(r"""
# 2. Unpack any zips (Kaggle sometimes keeps them zipped) and list every file
for f in found:
    if f.endswith('.zip'):
        dest = os.path.join(WORK, os.path.basename(f)[:-4])
        if not os.path.isdir(dest):
            with zipfile.ZipFile(f) as z:
                z.extractall(dest)
        print('unpacked', f, '->', dest)
TREE_ROOTS = [WORK] + sorted({os.path.dirname(f) for f in found if not f.endswith('.zip')})
files = []
for r in TREE_ROOTS:
    for dp, dn, fn in os.walk(r):
        for f in fn:
            p = os.path.join(dp, f)
            files.append((p, os.path.getsize(p)))
by_ext = collections.Counter(os.path.splitext(p)[1].lower() for p, _ in files)
size_ext = collections.Counter()
for p, s in files:
    size_ext[os.path.splitext(p)[1].lower()] += s
REPORT['files_total'] = len(files)
REPORT['by_extension'] = {k: dict(count=v, MB=round(size_ext[k] / 1e6, 1)) for k, v in by_ext.most_common()}
dirs = collections.Counter(os.path.relpath(os.path.dirname(p), WORK) for p, _ in files)
REPORT['folders'] = dict(sorted(dirs.items())[:300])
with open(os.path.join(OUT, 'file_list.txt'), 'w') as fh:
    for p, s in sorted(files):
        fh.write(f'{s:>12d}  {p}\n')
print(len(files), 'files'); print(REPORT['by_extension'])
"""),
    code(r"""
# 3. Look inside each kind of data file: keys, shapes, a few sample records
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'h5py', 'ase'], check=False)
import h5py
from ase.io import iread
samples = {}

def h5_walk(path, limit=60):
    out = []
    with h5py.File(path, 'r') as h:
        def visit(name, obj):
            if len(out) >= limit:
                return
            if isinstance(obj, h5py.Dataset):
                out.append(dict(name=name, shape=list(obj.shape), dtype=str(obj.dtype),
                                attrs={k: str(v)[:120] for k, v in list(obj.attrs.items())[:8]}))
            else:
                out.append(dict(group=name, n_children=len(obj), attrs={k: str(v)[:120] for k, v in list(obj.attrs.items())[:8]}))
        h.visititems(visit)
        top = list(h.keys())
    return dict(top_keys_count=len(top), top_keys_first=top[:25], items=out)

for p, s in sorted(files, key=lambda x: -x[1]):
    ext = os.path.splitext(p)[1].lower()
    if ext in samples and len(samples[ext]) >= 3:
        continue
    try:
        if ext in ('.h5', '.hdf5'):
            info = h5_walk(p)
        elif ext in ('.xyz', '.extxyz'):
            fr = []
            for k, a in enumerate(iread(p, index=':')):
                if k >= 3:
                    break
                fr.append(dict(natoms=len(a), formula=a.get_chemical_formula(), info={kk: str(vv)[:100] for kk, vv in a.info.items()},
                               arrays=list(a.arrays.keys()), pbc=a.pbc.tolist()))
            info = dict(first_frames=fr)
        elif ext in ('.json',):
            t = open(p).read(4000)
            info = dict(head=t)
        elif ext in ('.csv', '.txt', '.md', '.yaml', '.yml', ''):
            info = dict(head=open(p, errors='replace').read(3000))
        elif ext in ('.model', '.pt', '.pth', '.ckpt'):
            info = dict(size_MB=round(s / 1e6, 1))
        else:
            continue
        samples.setdefault(ext, []).append(dict(path=p, size_MB=round(s / 1e6, 2), **info))
    except Exception as e:
        REPORT['errors'].append(f'{p}: {type(e).__name__}: {str(e)[:200]}')
REPORT['samples'] = samples
print({k: len(v) for k, v in samples.items()})
"""),
    code('OUR_199 = ' + json.dumps(IDS) + r"""

# 4. Which of our 199 screen MOFs are in uMOF? Search names, attributes and text for 'qmof-xxxxxxx' ids.
pat = re.compile(r'qmof-[0-9a-f]{7}')
hits = collections.Counter()
where = collections.defaultdict(set)
def scan_text(t, src):
    for m in pat.findall(t):
        hits[m] += 1
        where[m].add(src)
for p, s in files:
    ext = os.path.splitext(p)[1].lower()
    scan_text(p, 'path')
    try:
        if ext in ('.h5', '.hdf5'):
            with h5py.File(p, 'r') as h:
                def v(name, obj):
                    scan_text(name, os.path.basename(p))
                    for k, val in obj.attrs.items():
                        scan_text(str(val)[:500], os.path.basename(p))
                h.visititems(v)
                for name in list(h.keys())[:1]:
                    pass
        elif ext in ('.xyz', '.extxyz'):
            with open(p, errors='replace') as fh:
                for line in fh:
                    if 'qmof' in line:
                        scan_text(line, os.path.basename(p))
        elif ext in ('.csv', '.json', '.txt') and s < 300e6:
            scan_text(open(p, errors='replace').read(), os.path.basename(p))
    except Exception as e:
        REPORT['errors'].append(f'scan {p}: {type(e).__name__}: {str(e)[:200]}')
ours = sorted(i for i in OUR_199 if i in hits)
REPORT['qmof_ids_in_umof_total'] = len(hits)
REPORT['our_199_in_umof'] = len(ours)
REPORT['our_199_hits'] = {i: dict(mentions=hits[i], files=sorted(where[i])[:5]) for i in ours}
print(f'{len(hits)} QMOF ids mentioned in uMOF; {len(ours)} of our 199 are among them')
"""),
    code('%%writefile ZIF-8.cif\n' + CIF),
    code(r"""
# 5. Does the uMOF-MH model load and work? Energy and forces of our ZIF-8 crystal, timed.
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--upgrade', 'mace-torch'], check=False)
import torch
from ase.io import read
models = [p for p, s in files if os.path.splitext(p)[1].lower() in ('.model', '.pt', '.pth')]
REPORT['model_files'] = [(p, round(s / 1e6, 1)) for p, s in files if p in models]
print('model files:', REPORT['model_files'])
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
zif = read('ZIF-8.cif')
REPORT['model_tests'] = []
from mace.calculators import MACECalculator
for mp in models[:4]:
    rec = dict(model=mp, device=dev)
    try:
        t = time.time()
        try:
            calc = MACECalculator(model_paths=mp, device=dev, default_dtype='float64')
        except Exception as e1:
            rec['first_try'] = f'{type(e1).__name__}: {str(e1)[:200]}'
            calc = MACECalculator(model_paths=mp, device=dev, default_dtype='float32')
        rec['heads'] = list(getattr(calc, 'heads', []) or [])
        a = zif.copy(); a.calc = calc
        e = a.get_potential_energy(); f = a.get_forces()
        rec.update(ok=True, atoms=len(a), energy_eV=float(e), energy_per_atom_eV=float(e) / len(a),
                   max_force_eV_A=float(abs(f).max()), seconds=round(time.time() - t, 1))
    except Exception as e:
        rec.update(ok=False, error=f'{type(e).__name__}: {str(e)[:400]}')
    REPORT['model_tests'].append(rec)
    print(rec)
import importlib.metadata as md_
REPORT['versions'] = {k: md_.version(k) for k in ('mace-torch', 'torch', 'ase', 'h5py')}
"""),
    code(r"""
# 6. Save the report and zip it for download
REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
with open(os.path.join(OUT, 'umof_inspect_report.json'), 'w') as fh:
    json.dump(REPORT, fh, indent=1, default=str)
import shutil
z = shutil.make_archive(OUT, 'zip', OUT)
print('Saved', z)
print('Our 199 in uMOF:', REPORT.get('our_199_in_umof'), '| model loads:', [t.get('ok') for t in REPORT.get('model_tests', [])])
if REPORT['errors']:
    print(len(REPORT['errors']), 'errors recorded in the report (not fatal).')
"""),
]
nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                   'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
out = os.path.join(HERE, 'umof_inspect_kaggle.ipynb')
json.dump(nb, open(out, 'w', encoding='utf-8'), indent=1)
print('wrote', out)
