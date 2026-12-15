"""
build_rescoring_input.py - packs, for every MOF of the final QMOF-200 table, the files its result came from,
so a second energy model can re-score exactly the same slabs on Kaggle.

Why: every surface energy of the screen comes from CHGNet. To show the shapes do not hinge on that one model, a
second, independent model (uMOF-MH, trained on MOFs) and a third (MACE-MP-0) re-score the same relaxed slabs.
This needs, for each MOF, the slabs CHGNet relaxed, its relaxed bulk crystal, the slab table (areas, water counts,
which relaxations settled) and its face families. They are spread over 11 result zips; this script gathers them
into one folder per MOF, taking each MOF from the run its final result comes from (first run for the 104 MOFs the
December faults did not touch, the corrected re-run for the other 95), as data/qmof_screen/QMOF200_results_final.csv
records.

Inputs (unzipped):  the 4 re-run zips and the first-run team zips, passed as folders
Output:             rescoring_input/<qmof id>/{meta.json, slabs.csv, bulk.cif, slabs/*.cif}, plus
                    rescoring_input/mofwulff.py (the pipeline module, for the Wulff shape) and index.json
Usage:  python build_rescoring_input.py OUT_DIR --rerun P1 P2 P3 P4 --first Z1 Z2 ...
"""
import argparse, csv, glob, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def collect(folders):
    """For every MOF in these result folders: meta.json path, slab rows, summary row."""
    meta, slabs, summ = {}, {}, {}
    for d in folders:
        for f in glob.glob(os.path.join(d, '**', 'cache', '*', 'meta.json'), recursive=True):
            meta.setdefault(os.path.basename(os.path.dirname(f)), f)
        for f in glob.glob(os.path.join(d, '**', 'tierA_slabs*.csv'), recursive=True):
            for r in csv.DictReader(open(f, encoding='utf-8')):
                slabs.setdefault(r['mof'], {})[(r['family'], r['termination'], r['z0_A'], r['cap'])] = r
        for f in glob.glob(os.path.join(d, '**', 'tierA_summary*.csv'), recursive=True):
            for r in csv.DictReader(open(f, encoding='utf-8')):
                summ[r['id']] = r
    return meta, {k: list(v.values()) for k, v in slabs.items()}, summ


def find_structure(folders, tail):
    for d in folders:
        f = glob.glob(os.path.join(d, '**', 'structures', tail), recursive=True)
        if f:
            return f[0]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--rerun', nargs='+', required=True)
    ap.add_argument('--first', nargs='+', required=True)
    a = ap.parse_args()
    final = list(csv.DictReader(open(os.path.join(REPO, 'data', 'qmof_screen', 'QMOF200_results_final.csv'), encoding='utf-8')))
    R, F = collect(a.rerun), collect(a.first)
    os.makedirs(a.out, exist_ok=True)
    index, problems = {}, []
    for row in final:
        i = row['id']
        if row['cls'] in ('failed', ''):
            continue                                   # no slab energies to re-score
        src, folders = (R, a.rerun) if row['result_from'].startswith(('corrected re-run', 'separate run')) else (F, a.first)
        meta, slabs, summ = src
        if i not in meta or i not in slabs:
            problems.append(f'{i}: no meta or slab table in its source run')
            continue
        d = os.path.join(a.out, i)
        os.makedirs(os.path.join(d, 'slabs'), exist_ok=True)
        shutil.copy(meta[i], os.path.join(d, 'meta.json'))
        bulk = find_structure(folders, os.path.join(i, 'bulk_r800_f0.05.cif'))
        if not bulk:
            problems.append(f'{i}: no relaxed bulk'); continue
        shutil.copy(bulk, os.path.join(d, 'bulk.cif'))
        rows, n_cif = [], 0
        for r in slabs[i]:
            r = dict(r)
            if r.get('relaxed_cif'):
                f = find_structure(folders, r['relaxed_cif'].split('/structures/', 1)[1])
                if f:
                    shutil.copy(f, os.path.join(d, 'slabs', os.path.basename(f)))
                    r['relaxed_cif'] = 'slabs/' + os.path.basename(f)
                    n_cif += 1
                else:
                    r['relaxed_cif'] = ''
            rows.append(r)
        with open(os.path.join(d, 'slabs.csv'), 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
        index[i] = dict(result_from=row['result_from'], shape_class=row['cls'], habit=row['habit'],
                        crystal_system=row['crystal_system'], metals=row['metals'], slab_rows=len(rows), relaxed_cifs=n_cif)
    shutil.copy(os.path.join(REPO, 'code', 'morphology', 'pipeline_walkthrough', 'mofwulff.py'), os.path.join(a.out, 'mofwulff.py'))
    extra = [r['id'] for r in final if r['id'] not in index]   # failed MOFs: no slabs, but Part A still compares them
    json.dump(dict(n=len(index), problems=problems, mofs=index, extra_ids=extra), open(os.path.join(a.out, 'index.json'), 'w'), indent=1)
    print(len(index), 'MOFs packed;', sum(v['relaxed_cifs'] for v in index.values()), 'relaxed slabs;', len(problems), 'problems')
    for p in problems:
        print('  ', p)


if __name__ == '__main__':
    main()
