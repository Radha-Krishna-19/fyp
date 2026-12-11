"""Test: is a negative surface energy caused by strain in the bulk? The screen relaxed the bulk with the cell
fixed at the QMOF (DFT) cell. Here the bulk is relaxed again with the cell free; if CHGNet prefers a slightly
different cell, the bulk energy per atom drops, and every surface energy rises by N_bulk * drop / (2A)."""
import sys, glob, json, warnings, os; warnings.filterwarnings('ignore')
from pymatgen.core import Structure
from chgnet.model import StructOptimizer
from common import *
EV = 16.021766
out = {}
opt = StructOptimizer()
for i in sys.argv[1:]:
    s = Structure.from_file(glob.glob(f'{ROOT}/*/**/structures/{i}/bulk_r800_f0.05.cif', recursive=True)[0])
    b = json.load(open(glob.glob(f'{ROOT}/*/**/cache/{i}/bulk_r800_f0.05.json', recursive=True)[0]))
    r = opt.relax(s, fmax=0.05, steps=800, relax_cell=True, verbose=False)
    n = len(s); e_free = float(r['trajectory'].energies[-1]) / n
    de = e_free - b['e_per_atom_eV']
    vol = r['final_structure'].volume / s.volume - 1
    faces = {}
    for sl in slabs(i):
        if sl['gamma_relaxed_J_m2'] in ('', 'nan') or sl['converged'] != 'True': continue
        nb = int(sl['n_atoms']) - 3 * int(float(sl['n_water'] or 0)); A = float(sl['area_A2'])
        nw = int(float(sl['n_water'] or 0))
        g_old = float(sl['gamma_relaxed_J_m2']) + nw / (2 * A) * EV * 0.5695
        g_new = g_old - nb * de / (2 * A) * EV
        f = sl['family']
        if f not in faces or g_new < faces[f][1]: faces[f] = (round(g_old, 4), round(g_new, 4))
    out[i] = dict(e_fixed=b['e_per_atom_eV'], e_free=e_free, de_meV=round(1000 * de, 2), volume_change=round(vol, 4), faces=faces)
    print(i, f'de = {1000*de:.2f} meV/atom, volume {100*vol:+.1f}%', {f: v for f, v in faces.items()})
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'cell_relax_test.json'), 'w'), indent=1)
