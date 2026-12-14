"""Every step from stored slab energies to a named 3D crystal shape, for the MOFs of the re-run parts that have a
named shape. Written for the "How a result becomes a 3D shape" section of the website.

For each MOF it keeps: every slab record of the run (face family, termination, surface energy before and after
relaxation, converged or not), the surface energy chosen for each family by mofwulff.choose_gamma (the same
call the screen makes), every plane of the Wulff construction (unit normal in Cartesian coordinates, distance =
chosen surface energy, family), the resulting shape from mofwulff.wulff, its three spreads (singular values
of the corner coordinates), the two ratios of the Zingg rule and the shape name from mofwulff.name_habit.
The script stops if the shape name differs from the one in the run's own summary table.

Usage:  python shape_steps.py <unzipped re-run folder> [<more folders> ...]
Writes: website/shape_steps.js (window.SHAPE_STEPS)
"""
import json, os, sys, warnings
import numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pipeline_walkthrough'))
import mofwulff as mw
from pymatgen.core import Lattice
from screen_shapes import load_rerun, recs_from, with_members
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')


class Conv:      # the two attributes of a structure that wulff() and name_habit() read
    def __init__(self, m):
        self.lattice = Lattice(m['conv_lattice'])


def steps(m, rows, table_habit):
    fams = with_members(m)
    names = {f['key']: f.get('name', f['key']) for f in fams}
    recs = recs_from(rows)
    dmu = m['config']['water_dmu_eV']          # the water condition the run used (liquid water, -0.5695 eV)
    best = mw.choose_gamma(recs, 'water', need_relaxed=True, dmu=dmu)
    row, _ = mw.wulff_report(m, fams, recs, '/tmp/shape_steps', 'water')
    gam = {k: v['gamma'] for k, v in best.items()}
    conv = Conv(m)
    w = mw.wulff(conv, fams, gam, [np.array(r) for r in m['_rotations']])
    habit = mw.name_habit(w, fams, m.get('crystal_system', ''), conv)
    if habit.split(':')[0] != table_habit.split(':')[0] or row.get('habit', '').split(':')[0] != table_habit.split(':')[0]:
        raise SystemExit(f"{m.get('id')}: rebuilt '{habit}' / '{row.get('habit')}' differs from the run's '{table_habit}'")
    R = conv.lattice.reciprocal_lattice_crystallographic
    V = np.asarray(w['vertices']); c = V.mean(0); scale = float(np.max(np.linalg.norm(V - c, axis=1)))
    planes = []
    for f in fams:
        if f['key'] not in gam:
            continue
        for h in f['members']:
            n = R.get_cartesian_coords(h); n = n / np.linalg.norm(n)
            planes.append(dict(f=names[f['key']], n=np.round(n, 5).tolist(), d=round(float(gam[f['key']] - n @ c) / scale, 5)))
    planes.sort(key=lambda p: (p['d'], p['f']))
    e = [float(x) for x in w['extents']]
    axes = [np.round(a, 5).tolist() for a in w['axes']]
    span = [round(float(((V - c) @ a).max() - ((V - c) @ a).min()) / scale, 5) for a in w["axes"]]
    slabs = []
    for r in recs:
        k = r['family']
        at = lambda key: None if r.get(key) is None else round(mw.gamma_at_mu(r, key, dmu), 5)
        slabs.append(dict(f=names.get(k, k), t=r['termination'], g0=at('gamma_static_J_m2'), g=at('gamma_relaxed_J_m2'), ok=bool(r.get('converged')),
                          chosen=bool(k in best and r['termination'] == best[k]['termination'] and r.get('converged'))))
    slabs.sort(key=lambda x: (x['f'], x['g'] if x['g'] is not None else 9))
    return dict(id=m.get('id'), habit=habit, dmu=dmu, frac={names.get(k, k): round(v, 3) for k, v in w['area_fractions'].items()},
                gamma={names[k]: round(v, 5) for k, v in gam.items()}, slabs=slabs, planes=planes,
                faces=[dict(f=names.get(k, k), p=np.round((np.asarray(p) - c) / scale, 4).tolist()) for p, k in w['faces']],
                spread=[round(x, 5) for x in e], axes=axes, span=[round(x, 4) for x in span],
                ratio_ba=round(e[1] / e[0], 4), ratio_cb=round(e[2] / e[1], 4))


def main(folders):
    os.makedirs('/tmp/shape_steps', exist_ok=True)
    meta, slabs, summ = load_rerun(folders)
    out = []
    for i in sorted(summ):
        s = summ[i]
        if s.get('status') != 'ok' or s.get('habit', '').split(':')[0] not in NAMED:
            continue
        m = dict(meta[i], id=i)
        st = steps(m, slabs[i], s['habit'])
        st.update(metals=s.get('metals', ''), cs=m.get('crystal_system', s.get('crystal_system', '')), sg=m.get('space_group', s.get('space_group', '')))
        out.append(st)
        print(f"{i:14s} {st['habit'][:60]:60s} b/a={st['ratio_ba']:.3f} c/b={st['ratio_cb']:.3f} planes={len(st['planes'])} slabs={len(st['slabs'])}")
    js = ('/* written by code/morphology/screen_check_2026_12/shape_steps.py; do not edit by hand */\n'
          'window.SHAPE_STEPS = ' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n')
    open(os.path.join(REPO, 'website', 'shape_steps.js'), 'w', encoding='utf-8').write(js)
    print(f'{len(out)} MOFs, shape_steps.js {len(js) // 1024} KB')


if __name__ == '__main__':
    main(sys.argv[1:])
