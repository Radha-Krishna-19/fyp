"""
make_timing_notebook.py - writes dft_piece_timing_zif8.ipynb from the files in this folder.

Why a generator: the notebook must run on Kaggle (or any Linux machine) with nothing but its own
cells, so it carries a copy of zif8_pieces.py and of the ZIF-8 crystal file. Generating it here
keeps those copies identical to the real files in the project. Re-run this after editing
zif8_pieces.py:
    python code/dft_pieces/make_timing_notebook.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CIF = os.path.join(HERE, '..', 'morphology', 'steps1_8_check', 'input_cifs', 'ZIF-8.cif')
OUT = os.path.join(HERE, 'dft_piece_timing_zif8.ipynb')


def md(text):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': text.strip('\n').splitlines(True)}


def code(text):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [],
            'source': text.strip('\n').splitlines(True)}


pieces_src = open(os.path.join(HERE, 'zif8_pieces.py'), encoding='utf-8').read()
cif_src = open(CIF, encoding='utf-8').read()

cells = [
    md("""
# DFT timing test on small ZIF-8 pieces

**Purpose.** Find out how long DFT takes on the small pieces we plan to cut from a MOF, on the
hardware we actually have (Kaggle T4 GPUs, or a CPU). This decides whether "DFT only on small
pieces" is practical before we plan anything bigger. It is a timing test, not a final result.

**What it does**
1. Cuts two pieces out of the ZIF-8 crystal by a fixed rule (`zif8_pieces.py`):
   - shell 1: one Zn with its 4 linkers, loose ends capped with H, 49 atoms, charge +2
   - shell 2: shell 1 plus the 4 next Zn and their linkers, 193 atoms, charge +6
2. Runs DFT (PBE functional, def2-SVP basis, density fitting, single point, no geometry change) on:
   - one free linker, 2-methylimidazole (12 atoms)
   - shell 1 with one linker removed, Zn(HmIm)3 (37 atoms)
   - shell 1, Zn(HmIm)4 (49 atoms)
3. From those three it gets a first Zn-linker bond energy:
   `E_bond = E[Zn(HmIm)3] + E[HmIm] - E[Zn(HmIm)4]`
4. Estimates how long shell 2 would take from how the time grew, and runs it only if the
   estimate is under `SHELL2_MAX_MINUTES` (default 120) and a GPU is present.
5. Saves everything to `dft_timing_output/` (Kaggle: `/kaggle/working/dft_timing_output/`):
   `dft_timing_results.json`, `dft_timing_summary.txt` and the pieces as `.xyz`.

**How to run on Kaggle:** Settings -> Accelerator -> GPU T4 x2, Internet -> On, then Run All.
On a CPU-only machine it still works (Linux or WSL; PySCF does not run on plain Windows),
just slower, and shell 2 is skipped.

**Limits, stated up front:** no dispersion correction, no geometry relaxation, gas-phase capped
pieces, small basis set. The bond energy is a first number to compare CHGNet against later,
not a value for the paper.
"""),
    code("""
# Settings you may change
SHELL2_MAX_MINUTES = 120      # run the 193-atom piece only if its estimated time is below this
BASIS = 'def2-svp'            # small but standard basis set, has Zn
XC = 'PBE'                    # the same functional family the QMOF database used
"""),
    code(r"""
# 1. Check the hardware and install PySCF (plus GPU4PySCF when a CUDA 12 GPU is present)
import os, re, subprocess, sys, json, time, platform

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

smi = sh('nvidia-smi')
HAS_GPU = smi.returncode == 0
cuda = re.search(r'CUDA Version:\s*([0-9.]+)', smi.stdout or '')
CUDA_VERSION = cuda.group(1) if cuda else None
GPU_NAME = sh('nvidia-smi --query-gpu=name --format=csv,noheader').stdout.strip() if HAS_GPU else None
print('GPU:', GPU_NAME or 'none', '| CUDA:', CUDA_VERSION)

pkgs = ['pyscf', 'ase', 'scipy']
if HAS_GPU and CUDA_VERSION and CUDA_VERSION.startswith('12'):
    pkgs += ['gpu4pyscf-cuda12x', 'cutensor-cu12']
elif HAS_GPU:
    print('GPU found but CUDA is not 12.x, so the CPU will be used.')
    HAS_GPU = False
r = sh(f'{sys.executable} -m pip install -q ' + ' '.join(pkgs))
print(r.stdout[-500:], r.stderr[-1500:])

USE_GPU = False
if HAS_GPU:
    try:
        import gpu4pyscf  # noqa: F401
        USE_GPU = True
    except Exception as e:
        print('GPU4PySCF did not load, falling back to CPU:', e)
import pyscf
print('PySCF', pyscf.__version__, '| using', 'GPU' if USE_GPU else f'CPU ({os.cpu_count()} cores)')

OUT_DIR = '/kaggle/working/dft_timing_output' if os.path.isdir('/kaggle/working') else 'dft_timing_output'
os.makedirs(OUT_DIR, exist_ok=True)
"""),
    md("""
## 2. The piece builder and the crystal

The next two cells write `zif8_pieces.py` and `ZIF-8.cif` next to the notebook. They are exact
copies of `code/dft_pieces/zif8_pieces.py` and
`code/morphology/steps1_8_check/input_cifs/ZIF-8.cif` in the project (the same crystal file the
morphology pipeline uses).
"""),
    code('%%writefile zif8_pieces.py\n' + pieces_src),
    code('%%writefile ZIF-8.cif\n' + cif_src),
    code(r"""
# 3. Cut the pieces and save them
import warnings
warnings.filterwarnings('ignore')
import importlib, zif8_pieces
importlib.reload(zif8_pieces)
from ase.io import write

crystal, nl = zif8_pieces.load_crystal('ZIF-8.cif')
zn, labels = zif8_pieces.linker_labels(crystal, nl)
shell1, q1, d1 = zif8_pieces.build_piece(crystal, nl, labels, zn[0], shells=1)
shell2, q2, d2 = zif8_pieces.build_piece(crystal, nl, labels, zn[0], shells=2)
zn_l3, free_linker = zif8_pieces.remove_one_linker(shell1)
print('shell 1:', d1)
print('shell 2:', d2)
print('Zn(HmIm)3:', zn_l3.get_chemical_formula(), '| free linker:', free_linker.get_chemical_formula())

JOBS = [  # name, atoms, charge
    ('free_linker_HmIm', free_linker, 0),
    ('ZnHmIm3_one_linker_removed', zn_l3, q1),
    ('shell1_ZnHmIm4', shell1, q1),
]
for name, atoms, charge in JOBS + [('shell2', shell2, q2)]:
    write(os.path.join(OUT_DIR, f'{name}.xyz'), atoms, comment=f'charge {charge}')
"""),
    code(r"""
# 4. One DFT single point, timed. SCF settings chosen for charged Zn complexes, which can be
#    slow to settle: a small level shift and more cycles; if it still has not settled, a
#    second-order (Newton) solver finishes it.
from pyscf import gto, dft

def run_dft(name, atoms, charge):
    mol = gto.M(atom=[(s, p) for s, p in zip(atoms.get_chemical_symbols(), atoms.positions)],
                basis=BASIS, charge=charge, spin=0, verbose=0)
    if USE_GPU:
        from gpu4pyscf.dft import rks
        mf = rks.RKS(mol, xc=XC).density_fit()
    else:
        mf = dft.RKS(mol, xc=XC).density_fit()
    mf.grids.level = 2
    mf.conv_tol = 1e-7
    mf.max_cycle = 150
    mf.level_shift = 0.2
    cycles = {'n': 0}
    mf.callback = lambda env: cycles.__setitem__('n', cycles['n'] + 1)
    t0 = time.time()
    energy = mf.kernel()
    used_newton = False
    if not mf.converged:
        used_newton = True
        mf = mf.newton()
        energy = mf.kernel()
    seconds = time.time() - t0
    gpu_mem_gb = None
    if USE_GPU:
        import cupy
        gpu_mem_gb = round(cupy.get_default_memory_pool().total_bytes() / 1e9, 2)
    row = dict(name=name, atoms=len(atoms), formula=atoms.get_chemical_formula(), charge=charge,
               basis_functions=mol.nao, energy_hartree=float(energy), converged=bool(mf.converged),
               scf_cycles=cycles['n'], newton_used=used_newton, seconds=round(seconds, 1),
               gpu_memory_gb=gpu_mem_gb)
    print(f"{name}: {row['atoms']} atoms, {row['basis_functions']} basis functions, "
          f"{row['seconds']} s, converged={row['converged']}")
    return row
"""),
    code(r"""
# 5. Run the three small jobs
results = [run_dft(name, atoms, charge) for name, atoms, charge in JOBS]
"""),
    code(r"""
# 6. First Zn-linker bond energy, estimate for shell 2, and the shell 2 run if it fits
import math
HARTREE_TO_KJMOL = 2625.4996
E = {r['name']: r['energy_hartree'] for r in results}
all_converged = all(r['converged'] for r in results)
bond_kjmol = (E['ZnHmIm3_one_linker_removed'] + E['free_linker_HmIm'] - E['shell1_ZnHmIm4']) * HARTREE_TO_KJMOL
print(f'Zn-linker bond energy (first number, see limits): {bond_kjmol:.1f} kJ/mol'
      + ('' if all_converged else '  <- NOT trustworthy: a job did not converge'))

# time grows roughly as (basis functions)^k; k from the two biggest jobs
a, b = results[1], results[2]
k = math.log(b['seconds'] / a['seconds']) / math.log(b['basis_functions'] / a['basis_functions'])
from pyscf import gto as _gto
nao2 = _gto.M(atom=[(s, p) for s, p in zip(shell2.get_chemical_symbols(), shell2.positions)],
              basis=BASIS, charge=q2, spin=0, verbose=0).nao
est_min = b['seconds'] * (nao2 / b['basis_functions']) ** k / 60
print(f'time grows as (basis functions)^{k:.2f}; shell 2 has {nao2} basis functions; '
      f'estimated {est_min:.0f} min')

shell2_row = None
if USE_GPU and est_min < SHELL2_MAX_MINUTES:
    shell2_row = run_dft('shell2', shell2, q2)
else:
    print('shell 2 not run:', 'no GPU' if not USE_GPU else f'estimate above {SHELL2_MAX_MINUTES} min')
"""),
    code(r"""
# 7. Save everything
summary = dict(
    hardware=dict(device='GPU' if USE_GPU else 'CPU', gpu=GPU_NAME, cuda=CUDA_VERSION,
                  cpu_cores=os.cpu_count(), python=platform.python_version(),
                  pyscf=pyscf.__version__),
    method=dict(xc=XC, basis=BASIS, density_fitting=True, grid_level=2, conv_tol=1e-7,
                dispersion=None, geometry='as cut from ZIF-8.cif, not relaxed'),
    pieces=dict(shell1=d1, shell2=d2),
    jobs=results + ([shell2_row] if shell2_row else []),
    zn_linker_bond_energy_kjmol=round(bond_kjmol, 1),
    all_small_jobs_converged=all_converged,
    time_scaling_exponent=round(k, 2),
    shell2_basis_functions=nao2,
    shell2_estimated_minutes=round(est_min, 1),
    notes='Timing test. No dispersion, no relaxation, gas-phase capped pieces, small basis.',
)
with open(os.path.join(OUT_DIR, 'dft_timing_results.json'), 'w') as f:
    json.dump(summary, f, indent=2)
lines = [f"Device: {summary['hardware']['device']} {GPU_NAME or ''}",
         f'Method: {XC}/{BASIS}, density fitting, single point'] + \
        [f"{r['name']}: {r['atoms']} atoms, {r['basis_functions']} basis functions, "
         f"{r['seconds']} s, {r['scf_cycles']} cycles, converged={r['converged']}"
         for r in summary['jobs']] + \
        [f'Zn-linker bond energy (first number): {bond_kjmol:.1f} kJ/mol',
         f'Shell 2 estimate: {est_min:.0f} min ({nao2} basis functions)']
open(os.path.join(OUT_DIR, 'dft_timing_summary.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
print('\nSaved to', OUT_DIR)
"""),
]

nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python',
                                                  'name': 'python3'},
                                   'language_info': {'name': 'python'}},
      'nbformat': 4, 'nbformat_minor': 5}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1)
print('wrote', OUT)
