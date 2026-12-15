"""
make_missing_metals_notebook.py - writes notebooks/v6_fix/MOF_v6_missing_metals_Kaggle.ipynb.

The QMOF-200 screen covers 58 of the 63 metals in the eligible QMOF pool. The other 5 (Be, Ir, Np, Pu, Tc) occur
only in metal sets of 1 or 2 MOFs, which the variety rule (biggest sets first) did not reach. In the team manifest
(scale/manifest.csv, 16,229 MOFs) they occur in 14 MOFs; 12 of them are within the screen's own 300-atom limit
for the main set, and those 12 contain all 5 metals. This notebook runs those 12 with exactly the settings of the
corrected re-run (it is the qmof-e8e4dc5 notebook with a different MOF list), so their results are comparable.
The 2 left out are qmof-597b5a3 (Cd+Ir, 430 atoms) and qmof-8d70154 (Cd+Ir, 346 atoms): above the limit, and Ir is
already covered by two Ir+Zn MOFs.

Re-run after editing:  python code/morphology/screen_check_2026_12/make_missing_metals_notebook.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC = os.path.join(REPO, 'notebooks', 'v6_fix', 'MOF_v6_rerun_qmof-e8e4dc5_Kaggle.ipynb')
OUT = os.path.join(REPO, 'notebooks', 'v6_fix', 'MOF_v6_missing_metals_Kaggle.ipynb')

MOFS = {  # id: (metals, atoms), from the team manifest
    'qmof-1590fee': ('Ir+Zn', 140), 'qmof-8676659': ('Ir+Zn', 120),
    'qmof-20541f6': ('Np', 36), 'qmof-b4f1709': ('Np', 114), 'qmof-c6e619f': ('Li+Np', 41),
    'qmof-2263045': ('Pu', 60), 'qmof-7538884': ('Li+Pu', 41), 'qmof-79a6265': ('Li+Pu', 90), 'qmof-ca9f242': ('Pu', 76),
    'qmof-24053e1': ('Tc', 31),
    'qmof-c237471': ('Be+Cd', 108), 'qmof-dcd8104': ('Be+K', 104),
}

TITLE = """## The 5 metals missing from the QMOF-200 screen (Be, Ir, Np, Pu, Tc): 12 MOFs, on Kaggle
The QMOF-200 screen covers 58 of the 63 metals in the QMOF pool. The other 5 occur only in groups of 1 or 2 MOFs,
which our picking rule (one MOF from each of the 200 biggest metal groups) did not reach. This notebook runs the 12
MOFs that contain them and are within the screen's 300-atom limit, so that all 63 metals have a computed shape.

| Metal | MOFs |
|---|---|
| Be | qmof-c237471 (Be+Cd), qmof-dcd8104 (Be+K) |
| Ir | qmof-1590fee, qmof-8676659 (both Ir+Zn) |
| Np | qmof-20541f6, qmof-b4f1709, qmof-c6e619f (Li+Np) |
| Pu | qmof-2263045, qmof-7538884 (Li+Pu), qmof-79a6265 (Li+Pu), qmof-ca9f242 |
| Tc | qmof-24053e1 |

Settings, code and checks are exactly those of the corrected re-run of the 95 MOFs (same 800-step limit), so
the results go into the same table.

Expected time: about 2 hours. The 12 MOFs have 31 to 140 atoms, and MOFs of that size took a median of 8 to
12 minutes each in our runs; the two GPUs run them in parallel.

**Steps**
1. Kaggle → **Create → New Notebook → File → Import Notebook** → upload this file.
2. Right panel → **Session options**: Accelerator **GPU T4 x2**, Internet **On**.
   Then **Add Input → Datasets** → search **qmof-database** (shared by Radha Krishna) → add it.
3. Top right → **Save Version → Save & Run All (Commit)** → Save. You can close the tab and the laptop.
4. When the version shows *Complete*: **Output** → download **`mof_wulff_results_missing_metals_kaggle.zip`**
   and send it to Radha Krishna.

**Good to know**
- Do not use the interactive "Run All" for the real run: Kaggle stops idle interactive sessions.
- If some MOFs are left at the end, the last cell says so. Make a new version with this version's output added as
  input (**Add Input → Your Work → this notebook**) and commit again: finished MOFs are skipped.
- A MOF that takes more than 2 hours is stopped and marked "skipped" so it cannot block a GPU.
"""

SELECT_OLD_START = 'DONE_EARLIER = []'
SELECT_NEW = '''DONE_EARLIER = []
# The 12 MOFs with the 5 metals the screen does not cover (Be, Ir, Np, Pu, Tc), within the 300-atom limit
RERUN = %s
EXPECT = %s
# Finished in an earlier Kaggle version (added with Add Input): skip them and carry their results along
for prev_root in sorted({str(Path(p).parents[3]) for p in glob.glob("/kaggle/input/**/scale/done/A/*.json", recursive=True)}):
    dst = f"{OUT_DIR}/previous_{hashlib.md5(prev_root.encode()).hexdigest()[:8]}"
    if not os.path.exists(dst):
        shutil.copytree(prev_root, dst, ignore=shutil.ignore_patterns("*.zip"))
done_now = {Path(p).stem for p in glob.glob(f"{OUT_DIR}/**/scale/done/A/*.json", recursive=True)}
mine = MAN[MAN["id"].isin(RERUN)].copy()
wrong = [i for i in RERUN if i not in set(mine["id"]) or
         (mine.loc[mine["id"] == i, "metals"].iloc[0], int(mine.loc[mine["id"] == i, "natoms"].iloc[0])) != tuple(EXPECT[i])]
if wrong:
    raise SystemExit(f"These MOFs are missing or differ from the team manifest: {wrong}. Send this message to Radha Krishna.")
mine["tier"] = "A"          # run with the tier-A (relaxed) settings, like the main screen
mine["part"] = 0
REST = mine[~mine["id"].isin(done_now)]
REST = REST.sort_values("natoms", ascending=False)      # biggest first: the two GPUs finish at about the same time
print(f"this notebook: {len(mine)} MOFs | done in earlier Kaggle versions: {len(done_now)} | to run now: {len(REST)}")
''' % (json.dumps(list(MOFS)), json.dumps({k: list(v) for k, v in MOFS.items()}))


def main():
    nb = json.load(open(SRC, encoding='utf-8'))
    nb['cells'][0]['source'] = TITLE.splitlines(True)
    c2 = ''.join(nb['cells'][2]['source'])
    assert 'PERSON = "rerun_e8e4dc5"' in c2
    nb['cells'][2]['source'] = c2.replace('PERSON = "rerun_e8e4dc5"', 'PERSON = "missing_metals"').splitlines(True)
    c9 = ''.join(nb['cells'][9]['source'])
    i = c9.index(SELECT_OLD_START)
    nb['cells'][9]['source'] = (c9[:i] + SELECT_NEW).splitlines(True)
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            c['outputs'], c['execution_count'] = [], None
    json.dump(nb, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
