"""Write results/lab_comparison_sheet.csv: every screened MOF with its CSD refcode, our predicted shape, the
geometry-only (BFDH) shape, and empty columns for the laboratory shape, so the team can fill them in."""
import os, json, csv, re
from common import ROWS
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
rerun = set(json.load(open(os.path.join(RES, 'categories.json')))['rerun'])
ROD = {'qmof-e33a82c': 'rod'}          # rod_label_test.py: closing faces cut an infinite inorganic chain
rows = []
for r in ROWS:
    i = r['id']
    code = re.sub(r'^core_', '', r['name']).split('_')[0]
    status = 're-run pending' if i in rerun else 'final'
    shape = ROD.get(i) or (r['habit'].split(':')[0] if r['status'] == 'ok' else '')
    rows.append([code, i, r['metals'], r['space_group'], r['crystal_system'], status, shape if status == 'final' else '',
                 r.get('dominant_face', '') if status == 'final' else '', r['bfdh_habit'].split(':')[0] if r['bfdh_habit'] else '',
                 '', '', '', ''])
order = {'final': 0, 're-run pending': 1}
rows.sort(key=lambda x: (order[x[5]], x[6] in ('undefined', 'not enough faces', ''), x[0]))
hdr = ['CSD refcode', 'QMOF id', 'Metals', 'Space group', 'Crystal system', 'Our result', 'Predicted shape (CHGNet, liquid water)',
       'Largest face', 'Shape from geometry only (BFDH)', 'Lab shape', 'Grown without additives? (Y/N)', 'Source (DOI)', 'Match? (Y/N)']
with open(os.path.join(RES, 'lab_comparison_sheet.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
print(len(rows), 'rows;', sum(1 for x in rows if x[5] == 'final' and x[6] not in ('undefined', 'not enough faces', '')), 'with a final named shape')
