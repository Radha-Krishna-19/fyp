"""
make_rerelax_notebook.py - writes rerelax_umof_kaggle.ipynb, the notebook the team runs on Kaggle to relax every slab of
the screen again with uMOF-MH, the energy model the team chose on 18 December 2026.

Why: the second-model check only re-priced slabs whose atoms CHGNet had placed (single points). With uMOF-MH as the main
model it must also place the atoms (relax), so that positions and energies come from one model. See README.md.

What the notebook does, per MOF:
  1. relaxes the bulk crystal at fixed cell with uMOF-MH (as the screen did with CHGNet: FIRE, fmax 0.05 eV/A, 800 steps);
  2. relaxes one water molecule in a 15 A box (fmax 0.02, 300 steps), the screen's water reference;
  3. starts from every water-capped slab CHGNet relaxed and relaxes it again with uMOF-MH at fixed cell (fmax 0.05, 800);
  4. computes each surface energy with the screen's formula and rebuilds the shape with the screen's own step 7-8
     (mofwulff.wulff_report), so nothing but the model changes.

The MOFs are split into 5 parts of about equal work (by the CHGNet relaxation time the screen logged for each MOF), in
priority order: the 4 benchmark MOFs, the other 3 laboratory MOFs, the 42 MOFs where the models disagree on the
cheapest face, then the rest. A timing test (the 4 benchmarks only) comes first and prints the time each part will need.

Inputs (Kaggle datasets, or downloaded from data/kaggle_inputs/ on GitHub when absent): the uMOF-MH model, the 194 MOFs of the screen and
the extra MOFs (the 15 November MOFs, including the 7 laboratory MOFs, and the 12 missing-metal MOFs).

Run after editing:  python code/morphology/rerelax/make_rerelax_notebook.py <folder with rescoring_input/index.json>
The folder is only read for the CHGNet relaxation times used to balance the parts.
"""
import csv, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
N_PARTS = 5
PEOPLE = ['Radha Krishna', 'Isha', 'Keerthi', 'Kshitij', 'Rohith']
BENCH = ['ZIF-8', 'HKUST-1', 'UiO-66', 'Mg-MOF-74']                 # the four benchmark MOFs (Phase 4j)
LAB_OTHER = ['IRMOF-1', 'MIL-88B-open', 'MIL-47']                    # the other laboratory MOFs (E42, E47)


def md(t):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': t.strip('\n').splitlines(True)}


def code(t):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': t.strip('\n').splitlines(True)}


def plan(input_dir):
    """Every MOF with its priority and the CHGNet relaxation seconds the screen logged, then a balanced split."""
    idx = json.load(open(os.path.join(input_dir, 'index.json')))['mofs']
    secs = {}
    for mof in idx:
        s = 0.0
        for r in csv.DictReader(open(os.path.join(input_dir, mof, 'slabs.csv'), encoding='utf-8')):
            if r['cap'] == 'water' and r['relaxed_cif'] and r['gamma_relaxed_J_m2'] not in ('', 'nan'):
                s += float(r['relax_seconds'] or 0)
        secs[mof] = round(s, 1)
    median = sorted(secs.values())[len(secs) // 2]
    S = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_summary.json')))
    disputed = S['priority_for_DFT']['cheapest_face_differs_uMOF_MH'] + S['priority_for_DFT']['undefined_in_all_models']
    extra = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_extra_summary.json')))
    extra_ids = sorted(extra.get('mof_ids') or [])
    if not extra_ids:   # the extra summary keeps per-MOF results in the results zip
        import zipfile
        z = zipfile.ZipFile(os.path.join(REPO, 'data/second_model_check/g070_rescoring_results_extra_2026-12-16.zip'))
        extra_ids = sorted(os.path.basename(n)[:-5] for n in z.namelist() if '/partB/' in n and n.endswith('.json'))
    for m in BENCH + LAB_OTHER:
        assert m in extra_ids, m
    assert all(m in idx for m in disputed), 'a disputed MOF is not in the input'
    rows = []
    for m in BENCH:
        rows.append((m, 0, median))
    for m in LAB_OTHER:
        rows.append((m, 1, median))
    for m in disputed:
        rows.append((m, 2, secs[m]))
    for m in sorted(idx):
        if m not in disputed:
            rows.append((m, 3, secs[m]))
    for m in extra_ids:
        if m not in BENCH + LAB_OTHER:
            rows.append((m, 4, median))
    # within each priority group, longest first onto the part with the least work so far (balanced, deterministic)
    load = [0.0] * N_PARTS
    out = []
    for g in range(5):
        for m, _, s in sorted([r for r in rows if r[1] == g], key=lambda r: (-r[2], r[0])):
            if g == 0:
                p = 0      # the timing test runs the benchmarks on one account; they are also part 1's first MOFs
            else:
                p = min(range(N_PARTS), key=lambda i: (load[i], i))
            load[p] += s
            out.append(dict(mof=m, priority=g, part=p + 1, chgnet_relax_s=s))
    return out, [round(x / 3600, 1) for x in load], len(disputed)


PRIORITY_NAMES = ['benchmark', 'laboratory', 'models disagree', 'rest of the screen', 'extra (15 Nov run, missing metals)']


def build(input_dir):
    jobs, hours, n_disputed = plan(input_dir)
    by_part = {p: [j for j in jobs if j['part'] == p] for p in range(1, N_PARTS + 1)}
    table = '\n'.join(f'| {p} | {PEOPLE[p - 1]} | {len(by_part[p])} | {hours[p - 1]} |' for p in range(1, N_PARTS + 1))
    cells = [
        md(f"""
# Relax every slab again with uMOF-MH (team G070)

**Why.** On 18 December 2026 the team chose uMOF-MH as the main energy model. Until now it has only *priced* slabs
whose atoms CHGNet had placed. After a crystal is cut, the atoms at the cut settle into new positions (the
relaxation), and the surface energy is measured after that. If one model places the atoms and another prices them,
positions that look settled to the first can look strained to the second, and not by the same amount on every face;
since the shape comes from comparing faces, the shape can change. So uMOF-MH now does both jobs.

**What changes and what does not.** Only the model. Same slabs (CHGNet's relaxed slabs are the starting point), same
water reference, same surface-energy formula, same Wulff and naming code (`mofwulff.wulff_report`).

**Before you run it**
1. Inputs: nothing to add. With Internet on, the notebook downloads its inputs from the project's GitHub repository
   (`data/kaggle_inputs/`). Kaggle datasets with the same files also work, if you have them.
2. Settings → Accelerator **GPU T4 x2**, Internet **On**.
3. In cell 2 set `PART` to your number (table below). Only the first run: one person sets `TIMING_TEST = True`.
4. **Save Version → Save & Run All (Commit).** The notebook stops itself before Kaggle's 12-hour limit and saves.
5. Output → download **`g070_rerelax_part<N>.zip`** and send it to Radha Krishna.
6. If your part is not finished, run again with your previous version's output added as input: finished MOFs are skipped.

**Order of work.** First the **timing test** (the 4 benchmark MOFs, about 1 hour): it prints how many GPU hours each
part needs. Then all five parts at the same time.

| Part | Who | MOFs | CHGNet relaxation time of these MOFs, hours |
|---|---|---|---|
{table}

Within every part the MOFs run in priority order: benchmarks, laboratory MOFs, the {n_disputed} MOFs where the models
disagree on the cheapest face, the rest of the screen, then the extra MOFs. If time runs out, the most important
results are already done.
"""),
        code(r"""
# 1. Install and find the inputs
import subprocess, sys, os, glob, json, time, csv, shutil, warnings
warnings.filterwarnings('ignore')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'mace-torch', 'pymatgen', 'scipy'], check=False)
import numpy as np, torch
N_GPU = torch.cuda.device_count()
print('GPUs:', N_GPU, [torch.cuda.get_device_name(i) for i in range(N_GPU)])
if N_GPU == 0 and os.path.isdir('/kaggle/working'):
    raise SystemExit('No GPU: Settings -> Accelerator -> GPU T4 x2, then run again. On a CPU one MOF takes hours.')

def find(pattern):
    return sorted(glob.glob(pattern, recursive=True))

# The inputs are also kept in the project's GitHub repository (data/kaggle_inputs/), so no Kaggle dataset is needed:
# with Internet on, anything not found under /kaggle/input is downloaded from there once.
GH_INPUTS = 'https://github.com/Radha-Krishna-19/fyp/raw/main/data/kaggle_inputs/'
def fetch_from_github(name):
    import urllib.request, zipfile
    os.makedirs('inputs_from_github', exist_ok=True)
    dest = os.path.join('inputs_from_github', name)
    if not os.path.exists(dest):
        print('downloading', name, 'from GitHub ...', flush=True)
        urllib.request.urlretrieve(GH_INPUTS + name, dest)
    if name.endswith('.zip'):
        zipfile.ZipFile(dest).extractall(os.path.join('inputs_from_github', name[:-4]))
UMOF_MH = (find('/kaggle/input/**/uMOF-MH.model') or find('**/uMOF-MH.model') or [None])[0]
if not UMOF_MH:
    fetch_from_github('uMOF-MH.model')
    UMOF_MH = (find('**/uMOF-MH.model') or [None])[0]
IDXS = [f for f in (find('/kaggle/input/**/rescoring_input/index.json') or find('**/rescoring_input/index.json'))]
if len(IDXS) < 2:          # the 194 screen MOFs and the 28 extra MOFs (with the 7 laboratory MOFs) are two inputs
    fetch_from_github('g070_rescoring_input_195.zip'); fetch_from_github('g070_rescoring_input_extra.zip')
    IDXS = find('**/rescoring_input/index.json')
print('uMOF-MH model:', UMOF_MH); print('inputs:', IDXS)
if not (UMOF_MH and len(IDXS) >= 1):
    raise SystemExit('An input is missing: turn Internet on (Settings), or add the inputs as Kaggle datasets, then run again.')
ROOT_OF = {}                                   # MOF -> its folder in whichever input holds it
for f in IDXS:
    for m in json.load(open(f))['mofs']:
        ROOT_OF.setdefault(m, os.path.dirname(f))
MOFWULFF_DIR = os.path.dirname(IDXS[0])        # both inputs carry the same mofwulff.py
print(len(ROOT_OF), 'MOFs available')
"""),
        code(r"""
# 2. Settings
PART        = 1        # your part, 1 to 5 (see the table above)
LAB_CHECK   = True     # True: only the 7 laboratory MOFs (ZIF-8, HKUST-1, UiO-66, Mg-MOF-74, IRMOF-1, MIL-88B-open, MIL-47)
TIMING_TEST = False    # True: the 4 benchmark MOFs only, then a time estimate for every part of a full run
LAB_REST    = False    # True: the other 3 laboratory MOFs only
MODEL_NAME  = 'uMOF-MH'   # 'CHGNet 0.3.0' or 'MACE-MP-0' only for the control tests before hand-over
FMAX, STEPS = 0.05, 800   # the screen's slab and bulk relaxation settings
BUDGET_H    = 11.0        # stop starting new MOFs after this many hours (Kaggle stops a session at 12)
"""),
        code(r"""
# 3. The plan: every MOF, its priority and its part (balanced by the CHGNet relaxation time of the screen)
JOBS = json.loads(r'''__JOBS__''')
PRIORITY = __PRIO__
mine = ([j for j in JOBS if j['priority'] <= 1] if LAB_CHECK else [j for j in JOBS if j['priority'] == 0] if TIMING_TEST
        else [j for j in JOBS if j['priority'] == 1] if LAB_REST else [j for j in JOBS if j['part'] == PART])
missing = [j['mof'] for j in mine if j['mof'] not in ROOT_OF]
if missing:
    print('Not in the inputs, skipped:', missing)
mine = [j for j in mine if j['mof'] in ROOT_OF]
TAG = 'lab7' if LAB_CHECK else 'timing' if TIMING_TEST else 'lab_rest' if LAB_REST else f'part{PART}'
OUT = f'/kaggle/working/g070_rerelax_{TAG}' if os.path.isdir('/kaggle/working') else f'g070_rerelax_{TAG}'
os.makedirs(OUT, exist_ok=True)
for f in find(f'/kaggle/input/**/g070_rerelax_{TAG}/*/result.json') + find('/kaggle/input/**/g070_rerelax_timing/*/result.json'):
    # resume: finished MOFs of an earlier version of this part, and the benchmarks of the timing test
    d = os.path.join(OUT, os.path.basename(os.path.dirname(f)))
    if not os.path.exists(os.path.join(d, 'result.json')):
        shutil.copytree(os.path.dirname(f), d, dirs_exist_ok=True)
todo = [j for j in mine if not os.path.exists(os.path.join(OUT, j['mof'], 'result.json'))]
print(f'{TAG}: {len(mine)} MOFs, {len(mine) - len(todo)} already done, {len(todo)} to run')
for g in range(len(PRIORITY)):
    n = sum(j['priority'] == g for j in todo)
    if n:
        print(f'  {PRIORITY[g]}: {n}')
"""),
        code(r"""
# 4. The worker: one process per GPU, each takes the next MOF from the shared list until the list or the time runs out
WORKER = r'''
import sys, os, json, time, csv, fcntl, warnings
warnings.filterwarnings("ignore")
import numpy as np
job = json.load(open(sys.argv[1])); gpu = int(sys.argv[2])
os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
sys.path.insert(0, job["mofwulff_dir"])
import torch, mofwulff as mw
from ase.io import read, write
from ase.optimize import FIRE, BFGS
from ase import Atoms
DEV = "cuda" if torch.cuda.is_available() else "cpu"
if job["model"] == "uMOF-MH":
    from mace.calculators import MACECalculator
    calc = MACECalculator(model_paths=job["umof_mh"], device=DEV, default_dtype="float32", head="r2scan+d4")
elif job["model"] == "MACE-MP-0":      # control test only: the same MACE code path with a public model
    from mace.calculators import mace_mp
    calc = mace_mp(model="medium", device=DEV, default_dtype="float32")
else:
    from chgnet.model import CHGNet
    from chgnet.model.dynamics import CHGNetCalculator
    calc = CHGNetCalculator(model=CHGNet.load(model_name="0.3.0"), use_device=DEV)
EV_A2 = mw.EV_A2_TO_J_M2
FMAX, STEPS, OUT = job["fmax"], job["steps"], job["out"]
STOP = job["t0"] + job["budget_h"] * 3600

def relax(atoms, fmax, steps):
    # fixed cell, as the screen (CHGNet StructOptimizer, relax_cell=False, FIRE)
    atoms.calc = calc
    opt = FIRE(atoms, logfile=None)
    opt.run(fmax=fmax, steps=steps)
    f = float(np.linalg.norm(atoms.get_forces(), axis=1).max())
    return float(atoms.get_potential_energy()), opt.get_number_of_steps(), f

w = Atoms("OH2", positions=[[0, 0, 0], [0.757, 0.586, 0], [-0.757, 0.586, 0]], cell=[15, 15, 15], pbc=True)
w.center(); w.calc = calc
BFGS(w, logfile=None).run(fmax=0.02, steps=300)          # the screen's water reference
E_WATER = float(w.get_potential_energy())

def num(v):
    return float(v) if v not in ("", "nan", None) else None

def with_members(m):
    Rinv = [np.round(np.linalg.inv(np.array(R))).astype(int) for R in m["_rotations"]]
    return [f if f.get("members") else dict(f, members=sorted(
        {t for R in Rinv for hp in [tuple(int(x) for x in np.array(f["rep"]) @ R)] for t in (hp, tuple(-x for x in hp))}))
        for f in m["families"]]

def next_job():
    # a lock file so the two GPUs never take the same MOF
    with open(os.path.join(OUT, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        for j in job["todo"]:
            d = os.path.join(OUT, j["mof"])
            if not os.path.exists(d):
                os.makedirs(d); return j
    return None

while time.time() < STOP:
    j = next_job()
    if j is None:
        break
    mof = j["mof"]; root = os.path.join(job["root_of"][mof], mof); d = os.path.join(OUT, mof)
    t0 = time.time(); res = dict(mof=mof, part=j["part"], priority=j["priority"], model=job["model"], gpu=gpu,
                                 chgnet_relax_s=j["chgnet_relax_s"], water_energy_eV=E_WATER)
    try:
        m = json.load(open(os.path.join(root, "meta.json")))
        rows = list(csv.DictReader(open(os.path.join(root, "slabs.csv"), encoding="utf-8")))
        b = read(os.path.join(root, "bulk.cif"))
        e_b, n_b, f_b = relax(b, FMAX, STEPS)
        e_bulk_atom = e_b / len(b)
        res["bulk"] = dict(n_atoms=len(b), energy_eV=e_b, steps=n_b, final_fmax=round(f_b, 4), converged=f_b <= FMAX + 1e-9)
        write(os.path.join(d, "bulk_relaxed.cif"), b)
        recs, slabs = [], []
        for r in rows:
            rec = dict(family=r["family"], face=r["face"], cap=r["cap"], status=r["status"], termination=r["termination"],
                       gamma_static_J_m2=num(r["gamma_static_J_m2"]), gamma_relaxed_J_m2=None, converged=False,
                       n_water=int(float(r.get("n_water") or 0)), area_A2=float(r["area_A2"]),
                       water_slope_J_m2_per_eV=num(r.get("water_slope_J_m2_per_eV")), n_slab_atoms=r["n_slab_atoms"])
            if r["cap"] == "water" and r["relaxed_cif"] and num(r["gamma_relaxed_J_m2"]) is not None:
                s = read(os.path.join(root, r["relaxed_cif"]))
                ts = time.time()
                e_s, n_s, f_s = relax(s, FMAX, STEPS)
                n_slab = int(float(r["n_slab_atoms"]))
                g0 = (e_s - n_slab * e_bulk_atom - rec["n_water"] * E_WATER) / (2 * rec["area_A2"]) * EV_A2
                rec.update(gamma_relaxed_J_m2=g0, converged=f_s <= FMAX + 1e-9)
                name = os.path.basename(r["relaxed_cif"]).replace(".cif", "_umof.cif")
                write(os.path.join(d, name), s)
                slabs.append(dict(family=r["family"], termination=r["termination"], chgnet_gamma0=num(r["gamma_relaxed_J_m2"]),
                                  gamma0=round(g0, 5), steps=n_s, final_fmax=round(f_s, 4), converged=rec["converged"],
                                  seconds=round(time.time() - ts, 1), cif=name))
            recs.append(rec)
        res["slabs"] = slabs
        os.makedirs(os.path.join(d, "wulff"), exist_ok=True)
        row, _ = mw.wulff_report(m, with_members(m), recs, os.path.join(d, "wulff"), "water")
        res["habit"] = row.get("habit", "")
        res["class"] = res["habit"].split(":")[0].strip()
        names = {f["key"]: f.get("name", f["key"]) for f in m["families"]}
        res["gamma"] = {names.get(k[6:], k[6:]): v for k, v in row.items()
                        if k.startswith("gamma_") and not k.startswith("gamma0K") and k != "gamma_source"}
        res["cheapest_face"] = min(res["gamma"], key=res["gamma"].get) if res["gamma"] else None
        res["not_converged"] = sum(not s["converged"] for s in slabs) + (0 if res["bulk"]["converged"] else 1)
    except Exception as ex:
        res["error"] = f"{type(ex).__name__}: {str(ex)[:300]}"
    res["seconds"] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(d, "result.json"), "w"), indent=1)
    print(f"GPU{gpu} {mof}: {res.get('class', res.get('error', ''))[:60]} ({res['seconds'] / 60:.1f} min)", flush=True)
'''
open('/tmp/rerelax_worker.py', 'w').write(WORKER)
# a MOF folder without result.json was started but not finished (session stopped): run it again
for j in todo:
    d = os.path.join(OUT, j['mof'])
    if os.path.isdir(d) and not os.path.exists(os.path.join(d, 'result.json')):
        shutil.rmtree(d)
T0 = time.time()
json.dump(dict(todo=todo, root_of=ROOT_OF, mofwulff_dir=MOFWULFF_DIR, umof_mh=UMOF_MH, model=MODEL_NAME, fmax=FMAX,
               steps=STEPS, out=OUT, t0=T0, budget_h=BUDGET_H), open('/tmp/rerelax_job.json', 'w'))
procs = [subprocess.Popen([sys.executable, '/tmp/rerelax_worker.py', '/tmp/rerelax_job.json', str(g)])
         for g in range(max(N_GPU, 1))]
for p in procs:
    p.wait()
print('workers done in', round((time.time() - T0) / 3600, 2), 'h')
"""),
        code(r"""
# 5. Summary, the time estimate and the zip to download (Output tab)
R = [json.load(open(f)) for f in sorted(glob.glob(f'{OUT}/*/result.json'))]
ok = [r for r in R if 'error' not in r]
S = dict(tag=TAG, model=MODEL_NAME, mofs_done=len(R), errors=[(r['mof'], r['error']) for r in R if 'error' in r],
         mofs_with_unconverged_relaxations=[r['mof'] for r in ok if r['not_converged']],
         classes={r['mof']: r['class'] for r in ok}, cheapest_faces={r['mof']: r['cheapest_face'] for r in ok},
         left_to_run=[j['mof'] for j in mine if not os.path.exists(os.path.join(OUT, j['mof'], 'result.json'))])
# time estimate: uMOF-MH time against the CHGNet relaxation time the screen logged for the same MOFs
pairs = [(r['seconds'], r['chgnet_relax_s']) for r in ok if r['chgnet_relax_s'] > 0]
if pairs:
    ratio = sum(a for a, _ in pairs) / sum(b for _, b in pairs)
    S['time_ratio_umof_over_chgnet'] = round(ratio, 2)
    S['estimated_gpu_hours_per_part'] = {p: round(ratio * sum(j['chgnet_relax_s'] for j in JOBS if j['part'] == p) / 3600, 1)
                                         for p in range(1, 6)}
    S['estimated_session_hours_per_part_with_2_gpus'] = {p: round(h / max(N_GPU, 1), 1) for p, h in S['estimated_gpu_hours_per_part'].items()}
json.dump(S, open(f'{OUT}/summary.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in S.items() if k not in ('classes', 'cheapest_faces')}, indent=1))
for r in ok:
    print(f"{r['mof']:16s} {r['class']:28s} cheapest {r['cheapest_face']}  ({r['seconds'] / 60:.1f} min, "
          f"{len(r['slabs'])} slabs, {r['not_converged']} not converged)")
print('Saved', shutil.make_archive(OUT, 'zip', os.path.dirname(OUT) or '.', os.path.basename(OUT)))
"""),
    ]
    cells[3]['source'] = ''.join(cells[3]['source']).replace('__JOBS__', json.dumps(jobs)).replace(
        '__PRIO__', json.dumps(PRIORITY_NAMES)).splitlines(True)
    nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                       'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    out = os.path.join(HERE, 'rerelax_umof_kaggle.ipynb')
    json.dump(nb, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump(dict(parts=N_PARTS, people=PEOPLE, chgnet_hours_per_part=hours, jobs=jobs),
              open(os.path.join(HERE, 'rerelax_plan.json'), 'w'), indent=1)
    print('wrote', out, '| MOFs:', len(jobs), '| CHGNet hours per part:', hours)


if __name__ == '__main__':
    build(sys.argv[1])
