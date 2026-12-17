"""build_periodic_data.py - data for the screen by metal (website/periodic.html).

One record per MOF of the screen: its metals and its outcome.
  the 200 MOFs: website/screen_shapes.js (written by screen_shapes.py from the first run and the re-run): the class of
      its shape (lath, needle/rod, plate, block/prism), or a cubic polyhedron, or undefined / failed / open / too few faces
  the 12 MOFs for the five metals the 200 did not reach: data/qmof_screen/missing_metals/tierA_summary_gpu*.csv (habit)
Each MOF is marked if the model explorer (website/model_explorer_data.js) can draw it.
Checks: 200 + 12 MOFs, and 63 metals in all (58 + 5), as the Overview states.

Usage:  python build_periodic_data.py
Output: website/periodic_data.js (window.PERIODIC)
"""
import csv, glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')
CUBIC = ('cube', 'octahedron', 'rhombic_dodecahedron', 'cuboctahedron', 'truncated_octahedron', 'truncated_cube', 'truncated_rhombic_dodecahedron')


def outcome(cls, status):
    if status == 'failed':
        return 'failed'
    if cls in NAMED or cls in CUBIC:      # a cubic polyhedron is a named shape too, as in the Overview's 171 of 200
        return 'named'
    if cls == 'undefined':
        return 'undefined'
    return 'other'                       # cubic polyhedron names, open, too few faces


def main():
    src = open(os.path.join(REPO, 'website', 'screen_shapes.js'), encoding='utf-8').read()
    shapes = json.loads(src[src.index('['):src.rindex(']') + 1])
    mofs = [dict(id=s['id'], name=s.get('name', ''), metals=[m for m in s['metals'].split('+') if m], cls=s['cls'],
                 outcome=outcome(s['cls'], s.get('status')), cs=s.get('cs', ''), run='screen of 200') for s in shapes]
    extra = []
    for f in sorted(glob.glob(os.path.join(REPO, 'data', 'qmof_screen', 'missing_metals', 'tierA_summary_gpu*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            cls = r['habit'].split(':')[0].strip()
            extra.append(dict(id=r['id'], name=r['name'], metals=[m for m in r['metals'].split('+') if m], cls=cls,
                              outcome=outcome(cls, 'ok'), cs=r['crystal_system'], run='12 for the missing metals'))
    m200 = {m for x in mofs for m in x['metals']}
    mall = m200 | {m for x in extra for m in x['metals']}
    assert len(mofs) == 200 and len(extra) == 12, (len(mofs), len(extra))
    assert len(m200) == 58 and len(mall) == 63, (len(m200), len(mall))
    n200 = sum(x['outcome'] == 'named' for x in mofs)
    assert n200 == 171, n200                 # the Overview: 171 of 200 MOFs have a named crystal shape
    # which MOFs the model explorer can draw (website/model_explorer_data.js, a MOF with planes)
    mx = open(os.path.join(REPO, 'website', 'model_explorer_data.js'), encoding='utf-8').read()
    mx = json.loads(mx[mx.index('{'):mx.rindex('}') + 1])
    drawable = {m['id'] for m in mx['mofs'] if m['fams']}
    for x in mofs + extra:
        x['explorer'] = x['id'] in drawable
    out = dict(source=dict(screen='website/screen_shapes.js', missing_metals='data/qmof_screen/missing_metals/tierA_summary_gpu*.csv'),
               n_metals_200=len(m200), n_metals=len(mall), mofs=mofs + extra)
    with open(os.path.join(REPO, 'website', 'periodic_data.js'), 'w', encoding='utf-8') as fh:
        fh.write('/* written by code/morphology/screen_check_2026_12/build_periodic_data.py; do not edit by hand */\n')
        fh.write('window.PERIODIC = ' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n')
    print(f'{len(mofs)} + {len(extra)} MOFs, {len(m200)} metals in the 200, {len(mall)} in all')


if __name__ == '__main__':
    main()
