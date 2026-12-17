"""build_model_explorer.py - data for the model explorer page (website/models.html).

For every MOF of the second-model run it writes each face family's planes as unit normals and the surface energy
of each family under the three energy models, so the page can build the Wulff shape of any MOF under any model
(and of the energies in between) in the browser.

Sources
  energies and classes: data/second_model_check/g070_rescoring_results_195_2026-12-16.zip (partB/<mof>.json):
      'stored' = the screen's CHGNet values (the results table), 'MACE-MP-0' and 'uMOF-MH' = the same slabs re-scored
  lattices and families: the rescoring input the team ran it from (g070_rescoring_input.zip, <mof>/meta.json:
      conventional lattice, face families by representative, point-group rotations)
The planes are built as the pipeline builds them: members from the rotations (screen_shapes.with_members), normal
= the reciprocal-lattice vector of (hkl), as mofwulff.wulff. As a check, every model's shape is rebuilt here with
mofwulff.wulff and mofwulff.name_habit and compared with the class recorded in the results; the count is printed
and written to the data file.

Usage:  python build_model_explorer.py RESCORING_INPUT_DIR
Output: website/model_explorer_data.js (window.MODEL_EXPLORER)
"""
import json, os, sys, zipfile
import numpy as np
from pymatgen.core import Lattice

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'code', 'morphology', 'pipeline_walkthrough'))
sys.path.insert(0, os.path.join(REPO, 'code', 'morphology', 'screen_check_2026_12'))
import mofwulff as mw                       # noqa: E402
from screen_shapes import with_members      # noqa: E402

ZIP = os.path.join(REPO, 'data', 'second_model_check', 'g070_rescoring_results_195_2026-12-16.zip')
MODELS = [('CHGNet 0.3.0', 'stored'), ('MACE-MP-0', 'MACE-MP-0'), ('uMOF-MH', 'uMOF-MH')]


class Conv:
    def __init__(self, m):
        self.lattice = Lattice(m['conv_lattice'])


def main(root):
    z = zipfile.ZipFile(ZIP)
    P = {json.loads(z.read(n))['mof']: json.loads(z.read(n)) for n in z.namelist() if '/partB/' in n and n.endswith('.json')}
    out, checked, agree, missing, errors, differ = [], 0, 0, [], [], []
    for mof in sorted(P):
        r = P[mof]
        mp = os.path.join(root, mof, 'meta.json')
        if not os.path.exists(mp):                 # kept for the counts, but no planes: the page cannot draw it
            missing.append(mof)
            models = {label: dict(gamma=r[src]['gamma'], cls=r['table_class'] if src == 'stored' else r[src]['class'],
                                  lowest=r['stored_cheapest_face'] if src == 'stored' else r[src]['cheapest_face']) for label, src in MODELS}
            out.append(dict(id=mof, cs='', sg='', formula='', fams=[], models=models))
            continue
        m = json.load(open(mp))
        fams = with_members(m)
        R = Conv(m).lattice.reciprocal_lattice_crystallographic
        fam_out = []
        for f in fams:
            normals = []
            for h in f['members']:
                n = np.asarray(R.get_cartesian_coords(h), float)
                normals.append(np.round(n / np.linalg.norm(n), 6).tolist())
            fam_out.append(dict(name=f.get('name', f['key']), d=round(float(f['d_hkl']), 3), normals=normals))
        names = {f['key']: f.get('name', f['key']) for f in fams}
        key = {v: k for k, v in names.items()}
        models = {}
        for label, src in MODELS:
            g = r[src]['gamma']
            cls = r['table_class'] if src == 'stored' else r[src]['class']
            low = r['stored_cheapest_face'] if src == 'stored' else r[src]['cheapest_face']
            models[label] = dict(gamma=g, cls=cls, lowest=low)
            # check: the pipeline's own Wulff shape and name for these energies
            gam = {key[n]: v for n, v in g.items() if n in key and v is not None and np.isfinite(v)}
            if gam:
                try:
                    w = mw.wulff(Conv(m), fams, gam, [np.array(x) for x in m['_rotations']])
                    rebuilt = mw.name_habit(w, fams, m.get('crystal_system', ''), Conv(m)).split(':')[0].strip()
                except Exception as e:                     # geometry failure (qhull): recorded, not hidden
                    rebuilt = 'error: ' + type(e).__name__
                    errors.append(f'{mof} {label}')
                checked += 1
                agree += rebuilt == cls
                if rebuilt != cls:
                    differ.append(f'{mof} {label}: recorded {cls}, rebuilt {rebuilt}')
        out.append(dict(id=mof, cs=m.get('crystal_system', ''), sg=m.get('space_group', ''), formula=m.get('formula', ''),
                        fams=fam_out, models=models))
    data = dict(source=dict(energies=os.path.relpath(ZIP, REPO), lattices='g070_rescoring_input (meta.json per MOF)'),
                check=dict(shapes_rebuilt=checked, same_class_as_recorded=agree, differ=differ, geometry_errors=errors), missing_lattice=missing, mofs=out)
    with open(os.path.join(REPO, 'website', 'model_explorer_data.js'), 'w', encoding='utf-8') as fh:
        fh.write('/* written by code/morphology/rescoring/build_model_explorer.py; do not edit by hand */\n')
        fh.write('window.MODEL_EXPLORER = ' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';\n')
    print(f'{len(out)} MOFs written; {len(missing)} without a lattice (energies only): {missing}')
    print(f'shapes rebuilt with mofwulff: {checked}; same class as recorded: {agree}')
    print('differ:', differ)


if __name__ == '__main__':
    main(sys.argv[1])
