"""
lab_search_sheets.py - writes the laboratory-shape search sheets for the team: the 200 MOFs of the screen split into
5 parts, one CSV per person, in data/experimental_morphology/lab_search_2026-12/.

Why: the predictions have been compared with real crystals for only 7 MOFs, too few to show the method works. Each
person looks up the papers that first made their MOFs and records the crystal shape seen in the microscope images.

The sheets are blind on purpose: they hold no prediction. Whoever reads a paper records what the paper shows, without
knowing what our pipeline predicted, so the comparison cannot be bent towards a match. Matching is done afterwards by
a scoring script, against the uMOF-MH shapes of the re-relax run.

Run:  python code/morphology/screen_check_2026_12/lab_search_sheets.py
"""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(HERE, 'results', 'lab_comparison_sheet.csv')
OUT = os.path.join(REPO, 'data', 'experimental_morphology', 'lab_search_2026-12')
PEOPLE = ['Radha Krishna', 'Isha', 'Keerthi', 'Kshitij', 'Rohith']
SHAPES = ['cube', 'octahedron', 'rhombic dodecahedron', 'truncated (name it in Notes)', 'plate / sheet', 'rod / needle',
          'block / prism', 'lath (flat and long)', 'sphere / irregular / aggregate', 'not shown in the paper']

rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
# the 200th MOF ran separately and is not in lab_comparison_sheet.csv (final_table.py, tierA_summary_e8e4dc5.csv)
rows.append({'CSD refcode': 'XOMHIR', 'QMOF id': 'qmof-e8e4dc5', 'Metals': 'Co+Na', 'Crystal system': 'monoclinic'})
assert len({r['QMOF id'] for r in rows}) == 200
rows.sort(key=lambda r: r['CSD refcode'])
os.makedirs(OUT, exist_ok=True)
HDR = ['CSD refcode', 'QMOF id', 'Metals', 'Crystal system', 'Paper that made it (DOI)', 'Images? (SEM / optical / none)',
       'Lab shape (one word from the list)', 'Size (um)', 'Solvent', 'Temperature (C)', 'Additive or modulator (name or none)',
       'Figure number', 'Notes']
for p, name in enumerate(PEOPLE):
    mine = rows[p::len(PEOPLE)]
    fn = os.path.join(OUT, f'part{p + 1}_{name.replace(" ", "_")}.csv')
    with open(fn, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(HDR)
        for r in mine:
            w.writerow([r['CSD refcode'], r['QMOF id'], r['Metals'], r['Crystal system']] + [''] * (len(HDR) - 4))
    print(fn, len(mine))
with open(os.path.join(OUT, 'shape_words.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(SHAPES) + '\n')
