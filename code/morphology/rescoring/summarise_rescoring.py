"""
summarise_rescoring.py - reads the team's Kaggle output of rescoring_kaggle.ipynb
(data/second_model_check/g070_rescoring_results_2026-12-15.zip) and writes the numbers the paper and site use:
results/rescoring_summary.json.

Usage: python code/morphology/rescoring/summarise_rescoring.py
"""
import collections, io, json, os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ZIP = os.path.join(REPO, 'data', 'second_model_check', 'g070_rescoring_results_2026-12-15.zip')
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')
ORDER = {'needle/rod': 0, 'lath': 1, 'block/prism': 1, 'plate': 2}   # Zingg: neighbours differ by one ratio crossing 2/3
MODELS = ('uMOF-MH', 'MACE-MP-0')


def zingg_neighbours(a, b):
    # Zingg classes: rod (b/a<2/3, c/b>=2/3), lath (both <2/3), block (both >=2/3), plate (b/a>=2/3, c/b<2/3).
    # Neighbours differ in exactly one of the two ratios.
    key = {'needle/rod': (1, 0), 'lath': (1, 1), 'block/prism': (0, 0), 'plate': (0, 1)}
    return sum(x != y for x, y in zip(key[a], key[b])) == 1


def main():
    z = zipfile.ZipFile(ZIP)
    R = [json.loads(z.read(n)) for n in z.namelist() if '/partB/' in n and n.endswith('.json')]
    A = json.loads(z.read([n for n in z.namelist() if n.endswith('partA/summary.json')][0]))
    out = dict(source=os.path.relpath(ZIP, REPO), mofs=len(R), partA=A)
    ctrl = sorted(r['control_max_abs_diff_J_m2'] for r in R)
    out['control'] = dict(chosen_gamma_identical=sum(all(abs(r['stored']['gamma'][k] - r['CHGNet 0.3.0']['gamma'].get(k, 9)) < 1e-3
                                                          for k in r['stored']['gamma']) for r in R),
                          mofs_with_any_slab_off_by_more_than_0_001=sum(c > 1e-3 for c in ctrl),
                          same_class=sum(r['CHGNet 0.3.0']['class'] == r['stored']['habit'].split(':')[0].strip() for r in R))
    named = [r for r in R if r['table_class'] in NAMED]
    und = [r for r in R if r['table_class'] == 'undefined']
    for m in MODELS:
        ch = [r for r in named if r[m]['class'] in NAMED and r[m]['class'] != r['table_class']]
        out[m] = dict(
            named_in_table=len(named),
            same_class=sum(r[m]['class'] == r['table_class'] for r in named),
            changed_to_neighbour_class=sum(zingg_neighbours(r['table_class'], r[m]['class']) for r in ch),
            changed_to_opposite_class=sum(not zingg_neighbours(r['table_class'], r[m]['class']) for r in ch),
            named_became_undefined=sorted(r['mof'] for r in named if r[m]['class'] == 'undefined'),
            same_cheapest_face_all=sum(r[m]['cheapest_face'] == r['stored_cheapest_face'] for r in R),
            same_cheapest_face_named=sum(r[m]['cheapest_face'] == r['stored_cheapest_face'] for r in named),
            undefined_in_table=len(und),
            undefined_now_named=sorted(r['mof'] for r in und if r[m]['class'] in NAMED),
            undefined_still=sorted(r['mof'] for r in und if r[m]['class'] not in NAMED),
            class_counts=dict(collections.Counter(r[m]['class'] for r in R)))
    both = [r for r in named if r['uMOF-MH']['class'] == r['MACE-MP-0']['class'] == r['table_class']]
    out['all_three_same_class_named'] = len(both)
    face_diff = sorted(r['mof'] for r in R if r['uMOF-MH']['cheapest_face'] != r['stored_cheapest_face'])
    out['priority_for_DFT'] = dict(cheapest_face_differs_uMOF_MH=face_diff,
                                   undefined_in_all_models=sorted(r['mof'] for r in und if all(r[m]['class'] not in NAMED for m in MODELS)))
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, 'results', 'rescoring_summary.json'), 'w'), indent=1)
    s = {k: v for k, v in out.items() if k not in ('partA',)}
    print(json.dumps(s, indent=1)[:4000])


if __name__ == '__main__':
    main()
