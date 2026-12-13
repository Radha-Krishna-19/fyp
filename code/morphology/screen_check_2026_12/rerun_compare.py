"""Compare re-run results with the first run of the QMOF-200 screen.

Usage:  python rerun_compare.py <unzipped re-run folder> [<more folders> ...]
Writes results/rerun_compare.json and prints one line per MOF: old shape -> new shape.
"""
import csv, glob, json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OLD = {r['id']: r for r in csv.DictReader(open(os.path.join(REPO, 'data', 'qmof_screen', 'QMOF200_results_all.csv')))}
CAT = json.load(open(os.path.join(HERE, 'results', 'categories.json')))
RERUN = CAT['rerun']


def shape(habit):
    h = (habit or '').split(':')[0].strip()
    return h or 'failed'


def load(folders):
    new = {}
    for d in folders:
        for f in glob.glob(os.path.join(d, '**', 'tierA_summary*.csv'), recursive=True):
            for r in csv.DictReader(open(f, encoding='utf-8')):
                new[r['id']] = r
        for f in glob.glob(os.path.join(d, '**', 'run_log*.txt'), recursive=True):
            for line in open(f, encoding='utf-8'):
                if line.startswith('[1/1] ') and ': FAILED ' in line:
                    i = line.split()[1].rstrip(':')
                    if i not in new:
                        new[i] = dict(id=i, habit='', status='failed', reason=line.split('FAILED ', 1)[1].strip()[:120])
    return new


def main(folders):
    new = load(folders)
    rows = []
    for i in sorted(new):
        o, n = OLD.get(i, {}), new[i]
        why = CAT['categories'].get(i) or ('first run failed' if o.get('status') == 'failed' else
                                           'faces or building blocks change with the corrected rules')
        rows.append(dict(id=i, metals=o.get('metals', n.get('metals', '')), crystal_system=o.get('crystal_system', ''),
                         old=shape(o.get('habit')), new=shape(n.get('habit')) if n.get('status') != 'failed' else 'failed',
                         new_habit=n.get('habit', ''), bfdh=n.get('bfdh_habit', ''), why_rerun=why,
                         fail_reason=n.get('reason', '')))
    for r in rows:
        print(f"{r['id']:14s} {r['metals']:8s} {r['crystal_system']:12s} {r['old']:12s} -> {r['new']:12s} | {r['why_rerun']}")
    summary = dict(
        n=len(rows), in_rerun_list=sum(r['id'] in RERUN for r in rows),
        old=collections.Counter(r['old'] for r in rows), new=collections.Counter(r['new'] for r in rows),
        old_to_new=collections.Counter(f"{r['old']} -> {r['new']}" for r in rows))
    print(json.dumps(summary, indent=1))
    json.dump(dict(summary=summary, rows=rows), open(os.path.join(HERE, 'results', 'rerun_compare.json'), 'w'),
              indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1:])
