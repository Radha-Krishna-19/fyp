"""
make_umof_bond_notebook.py - writes umof_bond_test_kaggle.ipynb: does uMOF-MH, the team's main energy model since
18 December 2026, price a broken Zn-linker bond of ZIF-8 the way DFT does?

Why this test: a crystal face is a crystal cut open, and its energy is mostly the cost of the bonds the cut breaks. The
check of uMOF-MH against DFT so far used whole crystals, slightly shaken, where no bond breaks (evidence E43). On this
same bond CHGNet and MACE-MP-0 gave about half the DFT value (E41). This is the one direct test of a broken bond.

Like with like: uMOF-MH was trained on r2SCAN-D4 DFT, so the notebook computes the bond with r2SCAN (def2-TZVP, PySCF)
plus the D4 dispersion correction, the same level. The PBE values of E41 are kept for reference only.

The pieces are the same three as E41 (zif8_pieces.py, fixed rule): Zn(mIm)2(HmIm)2 (47 atoms, neutral), the same
with one HmIm linker removed, and the free HmIm. They are written into the notebook as coordinates, so the notebook
needs only the uMOF-MH model (a Kaggle dataset, or downloaded from data/kaggle_inputs/ on GitHub).

Run after editing:  python code/dft_pieces/make_umof_bond_notebook.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from compare_bond_energy import pieces

E41 = json.load(open(os.path.join(HERE, 'results', 'bond_energy_compare.json')))


def md(t):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': t.strip('\n').splitlines(True)}


def code(t):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': t.strip('\n').splitlines(True)}


def main():
    desc, P = pieces()
    geo = {k: dict(symbols=a.get_chemical_symbols(), positions=[[round(float(x), 6) for x in p] for p in a.positions])
           for k, a in P.items()}
    ref = {k: v['bond_kJ_mol'] for k, v in E41['methods'].items()}
    cells = [
        md(f"""
# Does uMOF-MH get a broken bond right? (team G070)

**Why.** A crystal face is the crystal cut open; its energy is mostly the cost of the bonds the cut breaks. uMOF-MH
was checked against DFT only on whole crystals, where no bond breaks. On this ZIF-8 Zn–linker bond, CHGNet and
MACE-MP-0 gave about half the DFT value. This notebook puts the same bond through uMOF-MH and through DFT at the level
uMOF-MH was trained on (r2SCAN-D4).

**How to read the result.** Bond energy = E[piece without one linker] + E[free linker] − E[whole piece]. If uMOF-MH
is within about 15% of r2SCAN-D4, its broken bonds, and so its face energies, are believable. If it is about half,
like CHGNet, all three models underprice broken bonds.

**Steps**
1. Settings: **GPU T4** (the DFT runs on the CPU; about 30–60 minutes), Internet **On**. No input to add: the
   notebook downloads the uMOF-MH model from the project's GitHub repository (`data/kaggle_inputs/`).
2. Save Version → Save & Run All (Commit).
3. Output → download **`umof_bond_test.json`** and send it to Radha Krishna.

Piece: {desc}. Earlier results (E41, PBE, no dispersion): {json.dumps(ref)} kJ/mol.
"""),
        code(r"""
# 1. Install, find uMOF-MH, read the three pieces
import subprocess, sys, os, glob, json, time
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'mace-torch', 'pyscf', 'dftd4'], check=False)
import numpy as np, torch
from ase import Atoms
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
UMOF_MH = (sorted(glob.glob('/kaggle/input/**/uMOF-MH.model', recursive=True)) or sorted(glob.glob('**/uMOF-MH.model', recursive=True)) or [None])[0]
if not UMOF_MH:
    fetch_from_github('uMOF-MH.model')
    UMOF_MH = (sorted(glob.glob('**/uMOF-MH.model', recursive=True)) or [None])[0]
if not UMOF_MH:
    raise SystemExit('No uMOF-MH model: turn Internet on (Settings) and run again.')
GEO = json.loads(r'''__GEO__''')
P = {k: Atoms(v['symbols'], positions=v['positions']) for k, v in GEO.items()}
HARTREE_EV, EV_KJMOL = 27.211386245988, 96.48533212
def bond(E):
    return E['Zn(mIm)2(HmIm)'] + E['HmIm'] - E['Zn(mIm)2(HmIm)2']
R = dict(piece=__DESC__, earlier_E41_kJ_mol=__REF__, methods={})
print({k: len(a) for k, a in P.items()})
"""),
        code(r"""
# 2. uMOF-MH (each piece in a 30 A box, as for CHGNet and MACE in E41)
from mace.calculators import MACECalculator
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
calc = MACECalculator(model_paths=UMOF_MH, device=DEV, default_dtype='float64', head='r2scan+d4')
E = {}
for k, a in P.items():
    b = a.copy(); b.set_cell([30, 30, 30]); b.center(); b.pbc = True; b.calc = calc
    E[k] = float(b.get_potential_energy())
R['methods']['uMOF-MH'] = dict(energies_eV=E, bond_kJ_mol=round(bond(E) * EV_KJMOL, 1))
print('uMOF-MH bond:', R['methods']['uMOF-MH']['bond_kJ_mol'], 'kJ/mol')
"""),
        code(r"""
# 3. DFT at uMOF-MH's training level: r2SCAN / def2-TZVP (PySCF, density fitting) + D4 dispersion
from pyscf import gto, dft
def r2scan(a):
    mol = gto.M(atom=[(s, p) for s, p in zip(a.get_chemical_symbols(), a.positions)], basis='def2-tzvp', charge=0, spin=0, verbose=0)
    mf = dft.RKS(mol, xc='r2scan').density_fit()
    mf.grids.level = 4          # meta-GGAs need a finer grid than PBE
    mf.conv_tol, mf.max_cycle, mf.level_shift = 1e-8, 200, 0.2
    t = time.time(); e = mf.kernel()
    if not mf.converged:
        mf = mf.newton(); e = mf.kernel()
    return float(e) * HARTREE_EV, bool(mf.converged), round(time.time() - t, 1)
def d4(a):
    try:
        from dftd4.interface import DampingParam, DispersionModel
        BOHR = 0.529177210903
        nums = np.array(a.get_atomic_numbers()); pos = np.array(a.positions) / BOHR
        r = DispersionModel(nums, pos).get_dispersion(DampingParam(method='r2scan'), grad=False)
        return float(r['energy']) * HARTREE_EV
    except Exception as ex:
        print('D4 not available:', ex); return None
E, E4, info = {}, {}, {}
for k, a in P.items():
    e, conv, s = r2scan(a); E[k] = e; E4[k] = d4(a); info[k] = dict(converged=conv, seconds=s)
    print(f'{k}: converged {conv}, {s} s', flush=True)
R['methods']['DFT r2SCAN/def2-TZVP'] = dict(energies_eV=E, bond_kJ_mol=round(bond(E) * EV_KJMOL, 1), runs=info)
if all(v is not None for v in E4.values()):
    Ed = {k: E[k] + E4[k] for k in E}
    R['methods']['DFT r2SCAN-D4/def2-TZVP'] = dict(energies_eV=Ed, d4_eV=E4, bond_kJ_mol=round(bond(Ed) * EV_KJMOL, 1))
R['all_dft_converged'] = all(v['converged'] for v in info.values())
"""),
        code(r"""
# 4. The answer, saved
ref = R['methods'].get('DFT r2SCAN-D4/def2-TZVP') or R['methods']['DFT r2SCAN/def2-TZVP']
u = R['methods']['uMOF-MH']['bond_kJ_mol']
R['reference'] = 'DFT r2SCAN-D4/def2-TZVP' if 'DFT r2SCAN-D4/def2-TZVP' in R['methods'] else 'DFT r2SCAN/def2-TZVP (no D4)'
R['umof_over_dft'] = round(u / ref['bond_kJ_mol'], 3)
R['verdict'] = ('within 15% of DFT' if abs(R['umof_over_dft'] - 1) <= 0.15 else
                'about half of DFT, like CHGNet' if R['umof_over_dft'] < 0.65 else 'off by more than 15%')
R['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
json.dump(R, open('/kaggle/working/umof_bond_test.json' if os.path.isdir('/kaggle/working') else 'umof_bond_test.json', 'w'), indent=1)
for k, v in R['methods'].items():
    print(f'{k:28s} {v["bond_kJ_mol"]:7.1f} kJ/mol')
print('uMOF-MH / DFT =', R['umof_over_dft'], '->', R['verdict'])
"""),
    ]
    c = ''.join(cells[1]['source']).replace('__GEO__', json.dumps(geo)).replace('__DESC__', json.dumps(desc)).replace('__REF__', json.dumps(ref))
    cells[1]['source'] = c.splitlines(True)
    nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                       'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    out = os.path.join(HERE, 'umof_bond_test_kaggle.ipynb')
    json.dump(nb, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('wrote', out)


if __name__ == '__main__':
    main()
