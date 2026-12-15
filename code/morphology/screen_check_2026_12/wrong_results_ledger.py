"""
wrong_results_ledger.py - one record for every result of the QMOF-200 screen that is not a confident shape, with its
cause, the evidence for that cause, whether it comes from our method or from the energy model, and what would fix it.
It also records what went right and why, and the gaps that remain after all runs.

It only joins results that other committed scripts produced; it computes nothing new except one test (whether the
MOFs that change shape class between models lie closer to the Zingg 2/3 limits).

Inputs (all committed):
  data/qmof_screen/QMOF200_results_final.csv                          final table of 200 MOFs
  code/morphology/screen_check_2026_12/results/wrong_results.json     causes of the 16 re-run undefined and the 5 failed
  code/morphology/screen_check_2026_12/results/first_run_undefined.json   the 5 first-run undefined
  code/morphology/screen_check_2026_12/results/dispersion_check.json  CHGNet + D3 on the re-run MOFs
  code/morphology/screen_check_2026_12/results/check_36b3041.json     the hydrogen-bonded layers of qmof-36b3041
  data/second_model_check/g070_rescoring_results_195_2026-12-16.zip   uMOF-MH and MACE-MP-0 re-scoring of 195 MOFs
  code/morphology/rescoring/results/rescoring_summary.json, rescoring_extra_summary.json
  first-run slab tables (for qmof-4e25873), passed as folders

Output: results/wrong_results_ledger.json
Usage:  python wrong_results_ledger.py [FIRST_RUN_RESULT_FOLDERS ...]
"""
import csv, glob, json, math, os, statistics, sys, zipfile
from scipy.stats import mannwhitneyu

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
RES = os.path.join(HERE, 'results')
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')


def load(name):
    return json.load(open(os.path.join(RES, name), encoding='utf-8'))


def ratio_distance(row):
    """Smallest log-distance of the two Zingg ratios (b/a, c/b) from the 2/3 limit; the table stores a/b and b/c."""
    a, b = 1 / float(row['aspect_e1_e2']), 1 / float(row['aspect_e2_e3'])
    return min(abs(math.log(a / (2 / 3))), abs(math.log(b / (2 / 3))))


def main(first_folders):
    F = {r['id']: r for r in csv.DictReader(open(os.path.join(REPO, 'data/qmof_screen/QMOF200_results_final.csv'), encoding='utf-8'))}
    W = {r['id']: r for r in load('wrong_results.json')['rows']}
    FU = load('first_run_undefined.json')['mofs']
    D3 = load('dispersion_check.json')
    H = load('check_36b3041.json')
    z = zipfile.ZipFile(os.path.join(REPO, 'data/second_model_check/g070_rescoring_results_195_2026-12-16.zip'))
    P = {json.loads(z.read(n))['mof']: json.loads(z.read(n)) for n in z.namelist() if '/partB/' in n and n.endswith('.json')}
    RS = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_summary.json'), encoding='utf-8'))
    RX = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_extra_summary.json'), encoding='utf-8'))
    other = lambda i, m: P[i][m]['class'] if i in P else 'not re-scored'
    ledger = []

    # 1. the 21 undefined
    for i, r in F.items():
        if r['cls'] != 'undefined':
            continue
        if i in W:
            w = W[i]
            zero = eval(w['families_at_or_below_zero']) if isinstance(w['families_at_or_below_zero'], str) else w['families_at_or_below_zero']
            water, bonds = int(w['water_on_those_faces']), int(w['bonds_broken_on_those_faces'])
            dim = int(w['dimensionality'])
            shift = w['dmu_all_positive_eV']
            shift = None if shift in (None, 'None') else round(float(shift) - float(load('wrong_results.json')['dmu_liquid_water_eV']), 3)  # shift from liquid water
            d3 = D3[i]['chgnet_d3']['habit'].split(':')[0].strip() if i in D3 else 'not computed'
            src = 'wrong_results.json, dispersion_check.json'
        else:
            u = FU[i]
            zero = u['families_at_or_below_zero']
            water, bonds = u['water_on_those_faces'], u['bonds_broken_on_those_faces']
            dim = u['dimensionality']
            shift = u.get('shift_from_liquid_water_eV')
            d3 = u['d3']['chgnet_d3']['habit'].split(':')[0].strip()
            src = 'first_run_undefined.json'
        shift = None if shift in (None, 'None') else float(shift)
        if i == 'qmof-36b3041':
            dim = H['dimensionality_without_hydrogen_bonds']
            kind, cause, who = 'hydrogen-bonded layers', (
                'Layers of a dysprosium selenite joined only by O-H...O hydrogen bonds (1.65-1.67 A). The zero-cost {100} face '
                'separates two layers: it breaks no framework bond and carries no water. Its surface energy is +0.53 J/m2 before '
                'relaxing and -0.23 after, so the layers rearrange strongly once cut. No potential, with or without dispersion, '
                'prices this cut above zero.'), 'open question: hydrogen bonding and strong relaxation at the cut'
            fix = 'First target for DFT on a small piece (the two layers and the hydrogen bonds between them).'
        elif water == 0 and bonds == 0:
            kind = 'cut between unbonded parts'
            cause = ('The face at or below zero carries no water and breaks no bond: it separates parts of the crystal that '
                     'our bond rules (and an independent bond finder) do not join. What holds them together is dispersion, '
                     'which CHGNet does not include.')
            who = 'energy model (no dispersion in CHGNet)'
            fix = 'An energy with dispersion: CHGNet + D3 gives ' + d3 + '; uMOF-MH gives ' + other(i, 'uMOF-MH') + '.'
        elif shift is not None:
            kind = 'water-driven'
            cause = (f'The face at or below zero carries water caps. In surroundings {abs(shift):.2f} eV drier than liquid water '
                     'every face costs energy and the crystal has a shape: wetting this cut is favourable in liquid water.')
            who = 'water reference (a real dependence on surroundings, not an error)'
            fix = 'Report the shape with the water condition it holds for; with dispersion: D3 gives ' + d3 + ', uMOF-MH ' + other(i, 'uMOF-MH') + '.'
        else:
            kind = 'several faces, one dry'
            cause = ('Several faces fall below zero after relaxing; one of them is dry and breaks no bond. Drier surroundings '
                     'do not give a shape.')
            who = 'energy model (no dispersion) and strong relaxation'
            fix = 'With dispersion: D3 gives ' + d3 + ', uMOF-MH ' + other(i, 'uMOF-MH') + '.'
        ledger.append(dict(id=i, outcome='undefined', kind=kind, metals=r['metals'], crystal_system=r['crystal_system'],
                           dimensionality={0: 'molecules or clusters', 1: 'chains', 2: 'layers', 3: '3D framework'}[dim],
                           zero_faces={k: v['gamma_J_m2'] for k, v in zero.items()}, water_on_zero_faces=water,
                           bonds_broken_on_zero_faces=bonds, drier_by_eV=shift, with_D3=d3,
                           uMOF_MH=other(i, 'uMOF-MH'), MACE_MP_0=other(i, 'MACE-MP-0'),
                           cause=cause, caused_by=who, fix=fix, status='explained' if i != 'qmof-36b3041' else 'cause found, energy open',
                           source=src + ', second-model run'))

    # 2. the 5 failed
    for i, r in F.items():
        if r['cls'] != 'failed':
            continue
        w = W[i]
        oom = 'out of memory' in w['log']
        ledger.append(dict(id=i, outcome='failed', kind='GPU memory' if oom else 'no slab', metals=r['metals'],
                           log=w['log'],
                           cause=('The relaxation needed more memory than the 14.56 GiB T4 GPU has.' if oom else
                                  'The run stopped before any energy: no face could be cut and capped. The structure files '
                                  'are not in the result zips, so the cutting step cannot be traced from what we have.'),
                           caused_by='hardware limit' if oom else 'our method (slab cutting); cause not traced',
                           fix=('A larger GPU, or fewer atoms per slab.' if oom else
                                'Re-run the cutting step alone with its structure saved, to see which rule rejects every cut.'),
                           status='explained' if oom else 'open: no data to trace', source='wrong_results.json (run logs)'))

    # 3. too few faces, open, mixed
    fams = []
    for d in first_folders:
        for f in glob.glob(os.path.join(d, '**', 'tierA_slabs*.csv'), recursive=True):
            fams += [s for s in csv.DictReader(open(f, encoding='utf-8')) if s['mof'] == 'qmof-4e25873']
    fam_status = {s['family']: s['status'] for s in fams}
    ledger.append(dict(id='qmof-4e25873', outcome='too few faces', kind='only one face can be cut', metals=F['qmof-4e25873']['metals'],
                       family_status=fam_status,
                       cause=('Only {010} could be cut without breaking an organic or metal-metal bond, and that cut breaks nothing '
                              '(surface energy 0.002 J/m2: separate layers). Every cut of the other three families breaks a bond '
                              'the method may not break, so one face family cannot close a crystal.'),
                       caused_by='our method: only faces with index up to 1 are searched, and cuts may not break organic bonds',
                       fix='Search higher-index faces, or allow terminations that break bonds and price them.',
                       status='explained', source='first-run slab table (tierA_slabs)'))
    ledger.append(dict(id='qmof-e33a82c', outcome='open', kind='rod with unpriced ends', metals=F['qmof-e33a82c']['metals'],
                       cause=('The faces that would close the crystal cut an infinite metal-oxygen chain, which the method may not '
                              'cut. The crystal is therefore a rod whose end faces cannot be priced. The corrected label calls it a rod.'),
                       caused_by='our method (chains may not be cut); the shape itself is a rod',
                       fix='Price the chain ends, or report it as a rod (done in the shape explorer).',
                       status='explained', source='screen_shapes.py rebuild'))
    ledger.append(dict(id='qmof-01816cf', outcome='mixed', kind='cubic shape between two named solids', metals=F['qmof-01816cf']['metals'],
                       area_fractions=json.loads(F['qmof-01816cf']['area_fractions']),
                       cause=('Not a failure. A cubic crystal is named by its polyhedron; this one is a cube ({100} 93% of the '
                              'surface) with small {110} edges, which is neither a pure cube nor a named truncation. Its two Zingg '
                              'ratios are both 1.0, so by the Zingg rule it is a block.'),
                       caused_by='naming only', fix='None needed.', status='explained', source='QMOF200_results_final.csv'))

    # 4. laboratory misses
    for m in ('UiO-66', 'MIL-47'):
        v = RX['laboratory'][m]
        ledger.append(dict(id=m, outcome='laboratory miss', kind='predicted shape differs from the laboratory', lab_shape=v['lab_shape'],
                           CHGNet=v['CHGNet'], uMOF_MH=v['uMOF_MH'], MACE=v['MACE'], evidence=v['evidence'],
                           cause=('All three energy models give the same prediction, so the energy model is not the cause. '
                                  + ('The laboratory evidence is weak: one paper may mean the cubic lattice, not cube-shaped crystals, and '
                                     'the other shows clusters. ' if m == 'UiO-66' else 'One paper reports microrods. ')
                                  + 'What else differs between the real crystal and our model (solvent, modulators, defects, higher-index '
                                    'faces) has not been tested.'),
                           caused_by='our method or the laboratory record; not the energy model', fix='More laboratory records for this MOF, then test the candidates one by one.',
                           status='cause not established', source='rescoring_extra_summary.json, data/experimental_morphology'))

    # 5. class changes between models, and whether they sit near the 2/3 limits
    test = {}
    for m in ('uMOF-MH', 'MACE-MP-0'):
        ch = [ratio_distance(F[k]) for k, v in P.items() if F[k]['cls'] in NAMED and v[m]['class'] in NAMED and v[m]['class'] != F[k]['cls']]
        kp = [ratio_distance(F[k]) for k, v in P.items() if F[k]['cls'] in NAMED and v[m]['class'] == F[k]['cls']]
        test[m] = dict(changed=len(ch), kept=len(kp), median_distance_changed=round(statistics.median(ch), 3),
                       median_distance_kept=round(statistics.median(kp), 3),
                       mann_whitney_p=float(f"{mannwhitneyu(ch, kp, alternative='less').pvalue:.2g}"))
    good = [
        'The three well-documented laboratory MOFs (ZIF-8, HKUST-1, MOF-5) are reproduced by every energy model.',
        'Re-scoring with CHGNet itself gives back every surface energy a shape was built from, for all 195 MOFs.',
        'The December fixes turned all 17 open results of the re-run and half of its undefined results into named shapes, '
        'and left the four benchmarks exactly as they were.',
        f'The lowest-energy face is kept by uMOF-MH for {RS["uMOF-MH"]["same_cheapest_face_named"]} and by MACE-MP-0 for '
        f'{RS["MACE-MP-0"]["same_cheapest_face_named"]} of the {RS["uMOF-MH"]["named_in_table"]} named shapes.',
        'Every metal of the QMOF pool has at least one computed shape.',
    ]
    gaps = [
        'qmof-36b3041: cause found (hydrogen-bonded layers), but why the cut costs nothing under every model is open.',
        'qmof-51d44f0 and qmof-05dadc1: the cutting step that rejected every slab cannot be traced; the structure files were not saved.',
        'UiO-66 and MIL-47: laboratory misses with the cause not established.',
        f'{len(RS["priority_for_DFT"]["cheapest_face_differs_uMOF_MH"])} MOFs where uMOF-MH and CHGNet disagree on the lowest-energy face: '
        'which is right needs DFT on small pieces.',
        'The second models scored CHGNet geometries; no MOF has been relaxed with uMOF-MH yet.',
        'The QMOF shapes have no laboratory comparison.',
    ]
    out = dict(n=len(ledger), counts={k: sum(1 for x in ledger if x['outcome'] == k) for k in dict.fromkeys(x['outcome'] for x in ledger)},
               ledger=ledger, class_change_test=test, good=good, gaps=gaps,
               dft_targets=sorted(RS['priority_for_DFT']['cheapest_face_differs_uMOF_MH'] + ['qmof-36b3041']))
    json.dump(out, open(os.path.join(RES, 'wrong_results_ledger.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(dict(n=out['n'], counts=out['counts'], test=test), indent=1))
    for x in ledger:
        print(x['id'], '|', x['outcome'], '|', x['kind'], '|', x.get('dimensionality', ''), '|', x.get('with_D3', ''), x.get('uMOF_MH', ''), '|', x['status'])


if __name__ == '__main__':
    main(sys.argv[1:])
