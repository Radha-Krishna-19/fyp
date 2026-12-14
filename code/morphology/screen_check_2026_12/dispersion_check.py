"""Does the missing van der Waals (dispersion) attraction explain the 'undefined' MOFs?

Why this check
--------------
CHGNet was trained on PBE calculations (Materials Project, MPtrj). PBE does not describe dispersion, the weak
attraction between atoms that are not bonded. In the 9 undefined MOFs of the re-run, the face that costs zero cuts
between chains, layers or molecules without breaking a bond (wrong_results.py), so the only thing that should make
that face cost anything is exactly this attraction. If the model leaves it out, a surface energy near zero is what
one would expect, and it would not mean the face is free.

D3 (Grimme's dispersion correction with Becke-Johnson damping, PBE parameters) is an additive correction: it can be
added to energies computed without it. Here it is added to the stored CHGNet-relaxed slabs and bulk, as a single
point on the same geometry (no new relaxation):

    gamma_D3 = gamma_CHGNet + [E_D3(slab) - n_slab * e_D3(bulk per atom) - n_water * E_D3(H2O)] / (2 A)

with n_slab the slab atoms that are not added water, e_D3(bulk per atom) from the relaxed bulk, and the area A
from the run. The surface energies at the liquid-water reference are then chosen per face family exactly as the
screen does (mofwulff.choose_gamma) and the shape is rebuilt (mofwulff.wulff, name_habit).

The same is done for every MOF of re-run parts 1 and 2 that has a named shape, as a control: a correction that
only 'fixes' the undefined ones while scrambling the others would not be believable.

Limits, stated: D3 pairs cut off at 20 A (see CUTOFF); single point on the CHGNet geometry (the slab is not relaxed again with D3); D3 is an empirical
correction, not DFT; it is computed with torch-dftd (Grimme's D3 in PyTorch).

Usage:  python dispersion_check.py <re-run folder> [<more folders> ...]
Writes: results/dispersion_check.json
"""
import collections, csv, glob, json, os, sys, time, warnings
import numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pipeline_walkthrough'))
import mofwulff as mw
from ase import Atoms
from ase.io import read
from pymatgen.core import Lattice
from torch_dftd.torch_dftd3_calculator import TorchDFTD3Calculator
from screen_shapes import load_rerun, recs_from, with_members

EV_A2_TO_J_M2 = 16.0217663
# Pair cut-off for D3, in Angstrom. Checked on the zero-cost {01-1} face of qmof-18e6c5c (400-atom slab): the D3 part
# of its surface energy is 0.0875, 0.0897, 0.0906 and 0.0912 J/m2 at 12, 16, 20 and 25 A. 20 A is within 0.001 J/m2
# of 25 A and fits in memory (the default, about 50 A, does not, for the largest slabs).
CUTOFF = 20.0
DMU = -0.5695
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')


def e_d3(atoms):
    atoms = atoms.copy()
    atoms.calc = TorchDFTD3Calculator(atoms=atoms, damping='bj', xc='pbe', device='cpu', cutoff=CUTOFF, cnthr=CUTOFF)
    return float(atoms.get_potential_energy())


WATER = Atoms('OH2', positions=[[0, 0, 0], [0.9572, 0, 0], [-0.2399, 0.9266, 0]])
E_D3_WATER = e_d3(WATER)


class Conv:
    def __init__(self, m):
        self.lattice = Lattice(m['conv_lattice'])


def local(folders, kaggle_path):
    """The run stored absolute Kaggle paths; find the same file in the unzipped folders."""
    tail = kaggle_path.split('/structures/', 1)[1]
    for d in folders:
        f = glob.glob(os.path.join(d, '**', 'structures', tail), recursive=True)
        if f:
            return f[0]
    return None


def main(folders):
    meta, slabs, summ = load_rerun(folders)
    ids = [i for i in sorted(summ) if summ[i].get('status') == 'ok' and
           (summ[i].get('habit', '').split(':')[0] in NAMED or summ[i].get('habit', '').startswith('undefined'))]
    ids.sort(key=lambda i: (not summ[i]['habit'].startswith('undefined'), i))   # the undefined ones first
    out = {}
    for i in ids:
        t0 = time.time()
        m = dict(meta[i], id=i)
        bulk_f = [f for d in folders for f in glob.glob(os.path.join(d, '**', 'structures', i, 'bulk_r800_f0.05.cif'), recursive=True)]
        bulk = read(bulk_f[0])
        e_bulk_atom = e_d3(bulk) / len(bulk)
        bulk_comp = collections.Counter(bulk.get_chemical_symbols())
        recs = recs_from(slabs[i])
        recs_d3, skipped = [], 0
        for raw, r in zip(slabs[i], recs):
            r2 = dict(r)
            if r.get('cap') == 'water' and r.get('gamma_relaxed_J_m2') is not None and r.get('converged') and raw.get('relaxed_cif'):
                f = local(folders, raw['relaxed_cif'])
                if f is None:
                    skipped += 1
                    continue
                s = read(f)
                nw = int(raw['n_water'] or 0)
                n_slab = len(s) - 3 * nw
                comp = collections.Counter(s.get_chemical_symbols())
                comp['O'] -= nw
                comp['H'] -= 2 * nw
                k = n_slab / len(bulk)
                stoich = all(abs(comp[e] - k * bulk_comp[e]) < 1e-6 for e in set(comp) | set(bulk_comp))
                d = (e_d3(s) - n_slab * e_bulk_atom - nw * E_D3_WATER) / (2 * float(raw['area_A2'])) * EV_A2_TO_J_M2
                r2['gamma_relaxed_J_m2'] = r['gamma_relaxed_J_m2'] + d
                r2['d3_J_m2'] = d
                r2['stoich'] = stoich
            recs_d3.append(r2)
        fams = with_members(m)
        names = {f['key']: f.get('name', f['key']) for f in fams}
        conv = Conv(m)
        res = {}
        for label, rr in (('chgnet', recs), ('chgnet_d3', recs_d3)):
            best = mw.choose_gamma(rr, 'water', need_relaxed=True, dmu=DMU)
            gam = {k: v['gamma'] for k, v in best.items()}
            if any(g <= 0 for g in gam.values()):
                habit = 'undefined: gamma <= 0 for ' + ','.join(names.get(k, k) for k, g in gam.items() if g <= 0)
            else:
                try:
                    w = mw.wulff(conv, fams, gam, [np.array(x) for x in m['_rotations']])
                    habit = mw.name_habit(w, fams, m.get('crystal_system', ''), conv)
                except Exception as e:
                    habit = f'no shape ({type(e).__name__})'
            res[label] = dict(habit=habit, gamma={names.get(k, k): round(g, 4) for k, g in gam.items()})
        d3s = [r['d3_J_m2'] for r in recs_d3 if 'd3_J_m2' in r]
        out[i] = dict(table=summ[i]['habit'], **res, slabs_corrected=len(d3s), slabs_skipped=skipped,
                      all_stoichiometric=all(r.get('stoich', True) for r in recs_d3),
                      d3_min_J_m2=round(min(d3s), 4) if d3s else None, d3_max_J_m2=round(max(d3s), 4) if d3s else None)
        print(f"{i:14s} {summ[i]['habit'].split(':')[0]:11s} -> CHGNet+D3: {res['chgnet_d3']['habit'][:55]:55s} "
              f"D3 {out[i]['d3_min_J_m2']}..{out[i]['d3_max_J_m2']} J/m2  ({len(d3s)} slabs, {time.time() - t0:.0f} s)", flush=True)
        json.dump(out, open(os.path.join(HERE, 'results', 'dispersion_check.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1:])
