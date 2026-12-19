"""test_umof_bond_notebook.py - code-path test of umof_bond_test_kaggle.ipynb before hand-over (CPU): MACE-MP-0 stands in for
uMOF-MH (its model file is only on Kaggle) and must give the E41 MACE value, 73.8 kJ/mol, from the coordinates written
into the notebook; the r2SCAN step runs on the 12-atom free linker only; D4 must load.
Usage: python test_umof_bond_notebook.py umof_bond_test_kaggle.ipynb   Writes: results/umof_bond_notebook_test.json"""
import json, sys
nb = json.load(open(sys.argv[1])); src = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
src[0] = src[0].replace('def fetch_from_github(name):', 'def fetch_from_github(name):\n    return  # the test reads local inputs only\ndef _fetch_unused(name):')
src[0] = src[0].replace("subprocess.run([sys.executable, '-m', 'pip'", "(lambda *a, **k: None)([sys.executable, '-m', 'pip'").replace("if not UMOF_MH:", "UMOF_MH = 'x'\nif not UMOF_MH:")
src[1] = src[1].replace("calc = MACECalculator(model_paths=UMOF_MH, device=DEV, default_dtype='float64', head='r2scan+d4')",
                        "from mace.calculators import mace_mp; calc = mace_mp(model='medium', device=DEV, default_dtype='float64')")
src[2] = src[2].replace("for k, a in P.items():\n    e, conv", "for k, a in [('HmIm', P['HmIm'])]:\n    e, conv")
g = {}
for i, s in enumerate(src[:2]):
    exec(compile(s, f'cell{i}', 'exec'), g)
exec(compile(src[2].split('R[\'methods\'][\'DFT r2SCAN')[0], 'cell2', 'exec'), g)
print('HmIm r2SCAN', g['E'], g['info'])
print(json.dumps({k: v for k, v in g['R']['methods'].items()}, default=str)[:900]); print(g['E4'])
import os
out = dict(stand_in_model='MACE-MP-0 medium', stand_in_bond_kJ_mol=g['R']['methods']['uMOF-MH']['bond_kJ_mol'],
           e41_mace_bond_kJ_mol=73.8, r2scan_free_linker=g['info'], d4_free_linker_eV=g['E4'].get('HmIm'))
out['geometry_reproduces_E41'] = out['stand_in_bond_kJ_mol'] == 73.8
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'umof_bond_notebook_test.json'), 'w'), indent=1)
print(out)
