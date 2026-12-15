"""Crystal shapes of every MOF of the QMOF-200 screen, for the screen explorer on the website.

For each MOF the Wulff shape is rebuilt from the stored slab results with mofwulff.wulff_report (the same
function the screen used), and the faces are written as polygons. MOFs of the re-run use the re-run results;
the others use the first run. A MOF with no shape (undefined, failed) keeps its reason.

Usage:  FYP_RESULT_ZIPS=<first-run folders> python screen_shapes.py <re-run folder> [...]
Writes: website/screen_shapes.js (window.SCREEN_SHAPES) and results/screen_shapes_check.json
        (rebuilt shape class against the class in the results table, per MOF).
"""
import csv, glob, json, os, sys, warnings
import numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pipeline_walkthrough'))
import mofwulff as mw
import common as C

REPO = C.REPO


def recs_from(rows):
    num = lambda v: float(v) if v not in ('', 'nan', None) else None
    return [dict(family=s['family'], face=s['face'], cap=s['cap'], status=s['status'], termination=s['termination'],
                 gamma_static_J_m2=num(s['gamma_static_J_m2']), gamma_relaxed_J_m2=num(s['gamma_relaxed_J_m2']),
                 converged=s.get('converged') == 'True', n_water=int(float(s.get('n_water') or 0)), area_A2=float(s['area_A2']))
            for s in rows]


def load_rerun(folders):
    meta, slabs, summ = {}, {}, {}
    for d in folders:
        for f in glob.glob(os.path.join(d, '**', 'cache', '*', 'meta.json'), recursive=True):
            meta[os.path.basename(os.path.dirname(f))] = json.load(open(f))
        for f in glob.glob(os.path.join(d, '**', 'tierA_slabs*.csv'), recursive=True):
            for r in csv.DictReader(open(f, encoding='utf-8')):
                slabs.setdefault(r['mof'], {})[(r['family'], r['termination'], r['z0_A'])] = r
        for f in glob.glob(os.path.join(d, '**', 'tierA_summary*.csv'), recursive=True):
            for r in csv.DictReader(open(f, encoding='utf-8')):
                summ[r['id']] = r
    return meta, {k: list(v.values()) for k, v in slabs.items()}, summ


def shape_class(h):
    return (h or '').split(':')[0].strip()


def with_members(m):
    """meta.json stores each face family by its representative only; rebuild its members from the point-group
    rotations, as wulff_report does internally."""
    Rinv = [np.round(np.linalg.inv(np.array(R))).astype(int) for R in m['_rotations']]
    return [f if f.get('members') else dict(f, members=sorted(
        {t for R in Rinv for hp in [tuple(int(x) for x in np.array(f['rep']) @ R)] for t in (hp, tuple(-x for x in hp))}))
        for f in m['families']]


def geometry(m, recs):
    row, w = mw.wulff_report(m, with_members(m), recs_from(recs), '/tmp/screen_shapes', 'water')
    if w is None:
        return row, None
    V = np.asarray(w['vertices']); c = V.mean(0); R = float(np.max(np.linalg.norm(V - c, axis=1))) or 1.0
    gam = {k[len('gamma_'):]: v for k, v in row.items() if k.startswith('gamma_') and not k.startswith('gamma0K') and k != 'gamma_source'}
    names = {f['key']: f.get('name', f['key']) for f in m['families']}
    faces = []
    for poly, key in w['faces']:
        P = (np.asarray(poly) - c) / R
        n = np.cross(P[1] - P[0], P[2] - P[0]); n = n / (np.linalg.norm(n) or 1)
        if np.dot(n, P.mean(0)) < 0:
            n = -n
        faces.append(dict(k=names.get(key, key), n=np.round(n, 4).tolist(), p=np.round(P, 4).tolist()))
    fr = {names.get(k, k): round(v, 3) for k, v in sorted(w['area_fractions'].items(), key=lambda kv: -kv[1])}
    return row, dict(faces=faces, frac=fr, gamma={names.get(k, k): v for k, v in gam.items()}, bounded=bool(w['bounded']))


def main(rerun_folders):
    os.makedirs('/tmp/screen_shapes', exist_ok=True)
    rmeta, rslabs, rsumm = load_rerun(rerun_folders)
    out, check = [], []
    for r in C.ROWS:
        i = r['id']
        rerun = i in rsumm
        base = dict(id=i, name=r['name'], metals=r['metals'], cs=r['crystal_system'], sg=r['space_group'],
                    natoms=int(float(r['natoms'] or 0)), who={'RadhaKrishna': 'Radha Krishna'}.get(r['who'].replace('_kaggle', ''), r['who'].replace('_kaggle', '')), rerun=rerun,
                    first=shape_class(r['habit']) or r['status'])
        if rerun:
            s = rsumm[i]
            base.update(habit=s.get('habit', ''), bfdh=s.get('bfdh_habit', ''), status=s.get('status', ''))
            m, recs = rmeta.get(i), rslabs.get(i, [])
        else:
            base.update(habit=r['habit'], bfdh=r['bfdh_habit'], status=r['status'])
            m, recs = C.meta(i), C.slabs(i)
        base['cls'] = shape_class(base['habit']) or base['status'] or 'failed'
        geo = None
        if m and recs and base['status'] == 'ok':
            try:
                row, geo = geometry(m, recs)
                check.append(dict(id=i, table=base['cls'], rebuilt=shape_class(row.get('habit')), same=shape_class(row.get('habit')) == base['cls']))
                if shape_class(row.get('habit')) != base['cls']:
                    base['now'] = row.get('habit')          # what the corrected code reports from the same stored energies
            except Exception as e:
                check.append(dict(id=i, table=base['cls'], rebuilt='error: ' + str(e)[:80], same=False))
        if geo:
            base.update(geo)
        out.append(base)
    # MOFs with no first-run row: the 200th MOF (qmof-e8e4dc5), run separately after the re-run
    known = {r['id'] for r in C.ROWS}
    for i in sorted(set(rsumm) - known):
        s = rsumm[i]
        base = dict(id=i, name=s.get('name', ''), metals=s.get('metals', ''), cs=s.get('crystal_system', ''), sg=s.get('space_group', ''),
                    natoms=int(float(s.get('natoms') or 0)), who='', rerun=False, separate=True, first='not finished',
                    habit=s.get('habit', ''), bfdh=s.get('bfdh_habit', ''), status=s.get('status', ''))
        base['cls'] = shape_class(base['habit']) or base['status'] or 'failed'
        geo = None
        if rmeta.get(i) and rslabs.get(i) and base['status'] == 'ok':
            row, geo = geometry(rmeta[i], rslabs[i])
            check.append(dict(id=i, table=base['cls'], rebuilt=shape_class(row.get('habit')), same=shape_class(row.get('habit')) == base['cls']))
        if geo:
            base.update(geo)
        out.append(base)
    js = ('/* written by code/morphology/screen_check_2026_12/screen_shapes.py; do not edit by hand */\n'
          'window.SCREEN_SHAPES = ' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n')
    open(os.path.join(REPO, 'website', 'screen_shapes.js'), 'w', encoding='utf-8').write(js)
    json.dump(check, open(os.path.join(HERE, 'results', 'screen_shapes_check.json'), 'w'), indent=1)
    same = sum(c['same'] for c in check)
    print(f'{len(out)} MOFs, {sum("faces" in o for o in out)} with a shape, rebuilt class equals table class for {same} of {len(check)}')
    for c in check:
        if not c['same']:
            print('  differs:', c)
    print(f'screen_shapes.js {len(js) // 1024} KB')


if __name__ == '__main__':
    main(sys.argv[1:])
