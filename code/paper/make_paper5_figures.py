"""
make_paper5_figures.py - the new figures of paper 5 (docs/paper/G070_paper_5_final_screen.pdf), drawn from the
project's own result files:

  data/qmof_screen/QMOF200_results_all.csv, QMOF200_results_final.csv     first run and final table
  data/second_model_check/g070_rescoring_results_195_2026-12-16.zip          second-model check (team Kaggle run)
  code/morphology/rescoring/results/rescoring_summary.json               its summary

Output: docs/paper/paper5_figures/*.png and paper5_numbers.json (every number the new text quotes)
Usage:  python code/paper/make_paper5_figures.py
"""
import collections, csv, json, os, zipfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import fisher_exact

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(REPO, 'docs', 'paper', 'paper5_figures')
NAMED = ('lath', 'needle/rod', 'plate', 'block/prism')
COL = {'lath': '#4C78A8', 'needle/rod': '#F58518', 'plate': '#54A24B', 'block/prism': '#B279A2'}
LOW = ('triclinic', 'monoclinic', 'orthorhombic')
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 200})


def rows(name):
    return list(csv.DictReader(open(os.path.join(REPO, 'data', 'qmof_screen', name), encoding='utf-8')))


def main():
    os.makedirs(OUT, exist_ok=True)
    first, final = rows('QMOF200_results_all.csv'), rows('QMOF200_results_final.csv')
    num = {}
    # 1. outcome, first run against final
    cats = list(NAMED) + ['undefined', 'open', 'other', 'failed', 'not finished']
    def cnt(R):
        c = collections.Counter((r['cls'] or 'failed') if (r['cls'] or 'failed') in cats else ('other' if r['cls'] in ('mixed', 'too few faces') else r['cls']) for r in R)
        if len(R) == 199:
            c['not finished'] += 1
        return [c.get(k, 0) for k in cats]
    a, b = cnt(first), cnt(final)
    num['outcome'] = dict(categories=cats, first_run=a, final=b)
    x = np.arange(len(cats)); fig, ax = plt.subplots(figsize=(6.6, 2.4))
    ax.bar(x - 0.2, a, 0.4, label='First run', color='#BBBBBB'); ax.bar(x + 0.2, b, 0.4, label='Final (corrected)', color='#4C78A8')
    for i, (u, v) in enumerate(zip(a, b)):
        ax.text(i + 0.2, v + 0.5, str(v), ha='center', fontsize=7)
    ax.set_xticks(x, cats, rotation=25, ha='right'); ax.set_ylabel('MOFs'); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_screen_outcome.png')); plt.close(fig)
    # 2. class by crystal system (final)
    named = [r for r in final if r['cls'] in NAMED]
    order = ['triclinic', 'monoclinic', 'orthorhombic', 'tetragonal', 'trigonal', 'hexagonal', 'cubic']
    fig, ax = plt.subplots(figsize=(6.6, 2.3)); left = np.zeros(len(order))
    for k in NAMED:
        v = np.array([sum(r['cls'] == k and r['crystal_system'] == s for r in named) for s in order])
        ax.barh(order, v, left=left, color=COL[k], label=k); left += v
    for i, t in enumerate(left):
        ax.text(t + 0.5, i, str(int(t)), va='center', fontsize=7)
    ax.invert_yaxis(); ax.set_xlabel('MOFs with a named shape'); ax.legend(frameon=False, ncol=4, fontsize=7, loc='lower right')
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_crystal_system.png')); plt.close(fig)
    lo = [r for r in named if r['crystal_system'] in LOW]; hi = [r for r in named if r['crystal_system'] not in LOW]
    el = lambda R: sum(r['cls'] != 'block/prism' for r in R)
    p = fisher_exact([[el(lo), len(lo) - el(lo)], [el(hi), len(hi) - el(hi)]]).pvalue
    num['symmetry'] = dict(low=[el(lo), len(lo)], high=[el(hi), len(hi)], fisher_p=round(float(p), 3))
    # 3. CHGNet against BFDH (final)
    both = [r for r in named if r['bcls'] in NAMED]
    M = np.array([[sum(r['cls'] == c and r['bcls'] == bb for r in both) for bb in NAMED] for c in NAMED])
    num['bfdh'] = dict(agree=int(np.trace(M)), n=len(both), bfdh_blocks=int(M[:, 3].sum()), energy_blocks=int(M[3].sum()))
    fig, ax = plt.subplots(figsize=(3.2, 2.8)); ax.imshow(M, cmap='Blues')
    for i in range(4):
        for j in range(4):
            ax.text(j, i, str(M[i, j]), ha='center', va='center', fontsize=8, color='white' if M[i, j] > M.max() / 2 else 'black')
    ax.set_xticks(range(4), NAMED, rotation=30, ha='right'); ax.set_yticks(range(4), NAMED)
    ax.set_xlabel('BFDH (geometry)'); ax.set_ylabel('CHGNet surface energies')
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_bfdh_vs_energy.png')); plt.close(fig)
    # 4. second-model check
    RS = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_summary.json'), encoding='utf-8'))
    z = zipfile.ZipFile(os.path.join(REPO, 'data/second_model_check/g070_rescoring_results_195_2026-12-16.zip'))
    PB = {json.loads(z.read(n))['mof']: json.loads(z.read(n)) for n in z.namelist() if '/partB/' in n and n.endswith('.json')}
    cs = {r['id']: r['crystal_system'] for r in final}
    um = [v for v in PB.values() if v['uMOF-MH']['class'] in NAMED]
    ulo = [v for v in um if cs.get(v['mof']) in LOW]; uhi = [v for v in um if cs.get(v['mof']) not in LOW]
    uel = lambda R: sum(v['uMOF-MH']['class'] != 'block/prism' for v in R)
    num['symmetry_uMOF_MH'] = dict(low=[uel(ulo), len(ulo)], high=[uel(uhi), len(uhi)],
                                   fisher_p=round(float(fisher_exact([[uel(ulo), len(ulo) - uel(ulo)], [uel(uhi), len(uhi) - uel(uhi)]]).pvalue), 3))
    A = RS['partA']['all_frames']; models = ['CHGNet 0.3.0', 'MACE-MP-0', 'uMOF-MH']
    fig, axs = plt.subplots(1, 3, figsize=(6.8, 2.3))
    axs[0].bar(['CHGNet', 'MACE', 'uMOF-MH'], [A[m]['force_MAE_eV_A'] for m in models], color=['#999999', '#F58518', '#4C78A8'])
    axs[0].set_title('(a) Force error against DFT', fontsize=8); axs[0].set_ylabel('eV/Å')
    U, M_ = RS['uMOF-MH'], RS['MACE-MP-0']
    axs[1].bar(['CHGNet', '+D3', 'MACE', 'uMOF-MH'], [0, 19, len(M_['undefined_now_named']), len(U['undefined_now_named'])], color=['#999999', '#999999', '#F58518', '#4C78A8'])
    axs[1].set_title('(b) Undefined that get a shape (of 21)', fontsize=8); axs[1].set_ylim(0, 21)
    axs[1].tick_params(axis='x', labelrotation=30, labelsize=7); axs[0].tick_params(axis='x', labelrotation=30, labelsize=7)
    lab = ['same class', 'neighbour', 'opposite', 'same main face']
    xs = np.arange(4)
    axs[2].bar(xs - 0.2, [M_['same_class'], M_['changed_to_neighbour_class'], M_['changed_to_opposite_class'], M_['same_cheapest_face_named']], 0.4, color='#F58518', label='MACE')
    axs[2].bar(xs + 0.2, [U['same_class'], U['changed_to_neighbour_class'], U['changed_to_opposite_class'], U['same_cheapest_face_named']], 0.4, color='#4C78A8', label='uMOF-MH')
    axs[2].set_xticks(xs, lab, rotation=30, ha='right', fontsize=7); axs[2].set_title('(c) 170 named shapes vs CHGNet', fontsize=8); axs[2].legend(frameon=False, fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_second_model.png')); plt.close(fig)
    json.dump(num, open(os.path.join(OUT, 'paper5_numbers.json'), 'w'), indent=1)
    print(json.dumps(num, indent=1))


if __name__ == '__main__':
    main()
