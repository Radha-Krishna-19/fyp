"""
test_rerelax_cpu.py - control test of rerelax_umof_kaggle.ipynb before hand-over, on a CPU, by running the notebook's
own cells (pip skipped) on a few MOFs of the screen with a stand-in model.

  * CHGNet 0.3.0 re-relaxing the slabs it relaxed itself must give back the stored surface energies and shapes
    (the formula, the water reference, the bulk and the Wulff step are then exactly the screen's).
  * MACE-MP-0 runs the same MACE code path as uMOF-MH (the uMOF-MH model file is only on Kaggle) with real relaxations.

Usage:  python test_rerelax_cpu.py <folder holding rescoring_input/> <model> <mof,mof,...>
Writes: results/control_<model>.json
"""
import json, os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
work, model, mofs = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
nb = json.load(open(os.path.join(HERE, 'rerelax_umof_kaggle.ipynb')))
src = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
src[0] = src[0].replace('def fetch_from_github(name):', 'def fetch_from_github(name):\n    return  # the test reads local inputs only\ndef _fetch_unused(name):')
src[0] = src[0].replace("subprocess.run([sys.executable, '-m', 'pip'", "(lambda *a, **k: None)([sys.executable, '-m', 'pip'")
src[0] = src[0].replace("if not (UMOF_MH and len(IDXS) >= 1):", "UMOF_MH = UMOF_MH or 'none'\nif not (UMOF_MH and len(IDXS) >= 1):")
src[1] = src[1].replace("MODEL_NAME  = 'uMOF-MH'", f"MODEL_NAME  = {model!r}").replace('LAB_CHECK   = True', 'LAB_CHECK   = False')
src[2] = src[2].replace("mine = [j for j in mine if j['mof'] in ROOT_OF]", "mine = [j for j in JOBS if j['mof'] in TEST_MOFS and j['mof'] in ROOT_OF]")
os.chdir(work)
shutil.rmtree('g070_rerelax_part1', ignore_errors=True)
g = {'TEST_MOFS': mofs}
for s in src:
    exec(compile(s, 'cell', 'exec'), g)
idx = {}
for f in g['IDXS']:
    idx.update(json.load(open(f))['mofs'])
rows = []
for m in mofs:
    r = json.load(open(os.path.join(g['OUT'], m, 'result.json')))
    rows.append(dict(mof=m, stored_habit=idx[m]['habit'], new_habit=r.get('habit'), same_habit=r.get('habit') == idx[m]['habit'],
                     max_abs_gamma_change_J_m2=round(max(abs(s['gamma0'] - s['chgnet_gamma0']) for s in r['slabs']), 5),
                     slab_steps=[s['steps'] for s in r['slabs']], bulk_steps=r['bulk']['steps'],
                     all_converged=r['not_converged'] == 0, minutes=round(r['seconds'] / 60, 1)))
out = os.path.join(HERE, 'results', f"control_{model.replace(' ', '_')}.json")
json.dump(dict(model=model, device='cpu', mofs=rows), open(out, 'w'), indent=1)
print(json.dumps(rows, indent=1))
