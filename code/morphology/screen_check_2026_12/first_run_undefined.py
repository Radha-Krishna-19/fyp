"""
first_run_undefined.py - the same two checks the 16 re-run undefined MOFs got (wrong_results.py and
dispersion_check.py), applied to the 5 undefined MOFs whose final result comes from the first run
(qmof-13ec2a4, -c4b5b05, -1182ebe, -fade50b, -08e91e8). With this, all 21 undefined MOFs of the final table
have been through the same checks.

Check 1 (wrong_results.undefined_detail): which faces are at or below zero, how much water and how many broken
         bonds they carry, and how much drier the water reference must be before every face is positive.
Check 2 (wrong_results.dimensionality): Larsen dimensionality of the relaxed bulk with CrystalNN bonds.
Check 3 (dispersion_check): add D3 dispersion (BJ, PBE, 20 A cutoff) to the stored CHGNet energies and rebuild.

Input:  the per-MOF folders written by code/morphology/rescoring/build_rescoring_input.py
        (meta.json, slabs.csv, bulk.cif, slabs/*.cif, taken from the first-run zips)
Output: results/first_run_undefined.json
Usage:  python first_run_undefined.py RESCORING_INPUT_DIR
"""
import collections, csv, json, os, sys, time
import numpy as np
from ase.io import read
from pymatgen.analysis.dimensionality import get_dimensionality_larsen
from pymatgen.analysis.graphs import StructureGraph
from pymatgen.analysis.local_env import CrystalNN
from pymatgen.core import Structure

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wrong_results as wr                     # undefined_detail, DMU_RUN
import dispersion_check as dc                  # e_d3, E_D3_WATER, DMU, Conv
from screen_shapes import recs_from, with_members, mw

IDS = ['qmof-13ec2a4', 'qmof-c4b5b05', 'qmof-1182ebe', 'qmof-fade50b', 'qmof-08e91e8']


def d3_rebuild(m, rows, bulk, root):
    e_bulk_atom = dc.e_d3(bulk) / len(bulk)
    recs = recs_from(rows)
    recs_d3, d3s = [], []
    for raw, r in zip(rows, recs):
        r2 = dict(r)
        if r.get('cap') == 'water' and r.get('gamma_relaxed_J_m2') is not None and r.get('converged') and raw.get('relaxed_cif'):
            s = read(os.path.join(root, raw['relaxed_cif']))
            nw = int(raw['n_water'] or 0)
            n_slab = len(s) - 3 * nw
            d = (dc.e_d3(s) - n_slab * e_bulk_atom - nw * dc.E_D3_WATER) / (2 * float(raw['area_A2'])) * mw.EV_A2_TO_J_M2
            r2['gamma_relaxed_J_m2'] = r['gamma_relaxed_J_m2'] + d
            d3s.append(d)
        recs_d3.append(r2)
    fams = with_members(m)
    names = {f['key']: f.get('name', f['key']) for f in fams}
    res = {}
    for label, rr in (('chgnet', recs), ('chgnet_d3', recs_d3)):
        gam = {k: v['gamma'] for k, v in mw.choose_gamma(rr, 'water', need_relaxed=True, dmu=dc.DMU).items()}
        if any(g <= 0 for g in gam.values()):
            habit = 'undefined: gamma <= 0 for ' + ','.join(names.get(k, k) for k, g in gam.items() if g <= 0)
        else:
            try:
                conv = dc.Conv(m)
                w = mw.wulff(conv, fams, gam, [np.array(x) for x in m['_rotations']])
                habit = mw.name_habit(w, fams, m.get('crystal_system', ''), conv)
            except Exception as e:
                habit = f'no shape ({type(e).__name__})'
        res[label] = dict(habit=habit, gamma={names.get(k, k): round(g, 4) for k, g in gam.items()})
    return dict(**res, slabs_corrected=len(d3s), d3_min_J_m2=round(min(d3s), 4) if d3s else None,
                d3_max_J_m2=round(max(d3s), 4) if d3s else None)


def main(root):
    index = json.load(open(os.path.join(root, 'index.json')))['mofs']
    out = {}
    for i in IDS:
        t0 = time.time()
        d = os.path.join(root, i)
        m = dict(json.load(open(os.path.join(d, 'meta.json'))), id=i)
        rows = list(csv.DictReader(open(os.path.join(d, 'slabs.csv'), encoding='utf-8')))
        bulk = read(os.path.join(d, 'bulk.cif'))
        dim = int(get_dimensionality_larsen(StructureGraph.from_local_env_strategy(
            Structure.from_file(os.path.join(d, 'bulk.cif')), CrystalNN())))
        out[i] = dict(table=index[i]['habit'], result_from=index[i]['result_from'], metals=index[i]['metals'],
                      dimensionality=dim, **wr.undefined_detail(m, rows), d3=d3_rebuild(m, rows, bulk, d),
                      seconds=round(time.time() - t0, 1))
        r = out[i]
        print(f"{i}  dim={dim}  water={r['water_on_those_faces']}  bonds={r['bonds_broken_on_those_faces']}  "
              f"drier by {r.get('shift_from_liquid_water_eV')} eV -> {str(r.get('shape_there'))[:30]}  |  "
              f"CHGNet+D3: {r['d3']['chgnet_d3']['habit'][:45]}", flush=True)
    dims = collections.Counter(v['dimensionality'] for v in out.values())
    summary = dict(n=len(out), dimensionality={str(k): dims.get(k, 0) for k in (0, 1, 2, 3)},
                   no_water_no_broken_bond=sum(1 for v in out.values() if v['water_on_those_faces'] == 0 and v['bonds_broken_on_those_faces'] == 0),
                   d3_gives_shape=sum(1 for v in out.values() if not v['d3']['chgnet_d3']['habit'].startswith(('undefined', 'no shape'))))
    print(summary)
    json.dump(dict(summary=summary, mofs=out), open(os.path.join(HERE, 'results', 'first_run_undefined.json'), 'w'),
              indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1])
