"""The final QMOF-200 result table: the first run for the 104 MOFs the December 2026 check did not touch, the
corrected re-run for the 95 it did.

Why: the December check found four faults in the module (evidence E31) and listed the 95 MOFs whose result they could
change (results/categories.json, key 'rerun'). Those 95 were run again with the corrected module, in four parts
(data/qmof_screen/rerun/). The other 104 keep their first-run result. This script joins the two, row by row, and
says for every MOF where its result comes from, so no number in the final table is without a source.

Inputs : data/qmof_screen/QMOF200_results_all.csv            first run, 199 MOFs that finished
         data/qmof_screen/rerun/tierA_summary_rerun_part*.csv re-run, 95 MOFs
         results/categories.json                              which MOFs had to be re-run
Output : data/qmof_screen/QMOF200_results_final.csv
         results/final_counts.json                            shape classes, first run against final

Usage  : python final_table.py
"""
import collections, csv, glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DATA = os.path.join(REPO, 'data', 'qmof_screen')
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')


def shape_class(habit, status='ok'):
    """The class word the screen uses: the part of the habit text before the first colon."""
    if status != 'ok' or not habit:
        return 'failed'
    return habit.split(':')[0].strip()


def main():
    first = list(csv.DictReader(open(os.path.join(DATA, 'QMOF200_results_all.csv'), encoding='utf-8')))
    cols = list(first[0].keys())
    rerun_ids = set(json.load(open(os.path.join(HERE, 'results', 'categories.json')))['rerun'])
    rerun = {}
    for f in sorted(glob.glob(os.path.join(DATA, 'rerun', 'tierA_summary_rerun_part*of4.csv'))):
        part = os.path.basename(f).split('part')[1][0]
        for r in csv.DictReader(open(f, encoding='utf-8')):
            rerun[r['id']] = dict(r, _part=part)
    assert set(rerun) == rerun_ids, f're-run set differs from the list of 95: {sorted(set(rerun) ^ rerun_ids)}'
    out, old_cls, new_cls = [], collections.Counter(), collections.Counter()
    for r in first:
        row = dict(r)
        old = r['cls'] or 'failed'
        if r['id'] in rerun:
            x = rerun[r['id']]
            for k in cols:
                if k in x and k not in ('who', 'part', 'name', 'source'):
                    row[k] = x[k]
            row['cls'] = shape_class(x.get('habit', ''), x.get('status', 'ok'))
            row['result_from'] = f'corrected re-run, part {x["_part"]} of 4'
        else:
            row['result_from'] = 'first run (not affected by the December faults)'
        old_cls[old] += 1
        new_cls[row['cls'] or 'failed'] += 1
        out.append(row)
    with open(os.path.join(DATA, 'QMOF200_results_final.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols + ['result_from'])
        w.writeheader()
        w.writerows(out)
    named = lambda c: sum(c[k] for k in NAMED)
    res = dict(n=len(out), from_rerun=sum(r['id'] in rerun for r in out), from_first_run=sum(r['id'] not in rerun for r in out),
               first_run=dict(old_cls), final=dict(new_cls), named_first=named(old_cls), named_final=named(new_cls))
    json.dump(res, open(os.path.join(HERE, 'results', 'final_counts.json'), 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
