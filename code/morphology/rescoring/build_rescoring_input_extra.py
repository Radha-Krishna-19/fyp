"""
build_rescoring_input_extra.py - packs a second input for rescoring_kaggle.ipynb, in the same format as
build_rescoring_input.py, for the MOFs outside the QMOF-200 table:

  1. the 12 missing-metal MOFs (Be, Ir, Np, Pu, Tc), run on Kaggle on 15 Dec 2026
     (mof_wulff_results_missing_metals_kaggle.zip), so they get the same second-model check as the 194;
  2. the 55 named MOFs of the 15 November run (mof_wulff_results_final_20261115_0756.zip), which include all
     7 MOFs with a laboratory crystal shape (ZIF-8, HKUST-1, Mg-MOF-74, UiO-66, MOF-5 = IRMOF-1, MIL-88B, MIL-47).
     These decide which energy model matches real crystals.

Output: OUT_DIR/rescoring_input/<id>/{meta.json, slabs.csv, bulk.cif, slabs/*.cif}, mofwulff.py, index.json
Usage:  python build_rescoring_input_extra.py OUT_DIR --missing MISSING_METALS_DIR --nov NOV15_DIR
"""
import argparse, csv, glob, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_rescoring_input import collect, find_structure, REPO

LAB = {'ZIF-8': 'rhombic dodecahedron', 'HKUST-1': 'octahedron', 'Mg-MOF-74': 'needle/rod', 'UiO-66': 'cube',
       'IRMOF-1': 'cube', 'MIL-88B-dry': 'needle/rod', 'MIL-88B-open': 'needle/rod', 'MIL-47': 'needle/rod (microrods)'}


def pack(i, meta_path, rows, folders, out, info):
    d = os.path.join(out, i)
    os.makedirs(os.path.join(d, 'slabs'), exist_ok=True)
    shutil.copy(meta_path, os.path.join(d, 'meta.json'))
    bulk = find_structure(folders, os.path.join(i, 'bulk_r800_f0.05.cif'))
    if not bulk:
        return f'{i}: no relaxed bulk'
    shutil.copy(bulk, os.path.join(d, 'bulk.cif'))
    new, n = [], 0
    for r in rows:
        r = dict(r)
        if r.get('relaxed_cif'):
            f = find_structure(folders, r['relaxed_cif'].split('/structures/', 1)[1])
            if f:
                shutil.copy(f, os.path.join(d, 'slabs', os.path.basename(f)))
                r['relaxed_cif'] = 'slabs/' + os.path.basename(f)
                n += 1
            else:
                r['relaxed_cif'] = ''
        new.append(r)
    keys = list(dict.fromkeys(k for r in new for k in r))
    with open(os.path.join(d, 'slabs.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader(); w.writerows(new)
    info.update(slab_rows=len(new), relaxed_cifs=n)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--missing', required=True); ap.add_argument('--nov', required=True)
    a = ap.parse_args()
    out = os.path.join(a.out, 'rescoring_input')
    os.makedirs(out, exist_ok=True)
    index, problems = {}, []
    meta, slabs, summ = collect([a.missing])
    for i in sorted(summ):
        s = summ[i]
        info = dict(result_from='missing-metal run, 15 Dec 2026', shape_class=s.get('habit', '').split(':')[0].strip(),
                    habit=s.get('habit', ''), crystal_system=s.get('crystal_system', ''), metals=s.get('metals', ''), group='missing metals')
        p = pack(i, meta[i], slabs[i], [a.missing], out, info) if i in meta and i in slabs else f'{i}: no meta or slabs'
        (problems.append(p) if p else index.__setitem__(i, info))
    nov_rows = {}
    for r in csv.DictReader(open(os.path.join(a.nov, 'slabs_all.csv'), encoding='utf-8')):
        nov_rows.setdefault(r['mof'], []).append(r)
    habits = {r['mof']: r.get('habit', '') for r in csv.DictReader(open(os.path.join(a.nov, 'wulff_summary.csv'), encoding='utf-8'))} \
        if os.path.exists(os.path.join(a.nov, 'wulff_summary.csv')) else {}
    for i in sorted(nov_rows):
        mp = os.path.join(a.nov, 'cache', i, 'meta.json')
        if not os.path.exists(mp):
            problems.append(f'{i}: no meta'); continue
        info = dict(result_from='15 November run', shape_class=habits.get(i, '').split(':')[0].strip(), habit=habits.get(i, ''),
                    crystal_system='', metals='', group='laboratory MOF' if i in LAB else 'November set', lab_shape=LAB.get(i, ''))
        p = pack(i, mp, nov_rows[i], [a.nov], out, info)
        (problems.append(p) if p else index.__setitem__(i, info))
    shutil.copy(os.path.join(REPO, 'code', 'morphology', 'pipeline_walkthrough', 'mofwulff.py'), os.path.join(out, 'mofwulff.py'))
    json.dump(dict(n=len(index), problems=problems, mofs=index, extra_ids=[]), open(os.path.join(out, 'index.json'), 'w'), indent=1)
    print(len(index), 'MOFs packed;', sum(v['relaxed_cifs'] for v in index.values()), 'relaxed slabs;', len(problems), 'problems')
    for p in problems:
        print('  ', p)


if __name__ == '__main__':
    main()
