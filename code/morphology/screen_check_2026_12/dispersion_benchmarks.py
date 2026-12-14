"""The dispersion (D3) test of dispersion_check.py on the laboratory MOFs of the 15 November run: first the four
benchmark MOFs with a laboratory crystal shape (ZIF-8, HKUST-1, Mg-MOF-74 and UiO-66), then the other laboratory MOFs
of that run whose slabs the corrected module reproduces exactly.

This is the deciding test: dispersion changes 15 of the 36 named shapes of the re-run, so it may only be used if it
does not spoil the benchmarks the pipeline already gets right (3 of 4, evidence E30).

Data: the 15 November 2026 benchmark run (mof_wulff_results_final_20261115_0756.zip): slabs_all.csv, structures/<MOF>/
and cache/<MOF>/meta.json. Its liquid-water surface energies for ZIF-8 ({110} 0.0565, {111} 0.0709, {100} 0.0829 J/m2)
are the ones the website uses (pipeline_walkthrough/build_page_data.py), which this script checks before anything else.

Usage:  python dispersion_benchmarks.py <unzipped mof_wulff_results_final_20261115_0756 folder>
Writes: results/dispersion_benchmarks.json
"""
import collections, csv, json, os, sys, warnings
import numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pipeline_walkthrough'))
import mofwulff as mw
from ase.io import read
from pymatgen.core import Lattice
from screen_shapes import recs_from, with_members
from dispersion_check import e_d3, E_D3_WATER, EV_A2_TO_J_M2, DMU

# The 4 benchmarks (evidence E30) and the other laboratory MOFs of the same run whose slabs the corrected module
# reproduces exactly (lab16_module_check.py: 15 of 16 identical; MIL-140A-DFT differs and is left out).
MOFS = ('ZIF-8', 'HKUST-1', 'Mg-MOF-74', 'UiO-66', 'IRMOF-1', 'MIL-88B-open', 'Ni-DOBDC', 'MIL-47',
        'CoBDP', 'Cd3BTB2', 'IRMOF-15', 'MOF-70', 'ZnBDC', 'MIL-88A-open', 'MOF-1-Dybtsev-dmol')
LAB = {'ZIF-8': 'rhombic dodecahedron, {110}', 'HKUST-1': 'octahedron, {111}',
       'Mg-MOF-74': 'hexagonal rod, prism faces', 'UiO-66': 'cube, {100} (the known miss)'}   # E30, experiment.html


class Conv:
    def __init__(self, m):
        self.lattice = Lattice(m['conv_lattice'])


def shape(m, recs):
    fams = with_members(m)
    names = {f['key']: f.get('name', f['key']) for f in fams}
    best = mw.choose_gamma(recs, 'water', need_relaxed=True, dmu=DMU)
    gam = {k: v['gamma'] for k, v in best.items()}
    conv = Conv(m)
    w = mw.wulff(conv, fams, gam, [np.array(x) for x in m['_rotations']])
    habit = mw.name_habit(w, fams, m.get('crystal_system', ''), conv)
    frac = {names.get(k, k): round(v, 3) for k, v in sorted(w['area_fractions'].items(), key=lambda kv: -kv[1]) if v > 0.005}
    return habit, {names.get(k, k): round(g, 4) for k, g in gam.items()}, frac


def main(root):
    rows = list(csv.DictReader(open(os.path.join(root, 'slabs_all.csv'), encoding='utf-8')))
    out = {}
    for mof in MOFS:
        m = json.load(open(os.path.join(root, 'cache', mof, 'meta.json')))
        raw = [r for r in rows if r['mof'] == mof]
        recs = recs_from(raw)
        bulk = read(os.path.join(root, 'structures', mof, 'bulk_r800_f0.05.cif'))
        e_bulk_atom = e_d3(bulk) / len(bulk)
        bulk_comp = collections.Counter(bulk.get_chemical_symbols())
        recs_d3, d3s, stoich = [], [], True
        for r_raw, r in zip(raw, recs):
            r2 = dict(r)
            if r.get('cap') == 'water' and r.get('gamma_relaxed_J_m2') is not None and r.get('converged') and r_raw.get('relaxed_cif'):
                s = read(os.path.join(root, 'structures', mof, os.path.basename(r_raw['relaxed_cif'])))
                nw = int(r_raw['n_water'] or 0)
                n_slab = len(s) - 3 * nw
                comp = collections.Counter(s.get_chemical_symbols()); comp['O'] -= nw; comp['H'] -= 2 * nw
                k = n_slab / len(bulk)
                stoich &= all(abs(comp[e] - k * bulk_comp[e]) < 1e-6 for e in set(comp) | set(bulk_comp))
                d = (e_d3(s) - n_slab * e_bulk_atom - nw * E_D3_WATER) / (2 * float(r_raw['area_A2'])) * EV_A2_TO_J_M2
                r2['gamma_relaxed_J_m2'] = r['gamma_relaxed_J_m2'] + d
                d3s.append(round(d, 4))
            recs_d3.append(r2)
        h0, g0, f0 = shape(m, recs)
        h1, g1, f1 = shape(m, recs_d3)
        out[mof] = dict(lab=LAB.get(mof, ''), chgnet=dict(habit=h0, gamma=g0, frac=f0), chgnet_d3=dict(habit=h1, gamma=g1, frac=f1),
                        d3_J_m2=d3s, all_stoichiometric=stoich)
        print(f'{mof:10s} lab: {LAB.get(mof, "-")}\n   CHGNet    {g0}  -> {f0}\n   CHGNet+D3 {g1}  -> {f1}', flush=True)
    if out['ZIF-8']['chgnet']['gamma'] != {'{110}': 0.0565, '{100}': 0.0829, '{111}': 0.0709}:
        raise SystemExit('ZIF-8 surface energies differ from the ones the website uses: wrong input folder')
    json.dump(out, open(os.path.join(HERE, 'results', 'dispersion_benchmarks.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1])
