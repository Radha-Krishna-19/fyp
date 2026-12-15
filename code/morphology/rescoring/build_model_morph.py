"""
build_model_morph.py - Wulff shapes between the CHGNet and the uMOF-MH surface energies of a few MOFs, for the
"CHGNet -> uMOF-MH" slider on the website (The project explained, section "Checking the energy model").

For each MOF the surface energies of the two models come from the second-model run
(data/second_model_check/g070_rescoring_results_195_2026-12-16.zip: 'stored' = the screen's CHGNet values,
'uMOF-MH' = the same slabs re-scored). The slider shows the Wulff shapes of the energies
gamma(t) = (1 - t) gamma_CHGNet + t gamma_uMOF-MH for t = 0, 0.1, ..., 1: the two ends are the two models'
shapes, the steps between are the shapes of the energies in between, so the reader sees which face grows or
shrinks. Every shape is built with mofwulff.wulff and named with mofwulff.name_habit, as in the screen; the
script checks that t = 0 and t = 1 give the classes recorded in the second-model results.

The MOFs are chosen by rule, not by hand: the first three (by id) whose shape class changes between the models while
their lowest-energy face stays, and the first whose class and face both stay, as a contrast.

Input:  the per-MOF folders written by build_rescoring_input.py (meta.json: lattice, families, rotations)
Output: website/model_morph_data.js
Usage:  python build_model_morph.py RESCORING_INPUT_DIR
"""
import json, os, sys, zipfile
import numpy as np
from pymatgen.core import Lattice

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'code', 'morphology', 'pipeline_walkthrough'))
sys.path.insert(0, os.path.join(REPO, 'code', 'morphology', 'screen_check_2026_12'))
import mofwulff as mw
from screen_shapes import with_members

NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')
ZIP = os.path.join(REPO, 'data', 'second_model_check', 'g070_rescoring_results_195_2026-12-16.zip')


class Conv:
    def __init__(self, m):
        self.lattice = Lattice(m['conv_lattice'])


def shape(m, fams, gam_by_name):
    names = {f['key']: f.get('name', f['key']) for f in fams}
    key = {v: k for k, v in names.items()}
    gam = {key[n]: g for n, g in gam_by_name.items() if n in key}
    w = mw.wulff(Conv(m), fams, gam, [np.array(x) for x in m['_rotations']])
    habit = mw.name_habit(w, fams, m.get('crystal_system', ''), Conv(m))
    V = np.asarray(w['vertices']); c = V.mean(0); R = float(np.max(np.linalg.norm(V - c, axis=1))) or 1.0
    faces = []
    for poly, k in w['faces']:
        P = (np.asarray(poly) - c) / R
        faces.append(dict(k=names.get(k, k), p=np.round(P, 4).tolist()))
    frac = {names.get(k, k): round(v, 3) for k, v in sorted(w['area_fractions'].items(), key=lambda kv: -kv[1])}
    return dict(habit=habit, cls=habit.split(':')[0].strip(), faces=faces, frac=frac, bounded=bool(w['bounded']))


def main(root):
    z = zipfile.ZipFile(ZIP)
    P = {json.loads(z.read(n))['mof']: json.loads(z.read(n)) for n in z.namelist() if '/partB/' in n and n.endswith('.json')}
    ok = lambda r: r['table_class'] in NAMED and r['uMOF-MH']['class'] in NAMED and os.path.exists(os.path.join(root, r['mof'], 'meta.json'))
    change = [k for k in sorted(P) if ok(P[k]) and P[k]['uMOF-MH']['class'] != P[k]['table_class'] and P[k]['uMOF-MH']['cheapest_face'] == P[k]['stored_cheapest_face']]
    same = [k for k in sorted(P) if ok(P[k]) and P[k]['uMOF-MH']['class'] == P[k]['table_class'] and P[k]['uMOF-MH']['cheapest_face'] == P[k]['stored_cheapest_face']]
    pick = change[:3] + same[:1]
    out = []
    for i in pick:
        r = P[i]; m = json.load(open(os.path.join(root, i, 'meta.json')))
        fams = with_members(m)
        gc, gu = r['stored']['gamma'], r['uMOF-MH']['gamma']
        common = [n for n in gc if n in gu]
        frames = []
        for t in np.round(np.linspace(0, 1, 11), 2):
            g = {n: (1 - t) * gc[n] + t * gu[n] for n in common}
            s = shape(m, fams, g); s['t'] = float(t)
            frames.append(s)
        assert frames[0]['cls'] == r['table_class'] and frames[-1]['cls'] == r['uMOF-MH']['class'], (i, frames[0]['cls'], frames[-1]['cls'])
        out.append(dict(id=i, crystal_system=m.get('crystal_system', ''), chgnet=dict(cls=r['table_class'], gamma=gc, lowest=r['stored_cheapest_face']),
                        umof=dict(cls=r['uMOF-MH']['class'], gamma=gu, lowest=r['uMOF-MH']['cheapest_face']), frames=frames))
        print(i, r['table_class'], '->', r['uMOF-MH']['class'], '| lowest-energy face', r['stored_cheapest_face'], '|', [f['cls'] for f in frames])
    with open(os.path.join(REPO, 'website', 'model_morph_data.js'), 'w', encoding='utf-8') as fh:
        fh.write('/* written by code/morphology/rescoring/build_model_morph.py from ' + os.path.relpath(ZIP, REPO) + '; do not edit by hand */\n')
        fh.write('window.MODEL_MORPH = ' + json.dumps(dict(source=os.path.relpath(ZIP, REPO), mofs=out), separators=(',', ':')) + ';\n')


if __name__ == '__main__':
    main(sys.argv[1])
