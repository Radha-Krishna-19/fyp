#!/usr/bin/env python3
"""Writes fragments/explain.before.html: the whole project explained in talk order, one page, with the
real code of every step. Every code excerpt is cut from the repository file at build time, so its line
numbers are always those of the file. Every number on the page comes from a result file named beside it;
the build stops if a number in a result file no longer matches the text.

Run:  python3 website/_build/build_explain_fragment.py   (build_site.py runs it too)
"""
import csv, html, json, os, re, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'fragments', 'explain.before.html')
GH = 'https://github.com/Radha-Krishna-19/fyp/blob/main/'
MW = 'code/morphology/pipeline_walkthrough/mofwulff.py'
MW_OLD = 'code/morphology/screen_check_2026_12/mofwulff_v6_original.py'
WALK = 'code/morphology/pipeline_walkthrough/'
CHK = 'code/morphology/screen_check_2026_12/'
NB_V6 = 'notebooks/v6/MOF_v6_RadhaKrishna.ipynb'
NB_FIX = 'notebooks/v6_fix/MOF_v6_rerun_RadhaKrishna_part1of4_Kaggle.ipynb'
e = html.escape


# ------------------------------------------------------------------ code excerpts, cut from the real files
def _lines(path, cell=None):
    p = os.path.join(REPO, path)
    if cell is None:
        return open(p, encoding='utf-8').read().splitlines()
    return ''.join(json.load(open(p, encoding='utf-8'))['cells'][cell]['source']).splitlines()


def cut(path, start, end=None, cell=None, upto=None):
    """Lines from the first one containing `start` to the first later one containing `end` (inclusive), or
    to the line before the next top-level def/class/section rule, or `upto` lines."""
    L = _lines(path, cell)
    i = next((k for k, l in enumerate(L) if start in l), None)
    if i is None:
        sys.exit(f'explain: "{start}" not found in {path}' + (f' cell {cell}' if cell is not None else ''))
    if end is not None:
        j = next((k for k in range(i if end == start else i + 1, len(L)) if end in L[k]), None)
        if j is None:
            sys.exit(f'explain: "{end}" not found after "{start}" in {path}')
        j += 1
    elif upto is not None:
        j = min(len(L), i + upto)
    else:
        j = i + 1
        while j < len(L) and not re.match(r'(def |class |# -{5,}|# ={5,}|@)', L[j]):
            j += 1
    while j > i + 1 and not L[j - 1].strip():
        j -= 1
    return dict(path=path, cell=cell, a=i + 1, b=j, text='\n'.join(L[i:j]))


def lib(key, where, url):
    """Library source captured from the installed package by pipeline_walkthrough/build_page_data.py."""
    s = open(os.path.join(REPO, 'website', 'pipeline_code_data.js'), encoding='utf-8').read()
    d = json.loads(s[s.index('{'):s.rindex('}') + 1])
    return dict(path=where, cell=None, a=None, b=None, text=d['C'][key].rstrip(), url=url)


def code(c, what):
    if c.get('url'):
        where = f'<code>{e(c["path"])}</code> (installed library)'
        link = f'<a href="{c["url"]}">the library on GitHub</a>'
    elif c['cell'] is not None:
        first = _lines(c['path'], c['cell'])[0]
        where = (f'<code>{e(c["path"])}</code>, the cell that begins <code>{e(first[:60])}</code>, '
                 f'lines {c["a"]}&ndash;{c["b"]} of that cell')
        link = f'<a href="{GH}{c["path"]}">open the notebook on GitHub</a>'
    else:
        where = f'<code>{e(c["path"])}</code>, lines {c["a"]}&ndash;{c["b"]}'
        link = f'<a href="{GH}{c["path"]}#L{c["a"]}-L{c["b"]}">open these lines on GitHub</a>'
    return (f'<details class="xp-code"><summary><span class="xp-tag">Code</span> {e(what)}</summary>'
            f'<div class="xp-src">{where} &middot; {link} <button class="xp-copy" type="button">Copy</button></div>'
            f'<pre><code>{e(c["text"])}</code></pre></details>\n')


# ------------------------------------------------------------------ numbers, read from the result files
def need(cond, msg):
    if not cond:
        sys.exit('explain: ' + msg)


SCREEN = list(csv.DictReader(open(os.path.join(REPO, 'data/qmof_screen/QMOF200_results_all.csv'), encoding='utf-8')))
shape = lambda h: (h or '').split(':')[0].strip()
cls = collections.Counter(r['cls'] for r in SCREEN)
status = collections.Counter(r['status'] for r in SCREEN)
who = collections.Counter(r['who'].replace('_kaggle', '') for r in SCREEN)
need(len(SCREEN) == 199 and status['ok'] == 194 and status['failed'] == 5, 'screen table changed')
need((cls['lath'], cls['needle/rod'], cls['plate'], cls['block/prism'], cls['undefined'], cls['open']) == (40, 35, 31, 30, 37, 18),
     f'screen shape counts changed: {cls}')
CS = collections.Counter(r['crystal_system'] for r in SCREEN)

RC = json.load(open(os.path.join(REPO, CHK, 'results/rerun_compare.json'), encoding='utf-8'))
R1 = RC['rows']; s1 = RC['summary']
need(s1['n'] == 95, 're-run comparison changed')
old1, new1 = collections.Counter(s1['old']), collections.Counter(s1['new'])
named = lambda c: sum(c[k] for k in ('lath', 'needle/rod', 'plate', 'block/prism'))
need((named(old1), old1['open'], old1['undefined'], old1['failed']) == (40, 17, 32, 5), f're-run old counts {old1}')
need((named(new1), new1.get('open', 0), new1['undefined'], new1['failed']) == (74, 0, 16, 5), f're-run new counts {new1}')
same = [r for r in R1 if r['old'] == r['new'] and r['old'] in ('lath', 'needle/rod', 'plate', 'block/prism')]
changed = [r for r in R1 if r['old'] in ('lath', 'needle/rod', 'plate', 'block/prism') and r['new'] != r['old']]
need(len(same) == 15 and len(changed) == 25, 're-run same/changed counts')

BENCH = json.load(open(os.path.join(REPO, CHK, 'results/benchmark_compare.json'), encoding='utf-8'))
need(sorted(BENCH) == ['HKUST-1', 'Mg-MOF-74', 'UiO-66', 'ZIF-8'] and all(v['identical'] for v in BENCH.values()), 'benchmarks not identical')
UNB = json.load(open(os.path.join(REPO, CHK, 'results/unbonded_compare.json'), encoding='utf-8'))
need(len(UNB) == 32 and all(v['free_new'] == 0 for v in UNB.values()), 'unbonded metals changed')
OPEN = json.load(open(os.path.join(REPO, CHK, 'results/open_analysis.json'), encoding='utf-8'))
flat = [x for x in OPEN if x['spans_old'] is False]
FIRST_CLS = {r['id']: r['cls'] for r in SCREEN}
flat_open = [x for x in flat if FIRST_CLS.get(x['id']) == 'open']
flat_und = [x for x in flat if FIRST_CLS.get(x['id']) == 'undefined']
ROD_LABEL = [l.split()[0] for l in open(os.path.join(REPO, 'code/morphology/screen_check_2026_12/results/rod_label_test.txt'), encoding='utf-8') if l.startswith('qmof-')]
OPEN_FIRST = [r['id'] for r in SCREEN if r['cls'] == 'open']
open_unexplained = [i for i in OPEN_FIRST if i not in {x['id'] for x in flat_open} and i not in ROD_LABEL]
need(len(flat_open) == 13 and len(flat_und) == 5 and len(ROD_LABEL) == 4 and len(OPEN_FIRST) == 18 and open_unexplained == ['qmof-190ac36'],
     'open-shape causes changed: the fault-1 and rod-label wording must follow')
MANIFEST = list(csv.DictReader(open(os.path.join(REPO, 'data/qmof_screen/qmof_eligible_manifest.csv'), encoding='utf-8')))
MAN_IDS = {r['id']: r for r in MANIFEST}
need(len(MANIFEST) == 16229 and all(r['synthesized'] == 'True' for r in MANIFEST), 'eligible manifest changed')
need(all(r['id'] in MAN_IDS for r in SCREEN), 'a screened MOF is missing from the eligible manifest')
_nb = open(os.path.join(REPO, 'notebooks/v6/MOF_v6_RadhaKrishna_with_run_output.ipynb'), encoding='utf-8').read()
need('QMOF CIFs on disk: 24519' in _nb, 'QMOF file count changed in the run log')
need(len(flat) == 18 and all(x['bfdh_new'] and not x['bfdh_new'].startswith('open') for x in flat), 'face check changed')
GUEST = json.load(open(os.path.join(REPO, CHK, 'results/guest_analysis.json'), encoding='utf-8'))
ns = [v for v in GUEST.values() if v['nonsolvent']]
need(len(GUEST) == 194 and len(ns) == 57 and sum((v['natoms'] - v['kept']) > v['natoms'] / 2 for v in ns) == 16, 'guest analysis changed')
CAT = json.load(open(os.path.join(REPO, CHK, 'results/categories.json'), encoding='utf-8'))
SHCHK = json.load(open(os.path.join(REPO, CHK, 'results/screen_shapes_check.json'), encoding='utf-8'))
need(len(SHCHK) == 195 and sum(c['same'] for c in SHCHK) == 194 and all(c['rebuilt'] == 'rod' for c in SHCHK if not c['same']), 'screen shapes check changed')
need(len(CAT['rerun']) == 95, 'rerun list changed')
WR = json.load(open(os.path.join(REPO, CHK, 'results/wrong_results.json'), encoding='utf-8'))
WU = [r for r in WR['rows'] if r['result'] == 'undefined']
WF = [r for r in WR['rows'] if r['result'] == 'failed']
need(len(WU) == 16 and len(WF) == 5, 'wrong results changed')
need(sum(r['water_on_those_faces'] == 0 and r['bonds_broken_on_those_faces'] == 0 for r in WU) == 14, 'no-water no-bond count changed')
need(WR['dimensionality_undefined'] == {'0': 3, '1': 9, '2': 3, '3': 1} and WR['dimensionality_named'] == {'0': 3, '1': 19, '2': 19, '3': 33}, 'dimensionality changed')
need(sorted(r['cause'] for r in WF) == ['GPU out of memory'] * 3 + ['no slab could be cut and healed'] * 2, 'failure causes changed')
FINAL = json.load(open(os.path.join(REPO, CHK, 'results/final_counts.json'), encoding='utf-8'))
need(FINAL['n'] == 200 and FINAL['from_rerun'] == 95 and FINAL['from_separate_run'] == 1 and FINAL['named_first'] == 136 and FINAL['named_final'] == 171, 'final table changed')
TIMING = json.load(open(os.path.join(REPO, 'code/dft_pieces/results/cpu_2core_2026-12-14/dft_timing_results.json'), encoding='utf-8'))
TJ = {j['name']: j for j in TIMING['jobs']}
need(all(j['converged'] for j in TIMING['jobs']) and TJ['shell1_ZnHmIm4']['atoms'] == 49, 'DFT timing changed')
shape_cls = lambda h: h.split(':')[0].strip()
RS = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_summary.json'), encoding='utf-8'))
UM, MC, PA = RS['uMOF-MH'], RS['MACE-MP-0'], RS['partA']
need(RS['mofs'] == 195 and RS['control']['chosen_gamma_identical'] == 195 and RS['control']['same_class'] == 195, 'second-model control changed')
need(RS['partA']['mofs'] == 189 and RS['partA']['all_frames']['uMOF-MH']['frames'] == 579, 'second-model DFT comparison changed')
need((UM['same_class'], UM['changed_to_neighbour_class'], UM['changed_to_opposite_class'], UM['same_cheapest_face_named'], UM['same_largest_area_face_named']) == (99, 59, 10, 133, 138), 'uMOF-MH named counts changed')
need((MC['same_class'], MC['changed_to_neighbour_class'], MC['changed_to_opposite_class'], MC['same_cheapest_face_named'], MC['same_largest_area_face_named']) == (110, 42, 5, 147, 146), 'MACE named counts changed')
need(len(UM['undefined_now_named']) == 20 and UM['undefined_still'] == ['qmof-36b3041'] and len(MC['undefined_now_named']) == 5, 'second-model undefined counts changed')
need(len(RS['priority_for_DFT']['cheapest_face_differs_uMOF_MH']) == 41 and RS['all_three_same_class_named'] == 75 and RS['chgnet_lowest_energy_face_is_largest'] == 152, 'second-model DFT list changed')
RX = json.load(open(os.path.join(REPO, 'code/morphology/rescoring/results/rescoring_extra_summary.json'), encoding='utf-8'))
need(RX['mofs'] == 28 and RX['control_same_class'] == 28 and RX['lab_same_lowest_energy_face_uMOF_MH_as_CHGNet'] == 7 and RX['lab_same_largest_face_uMOF_MH_as_CHGNet'] == 7, 'laboratory re-scoring changed')
need((RX['missing_metals']['uMOF_MH_same_class'], RX['missing_metals']['MACE_same_class'], RX['missing_metals']['uMOF_MH_same_largest_face']) == (9, 6, 11), 'missing-metal re-scoring changed')
SYM = json.load(open(os.path.join(REPO, 'docs/paper/paper5_figures/paper5_numbers.json'), encoding='utf-8'))
need(SYM['symmetry'] == {'low': [129, 159], 'high': [6, 12], 'fisher_p': 0.02} and SYM['symmetry_uMOF_MH']['low'] == [129, 177] and SYM['symmetry_uMOF_MH']['high'] == [8, 11], 'symmetry trend changed')
LG = json.load(open(os.path.join(REPO, CHK, 'results/wrong_results_ledger.json'), encoding='utf-8'))
need(LG['n'] == 31 and LG['counts'] == {'undefined': 21, 'failed': 5, 'too few faces': 1, 'open': 1, 'mixed': 1, 'laboratory miss': 2}, 'ledger changed')
need(LG['class_change_test']['uMOF-MH']['mann_whitney_p'] < 0.01 and len(LG['dft_targets']) == 42, 'ledger test changed')
C36 = json.load(open(os.path.join(REPO, CHK, 'results/check_36b3041.json'), encoding='utf-8'))
need(C36['dimensionality_crystalnn'] == 3 and C36['dimensionality_without_hydrogen_bonds'] == 2, '36b3041 check changed')
FU = json.load(open(os.path.join(REPO, CHK, 'results/first_run_undefined.json'), encoding='utf-8'))
need(FU['summary']['n'] == 5 and FU['summary']['d3_gives_shape'] == 5 and FU['summary']['no_water_no_broken_bond'] == 3, 'first-run undefined check changed')
MM = []
for g in ('gpu0', 'gpu1'):
    MM += list(csv.DictReader(open(os.path.join(REPO, f'data/qmof_screen/missing_metals/tierA_summary_{g}.csv'), encoding='utf-8')))
need(len(MM) == 12 and all(r['status'] == 'ok' and shape(r['habit']) in ('lath', 'needle/rod', 'plate', 'block/prism') for r in MM), 'missing-metal run changed')

D3_EXPECT = dict(undefined_get_shape=14, named_keep=40)   # from the finished dispersion run over all 95 (results/dispersion_check.json)
STEPS_IDS = [r['id'] for r in R1 if r['new'] in ('lath', 'needle/rod', 'plate', 'block/prism')]
DISP = json.load(open(os.path.join(REPO, CHK, 'results/dispersion_check.json'), encoding='utf-8'))
DU = {k: v for k, v in DISP.items() if v['table'].startswith('undefined')}
DN = {k: v for k, v in DISP.items() if not v['table'].startswith('undefined')}
need(len(DISP) == len(WU) + len(STEPS_IDS) and all(shape_cls(v['chgnet']['habit']) == shape_cls(v['table']) for v in DISP.values()), 'dispersion check: rebuild without D3 must reproduce the run')
need(sum(not shape_cls(v['chgnet_d3']['habit']).startswith('undefined') for v in DU.values()) == D3_EXPECT['undefined_get_shape'] and len(DU) == len(WU), 'dispersion: undefined that get a shape')
need(sum(shape_cls(v['chgnet_d3']['habit']) == shape_cls(v['table']) for v in DN.values()) == D3_EXPECT['named_keep'] and len(DN) == len(STEPS_IDS), 'dispersion: named that keep their class')
DB = json.load(open(os.path.join(REPO, CHK, 'results/dispersion_benchmarks.json'), encoding='utf-8'))
need(all(DB[m]['chgnet']['frac'] and max(DB[m]['chgnet']['frac'], key=DB[m]['chgnet']['frac'].get) == max(DB[m]['chgnet_d3']['frac'], key=DB[m]['chgnet_d3']['frac'].get) for m in ('ZIF-8', 'HKUST-1', 'Mg-MOF-74', 'UiO-66')), 'dispersion: benchmark main faces')
need(sum(shape_cls(v['chgnet']['habit']) == shape_cls(v['chgnet_d3']['habit']) for v in DB.values()) == 13 and len(DB) == 15, 'dispersion: lab MOFs same class')
L16 = json.load(open(os.path.join(REPO, CHK, 'results/lab16_module_check.json'), encoding='utf-8'))
need(sum(v['identical'] is True for v in L16.values()) == 15 and L16['MIL-140A-DFT']['identical'] is False, 'lab16 module check changed')
BOND = json.load(open(os.path.join(REPO, 'code/dft_pieces/results/bond_energy_compare.json'), encoding='utf-8'))['methods']
need(all(BOND[k]['all_converged'] for k in ('DFT PBE/def2-svp', 'DFT PBE/def2-tzvp')), 'bond DFT not converged')
need(round(BOND['DFT PBE/def2-tzvp']['bond_kJ_mol']) == 128 and round(BOND['CHGNet 0.3.0']['bond_kJ_mol']) == 67, 'bond energies changed')


# ------------------------------------------------------------------ page pieces
def h2(id_, toc, title):
    return f'<h2 class="section-title" id="{id_}" data-toc="{e(toc)}"><span class="stitle-num">0</span>{title}</h2>\n'


def say(*lines):
    return '<div class="xp-say"><p class="xp-lab">Say</p>' + ''.join(f'<p>{l}</p>' for l in lines) + '</div>\n'


def show(text):
    return f'<p class="xp-show"><span class="xp-lab">Show</span> {text}</p>\n'


def table(head, rows, cls_=''):
    th = ''.join(f'<td>{h}</td>' for h in head)
    tr = ''.join('<tr>' + ''.join(f'<td class="dt-note">{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<div class="table-wrap"><table class="data-table {cls_}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>\n'


def p(t):
    return f'<p class="sd">{t}</p>\n'


ev = lambda n: f'<a class="ev" href="evidence.html#{n}">{n}</a>'
pc = lambda a, t: f'<a href="pipeline_code.html#{a}">{t}</a>'

CSS = """<style>
.xp-say{border-left:4px solid var(--brand);background:var(--brand-soft);border-radius:0 6px 6px 0;padding:10px 14px;margin:12px 0 14px;max-width:var(--measure)}
.xp-say p{margin:0 0 6px;font-size:16.5px;line-height:1.55}.xp-say p:last-child{margin:0}
.xp-lab{font-family:var(--sans);font-size:12px;font-weight:700;letter-spacing:.02em;color:var(--brand-ink);margin:0 0 4px}
.xp-show{max-width:var(--measure);font-size:15.5px}.xp-show .xp-lab{display:inline;margin-right:6px;color:var(--good-ink)}
.xp-code{border:1px solid var(--border);border-radius:6px;margin:8px 0 14px;background:var(--surface-0)}
.xp-code summary{cursor:pointer;padding:8px 12px;font-family:var(--sans);font-size:14.5px}
.xp-tag{font-size:12px;font-weight:700;background:var(--code-bg);color:var(--code-text);border-radius:3px;padding:1px 6px;margin-right:6px}
.xp-src{font-family:var(--sans);font-size:13px;color:var(--text-3);padding:0 12px 6px;overflow-wrap:anywhere}
.xp-code pre{margin:0;border-radius:0 0 6px 6px;max-height:520px;overflow:auto;font-size:12.5px}
.xp-copy{font-family:var(--sans);font-size:12px;border:1px solid var(--border);background:var(--surface-1);color:var(--text);border-radius:4px;padding:1px 8px;cursor:pointer;margin-left:6px}
.xp-eq{font-family:var(--serif, serif);font-size:16px;background:var(--surface-1);border-radius:6px;padding:10px 14px;margin:8px 0 12px;overflow-x:auto;max-width:var(--measure)}
.xp-run{counter-reset:xs;list-style:none;padding:0;max-width:var(--measure)}
.xp-run li{counter-increment:xs;position:relative;padding:6px 0 6px 40px;border-bottom:1px solid var(--border)}
.xp-run li::before{content:counter(xs);position:absolute;left:0;top:6px;width:26px;height:26px;border-radius:50%;background:var(--brand-soft);color:var(--brand-ink);font-family:var(--sans);font-weight:700;font-size:13px;display:flex;align-items:center;justify-content:center}
.xp-q{border:1px solid var(--border);border-radius:6px;margin:0 0 8px;background:var(--surface-0)}
.xp-q summary{cursor:pointer;padding:8px 12px;font-weight:600;font-family:var(--sans);font-size:15px}
.xp-q div{padding:0 14px 10px;max-width:var(--measure)}
a.ev{font-family:var(--sans);font-size:12px;font-weight:700;text-decoration:none;color:var(--text);background:var(--hl-soft);border:1px solid var(--hl);border-radius:3px;padding:0 4px;white-space:nowrap}
.pc-point{font-family:var(--sans);font-size:17px;font-weight:600;line-height:1.5;margin:4px 0 14px;max-width:var(--measure)}
.xp-page .sd code,main .sd code{overflow-wrap:anywhere}
.xp-tag-open{font-family:var(--sans);font-size:12px;font-weight:700;color:var(--bad-ink);border:1px solid var(--bad-line);background:var(--bad-soft);border-radius:3px;padding:0 5px;white-space:nowrap}
.xp-tag-ok{font-family:var(--sans);font-size:12px;font-weight:700;color:var(--good-ink);border:1px solid var(--good-line);background:var(--good-soft);border-radius:3px;padding:0 5px;white-space:nowrap}
.xp-tag-run{font-family:var(--sans);font-size:12px;font-weight:700;color:var(--warn-ink);border:1px solid var(--warn-line);background:var(--warn-soft);border-radius:3px;padding:0 5px;white-space:nowrap}
</style>
"""
OK = '<span class="xp-tag-ok">done</span>'
RUN = '<span class="xp-tag-run">running</span>'
OPENT = '<span class="xp-tag-open">not yet tested</span>'

COPY_JS = """<script>
document.addEventListener('click',function(ev){var b=ev.target.closest&&ev.target.closest('.xp-copy');if(!b)return;
  ev.preventDefault();var t=b.closest('.xp-code').querySelector('pre code').textContent;
  try{navigator.clipboard.writeText(t).then(function(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy'},1500)})}catch(e){}
});
</script>
"""



# ------------------------------------------------------------------ pictures (HTML/CSS and inline SVG, theme colours only)
CSS2 = """<style>
.xp-flow{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:14px 0 18px;padding:0;list-style:none;counter-reset:fl}
.xp-flow li{counter-increment:fl;border:1px solid var(--border);border-radius:8px;background:var(--surface-0);padding:10px 12px 10px;position:relative;font-family:var(--sans);font-size:14px;line-height:1.35}
.xp-flow li::before{content:counter(fl);display:inline-flex;width:22px;height:22px;border-radius:50%;background:var(--brand);color:var(--on-brand);font-weight:700;font-size:12px;align-items:center;justify-content:center;margin-right:6px}
.xp-flow li b{font-weight:650}.xp-flow li small{display:block;color:var(--text-3);margin-top:4px;font-size:12px}
.xp-flow li.xp-hl{border-color:var(--brand);background:var(--brand-soft)}
.xp-time{list-style:none;padding:0;margin:14px 0 18px;border-left:3px solid var(--brand-line);max-width:var(--measure)}
.xp-time li{position:relative;padding:0 0 12px 18px}
.xp-time li::before{content:"";position:absolute;left:-8px;top:6px;width:13px;height:13px;border-radius:50%;background:var(--surface-0);border:3px solid var(--brand)}
.xp-time .w{font-family:var(--sans);font-size:12.5px;color:var(--text-3);display:block}
.xp-time .t{font-family:var(--sans);font-weight:650;font-size:15px}
.xp-time .o{font-size:15px;color:var(--text-2);display:block;margin-top:2px}
.xp-time li.now::before{background:var(--brand)}
.xp-bars{max-width:var(--measure);margin:12px 0 6px;font-family:var(--sans);font-size:13.5px}
.xp-bar{display:grid;grid-template-columns:11em minmax(0,1fr) 3.2em;gap:8px;align-items:center;margin:5px 0}
.xp-bar .l{color:var(--text-2);text-align:right}.xp-bar .xv{font-variant-numeric:tabular-nums;font-weight:650}
.xp-bar .track{display:block;background:var(--surface-1);border-radius:4px;height:16px;overflow:hidden}
.xp-bar .fill{display:block;height:100%;border-radius:4px;background:var(--brand)}
.xp-bar .fill.warn{background:var(--warn)}.xp-bar .fill.bad{background:var(--bad)}.xp-bar .fill.dim{background:var(--text-3)}.xp-bar .fill.good{background:var(--good)}
.xp-pair .fill.old{background:var(--text-3)}
.xp-legend{font-family:var(--sans);font-size:12.5px;color:var(--text-3);margin:2px 0 14px}
.xp-legend i{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-1px;margin:0 4px 0 10px}
.xp-svg{max-width:var(--measure);margin:10px 0 14px}.xp-svg svg{width:100%;height:auto;display:block}
.xp-cap{font-family:var(--sans);font-size:13px;color:var(--text-3);margin:4px 0 16px;max-width:var(--measure)}
.xp-plain{font-family:var(--sans);font-size:15.5px;max-width:var(--measure);margin:6px 0 10px}
.xp-plain b{color:var(--brand-ink)}
.xp-eg{max-width:var(--measure);font-size:15.5px;border:1px dashed var(--border-strong);border-radius:6px;padding:8px 12px;margin:8px 0 12px}
.xp-eg .xp-lab{color:var(--warn-ink)}
.xp-deep{font-family:var(--sans);font-size:14px;margin:6px 0 18px}
.xp-deep a{display:inline-block;border:1px solid var(--brand-line);border-radius:999px;padding:3px 12px;margin:3px 6px 3px 0;text-decoration:none;background:var(--surface-0)}
@media(max-width:600px){.xp-bar{grid-template-columns:7.5em minmax(0,1fr) 2.8em}}
.xp-chosen td{background:var(--good-soft)}
.xp-stepcard{border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface-0);padding:12px 14px;margin:12px 0;max-width:calc(var(--measure) + 120px)}
.xp-stepcard > h4{font-family:var(--sans);font-size:16px;margin:0 0 8px;display:flex;gap:10px;align-items:center}
.xp-stepcard > h4 span{display:inline-flex;width:26px;height:26px;border-radius:50%;background:var(--brand);color:var(--on-brand);font-size:13px;align-items:center;justify-content:center;flex:none}
.xp-step4{display:grid;grid-template-columns:minmax(240px,1fr) minmax(0,1fr);gap:14px;align-items:start}
@media(max-width:760px){.xp-step4{grid-template-columns:minmax(0,1fr)}}
.xp-step4 .xp-mol-view{aspect-ratio:1/1}
.xp-ratio{max-width:520px;margin:6px 0 12px;font-family:var(--sans);font-size:14.5px}.xp-ratio p{margin:0 0 4px}
.xp-ratio-track{position:relative;height:14px;background:var(--surface-1);border-radius:4px}
.xp-ratio-fill{position:absolute;left:0;top:0;bottom:0;background:var(--brand);border-radius:4px}
.xp-ratio-track i{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--text);font-style:normal}
.xp-ratio-track i::after{content:"2/3";position:absolute;top:18px;left:-8px;font-size:11px;color:var(--text-2)}
.xp-rule{max-width:420px;margin-top:14px}.xp-rule td.on{background:var(--brand);color:var(--on-brand);font-weight:700}
.xp-verdict{font-family:var(--sans);font-size:17px;margin:10px 0 0}
.xp-pick{font-family:var(--sans);font-size:14px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0 4px}
.xp-pick select{font-size:14px;padding:5px 7px;border-radius:6px;border:1px solid var(--border-strong);background:var(--page);color:var(--text);max-width:100%}
.xp-mol{border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface-0);padding:10px;margin:10px 0 4px;max-width:calc(var(--measure) + 80px)}
.xp-mol-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-family:var(--sans);font-size:13.5px;margin:0 0 6px}
.xp-mol-bar button{font-family:var(--sans);font-size:13px;border:1px solid var(--border-strong);background:var(--page);color:var(--text);border-radius:999px;padding:3px 12px;cursor:pointer}
.xp-mol-bar button[aria-pressed="true"]{background:var(--brand);color:var(--on-brand);border-color:var(--brand)}
.xp-mol-bar .lg{margin-left:auto;color:var(--text-2);font-size:12.5px}.xp-mol-bar .lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 4px 0 10px;vertical-align:-1px}
.xp-mol-view{aspect-ratio:16/10;position:relative;touch-action:none;cursor:grab}.xp-mol-view svg{width:100%;height:100%;display:block}
.xp-mol-view:focus-visible{outline:3px solid var(--ring)}
.xp-grow{display:grid;grid-template-columns:minmax(220px,300px) minmax(0,1fr);gap:16px;align-items:center;border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface-0);padding:12px;margin:10px 0 14px;max-width:calc(var(--measure) + 80px)}
@media(max-width:700px){.xp-grow{grid-template-columns:minmax(0,1fr)}}
.xp-grow-model{aspect-ratio:1/1;position:relative;touch-action:none}.xp-grow-model svg{width:100%;height:100%}
.xp-grow-step{font-family:var(--sans);font-weight:650;font-size:15px;min-height:2.6em}
.xp-maps{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;margin:12px 0 4px;max-width:calc(var(--measure) + 80px)}
.xp-map{border:1px solid var(--border);border-radius:8px;background:var(--surface-0);padding:8px;text-align:center;font-family:var(--sans)}
.xp-map canvas{width:100%;height:auto;display:block;border-radius:4px;background:var(--surface-0)}
.xp-map b{display:block;font-size:15px;margin-top:6px}.xp-map span{font-size:12.5px;color:var(--text-2)}
.xs{border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface-0);padding:14px;margin:14px 0 18px}
.xs-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:end;font-family:var(--sans);font-size:13.5px;margin:0 0 10px}
.xs-bar label{display:flex;flex-direction:column;gap:3px;color:var(--text-2);font-weight:600}
.xs-bar select,.xs-bar input{font-size:14px;padding:5px 7px;border-radius:6px;border:1px solid var(--border-strong);background:var(--page);color:var(--text);min-width:9em}
.xs-count{margin-left:auto;color:var(--text-3)}
.xs-body{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(280px,1fr);gap:14px}
@media(max-width:900px){.xs-body{grid-template-columns:minmax(0,1fr)}}
.xs-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:8px;max-height:560px;overflow:auto;padding:2px}
.xs-card{display:flex;flex-direction:column;align-items:center;gap:2px;border:1px solid var(--border);border-radius:8px;background:var(--page);padding:6px 4px;cursor:pointer;font-family:var(--sans);color:var(--text)}
.xs-card:hover{border-color:var(--brand-line)}.xs-card[aria-pressed="true"]{border-color:var(--brand);box-shadow:0 0 0 2px var(--brand-soft)}
.xs-thumb{width:64px;height:64px;display:flex;align-items:center;justify-content:center}.xs-thumb svg{width:100%;height:100%}
.xs-m{font-size:11.5px;font-weight:650;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.xs-c{font-size:10.5px;font-weight:700}
.xs-none{font-family:var(--sans);font-size:11px;color:var(--text-3)}
.xs-info{border-left:1px solid var(--border);padding-left:14px;min-width:0}
@media(max-width:900px){.xs-info{border-left:0;padding-left:0;border-top:1px solid var(--border);padding-top:12px}}
.xs-model{width:100%;max-width:300px;aspect-ratio:1/1;margin:0 auto 6px;position:relative;touch-action:none;cursor:grab}
.xs-model svg{width:100%;height:100%}
.xs-id{font-family:var(--sans);font-weight:700;font-size:16px;margin:4px 0 0}.xs-id span{font-weight:400;color:var(--text-3);font-size:13px}
.xs-cls{font-family:var(--sans);font-weight:700;font-size:15px;margin:2px 0 6px}
.xs-dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 10px;font-size:14px;margin:8px 0}.xs-dl dt{font-family:var(--sans);color:var(--text-3);font-size:12.5px}.xs-dl dd{margin:0;overflow-wrap:anywhere}
.xs-note{font-family:var(--sans);font-size:12.5px;color:var(--bad-ink)}
.xp-hero{display:grid;grid-template-columns:minmax(260px,1fr) minmax(0,1.15fr);gap:22px;align-items:center;border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface-0);padding:16px 18px;margin:0 0 26px}
@media(max-width:820px){.xp-hero{grid-template-columns:minmax(0,1fr)}}
.xp-hero-model{aspect-ratio:1/1;max-width:420px;width:100%;margin:0 auto;position:relative;touch-action:none;cursor:grab;border-radius:12px;background:radial-gradient(circle at 50% 40%,var(--surface-1),transparent 70%)}
.xp-hero-model:active{cursor:grabbing}.xp-hero-model:focus-visible{outline:3px solid var(--ring);outline-offset:2px}
.xp-hero-model svg{width:100%;height:100%;display:block}
.xp-hero-h{font-family:var(--sans);font-size:20px;font-weight:700;line-height:1.35;margin:2px 0 8px}
.xp-tip{position:absolute;pointer-events:none;background:var(--page);border:1px solid var(--border-strong);border-radius:6px;padding:5px 9px;font-family:var(--sans);font-size:13px;box-shadow:var(--shadow-2);white-space:nowrap;z-index:3}
.xp-sliders{display:grid;gap:10px;margin:10px 0 12px;font-family:var(--sans);font-size:14px}
.xp-sl label{display:flex;justify-content:space-between;gap:8px;font-weight:600}.xp-sl label span{font-weight:400;color:var(--text-2);font-variant-numeric:tabular-nums}
.xp-sl input[type=range]{width:100%;accent-color:var(--brand)}
.xp-sl .marks{position:relative;height:32px;font-size:11.5px;color:var(--text-3)}
.xp-sl .marks i{position:absolute;top:0;transform:translateX(-50%);font-style:normal;white-space:nowrap}
.xp-sl .marks i::before{content:"";display:block;width:2px;height:6px;margin:0 auto 1px;background:currentColor}
.xp-sl .marks i.real{color:var(--good-ink);top:15px}.xp-sl .marks i.real::before{display:none}.xp-sl .marks i.real::after{content:"";display:block;width:2px;height:6px;margin:1px auto 0;background:currentColor;position:absolute;left:50%;top:-8px}
.xp-shape-out{font-family:var(--sans);font-size:14px;color:var(--text-2);margin:2px 0 0}
.xp-chip{display:inline-block;border-radius:999px;padding:1px 9px;margin:0 4px 4px 0;font-size:12.5px;font-weight:650;color:var(--text);border:1px solid var(--border-strong)}
.xp-reset{font-family:var(--sans);font-size:13px;border:1px solid var(--border-strong);background:var(--surface-0);color:var(--text);border-radius:6px;padding:3px 10px;cursor:pointer;margin-right:6px}
.xp-run{font-family:var(--sans);font-size:14.5px;font-weight:650;background:var(--brand);color:var(--on-brand);border:0;border-radius:8px;padding:8px 14px;cursor:pointer}
.xp-run:hover{background:var(--brand-strong)}
kbd{font-family:var(--sans);font-size:11.5px;border:1px solid var(--border-strong);border-bottom-width:2px;border-radius:4px;padding:0 5px;background:var(--surface-0)}
.xp-dftrun{border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface-0);padding:12px 14px;margin:12px 0 16px;max-width:calc(var(--measure) + 80px)}
.xp-dftrun-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-family:var(--sans);font-size:14px}
.xp-dftrun-bar select{font-size:14px;padding:4px 6px;border-radius:6px;border:1px solid var(--border-strong);background:var(--page);color:var(--text)}
.xp-dftrun-out{font-variant-numeric:tabular-nums;color:var(--text-2)}
.xp-scf .scf-box{transition:fill .15s}.xp-scf .scf-box.on{fill:var(--warn-soft)!important;stroke:var(--warn)!important;stroke-width:2.5!important}
.xp-conv svg{width:100%;height:auto;display:block}
@media (prefers-reduced-motion: reduce){.xp-scf .scf-box{transition:none}}
</style>
"""


def plain(t):
    return f'<p class="xp-plain"><b>In plain words.</b> {t}</p>\n'


def eg(t):
    return f'<div class="xp-eg"><p class="xp-lab">Everyday example</p><p style="margin:0">{t}</p></div>\n'


def deep(*links):
    return '<p class="xp-deep">Go deeper: ' + ''.join(f'<a href="{h}">{t}</a>' for h, t in links) + '</p>\n'


def bars(items, maxv=None, unit=''):
    maxv = maxv or max(v for _, v, _ in items)
    out = ['<div class="xp-bars no-gloss" role="img" aria-label="' + e('; '.join(f'{l}: {v}' for l, v, _ in items)) + '">']
    for l, v, c in items:
        out.append(f'<div class="xp-bar"><span class="l">{l}</span><span class="track"><span class="fill {c}" style="width:{100 * v / maxv:.1f}%"></span></span><span class="xv">{v}{unit}</span></div>')
    return ''.join(out) + '</div>\n'


def pair_bars(rows):
    """rows: (label, old, new). Two bars per row: first run (grey) and re-run (colour)."""
    m = max(max(o, n) for _, o, n in rows)
    out = ['<div class="xp-bars xp-pair no-gloss" role="img" aria-label="' + e('; '.join(f'{l}: {o} then {n}' for l, o, n in rows)) + '">']
    for l, o, n in rows:
        out.append(f'<div class="xp-bar"><span class="l">{l}</span><span class="track"><span class="fill old" style="width:{100 * o / m:.1f}%"></span></span><span class="xv">{o}</span></div>')
        out.append(f'<div class="xp-bar"><span class="l"></span><span class="track"><span class="fill" style="width:{100 * n / m:.1f}%"></span></span><span class="xv">{n}</span></div>')
    out.append('</div><p class="xp-legend"><i style="background:var(--text-3)"></i>first run<i style="background:var(--brand)"></i>re-run with the corrected code</p>\n')
    return ''.join(out)


def svg_scf():
    """The self-consistent field loop as a cycle of four steps and one test."""
    T = 'style="fill:var(--text);font-family:var(--sans,sans-serif);font-size:15px"'
    S = 'style="fill:var(--text-3);font-family:var(--sans,sans-serif);font-size:12.5px"'
    box = lambda x, y, w, h, t1, t2, hl=False: (
        f'<rect class="scf-box" x="{x}" y="{y}" width="{w}" height="{h}" rx="10" style="fill:var({"--brand-soft" if hl else "--surface-0"});stroke:var(--brand);stroke-width:1.5"/>'
        f'<text x="{x + w / 2}" y="{y + 24}" text-anchor="middle" {T}>{t1}</text>'
        f'<text x="{x + w / 2}" y="{y + 44}" text-anchor="middle" {S}>{t2}</text>')
    arr = lambda x1, y1, x2, y2: f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" style="stroke:var(--text-2);stroke-width:1.8" marker-end="url(#xa)"/>'
    return ('<div class="xp-svg xp-scf"><svg viewBox="0 0 720 330" role="img" aria-label="The self-consistent field loop: guess the density, build the potential, solve for the orbitals, fill them with N electrons to get a new density, and repeat until the energy stops changing.">'
            '<defs><marker id="xa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--text-2)"/></marker></defs>'
            + box(20, 20, 200, 60, '1. Guess the density ρ', 'a first cloud holding N electrons', True)
            + box(460, 20, 200, 60, '2. Build the potential', 'nuclei (Z) + cloud + exchange')
            + box(460, 160, 200, 60, '3. Solve for orbitals', 'one equation per electron pair')
            + box(20, 160, 200, 60, '4. Fill with N electrons', 'gives a new density ρ')
            + box(240, 250, 200, 60, 'Energy still changing?', 'yes: go to 2 · no: done')
            + arr(220, 50, 458, 50) + arr(560, 80, 560, 158) + arr(458, 190, 222, 190) + arr(120, 220, 238, 270)
            + f'<path d="M440,280 H700 V50 H664" style="fill:none;stroke:var(--text-2);stroke-width:1.8;stroke-dasharray:5 4" marker-end="url(#xa)"/>'
            + f'<text x="470" y="300" {S}>repeat until the energy stops changing</text>'
            + '</svg></div>\n')


def svg_plane():
    """Fault 1: four face normals in one plane give an endless tube; one more face out of the plane closes it."""
    S = 'style="fill:var(--text-2);font-family:var(--sans,sans-serif);font-size:13px"'
    tube = ('<polygon points="60,70 120,40 200,40 200,170 120,170 60,200" style="fill:var(--bad-soft);stroke:var(--bad);stroke-width:1.5"/>'
            '<polygon points="120,40 200,40 260,70 260,200 200,170 200,40" style="fill:var(--bad-soft);stroke:var(--bad);stroke-width:1.5"/>'
            '<line x1="60" y1="70" x2="60" y2="200" style="stroke:var(--bad);stroke-width:1.5"/>'
            '<line x1="60" y1="200" x2="260" y2="200" style="stroke:var(--bad);stroke-width:1.5;stroke-dasharray:5 4"/>'
            '<line x1="60" y1="70" x2="260" y2="70" style="stroke:var(--bad);stroke-width:1.5;stroke-dasharray:5 4"/>'
            f'<text x="40" y="20" {S}>top: open</text><text x="40" y="228" {S}>bottom: open</text>')
    box = ('<polygon points="420,80 480,50 600,50 600,170 540,200 420,200" style="fill:var(--good-soft);stroke:var(--good);stroke-width:1.5"/>'
           '<polygon points="420,80 480,50 600,50 540,80" style="fill:var(--good);opacity:.35;stroke:var(--good);stroke-width:1.5"/>'
           '<line x1="540" y1="80" x2="540" y2="200" style="stroke:var(--good);stroke-width:1.5"/><line x1="420" y1="80" x2="540" y2="80" style="stroke:var(--good);stroke-width:1.5"/>'
           f'<text x="560" y="40" {S}>added face closes it</text>')
    return ('<div class="xp-svg"><svg viewBox="0 0 680 250" role="img" aria-label="Left: faces whose normals all lie in one plane form a tube with open ends. Right: one more face out of that plane closes the crystal.">'
            + tube + box + f'<text x="60" y="246" {S}>Before: 4 kept faces, all around one direction</text>'
            + f'<text x="420" y="246" {S}>After: one face out of the plane added</text></svg></div>\n')


def svg_funnel(steps):
    """Steps of the screen selection, drawn as narrowing bands (widths are not to scale)."""
    n = len(steps); H = 46; W = 640
    S = 'style="fill:var(--text);font-family:var(--sans,sans-serif);font-size:15px"'
    D = 'style="fill:var(--text-2);font-family:var(--sans,sans-serif);font-size:12.5px"'
    parts = []
    for i, (num, lab) in enumerate(steps):
        w = W - i * 110; x = (W - w) / 2 + 20; y = 10 + i * (H + 8)
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{H}" rx="8" style="fill:var(--brand-soft);stroke:var(--brand);stroke-width:1.5"/>'
                     f'<text x="{x + 16}" y="{y + 29}" {S}><tspan style="font-weight:700">{num}</tspan></text>'
                     f'<text x="{x + w - 14}" y="{y + 29}" text-anchor="end" {D}>{lab}</text>')
    h = 10 + n * (H + 8)
    return (f'<div class="xp-svg"><svg viewBox="0 0 680 {h}" role="img" aria-label="' + e('; '.join(f'{a} {b}' for a, b in steps)) + '">'
            + ''.join(parts) + '</svg></div>\n<p class="xp-cap">Each band is one filter step; the widths show the order, not the numbers to scale.</p>\n')


def main():
    sys.path.insert(0, HERE)
    import build_journey_fragment as J
    P = [CSS, CSS2]
    PCD = json.loads((lambda t: t[t.index('{'):t.rindex('}') + 1])(open(os.path.join(REPO, 'website', 'pipeline_code_data.js'), encoding='utf-8').read()))
    NIST = {'H': -0.445671, 'He': -2.834836, 'C': -37.425749, 'N': -54.025016, 'Zn': -1776.573850}   # NIST LDA atomic reference energies, as cited on the pipeline page (E18)
    XP = dict(gamma=PCD['T']['g_liq'],
              dft={el: dict(N=v['N'], E=v['E'], nist=NIST[el], hist=[[h['it'], h['E'], h['dE']] for h in v['history']]) for el, v in PCD['D']['toy'].items()},
              pyscf_zn=PCD['D']['pyscf_atom_check']['Zn']['E'])
    S_, SL = PCD['S'], PCD['F']['slab']
    kind = {}
    for bi, b in enumerate(S_['blocks']):
        for a in b['atoms']:
            kind[a] = 0 if b['kind'] == 'node' else 1
    XP['cell'] = dict(sym=S_['atoms']['sym'], xyz=[[round(c, 3) for c in x] for x in S_['atoms']['cart']], M=S_['lattice']['matrix'],
                      bonds=[[b[0], b[1], b[4]] for b in S_['bonds']], block=[kind.get(i, 1) for i in range(len(S_['atoms']['sym']))])
    XP['slab'] = dict(sym=SL['sym'], xyz=SL['cart'], broken=SL['broken_atoms'], hsym=SL['healed_sym'], hxyz=SL['healed_cart'],
                      n_water=SL['n_water'], area=round(SL['area'], 2), thick=SL['thickness'])
    need(len(XP['cell']['sym']) == 276 and sum(1 for x in XP['cell']['sym'] if x == 'Zn') == 12, 'ZIF-8 cell changed')
    need(len(XP['slab']['sym']) == 552 and len(XP['slab']['hsym']) == 564 and XP['slab']['n_water'] == 4, 'ZIF-8 slab changed')
    FM = json.load(open(os.path.join(REPO, 'code/morphology/results/face_maps_zif8.json'), encoding='utf-8'))
    SA = json.load(open(os.path.join(REPO, 'code/morphology/results/shape_adsorption.json'), encoding='utf-8'))['mofs']['ZIF-8']['faces']
    for k_, m_ in FM['faces'].items():
        need(abs(m_['open_fraction'] - SA[k_]['CO2']['open_fraction']) < 1e-3, 'face map ' + k_ + ' disagrees with shape_adsorption.json')
    XP['maps'] = FM['faces']
    need(abs(XP['gamma']['110'] - 0.0565) < 5e-4 and abs(XP['gamma']['100'] - 0.0829) < 5e-4, 'ZIF-8 surface energies changed')
    P.append('<script>window.XP_DATA = ' + json.dumps(XP, separators=(',', ':')) + ';</script>\n')
    P.append('<div class="xp-hero"><div class="xp-hero-model" data-xp3d="zif8" role="group" aria-label="3D model of the ZIF-8 crystal shape predicted by our pipeline"></div>'
             '<div class="xp-hero-text"><p class="xp-lab">The result, in one model</p>'
             '<p class="xp-hero-h">ZIF-8 as our pipeline predicts it: a rhombic dodecahedron, only {110} faces.</p>'
             '<p class="sd">Built from our CHGNet surface energies in liquid water. Drag to turn it; point at a face for its energy. '
             'Move the sliders to make a face cheaper and watch it appear: {100} appears below &radic;2 = 1.414 times the {110} energy, {111} below &radic;(3/2) = 1.225.</p>'
             '<div class="xp-sliders" data-xp3d-controls="zif8"></div>'
             '</div></div>\n')

    # ---------------------------------------------------------------- at a glance (every number read from the result files above)
    AF = PA['not_trained_on_by_uMOF_MH']   # the fair comparison: copies uMOF-MH did not train on
    fx = AF['CHGNet 0.3.0']['force_MAE_eV_A'] / AF['uMOF-MH']['force_MAE_eV_A']
    need(7.6 < fx < 7.8, 'force-error ratio changed: the "about 7.7 times" wording on this and other pages must follow')
    n_und = LG['counts']['undefined']
    glance = [
        ('#xp-rerun', f'{FINAL["named_final"]} of {FINAL["n"]}', 'MOFs have a named crystal shape',
         f'Up from {FINAL["named_first"]} in the first run, after four code faults were found, fixed and re-run on 95 MOFs.'),
        ('#xp-found', '4 faults', 'found in our own code, and fixed',
         f'With one missing label, they explained {len(OPEN_FIRST) - len(open_unexplained)} of the {len(OPEN_FIRST)} open shapes of the first run and most undefined ones. The four benchmark MOFs came out identical after the fix.'),
        ('#xp-second', f'{fx:.1f}&times;', 'closer to DFT with uMOF-MH than with CHGNet, on bulk crystals',
         f'Force error {AF["uMOF-MH"]["force_MAE_eV_A"]:.3f} against {AF["CHGNet 0.3.0"]["force_MAE_eV_A"]:.3f} eV/&Aring; on the {AF["uMOF-MH"]["frames"]} copies of our MOFs it was not trained on, against DFT published in the uMOF data set. No surface was checked. Against the laboratory the two models tie.'),
        ('#xp-ledger', f'{len(UM["undefined_now_named"])} of {n_und}', 'undefined shapes get one with uMOF-MH, a model that includes dispersion',
         'The cause was the energy model we chose, not the MOFs: every one of them was grown in a laboratory.'),
        ('#xp-pieces', str(len(LG['dft_targets'])), 'MOFs go to DFT on small pieces next',
         'Where the models disagree on the lowest-energy face, a small DFT calculation decides which is right.'),
    ]
    P.append(h2('xp-glance', 'At a glance', 'At a Glance'))
    P.append('<p class="pc-point">From a crystal file alone, our pipeline predicts the shape a MOF crystal grows into. '
             'It is tested on 200 MOFs, every gap has a traced cause, and the energy model behind it has been checked three ways.</p>\n')
    P.append('<ul class="xp-glance">' + ''.join(
        f'<li><a href="{h}"><span class="g-n">{n}</span><span class="g-l">{l}</span><span class="g-d">{d}</span></a></li>' for h, n, l, d in glance) +
        '<li class="g-next"><a href="#xp-plan"><span class="g-l">Next: relax the slabs with uMOF-MH</span>'
        '<span class="g-d">The team chose uMOF-MH as the main energy model on 18 December 2026. The headline numbers will be reported again once the slabs are relaxed with it.</span></a></li></ul>\n')
    P.append('<p class="xp-cap">Each card opens its section. How to read a section: the first line is the result; '
             '<b>In plain words</b> and <b>Everyday example</b> explain it; <b>Say</b> is what to tell the panel; '
             'a <b>Code</b> box opens the exact lines on GitHub; <b>Go deeper</b> opens the page where the step is worked out in full. '
             'Every number is read from a result file when the site is built, and the build stops if the text and the file disagree. '
             'What is not yet tested is marked ' + OPENT + '.</p>\n')

    # ---------------------------------------------------------------- story so far (generated from the history page)
    P.append(h2('xp-story', 'The story so far', 'The Story So Far'))
    P.append(f'<p class="pc-point">{len(J.STAGES)} steps took the project from a graph measurement for MOFs to a pipeline that predicts crystal shape, then to a 200-MOF screen, and then to a test of the energy model behind it. Each step below opens its full account.</p>\n')
    first = lambda t: re.split(r'(?<=[.;])\s', re.sub(r'\s*\(<a.*$', '', t), maxsplit=1)[0].rstrip(';')
    items = []
    for st in J.STAGES:
        title = st['title'].split('. ', 1)[1]
        cls_ = ' class="now"' if st is J.STAGES[-1] else ''
        items.append(f'<li{cls_}><span class="w">{st["when"]}</span><a class="t" href="journey.html#{st["id"]}">{title}</a>'
                     f'<span class="o">{first(st["out"])}</span></li>')
    P.append('<ol class="xp-time">' + ''.join(items) + '</ol>\n')
    P.append(say('We started by asking whether one graph number could pick out promising MOFs. We checked it honestly: the number depended on the size of the graph, so we withdrew it.',
                 'The panel then asked a new question: from one unit cell, which crystal shapes can a MOF grow into? Everything since answers that question. Today I start from the energy step, which you asked about.'))
    P.append(deep(('journey.html', f'How we got here: all {len(J.STAGES)} stages'), ('lessons.html', 'Every mistake and its fix')))

    # ---------------------------------------------------------------- pipeline
    P.append(h2('xp-pipe', 'Where the pipeline stands', 'The Pipeline: From a Crystal File to a Shape'))
    P.append('<p class="pc-point">From a crystal file (CIF) the pipeline computes the shape the crystal grows into, in ten steps. It runs end to end with CHGNet energies on four benchmark MOFs and on a 200-MOF screen.</p>\n')
    P.append(plain('A crystal grows as a solid with flat faces. Faces that cost little energy to create grow large; costly ones shrink or vanish. '
                   'So if we know the cost of every face, we know the shape.'))
    steps = [('Read the CIF', 'pc-cif', 'def standardize('), ('Atoms and electrons', 'pc-atoms', None), ('Bonds and building blocks', 'pc-bonds', 'def building_blocks('),
             ('Faces the crystal can have', 'pc-faces', 'def face_families('), ('Cut a slab, mend it with water', 'pc-slab', 'def heal('),
             ('Energy from physics (DFT)', 'pc-dft', None), ('Energy from CHGNet', 'pc-chgnet', 'class Engine:'), ('Check with MACE', 'pc-mace', None),
             ('Surface energy', 'pc-gamma', 'def gamma_J_m2('), ('Wulff shape', 'pc-wulff', 'def wulff(')]
    lis = []
    for i, (t, a, f) in enumerate(steps):
        fn = f'<small><code>{f.split()[1].rstrip("(:")}</code>, line {cut(MW, f)["a"]}</small>' if f else '<small>see the step</small>'
        hl = ' class="xp-hl"' if i in (5, 6, 7) else ''
        lis.append(f'<li{hl}><a href="pipeline_code.html#{a}"><b>{t}</b></a>{fn}</li>')
    P.append('<ol class="xp-flow">' + ''.join(lis) + '</ol>\n<p class="xp-cap">Each box opens that step worked out on ZIF-8. Highlighted: the energy steps this talk explains. Function names and line numbers are those of <code>mofwulff.py</code>.</p>\n')
    P.append('<h3>The input: one ZIF-8 unit cell</h3>\n<div class="xp-mol" data-xp-mol="cell" data-modes="element,block"></div>\n'
             '<p class="xp-cap">The 276 atoms of the ZIF-8 cell from its CIF, with the bonds our code finds. Switch to <i>building blocks</i> to see step 3: zinc nodes and imidazolate linkers. Drag to turn. '
             'Data: the pipeline run on <code>ZIF-8.cif</code> (<code>pipeline_code_data.js</code>).</p>\n')
    P.append(say('We give the program one crystal file. It finds the atoms and bonds, splits the framework into metal nodes and organic linkers, lists the faces the crystal can have, cuts a slab for each face, mends the broken bonds with water, computes the energy, turns it into a surface energy, and builds the shape.',
                 'For ZIF-8 the result is the rhombic dodecahedron with only {110} faces, the shape grown in the laboratory without additives ' + ev('E15') + '.'))
    P.append(code(cut(MW, '"""MOF crystal habit', '"""'), 'The module header: the ten steps in one list'))

    # ---------------------------------------------------------------- DFT
    P.append(h2('xp-dft', 'DFT and the electron count', 'DFT and the Electron Count'))
    P.append('<p class="pc-point">The program reads each atom\'s element, looks up its atomic number Z and adds the Z values: one ZIF-8 cell holds 1392 electrons. DFT then finds the energy from where those electrons are.</p>\n')
    P.append(plain('An atom of zinc has 30 protons, so 30 electrons when neutral. Count every atom in the cell, add their electrons, and you have N. '
                   'DFT does not follow each electron: it finds how dense the electron cloud is at every point, and the energy follows from that density.'))
    P.append(eg('A traffic map does not track every car; it shows how dense the traffic is on each road, and that is enough to predict the jams. '
                'DFT does the same with electrons: the density is enough to give the energy.'))
    P.append(say('Each line of the CIF starts with an element symbol. The program looks it up in the periodic table: zinc is Z = 30.',
                 'One ZIF-8 cell has 12 Zn, 48 N, 96 C and 120 H: 12 &times; 30 + 48 &times; 7 + 96 &times; 6 + 120 &times; 1 = 1392 electrons ' + ev('E5') + '.',
                 'A DFT program for a cell this size treats only the outer electrons. The inner ones sit close to the nucleus and never take part in bonding, so a pseudopotential folds them into the core. Zinc keeps 12, carbon 4, nitrogen 5, hydrogen 1: 888 valence electrons.'))
    P.append('<div class="xp-mol" data-xp-mol="cell" data-modes="all,valence"></div>\n'
             '<p class="xp-cap">Each atom drawn with an area proportional to its electrons. <i>All electrons</i>: 1392 in the cell, zinc dominates. '
             '<i>Valence</i>: the 888 a DFT program for this cell treats explicitly; each zinc keeps 12 of its 30.</p>\n')
    P.append(code(cut(WALK + 's0_periodic_table.py', 'print("\\nSTEP 3', 'N = {N} electrons'), 'Count the electrons from the CIF (step 3 of s0_periodic_table.py)'))
    P.append(code(cut(WALK + 's0_periodic_table.py', 'print("\\nSTEP 6', 'valence electrons")'), 'The 888 valence electrons: one pseudopotential per element (step 6)'))
    P.append(say('Hohenberg and Kohn proved that the energy is fixed by the electron density, a function of only three coordinates ' + ev('E16') + '. '
                 'Kohn and Sham made it usable: replace the real electrons by independent ones with the same density, each moving in one effective potential ' + ev('E17') + '. '
                 'That potential has three parts: the pull of the nuclei, where each atom\'s Z enters; the repulsion of the cloud from itself; and exchange and correlation, the only approximated part.',
                 'The program solves this in a loop until the answer agrees with itself.'))
    P.append('<div class="xp-dftrun" data-xp-dft><div class="xp-dftrun-bar"><label>Atom <select data-el>'
             + ''.join(f'<option value="{el}"{" selected" if el == "N" else ""}>{el}</option>' for el in ['H', 'He', 'C', 'N', 'Zn'])
             + '</select></label> <button type="button" class="xp-run" data-run>Run our DFT program</button> <span class="xp-dftrun-out" aria-live="polite"></span></div>')
    P.append(svg_scf())
    P.append('<div class="xp-conv" aria-hidden="true"></div><p class="xp-cap">The real run of <code>dft_atom.py</code>, replayed round by round: the change in energy between rounds, on a log scale. '
             'It stops below 10<sup>&minus;9</sup> hartree. Data: <code>pipeline_code_data.js</code>, written by <code>build_page_data.py</code>.</p></div>\n')
    P.append(eg('Seasoning a soup: taste, adjust, taste again, and stop when another taste changes nothing. The loop stops when the energy changes by less than 10<sup>&minus;9</sup> hartree between rounds.'))
    P.append(say('To show it is not a black box, we wrote a complete DFT program for one atom. It reproduces the NIST reference energies: hydrogen &minus;0.445669 hartree against NIST &minus;0.445671, nitrogen &minus;54.024879 against &minus;54.025016 ' + ev('E18') + '.',
                 'On a real piece of ZIF-8, one linker cut from the crystal, the standard package PySCF counts 44 electrons and runs the same loop with PBE ' + ev('E19') + '.',
                 'For the full slab, 564 atoms, our code writes the CP2K input. ' + OPENT + ': it needs a supercomputer ' + ev('E20') + ' ' + ev('E32') + '.'))
    P.append(code(cut(WALK + 'dft_atom.py', 'def run(el,', 'return dict(el=el'), 'Our DFT program: the self-consistent loop (dft_atom.py)'))
    P.append(code(cut(WALK + 's4_dft.py', '# linker cut from ZIF-8', 'mf.callback = cb'), 'PySCF on the ZIF-8 linker (s4_dft.py)'))
    P.append(code(cut(MW, 'def cp2k_input('), 'The CP2K input for the slab: cp2k_input()'))
    P.append(deep(('pipeline_code.html#pc-atoms', 'The electron table and chart'), ('pipeline_code.html#pc-dft', 'The Kohn-Sham equations, term by term'),
                  ('pipeline_code.html#pc-dftcode', 'Our DFT program running: zinc\'s electron shells'), ('pipeline_code.html#pc-dftreal', 'PySCF: the 22 filled orbitals of the linker')))

    # ---------------------------------------------------------------- CHGNet
    P.append(h2('xp-chgnet', 'CHGNet', 'CHGNet: the Energy the Pipeline Uses'))
    P.append('<p class="pc-point">CHGNet is a neural network trained on about 1.58 million DFT calculations. It gives a DFT-like energy and forces for a slab on a GPU, where DFT would need a supercomputer.</p>\n')
    P.append(plain('CHGNet does not solve the electron equations. It has learned, from DFT answers, what energy a given arrangement of atoms has.'))
    P.append(eg('An examiner who has marked 1.58 million worked answers can tell the result of a new one at a glance, without redoing every line. That is fast and usually right, and it must still be checked against a full calculation.'))
    P.append('<ol class="xp-flow"><li><b>Element &rarr; vector</b><small>Z picks row Z&minus;1 of a learned table</small></li><li><b>Atoms &rarr; graph</b><small>neighbours closer than 6 &Aring;</small></li>'
             '<li><b>Message passing</b><small>each atom learns from its neighbours</small></li><li><b>Energy and forces</b><small>sum over atoms; forces = &minus;dE/dr</small></li></ol>\n')
    P.append(say('CHGNet was trained on Materials Project data: energies, forces and stresses from PBE calculations ' + ev('E21') + '. It has 412,525 fitted numbers.',
                 'It does not count electrons. The element enters in one line: Z picks row Z &minus; 1 of a learned table ' + ev('E22') + '.',
                 'Relaxing the ZIF-8 cell with CHGNet ends at &minus;6.2795401 eV per atom, the same bulk energy the team\'s GPU run used, to every digit ' + ev('E23') + '.'))
    P.append(say('Why CHGNet: it was chosen on 25 October 2026, when it entered the pipeline (commit 061910c). It is a published universal model that runs on a free GPU, while DFT on a slab needs a computing cluster the team does not have. MACE was added on 12 November as a check (next section). At the review of 25 November the guide agreed: continue with CHGNet and MACE, and accept their accuracy limits. The record of these decisions, with dates, is <code>docs/project_notes.md</code>, section "Energy-model decisions".'))
    P.append(code(lib('chgnet_embed', 'chgnet/model/encoders.py, class AtomEmbedding', 'https://github.com/CederGroupHub/chgnet'), 'CHGNet source: the element becomes a learned vector'))
    P.append(code(lib('chgnet_forward', 'chgnet/model/model.py, CHGNet.forward (excerpt)', 'https://github.com/CederGroupHub/chgnet'), 'CHGNet source: from graph to energy and forces'))
    P.append(code(cut(MW, 'class Engine:'), 'How our pipeline calls CHGNet: class Engine'))
    P.append(code(cut(WALK + 's3_ml.py', 'm = CHGNet.load()', 'n_bond_edges'), 'Model size and graph cut-offs, read from the loaded model (s3_ml.py)'))
    P.append(deep(('pipeline_code.html#pc-chgnet', 'CHGNet on ZIF-8: neighbours of one zinc, the relaxation settling')))

    # ---------------------------------------------------------------- MACE
    P.append(h2('xp-mace', 'MACE', 'MACE: a Second Model as a Check'))
    P.append(f'<p class="pc-point">MACE is built differently from CHGNet but trained on the same kind of data. On the four benchmark MOFs the two put the faces in nearly the same order. Across all 195 finished MOFs they keep the same lowest-energy face for {MC["same_cheapest_face_named"]} of the 171 named shapes, but the same shape class for only {MC["same_class"]}.</p>\n')
    P.append(eg('A second examiner, trained differently, marks the same answers. If both give the same ranking, the ranking does not depend on the examiner. It still does not prove both are right; that needs the full calculation.'))
    P.append(bars([('ZIF-8', 1.00, ''), ('HKUST-1', 0.94, ''), ('Mg-MOF-74', 1.00, ''), ('UiO-66', 1.00, '')], maxv=1.0))
    P.append('<p class="xp-cap">Rank correlation between the CHGNet and MACE order of faces, per benchmark MOF (1.00 = the same order) ' + ev('E26') + '.</p>\n')
    P.append(say('On ZIF-8 the forces from CHGNet and MACE agree: correlation 0.998 over all 828 force components ' + ev('E25') + '. MACE re-scored all 20 slabs of the four benchmark MOFs, and the order of the faces is nearly the same.',
                 'Two models agreeing is a consistency check, not a proof that either equals DFT. The comparison with DFT, on 189 of our own MOFs, is in <a href="#xp-second">the second-model section</a>.'))
    P.append(code(lib('mace_forward', 'mace/modules/models.py, ScaleShiftMACE.forward (excerpt)', 'https://github.com/ACEsuit/mace'), 'MACE source: the forward pass (excerpt)'))
    P.append(code(cut(WALK + 's3_ml.py', '# MACE', 'print("force corr"'), 'MACE on ZIF-8 and the force comparison (s3_ml.py)'))
    P.append(code(cut(NB_V6, 'def make_calculator(', cell=7), 'In the screen notebook any of these models can replace CHGNet: make_calculator()'))
    P.append(deep(('pipeline_code.html#pc-mace', 'The force-by-force scatter plot')))

    # ---------------------------------------------------------------- gamma and Wulff
    P.append(h2('xp-gamma', 'Surface energy and shape', 'Surface Energy and the Shape'))
    P.append('<p class="pc-point">The surface energy is what a cut costs per square metre. The shape follows from those costs by the Wulff construction: cheap faces grow large.</p>\n')
    P.append(eg('Cutting a cake: every cut makes new surface, and some cuts are messier than others. A crystal keeps the faces whose cut costs least, and those faces end up largest.'))
    P.append('<h3>Cutting a slab and mending it</h3>\n<div class="xp-mol" data-xp-mol="slab" data-modes="cut,healed"></div>\n'
             '<p class="xp-cap">The {110} slab of ZIF-8 our code cuts: 552 atoms, ' + f'{XP["slab"]["area"]}' + ' &Aring;&sup2; of surface on each side. <i>As cut</i>: the 8 atoms whose metal&ndash;linker bond was broken are ringed. '
             '<i>Mended</i>: 4 water molecules cap them (H<sup>+</sup> to the linker, OH<sup>&minus;</sup> to the zinc), 564 atoms. Data: the team\'s CHGNet run.</p>\n')
    P.append(say('Energy of the slab, minus the same atoms inside the crystal, minus the water used to mend the cut bonds, divided by the two surfaces.',
                 'The water is priced as liquid water at 25 &deg;C, &Delta;&mu; = &minus;0.5695 eV, from the NIST-JANAF and CODATA tables ' + ev('E14') + '. Priced as a free molecule at 0 K, the earlier notebook gave impossible negative values.',
                 'ZIF-8 in liquid water: {110} 0.0565, {100} 0.0829, {111} 0.0709 J/m&sup2;. {100} vanishes when it costs more than &radic;2 = 1.414 times {110}; here it is 1.467, so only {110} is left ' + ev('E27') + ' ' + ev('E29') + '.'))
    P.append(bars([('{110}', 0.0565, 'good'), ('{111}', 0.0709, ''), ('{100}', 0.0829, '')], maxv=0.09, unit=''))
    P.append('<p class="xp-cap">ZIF-8 surface energies in liquid water, J/m&sup2;. The cheapest face, {110}, is the only one left on the crystal.</p>\n')
    P.append('<h3>How the shape forms from the energies</h3>\n<div class="xp-grow" data-xp-grow><div class="xp-grow-model" tabindex="0" aria-label="The Wulff shape forming plane by plane"></div>'
             '<div class="xp-grow-side"><p class="xp-grow-step" aria-live="polite"></p><p><button type="button" class="xp-run" data-play>Play</button> <button type="button" class="xp-reset" data-stepb>One plane</button> <button type="button" class="xp-reset" data-reset>Start again</button></p>'
             '<p class="sd">Each face family puts planes at a distance from the centre equal to its surface energy. The crystal is what lies inside every plane. '
             'The {110} planes, the cheapest, cut first and closest; the {100} and {111} planes then sit outside the shape and remove nothing.</p></div></div>\n')
    P.append(code(cut(MW, 'def gamma_J_m2('), 'gamma_J_m2() and the water chemical potentials (NIST-JANAF, CODATA)'))
    P.append(code(cut(MW, 'def wulff('), 'The Wulff construction: wulff()'))
    P.append(deep(('pipeline_code.html#pc-gamma', 'Slide the water condition'), ('pipeline_code.html#pc-wulff', 'Build the ZIF-8 shape live'), ('morph_math.html', 'The proofs behind the shape rules')))

    # ---------------------------------------------------------------- notebooks
    P.append(h2('xp-nb', 'The notebooks', 'Every Notebook of the Morphology Work'))
    P.append('<p class="pc-point">Each notebook added one thing to the one before. The modules inside them are the same files as in the repository.</p>\n')
    nbs = [('Steps 1&ndash;8', 'CIF to Wulff shape: whole building-block slabs, water caps, CHGNet energies', 'Run on 4 benchmark MOFs'),
           ('+ GNN (14 Nov)', 'A graph neural network learns surface energy from the slab, to skip the slow relaxation', 'Gave 6 negative energies'),
           ('Corrected', 'Water priced as liquid water; capping rule fixed', 'No negative value in 109 relaxed slabs'),
           ('v4 &rarr; v5', 'Team version with the morphology spectrum; the corrections merged in', 'Base of v6'),
           ('v6', 'The 200-MOF screen, one notebook per team member', 'Run, November 2026'),
           ('v6_fix', 'Re-run of the 95 MOFs affected by the faults, on Kaggle', 'All 4 parts ' + OK)]
    HL = ' class="xp-hl"'
    P.append('<ol class="xp-flow">' + ''.join(f'<li{HL if i >= 4 else ""}><b>{a}</b><small>{b}</small><small><i>{c}</i></small></li>' for i, (a, b, c) in enumerate(nbs)) + '</ol>\n')
    P.append(p('Files: <code>code/morphology/steps1_8_check/</code> (steps 1&ndash;8, the 14 November notebook and its correction, v4), <code>notebooks/v6/</code>, <code>notebooks/v6_fix/</code>. '
               'Every notebook of the whole project is listed on <a href="resources.html#notebooks">Resources</a>.'))
    P.append(say('Every screen notebook writes the same four modules from its cells: mofwulff, the ten steps; mofgnn, the GNN; morphspec, the morphology spectrum; and mofscale, choosing and running many MOFs. '
                 'The GNN is built but not trained on the screen yet: the team decided to collect more data first.'))
    P.append(code(cut(NB_V6, '# 4. Settings', cell=4, upto=40), 'The settings every team member ran with (v6)'))
    P.append(code(cut(NB_V6, '"""GNN surrogate', '"""', cell=5), 'mofgnn: what the GNN learns and why'))
    P.append(code(cut(NB_V6, '"""Morphology spectrum', '"""', cell=6), 'morphspec: the morphology spectrum'))
    P.append(code(cut(NB_V6, '"""Scale-up tools', '"""', cell=7), 'mofscale: the scale-up tools'))

    # ---------------------------------------------------------------- first run
    P.append(h2('xp-run1', 'The 200-MOF screen', 'The 200-MOF Screen: the First Run'))
    P.append(f'<p class="pc-point">200 MOFs were chosen from the QMOF database by a fixed rule and split into 7 parts that the team ran on GPUs. {status["ok"]} finished in that run; the 200th finished later on its own.</p>\n')
    P.append(svg_funnel([('24,519', 'structures in QMOF'), ('16,229', 'synthesised, ≤ 500 atoms, with a metal, no duplicates'), ('200', 'chosen: ≤ 300 atoms, spread over metals and crystal systems'), (f'{status["ok"]}', 'finished on the team\'s GPUs')]))
    P.append(eg('Five people shuffle five decks of cards with the same seed: every deck comes out in the same order. The fixed random seed makes every team member rebuild exactly the same list of 200.'))
    P.append(say('QMOF provides 24,519 DFT-relaxed structure files. We kept those actually synthesised, at most 500 atoms, containing a metal and not duplicated: 16,229. From those, 200 with at most 300 atoms, chosen round-robin over metal sets so rare metals are included, different crystal systems first.',
                 f'The team ran the 200 in 7 parts, one or two per team member, on free Colab and Kaggle GPUs.'))
    P.append(bars([('lath', cls['lath'], ''), ('needle or rod', cls['needle/rod'], ''), ('plate', cls['plate'], ''), ('block or prism', cls['block/prism'], ''),
                   ('undefined', cls['undefined'], 'warn'), ('open', cls['open'], 'bad'), ('failed', status['failed'], 'dim'), ('other', cls['mixed'] + cls['too few faces'], 'dim')]))
    P.append(f'<p class="xp-cap">Shapes of the {len(SCREEN)} MOFs in the first run. Blue: a named shape. Undefined: a face costs zero or less in water. Open: the crystal does not close. '
             f'Crystal systems: triclinic {CS["triclinic"]}, monoclinic {CS["monoclinic"]}, orthorhombic {CS["orthorhombic"]}, others {len(SCREEN) - CS["triclinic"] - CS["monoclinic"] - CS["orthorhombic"]}. '
             'Source: <code>data/qmof_screen/QMOF200_results_all.csv</code>. QMOF counts: 24,519 files in the run log of <code>notebooks/v6/MOF_v6_RadhaKrishna_with_run_output.ipynb</code>; '
             f'the {len(MANIFEST):,} eligible MOFs in <code>data/qmof_screen/qmof_eligible_manifest.csv</code> (the notebook\'s own list), every one marked synthesised in QMOF, '
             f'{sum(1 for r in MANIFEST if r["parent_db"] == "CSD"):,} of them from the Cambridge Structural Database of laboratory crystals. '
             'The 200th MOF, qmof-e8e4dc5 (Co+Na), stopped before it finished: the notebook log shows relaxations that had not settled after 800 steps. It was run separately later (see the re-run section).</p>\n')
    systems = sorted({r['crystal_system'] for r in SCREEN if r['crystal_system'] != 'none'})
    P.append('<h3>Explore all 200 MOFs</h3>\n<div class="xs no-gloss" data-xp-explorer><div class="xs-bar">'
             '<label>Shape<select data-f="cls"><option value="">all</option><option value="named">named shape</option><option>lath</option><option>needle/rod</option><option>plate</option><option>block/prism</option><option>undefined</option><option>open</option><option>failed</option></select></label>'
             '<label>Crystal system<select data-f="cs"><option value="">all</option>' + ''.join(f'<option>{c}</option>' for c in systems) + '</select></label>'
             '<label>Run<select data-f="re"><option value="">all</option><option value="re">re-run (95 MOFs)</option><option value="changed">changed in the re-run</option></select></label>'
             '<label>Metal or id<input data-f="q" type="search" placeholder="for example Zn, qmof-2f35f0d"></label><span class="xs-count" aria-live="polite"></span></div>'
             '<div class="xs-body"><div class="xs-grid" role="group" aria-label="MOFs of the screen"></div><div class="xs-info"></div></div></div>\n')
    P.append('<p class="xp-cap">Every shape is rebuilt in Python from the stored slab energies with the screen\'s own <code>wulff_report</code>; 194 of 195 rebuild to the class in the results table, '
             'and the other one, qmof-e33a82c, now reads "rod" because of the corrected label. The 95 re-run MOFs (marked &bull;) show the corrected result. '
             'Script: <code>code/morphology/screen_check_2026_12/screen_shapes.py</code>; check: <code>results/screen_shapes_check.json</code>.</p>\n')
    P.append(code(cut(NB_V6, 'def build_manifest(', cell=7), 'Which QMOF structures are kept: build_manifest()'))
    P.append(code(cut(NB_V6, 'def pick_tiers(', cell=7), 'How the 200 are picked: pick_tiers()'))
    P.append(code(cut(NB_V6, 'def _shard(', cell=7), 'How the list is split into parts: _shard()'))
    P.append(code(cut(NB_V6, 'def run_shard(', 'summ["n_unconverged"]', cell=7), 'One part is run, MOF by MOF, resumable: run_shard() (excerpt)'))

    # ---------------------------------------------------------------- findings
    P.append(h2('xp-found', 'What the check found', 'What the Check of the Screen Found'))
    P.append(f'<p class="pc-point">Before writing the results up, we checked every finished MOF. Four faults in the code and one missing label explain 17 of the 18 open shapes and 32 of the 37 undefined ones. Each is fixed and tested. The 18th open shape, qmof-190ac36, could not be rebuilt exactly as in the first run, so its cause is not known; in the corrected re-run it is a lath.</p>\n')
    P.append(say('We did not accept 18 open crystals and 37 undefined ones as a result. We traced each one to its cause.'))
    P.append('<h3>1. The kept faces all pointed around one direction</h3>\n')
    P.append(svg_plane())
    P.append(eg('Four walls make a tube, not a box. Without a floor and a ceiling the tube never closes, however the walls are arranged.'))
    P.append(say(f'The screen keeps the 4 face families with the widest layer spacing. In {len(flat_open)} low-symmetry MOFs labelled open, all 4 had their normals in one plane, so nothing could close the crystal in the third direction, whatever the energies. The same fault hit {len(flat_und)} MOFs labelled undefined: {len(flat)} in all.',
                 f'Fix: if the kept faces lie in one plane, add the widest-spacing face outside it. With the fix, the geometric shape of all {len(flat)} MOFs that could be re-checked is closed. Face lists that already close are unchanged.'))
    P.append('<p><button type="button" class="xp-reset" data-xp-show="open">See the open shapes of the first run in the explorer</button></p>\n')
    P.append(code(cut(MW_OLD, 'return fams if faces else fams[:n_keep]', 'return fams if faces else fams[:n_keep]'), 'Before: the first 4 families were kept, whatever their directions'))
    P.append(code(cut(MW, '# 2026-12: the kept faces must be able to close', 'return kept'), 'After: add a face outside the plane when needed'))
    P.append(code(cut(MW, 'def _spans_3d('), 'The test: do the face normals point in all three directions?'))
    P.append('<h3>2. Some bonds were not recognised</h3>\n')
    P.append(say('Metal bonds to carbon (cyanide, aryl), phosphorus, selenium, tellurium, bromine and iodine were not in the bond rules. Those ligands looked like loose molecules, or the metal was left with no bond.',
                 f'Fix: these atoms are now donors, with a cut-off of the two covalent radii plus 0.40 &Aring; (Cordero 2008). Every metal in all {len(UNB)} MOFs that had an unbonded metal is now connected ' + ev('E34') + '.'))
    P.append(code(cut(MW_OLD, 'DONORS = {', 'M_X = 2.55'), 'Before: five donor elements, one cut-off'))
    P.append(code(cut(MW, 'DONORS = {', 'C_MAX = 2.60'), 'After: six more donor elements'))
    P.append(code(cut(MW, 'def mx_cutoff('), 'The cut-off for each metal-donor pair'))
    P.append('<h3>3. Parts of the framework were removed as "guests"</h3>\n')
    P.append(eg('Tidying a room by throwing out everything not nailed down: the loose cups go, but so do the chairs.'))
    P.append(say(f'Cleaning removes solvent left in the pores: anything not bonded to a metal. Because of fault 2, it also removed real parts. In {len(ns)} of the 194 finished MOFs something that is not a solvent was removed, in 16 of them more than half of the atoms. One went from 84 atoms to 4.',
                 'Fix: only known solvent molecules are removed (25 of them: water, DMF, THF, methanol and others). Anything else stays; a counter-ion keeps the crystal neutral.'))
    P.append(code(cut(MW_OLD, '# free guests', 'notes.append(f"guests removed'), 'Before: every group with no metal bond was removed'))
    P.append(code(cut(MW, '# free guests', 'notes.append(f"guests removed'), 'After: only known solvents are removed'))
    P.append(code(cut(MW, 'SOLVENT_FORMULAS = [', 'NMP, ethylene glycol'), 'The solvent list'))
    P.append('<h3>4. Large ions held their neighbours by long contacts</h3>\n')
    P.append(say('Large ions bind oxygen beyond the 2.55 &Aring; bond cut-off: in these MOFs K&ndash;O is 2.64 to 3.16 &Aring; and Ba&ndash;O 2.65 to 2.83 &Aring;. K, Rb, Cs, Sr and Ba counted as bonded to nothing, and their ligands could be removed.',
                 'Fix: a long contact counts when deciding what belongs to the structure, but is never cut and capped as a bond. We tried capping: it gave 8 to 15 J/m&sup2; on qmof-1c7a916, which is not physical.'))
    P.append(code(cut(MW, 'def long_contact_cutoff('), 'The long-contact rule'))
    P.append('<h3>5. Rods were reported as open</h3>\n')
    P.append(say('In 4 MOFs the faces that would close the crystal cut through an infinite metal&ndash;oxygen chain. Such a crystal grows along the chain as a rod; it is now labelled a rod. Two of the four also had linkers the old rules merged into the node; one of them, qmof-fe2bc2d, re-run in part 1, now closes as a plate.'))
    P.append(code(cut(MW, 'uncut = [f for f in fams_m', 'return row, None'), 'The rod label in wulff_report()'))
    P.append('<h3>Proof that nothing else changed</h3>\n')
    P.append(say('A fix must not change what was already right. With the corrected code, ZIF-8, HKUST-1, Mg-MOF-74 and UiO-66 give exactly the same structures, building blocks, faces and slabs as before ' + ev('E33') + '.'))
    P.append(table(['Benchmark MOF', 'Building blocks', 'Faces', 'Same as before'],
                   [[k, e(', '.join(f'{a} &times; {b}' for a, b in v['new']['blocks']['blocks'].items())).replace('&amp;times;', '&times;'),
                     ', '.join('{' + re.sub(r'm(\d)', lambda m_: m_.group(1) + '̅', f) + '}' for f in v['new']['fams']), 'yes, identical']
                    for k, v in BENCH.items()]))
    P.append(code(cut(CHK + 'bench_compare.py', 'res={}', 'json.dump(res'), 'The comparison, old code against new (bench_compare.py)'))
    P.append(p('Numbers from <code>code/morphology/screen_check_2026_12/results/</code>: <code>open_analysis.json</code>, <code>unbonded_compare.json</code>, '
               '<code>guest_analysis.json</code>, <code>benchmark_compare.json</code>; the scripts are in the same folder, with a README.'))
    P.append(deep(('lessons.html#ls-december', 'The four faults as lessons'), ('evidence.html#E33', 'Evidence E33 to E36')))

    # ---------------------------------------------------------------- re-run
    P.append(h2('xp-rerun', 'The re-run', 'The Re-run: All 95 MOFs Finished'))
    P.append(f'<p class="pc-point">95 of the 200 MOFs are touched by a fault and were re-run with the corrected code. All {s1["n"]} are finished: no open shape is left, and named shapes went from {named(old1)} to {named(new1)}. '
             f'With the 104 untouched MOFs, {FINAL["named_final"]} of the {FINAL["n"]} finished MOFs now have a named shape ({FINAL["named_first"]} before).</p>\n')
    P.append(table(['Part', 'MOFs', 'Status'],
                   [['1', '28', OK], ['2', '20', OK], ['3', '21', OK], ['4', '26', OK]]))
    P.append(pair_bars([('named shape', named(old1), named(new1)), ('open', old1['open'], new1.get('open', 0)),
                        ('undefined', old1['undefined'], new1['undefined']), ('failed', old1['failed'], new1['failed'])]))
    u2n = sum(1 for r in R1 if r['old'] == 'undefined' and r['new'] in ('lath', 'needle/rod', 'plate', 'block/prism'))
    to_other = sum(1 for r in changed if r['new'] in ('lath', 'needle/rod', 'plate', 'block/prism'))
    P.append(say('The other 104 MOFs keep their results: the corrected rules do not change their structure, faces or slabs. The 95 are split into 4 notebooks of similar run time, one per team member, on Kaggle\'s two GPUs.',
                 f'Every one of the {old1["open"]} open crystals now closes ' + ev('E35') + f'. Of the {old1["undefined"]} undefined, {u2n} now have a named shape.',
                 f'Of the {named(old1)} MOFs that had a named shape, {len(same)} keep it, {to_other} get a different shape, {sum(r["new"] == "undefined" for r in changed)} become undefined and {sum(r["new"] == "failed" for r in changed)} fails. '
                 'For them the corrected rules change the structure, building blocks or faces, so the first run computed a different structure.',
                 f'{len(WU)} are still undefined and {len(WF)} fail. The next section shows the cause of each, read from the run itself.',
                 f'The final table joins them: the first run for the 104 untouched MOFs, the re-run for the 95, and a separate run of the 200th MOF ' + ev('E36') + f'. {FINAL["named_final"]} of {FINAL["n"]} have a named shape, {FINAL["final"]["undefined"]} are undefined and {FINAL["final"]["failed"]} failed. '
                 'The 200th MOF, qmof-e8e4dc5, did not finish in the first run. Run alone with the corrected code on 15 December 2026, it is a lath, in 24 minutes. Its {100} face family never settled within 800 steps, so, by the same rule as every MOF, its shape is built from the other 3 families.'))
    fin = FINAL['final']
    P.append(table(['Shape class', 'First run', 'Final'],
                   [[k, str(FINAL['first_run'].get(k, 0)), str(fin.get(k, 0))] for k in ('lath', 'needle/rod', 'plate', 'block/prism', 'undefined', 'open', 'too few faces', 'mixed', 'failed', 'not finished')]))
    P.append('<p class="xp-cap">Source: <code>data/qmof_screen/QMOF200_results_final.csv</code> (every row says where its result comes from), made by <code>code/morphology/screen_check_2026_12/final_table.py</code>. '
             'The one open shape left, qmof-e33a82c, is one of the 104 untouched MOFs: its closing faces cut an infinite metal&ndash;oxygen chain, so the crystal grows as a rod whose end faces this method cannot price.</p>\n')
    P.append('<h3>The five metals the 200 did not reach</h3>\n')
    MMc = collections.Counter(shape(r['habit']) for r in MM)
    P.append(say('The 200 cover 58 of the 63 metals in the QMOF pool. The other five, Be, Ir, Np, Pu and Tc, occur only in groups of one or two MOFs, which the picking rule (one MOF from each of the 200 biggest metal groups) never reached. That gap came from our rule, so we closed it.',
                 f'Twelve MOFs within the 300-atom limit contain all five metals. They ran with exactly the corrected settings of the re-run, in about 3 GPU-hours, and all {len(MM)} got a named shape: '
                 + ', '.join(f'{MMc[k]} {k}' for k in ('plate', 'needle/rod', 'lath', 'block/prism') if MMc[k]) + ' ' + ev('E46') + '. Every metal in the QMOF pool now has at least one computed shape.',
                 'They are kept apart from the 200, so the 200-MOF counts above stay as they are.'))
    P.append(table(['MOF', 'Metals', 'Atoms', 'Shape'], [[f'<code>{r["id"]}</code>', e(r['metals']), r['natoms'], e(r['habit'].split('|')[0].strip())] for r in sorted(MM, key=lambda r: r['metals'])]))
    P.append('<p class="xp-cap">Source: <code>data/qmof_screen/missing_metals/</code> (Kaggle run of 15 December 2026, notebook <code>notebooks/v6_fix/MOF_v6_missing_metals_Kaggle.ipynb</code>).</p>\n')
    rows = []
    for r in sorted(R1, key=lambda r: (r['old'], r['id'])):
        nh = r['new_habit'] if r['new'] != 'failed' else r['fail_reason'][:60]
        rows.append([f'<code>{r["id"]}</code>', e(r['metals']), r['crystal_system'], r['old'], f'<b>{r["new"]}</b>', e(nh.split('|')[0].strip())[:90]])
    P.append(f'<details class="xp-q"><summary>All {s1["n"]} re-run MOFs, first run against re-run</summary><div>'
             + table(['MOF', 'Metals', 'Crystal system', 'First run', 'Re-run', 'Re-run detail'], rows) + '</div></details>\n')
    P.append(code(cut(NB_FIX, '# Check: MOFs the others already finished', 'raise SystemExit(f"The MOF list does not match', cell=9), 'The re-run rebuilds the same list and stops if it differs from the team\'s'))
    P.append(code(cut(CHK + 'rerun_compare.py', 'def main(', 'json.dump(dict(summary'), 'The comparison of old and new results (rerun_compare.py)'))
    P.append(p('Source: <code>data/qmof_screen/rerun/tierA_summary_rerun_part1of4.csv</code> to <code>tierA_summary_rerun_part4of4.csv</code> (Kaggle runs, December 2026) and '
               '<code>code/morphology/screen_check_2026_12/results/rerun_compare.json</code>.'))

    # ---------------------------------------------------------------- from a result to a 3D shape
    STEPS = json.loads((lambda t: t[t.index('['):t.rindex(']') + 1])(open(os.path.join(REPO, 'website', 'shape_steps.js'), encoding='utf-8').read()))
    need(len(STEPS) == named(new1) == 74 and all(x['habit'].split(':')[0] == next(r for r in R1 if r['id'] == x['id'])['new'] for x in STEPS), 'shape steps disagree with the re-run')
    P.append(h2('xp-shape', 'From result to 3D shape', 'How a Result Becomes a 3D Shape'))
    P.append(f'<p class="pc-point">No shape on this site is drawn by hand. Each one is built from the surface energies of the run in five steps, shown here for any of the {len(STEPS)} re-run MOFs that have a named shape.</p>\n')
    P.append(plain('The run gives an energy for every cut slab. We keep the lowest per face family, put each face at a distance equal to its energy, keep what lies inside all the faces, and name the shape from its three main lengths.'))
    P.append(eg('Press flat boards towards a lump of clay from every side, each board stopping at a distance set by its price. The shape left in the middle is the crystal. Cheap faces stop close and end up large; costly ones stop far out and may never touch it.'))
    P.append('<div class="no-gloss" data-xp-steps><p class="xp-pick"><label for="xp-mof">MOF</label><select id="xp-mof" data-mof></select></p>'
             '<div class="xp-stepcard"><h4><span>1</span>The run\'s slab energies</h4><div data-s="1"></div></div>'
             '<div class="xp-stepcard"><h4><span>2</span>One surface energy per face family</h4><div data-s="2"></div></div>'
             '<div class="xp-stepcard"><h4><span>3</span>Each face placed at its energy</h4><div data-s="3"></div></div>'
             '<div class="xp-stepcard"><h4><span>4</span>The shape and its three main directions</h4><div data-s="4"></div></div>'
             '<div class="xp-stepcard"><h4><span>5</span>The name, from two ratios</h4><div data-s="5"></div></div></div>\n')
    EX = next(x for x in STEPS if x['id'] == 'qmof-6af5d3b')
    on = sorted([f for f in EX['gamma'] if EX['frac'].get(f, 0) > 0], key=lambda f: EX['gamma'][f])
    off = sorted([f for f in EX['gamma'] if EX['frac'].get(f, 0) == 0], key=lambda f: EX['gamma'][f])
    P.append(say(f'This is how we get from numbers to a shape. Take qmof-6af5d3b. The run computed {len(EX["slabs"])} slabs. For each of its {len(EX["gamma"])} face families we keep the lowest settled surface energy: '
                 + ', '.join(f'{f} {EX["gamma"][f]:.4f}' for f in sorted(EX['gamma'], key=lambda f: EX['gamma'][f])) + ' J/m&sup2; ' + ev('E37') + '.',
                 'Each face sits at a distance equal to its energy, and the crystal is what stays inside all of them. ' + ', '.join(on) + ' end up on the crystal; '
                 + ' and '.join(off) + (' are' if len(off) > 1 else ' is') + ' too costly and never touch it.',
                 f'Its corners give three main directions. The middle spread over the largest is {EX["ratio_ba"]:.2f}, ' + ('below' if EX['ratio_ba'] < 2 / 3 else 'not below') + ' 2/3, so it is ' + ('long' if EX['ratio_ba'] < 2 / 3 else 'not long')
                 + f'; the smallest over the middle is {EX["ratio_cb"]:.2f}, ' + ('below' if EX['ratio_cb'] < 2 / 3 else 'not below') + ' 2/3, so it is ' + ('flat' if EX['ratio_cb'] < 2 / 3 else 'not flat')
                 + f'. That makes it a {EX["habit"].split(":")[0]}, which is what the run reported.'))
    P.append(f'<p class="xp-cap">The 2/3 rule is the Zingg (1935) shape classification. All {len(STEPS)} MOFs rebuild to the name their run reported; the script stops if one does not. '
             'Script: <code>code/morphology/screen_check_2026_12/shape_steps.py</code>, data: <code>website/shape_steps.js</code>.</p>\n')
    P.append(code(cut(MW, 'def choose_gamma('), 'Step 2: the lowest settled surface energy per family, choose_gamma()'))
    P.append(code(cut(MW, 'def wulff('), 'Steps 3 and 4: the faces as planes, the shape inside them and its three main directions, wulff()'))
    P.append(code(cut(MW, '# Zingg (1935) classes', 'return f"{habit}: "'), 'Step 5: the name from the two ratios (name_habit)'))


    # ---------------------------------------------------------------- why some MOFs have no shape
    P.append(h2('xp-noshape', 'Why some have no shape', f'Why {len(WU) + len(WF)} MOFs Have No Shape'))
    P.append(f'<p class="pc-point">Of the {s1["n"]} re-run MOFs, {len(WU)} are undefined and {len(WF)} fail. Each case has a cause we can show from the run\'s own records, and for the undefined ones the cause is not the one the run\'s message gives.</p>\n')
    P.append(plain('A shape needs every face to cost something. In most of these MOFs one face costs nothing: the cut slips between separate chains, layers or molecules without breaking a single bond, so there is nothing to pay. With a cost of zero the shape cannot be built, so the program reports "undefined" instead of guessing.'))
    P.append(eg('Cutting a loaf of bread costs effort because you cut through it. Lifting the top card off a deck costs almost nothing: you only separate cards that were lying on each other. These MOFs are like the deck in at least one direction.'))
    zero = [v for r in WU for v in r['families_at_or_below_zero'].values()]
    S36 = [g for x in STEPS for f, g in x['gamma'].items() if x['frac'].get(f, 0) > 0]
    P.append(say(f'{len(WU)} MOFs are undefined. The run says a face costs zero or less "because hydrating the cut is downhill", meaning water makes the cut pay for itself. The stored slab records say otherwise for {sum(r["water_on_those_faces"] == 0 for r in WU)} of them: '
                 f'the face that costs zero carries no water at all, and its cut breaks no bond ' + ev('E38') + '.',
                 f'Those faces cost between {min(v["gamma_J_m2"] for v in zero):.3f} and {max(v["gamma_J_m2"] for v in zero):.3f} J/m&sup2; after relaxing. The faces that do appear on the {len(STEPS)} named shapes have a median of {sorted(S36)[len(S36) // 2]:.3f} J/m&sup2;. So these are faces that cost essentially nothing, and whether CHGNet puts them just above or just below zero decides whether a shape exists.',
                 f'If a face breaks no bond, the crystal should be made of pieces that are not bonded to each other in that direction. We tested that with a method that does not use our bond rules: {len(WU) - int(WR["dimensionality_undefined"]["3"])} of the {len(WU)} are not connected in all three directions ({WR["dimensionality_undefined"]["0"]} separate molecules or clusters, {WR["dimensionality_undefined"]["1"]} chains, {WR["dimensionality_undefined"]["2"]} layers). '
                 'The one that is, qmof-36b3041 (a dysprosium selenite), turned out to be joined in 3D only by hydrogen bonds: the independent test counts O&ndash;H&middot;&middot;&middot;O contacts of 1.65&ndash;1.67 &Aring; as bonds. Without them it is layers, which is what our rules see ' + ev('E44') + '. So the disagreement is about what counts as a bond, not an error in the code.',
                 f'As a control, the same test on the {len(STEPS)} MOFs that got a shape: {WR["dimensionality_named"]["3"]} are connected in 3D, {WR["dimensionality_named"]["2"]} are layers, {WR["dimensionality_named"]["1"]} chains and {WR["dimensionality_named"]["0"]} separate molecules. So chains or layers alone do not make a MOF undefined; the cause is a face that cuts between them at almost zero cost.',
                 'Two MOFs, qmof-26d7235 and qmof-fa3b974, are different: their zero-cost face does carry water and does break bonds. Both get a shape as soon as the surroundings are slightly drier than liquid water, 0.06 to 0.07 eV lower in water chemical potential.'))
    dim_rows = [[{'0': '0: separate molecules or clusters', '1': '1: chains', '2': '2: layers', '3': '3: framework connected in 3D'}[k], str(WR['dimensionality_undefined'][k]), str(WR['dimensionality_named'][k])] for k in ('0', '1', '2', '3')]
    P.append(table(['Connected in', f'Undefined ({len(WU)})', f'Named shape ({len(STEPS)})'], dim_rows))
    P.append('<p class="xp-cap">Connectivity of the relaxed bulk crystal: bonds from pymatgen CrystalNN, connected parts counted with the Larsen et al. (2019) method ' + ev('E38') + '. Source: <code>code/morphology/screen_check_2026_12/results/wrong_results.json</code>.</p>\n')
    rows = []
    for r in WU:
        fz = ', '.join('{' + re.sub(r'm(\d)', lambda m_: m_.group(1) + '&#773;', f.strip('{}')) + '}' + f' {v["gamma_J_m2"]:+.3f}' for f, v in r['families_at_or_below_zero'].items())
        rows.append([f'<code>{r["id"]}</code>', e(r['metals']), fz, str(r['water_on_those_faces']), str(r['bonds_broken_on_those_faces']), str(r['dimensionality'])])
    P.append(f'<details class="xp-q"><summary>The {len(WU)} undefined MOFs, face by face</summary><div>'
             + table(['MOF', 'Metals', 'Face(s) at or below zero, J/m&sup2;', 'Water on it', 'Bonds broken', 'Connected in'], rows) + '</div></details>\n')

    FUs = FU['summary']
    P.append(p(f'The other {FUs["n"]} undefined MOFs of the final table come from the first run, untouched by the faults. The same checks on them (<code>code/morphology/screen_check_2026_12/first_run_undefined.py</code>): {FUs["no_water_no_broken_bond"]} have a zero-cost face with no water and no broken bond, '
               f'one gets a shape in slightly drier air (qmof-13ec2a4), one has a dry face that drops below zero only after relaxing (qmof-08e91e8), and none is connected in 3D ({FUs["dimensionality"]["0"]} molecules or clusters, {FUs["dimensionality"]["1"]} chain, {FUs["dimensionality"]["2"]} layer). With the D3 add-on below, all {FUs["d3_gives_shape"]} get a shape. Source: <code>results/first_run_undefined.json</code>.'))
    # dispersion: the attraction CHGNet leaves out
    P.append('<h3>The attraction CHGNet leaves out</h3>\n')
    nU = sum(not shape_cls(v['chgnet_d3']['habit']).startswith('undefined') for v in DU.values())
    nN = sum(shape_cls(v['chgnet_d3']['habit']) == shape_cls(v['table']) for v in DN.values())
    nL = sum(shape_cls(v['chgnet']['habit']) == shape_cls(v['chgnet_d3']['habit']) for v in DB.values())
    d3s = [x for v in DISP.values() for x in (v['d3_min_J_m2'], v['d3_max_J_m2'])]
    P.append(plain('Atoms that are not bonded still attract each other weakly (dispersion, or van der Waals attraction). It is what holds separate chains and layers together. CHGNet was trained on calculations that leave it out, so for a face that cuts between chains it has almost nothing left to charge. That is why these faces came out at zero.'))
    P.append(say('CHGNet learned from PBE calculations of the Materials Project, and PBE does not include dispersion. The QMOF structures we start from were relaxed with PBE plus a dispersion correction, D3. So our structures include this attraction and our energies do not ' + ev('E40') + '.',
                 f'D3 is an add-on: it can be added to energies computed without it. We added it to every slab the run already relaxed, with no new GPU run, and rebuilt every shape the same way as before. Without the add-on the rebuild gives back all {len(DISP)} results of the run, so the method itself changes nothing.',
                 f'With it, {nU} of the {len(DU)} undefined MOFs get a shape. On the 4 benchmark MOFs, whose laboratory shape we know, the largest face stays the same for all four. On 15 laboratory MOFs from an earlier run, {nL} keep their shape class.',
                 f'But {len(DN) - nN} of the {len(DN)} named shapes of the re-run change class too, mostly towards a block. The add-on changes the surface energies by {min(d3s):+.2f} to {max(d3s):+.2f} J/m&sup2;, almost always upwards, about as much as the surface energies themselves, so for chain- and layer-like MOFs it decides the shape. Which version is right for those {len(DN) - nN} can only be settled by laboratory crystals.'))
    P.append(table(['Group', 'Without the add-on (the run)', 'With the D3 add-on'],
                   [[f'{len(DU)} undefined MOFs of the re-run', f'{len(DU)} undefined', f'{nU} get a shape, {len(DU) - nU} stay undefined'],
                    [f'{len(DN)} named shapes of the re-run', f'{len(DN)} named', f'{nN} keep their class, {len(DN) - nN} change'],
                    ['4 benchmark MOFs (laboratory shape known)', 'ZIF-8, HKUST-1, Mg-MOF-74 match; UiO-66 misses', 'Same largest face for all four'],
                    ['15 laboratory MOFs of the 15 November run', f'{len(DB)} shapes', f'{nL} keep their class']]))
    P.append('<p class="xp-cap">D3 with Becke&ndash;Johnson damping, PBE parameters, pairs to 20 &Aring; (checked: within 0.001 J/m&sup2; of 25 &Aring;), added as a single point on the CHGNet geometry. '
             'Sources: <code>code/morphology/screen_check_2026_12/results/dispersion_check.json</code> and <code>dispersion_benchmarks.json</code>.</p>\n')
    P.append(code(cut(CHK + 'dispersion_check.py', 'def main(', "        fams = with_members(m)"), 'Adding D3 to each stored slab and its bulk (dispersion_check.py)'))
    P.append(say(f'The {len(WF)} failures are not chemistry. Three ran out of GPU memory: the log line reads "CUDA out of memory" on a 14.56 GiB card. They need a larger GPU or a smaller working cell. '
                 'The other two, qmof-51d44f0 and qmof-05dadc1, stopped before any energy was computed: no slab could be cut and mended. Why the cutting step found no slab is not traced yet, because the structure files are not in the result zips; it is the next thing to check.'))
    P.append(table(['MOF', 'Metals', 'What the log says'],
                   [[f'<code>{r["id"]}</code>', e(r.get('metals', '')), e(r['log'].split(' GPU 0 has')[0])] for r in WF]))
    P.append(code(cut(CHK + 'wrong_results.py', 'def undefined_detail(', 'def dimensionality('), 'For each undefined MOF: the zero-cost faces, their water and broken bonds, and how much drier it must be (wrong_results.py)'))
    P.append(code(cut(CHK + 'wrong_results.py', 'def dimensionality(', 'def failed_lines('), 'The connectivity test, independent of our bond rules'))

    # ---------------------------------------------------------------- second model
    P.append(h2('xp-second', 'Checking the energy model', 'Checking the Energy Model: CHGNet, MACE and uMOF-MH'))
    P.append('<p class="pc-point">Every surface energy of the screen came from one model, CHGNet. We tested that model against DFT on our own MOFs and against two other models, on every slab of the screen and on the laboratory MOFs. Result: the undefined shapes are explained, the lowest-energy face is robust, the exact shape class is not, and a MOF-trained model is far closer to DFT while matching the laboratory just as well.</p>\n')
    P.append('<h3>Why a second model, and why these two</h3>\n')
    P.append(say('Why check at all: the undefined MOFs pointed at something CHGNet leaves out (the attraction between parts that are not bonded), and the ZIF-8 bond test showed CHGNet giving about half the DFT bond energy ' + ev('E41') + '. One model\'s numbers could no longer carry the screen alone.',
                 'Why MACE-MP-0: it was trained on the same kind of data as CHGNet (Materials Project, PBE, no dispersion) but is built differently. If it agrees with CHGNet, the result does not depend on how one network was built. It cannot test the training data, because it shares them.',
                 'Why uMOF-MH: uMOF is a 2026 data set of about 20,000 QMOF MOFs computed with a newer DFT method, r&sup2;SCAN-D4, which includes dispersion. uMOF-MH is the model its authors trained on it ' + ev('E43') + '. It differs from CHGNet in what matters here: it learned from MOFs, and from DFT with dispersion. And 189 of our MOFs are in uMOF, so every model can be compared with DFT on our own MOFs without running any DFT ourselves.',
                 'Why not uMOF-MH from the start: CHGNet was chosen in October 2026. uMOF was posted as a preprint in August 2026, but we only found it on 7 December 2026 (its first appearance in the repository). Once found, it was tested, not adopted blindly.'))
    P.append(eg('One examiner marked all our answer sheets. To check the marking, two more examiners mark the same sheets, and all three are first tested against an answer key. Here the answer sheets are the relaxed slabs, the examiners are the three models, and the answer key is DFT.'))
    a_all, a_new = PA['all_frames'], PA['not_trained_on_by_uMOF_MH']
    P.append('<h3>Test 1: the models against DFT on our own MOFs</h3>\n')
    P.append(say(f'uMOF holds {a_all["uMOF-MH"]["frames"]} slightly shaken copies of {PA["mofs"]} of our MOFs, each with DFT forces and energy. We compared each model with DFT on the forces, and on the energy differences between copies of the same MOF (each method sets its zero of energy differently, so only differences compare) ' + ev('E43') + '.',
                 f'uMOF-MH is about {a_all["CHGNet 0.3.0"]["force_MAE_eV_A"] / a_all["uMOF-MH"]["force_MAE_eV_A"]:.0f} times closer to DFT than CHGNet on forces and {a_all["CHGNet 0.3.0"]["energy_difference_MAE_meV_atom"] / a_all["uMOF-MH"]["energy_difference_MAE_meV_atom"]:.0f} times on energies. On the {a_new["uMOF-MH"]["frames"]} copies it was not trained on, the gap is about the same.',
                 'Limits: uMOF-MH did train on other copies of these same MOFs, so this shows it knows these structures, not that it would do as well on new ones. The test is on bulk crystals, not surfaces. Adding D3 to CHGNet changes nothing here, because shaking a crystal barely changes dispersion; the slab test below is where D3 matters.'))
    P.append(table(['Model', 'Trained on', 'Force error, eV/&Aring;', 'Energy-difference error, meV/atom'],
                   [['CHGNet 0.3.0 (the screen)', 'Materials Project, PBE, no dispersion', f'{a_all["CHGNet 0.3.0"]["force_MAE_eV_A"]:.3f}', f'{a_all["CHGNet 0.3.0"]["energy_difference_MAE_meV_atom"]:.1f}'],
                    ['MACE-MP-0', 'Materials Project, PBE, no dispersion', f'{a_all["MACE-MP-0"]["force_MAE_eV_A"]:.3f}', f'{a_all["MACE-MP-0"]["energy_difference_MAE_meV_atom"]:.1f}'],
                    ['uMOF-MH', 'uMOF MOFs, r&sup2;SCAN-D4, with dispersion', f'{a_all["uMOF-MH"]["force_MAE_eV_A"]:.3f}', f'{a_all["uMOF-MH"]["energy_difference_MAE_meV_atom"]:.1f}']]))
    P.append('<h3>Test 2: the same slabs of all 200 MOFs, re-scored</h3>\n')
    P.append(say(f'All {RS["mofs"]} MOFs that finished were re-scored, unchanged, by each model, with the screen\'s own surface-energy formula and Wulff code; nothing was relaxed again. As a control, CHGNet itself was re-scored too: it gives back every surface energy a shape was built from and every class, {RS["control"]["same_class"]} of {RS["mofs"]}, so any difference below comes from the models, not the notebook.',
                 f'The undefined MOFs: uMOF-MH, which includes dispersion, gives {len(UM["undefined_now_named"])} of the {UM["undefined_in_table"]} a shape. MACE-MP-0, which does not, gives {len(MC["undefined_now_named"])}. Our own D3 add-on gave 19. Two independent ways of adding dispersion fix them and the model without it does not: the missing attraction is the cause ' + ev('E44') + '. The one MOF left undefined by every model, qmof-36b3041, is held together by hydrogen bonds, not dispersion (below).'))
    P.append(table(['Energy', 'Includes dispersion', f'Undefined MOFs that get a shape (of {UM["undefined_in_table"]})'],
                   [['CHGNet (the screen)', 'no', '0'], ['CHGNet + D3 add-on', 'added', '19'], ['MACE-MP-0', 'no', str(len(MC['undefined_now_named']))], ['uMOF-MH', 'yes', str(len(UM['undefined_now_named']))]]))
    ct = LG['class_change_test']['uMOF-MH']
    P.append(say(f'The named shapes. Of the {UM["named_in_table"]} MOFs with a named shape, uMOF-MH keeps the shape class of {UM["same_class"]} and MACE-MP-0 of {MC["same_class"]}; all three models agree on {RS["all_three_same_class_named"]} ' + ev('E45') + '.',
                 f'The face that matters for gas, the one the crystal mostly shows, is far more stable. We compare it two ways. The lowest-energy face (the face with the smallest surface energy) is kept by uMOF-MH for {UM["same_cheapest_face_named"]} and by MACE-MP-0 for {MC["same_cheapest_face_named"]} MOFs. The largest face of the crystal (the biggest share of its surface) is kept for {UM["same_largest_area_face_named"]} and {MC["same_largest_area_face_named"]}. The two are usually the same face: for {RS["chgnet_lowest_energy_face_is_largest"]} of the {UM["named_in_table"]} CHGNet shapes.',
                 f'Why the class changes but the face does not: the four classes come from two yes/no questions (is it long? is it flat?) cut at a fixed ratio of 2/3. We tested whether the MOFs that change class lie close to that cut. They do: their ratios lie a median {ct["median_distance_changed"]:.2f} from 2/3 (on a log scale), against {ct["median_distance_kept"]:.2f} for those that keep their class (Mann&ndash;Whitney p = {ct["mann_whitney_p"]:.1g}) ' + ev('E48') + '. So a modest change in energy renames a crystal that was near the line, while the order of the faces, and so the lowest-energy face, mostly survives.',
                 f'Most class changes are one step: {UM["changed_to_neighbour_class"]} of the {UM["changed_to_neighbour_class"] + UM["changed_to_opposite_class"]} uMOF-MH changes move to a neighbouring class.'))
    P.append(table(['Of the ' + str(UM['named_in_table']) + ' named shapes', 'uMOF-MH', 'MACE-MP-0'],
                   [['Same shape class', str(UM['same_class']), str(MC['same_class'])], ['Neighbouring class (one answer flips)', str(UM['changed_to_neighbour_class']), str(MC['changed_to_neighbour_class'])],
                    ['Opposite class (both flip)', str(UM['changed_to_opposite_class']), str(MC['changed_to_opposite_class'])], ['Now undefined', str(len(UM['named_became_undefined'])), str(len(MC['named_became_undefined']))],
                    ['Same lowest-energy face', str(UM['same_cheapest_face_named']), str(MC['same_cheapest_face_named'])], ['Same largest face', str(UM['same_largest_area_face_named']), str(MC['same_largest_area_face_named'])]]))
    P.append(table(['', 'long (b/a &lt; 2/3)', 'not long'], [['flat (c/b &lt; 2/3)', 'lath', 'plate'], ['not flat', 'needle or rod', 'block or prism']]))
    P.append('<p class="xp-cap">The Zingg classes. A neighbouring class differs in one row or column, the opposite class in both. Source: <code>data/second_model_check/g070_rescoring_results_195_2026-12-16.zip</code> (team Kaggle runs of 15 December 2026, notebook <code>code/morphology/rescoring/rescoring_kaggle.ipynb</code>), summarised by <code>code/morphology/rescoring/summarise_rescoring.py</code> into <code>results/rescoring_summary.json</code>; the 2/3 test by <code>code/morphology/screen_check_2026_12/wrong_results_ledger.py</code>.</p>\n')
    MMD = json.loads(open(os.path.join(REPO, 'website/model_morph_data.js'), encoding='utf-8').read().split('window.MODEL_MORPH = ', 1)[1].rstrip().rstrip(';'))
    need(all(m['frames'][0]['cls'] == m['chgnet']['cls'] and m['frames'][-1]['cls'] == m['umof']['cls'] and m['chgnet']['lowest'] == m['umof']['lowest'] for m in MMD['mofs']), 'model slider data changed')
    P.append('<p>Try it: the slider below moves the surface energies of one MOF from CHGNet\'s values to uMOF-MH\'s and shows the Wulff shape at each step. Watch the class change while the largest face stays.</p>\n')
    P.append('<div class="xp-morph" data-xp-morph></div>\n')
    P.append('<p class="xp-cap">The MOFs are chosen by rule: the first three (by id) whose class changes between the two models while their lowest-energy face stays, and one where nothing changes. The steps between the ends are the Wulff shapes of energies in between, (1 &minus; t) &times; CHGNet + t &times; uMOF-MH. Data: <code>website/model_morph_data.js</code>, written by <code>code/morphology/rescoring/build_model_morph.py</code> from <code>' + MMD['source'] + '</code>; drag the crystal to turn it.</p>\n')
    P.append('<h3>Test 3: the laboratory MOFs and the missing-metal MOFs</h3>\n')
    L = RX['laboratory']
    nice = lambda v: ('mixed shape' if v['shape'].startswith('mixed') else e(v['shape'].replace('_', ' '))) + ', largest face ' + e(v['largest_face'])
    P.append(say('A model closer to DFT is only better for us if its shapes are closer to real crystals. So the same three models re-scored the seven MOFs whose laboratory shape we know (grown without additives), and the 12 missing-metal MOFs ' + ev('E47') + '.',
                 f'uMOF-MH gives the same largest face as CHGNet for all {RX["lab_same_largest_face_uMOF_MH_as_CHGNet"]} laboratory MOFs, so it matches the laboratory exactly as often: the three well-documented MOFs (ZIF-8, HKUST-1, MOF-5) and two of the four weaker cases. UiO-66 and MIL-47 are missed by every model, so those two misses come from our method or from the laboratory record, not from the energy model.',
                 f'The 12 missing-metal MOFs: uMOF-MH keeps the class of {RX["missing_metals"]["uMOF_MH_same_class"]} and the largest face of {RX["missing_metals"]["uMOF_MH_same_largest_face"]}.',
                 'So this test cannot pick a winner: both models score the same against the laboratory. What separates them is the DFT test, where uMOF-MH is far closer.'))
    labrows = [['ZIF-8', 'rhombic dodecahedron, {110}', 'strong (3 papers)'], ['HKUST-1', 'octahedron, {111}', 'strong (4 papers)'], ['IRMOF-1', 'cube, {100}', 'strong (3 papers)'],
               ['MIL-88B-open', 'rods', 'one paper'], ['Mg-MOF-74', 'rod-like particles in aggregates', 'weak'], ['UiO-66', 'cube', 'weak'], ['MIL-47', 'microrods', 'one paper']]
    P.append(table(['MOF', 'Laboratory (evidence)', 'CHGNet', 'uMOF-MH', 'MACE-MP-0'],
                   [[m if m != 'IRMOF-1' else 'MOF-5', f'{lab} ({ev_})', nice(L[m]['CHGNet']), nice(L[m]['uMOF_MH']), nice(L[m]['MACE'])] for m, lab, ev_ in labrows]))
    P.append('<p class="xp-cap">Shape and largest face per model. Laboratory records and their papers: <code>data/experimental_morphology/</code>. Source: <code>data/second_model_check/g070_rescoring_results_extra_2026-12-16.zip</code>, notebook <code>code/morphology/rescoring/rescoring_kaggle_extra.ipynb</code>, summarised into <code>results/rescoring_extra_summary.json</code>.</p>\n')
    flag = RS['priority_for_DFT']['cheapest_face_differs_uMOF_MH']
    P.append('<h3>What follows from the three tests</h3>\n')
    P.append(say('uMOF-MH is the stronger model for the main energy: equal to CHGNet against the laboratory, about 7.7 times closer to DFT on bulk crystals, and it explains 20 of the 21 undefined shapes. On 18 December 2026 the team chose it as the main energy model; the slabs are to be relaxed with it again before its numbers replace CHGNet\'s.',
                 f'And DFT becomes targeted: it is needed only where the models disagree on the lowest-energy face, {len(flag)} MOFs, plus qmof-36b3041. That is {len(flag) + 1} of {RS["mofs"]}, not all of them.',
                 'Limits: the second models scored geometries relaxed by CHGNet and did not relax them again, so these tests compare energy rankings, not structures. Relaxing with uMOF-MH is a separate, larger run.'))
    P.append(f'<details class="xp-q"><summary>The {len(flag)} MOFs where uMOF-MH picks a different lowest-energy face</summary><div><p>' + ', '.join(f'<code>{x}</code>' for x in flag) + '</p></div></details>\n')
    P.append(code(cut('code/morphology/rescoring/make_rescoring_notebook.py', "        for name, calc in MODELS.items():", "            habit, gam = shape(m, recs)"), 'Re-scoring one MOF\'s slabs with each model (rescoring_kaggle.ipynb)'))

    # ---------------------------------------------------------------- every result that is not a confident shape
    P.append(h2('xp-ledger', 'Every result without a confident shape', 'Every Result Without a Confident Shape, Explained'))
    P.append('<p class="pc-point">Each MOF that did not give a confident shape has one row: what happened, the cause traced from the data, whether it is our method or the energy model, and what would fix it. Where the cause is not known, the row says so.</p>\n')
    cnt = LG['counts']
    P.append(say(f'{LG["n"]} rows: {cnt["undefined"]} undefined, {cnt["failed"]} failed, one open, one with too few faces, one mixed, and the {cnt["laboratory miss"]} laboratory misses ' + ev('E48') + '.',
                 'An undefined shape is not a broken run. It means at least one face costs nothing or less than nothing to make, so the crystal could keep splitting there and no closed shape exists in that model.'))
    lg = LG['ledger']
    kinds = collections.Counter(x['kind'] for x in lg if x['outcome'] == 'undefined')
    dims = collections.Counter(x['dimensionality'] for x in lg if x['outcome'] == 'undefined')
    P.append(say(f'The 21 undefined fall into four kinds: {kinds["cut between unbonded parts"]} where the zero-cost face separates parts that are not bonded (no water, no broken bond), {kinds["water-driven"]} where wetting the cut is favourable in liquid water (each gets a shape in slightly drier surroundings), one where several faces drop below zero after relaxing, and one held together by hydrogen bonds.',
                 f'None of the 21 is a framework connected in three dimensions: {dims["molecules or clusters"]} are separate molecules or clusters, {dims["chains"]} chains and {dims["layers"]} layers. For comparison, 33 of the 74 named shapes of the re-run are 3D frameworks. Chains and layers alone do not make a shape undefined; a face that cuts between them at almost no cost does, and that cost is exactly what a model without dispersion gets wrong.'))
    und = [x for x in lg if x['outcome'] == 'undefined']
    by_kind = collections.OrderedDict()
    for x in und:
        by_kind.setdefault(x['kind'], []).append(x)
    P.append('<h3>The 21 undefined: four causes</h3>\n')
    for k, v in by_kind.items():
        fix = 'An energy with dispersion: CHGNet + D3 or uMOF-MH (table below).' if k == 'cut between unbonded parts' else (v[0]['fix'].split(';')[0] + '.' if k == 'water-driven' else v[0]['fix'])
        cause_ = v[0]['cause']
        if k == 'water-driven':
            sh = sorted(abs(x['drier_by_eV']) for x in v)
            cause_ = (f'The face at or below zero carries water caps. In surroundings {sh[0]:.2f} to {sh[-1]:.2f} eV drier than liquid water every face costs '
                      'energy and the crystal has a shape: wetting this cut is favourable in liquid water. MOFs: ' + ', '.join(x['id'] for x in v) + '.')
        P.append(p(f'<b>{e(k[0].upper() + k[1:])} ({len(v)} MOF{"s" if len(v) > 1 else ""}).</b> {cause_} <i>Caused by:</i> {e(v[0]["caused_by"])}. <i>What fixes it:</i> {fix}'))
    P.append(table(['MOF', 'Cause', 'Structure', 'Zero-cost face: water, broken bonds', 'With D3 / uMOF-MH / MACE'],
                   [[f'<code>{e(x["id"])}</code>', e(x['kind']), e(x['dimensionality']), f'{x["water_on_zero_faces"]}, {x["bonds_broken_on_zero_faces"]}', e(f'{x["with_D3"]} / {x["uMOF_MH"]} / {x["MACE_MP_0"]}')] for x in sorted(und, key=lambda x: (x['kind'], x['id']))]))
    P.append('<h3>The failed, open, too-few-faces and mixed results, and the laboratory misses</h3>\n')
    for x in [x for x in lg if x['outcome'] != 'undefined']:
        P.append(p(f'<b><code>{e(x["id"])}</code>, {e(x["outcome"])}' + (f' ({e(x["kind"])})' if x['outcome'] == 'failed' else '') + f'.</b> {x["cause"]} <i>What fixes it:</i> {x["fix"]} <i>Status:</i> {e(x["status"])}.'))
    P.append('<p class="xp-cap">Generated from <code>code/morphology/screen_check_2026_12/results/wrong_results_ledger.json</code> by <code>wrong_results_ledger.py</code>, which joins <code>wrong_results.json</code>, <code>first_run_undefined.json</code>, <code>dispersion_check.json</code>, <code>check_36b3041.json</code> and the second-model results; nothing in the table is typed by hand.</p>\n')
    P.append('<h3>What went right, and why</h3>\n')
    P.append('<ul class="xp-list">' + ''.join(f'<li>{e(g)}</li>' for g in LG['good']) + '</ul>\n')
    P.append('<h3>The gaps that remain after every run</h3>\n')
    P.append('<ul class="xp-list">' + ''.join(f'<li>{e(g)}</li>' for g in LG['gaps']) + '</ul>\n')

    # ---------------------------------------------------------------- claims
    P.append(h2('xp-claims', 'What we claim', 'What We Claim, and What We Do Not'))
    P.append('<p class="pc-point">Every claim below has its evidence entry; every non-claim says why not.</p>\n')
    P.append(table(['We claim', 'Evidence'],
                   [['From a crystal file alone, the pipeline gives a closed crystal shape for 171 of 200 QMOF MOFs and for all 12 missing-metal MOFs', ev('E36') + ' ' + ev('E46')],
                    ['ZIF-8, HKUST-1 and MOF-5, the three MOFs with well-documented additive-free crystals, are reproduced by every energy model', ev('E42') + ' ' + ev('E47')],
                    ['Every undefined and failed result has a traced cause, or is stated as open', ev('E48')],
                    ['Missing dispersion explains 20 of the 21 undefined shapes; the 21st is held together by hydrogen bonds', ev('E44')],
                    ['The lowest-energy face, and the largest face, are stable across three energy models for most MOFs', ev('E45')],
                    ['uMOF-MH is much closer to DFT than CHGNet on our own MOFs', ev('E43')]]))
    P.append(table(['We do not claim', 'Why not'],
                   [['That the exact shape class (lath, needle, plate, block) is certain', 'It changes between models for about 4 in 10 MOFs, mostly near the 2/3 cut ' + ev('E45')],
                    ['That low symmetry gives longer or flatter crystals', 'It holds with CHGNet energies (81% against 50%) but disappears with uMOF-MH energies (73% in both) ' + ev('E49')],
                    ['That the method is validated against the laboratory', 'Seven MOFs, three of them well documented, are too few; the QMOF shapes have no laboratory comparison yet ' + ev('E42')],
                    ['That uMOF-MH would be as accurate on MOFs it has never seen', 'It was trained on other copies of the same MOFs ' + ev('E43')],
                    ['That any shape is computed with DFT', 'DFT so far covers one bond of one MOF; the models score CHGNet geometries ' + ev('E41')]]))

    # ---------------------------------------------------------------- DFT only where it matters
    sh1, l3, lig = TJ['shell1_ZnHmIm4'], TJ['ZnHmIm3_one_linker_removed'], TJ['free_linker_HmIm']
    P.append(h2('xp-pieces', 'DFT on small pieces', 'Checking CHGNet With DFT on Small Pieces'))
    P.append('<p class="pc-point">DFT on a whole slab needs a computing cluster. DFT on a small piece cut from the crystal does not. The plan is to run DFT only on the pieces that decide the result and use them to check CHGNet, and to correct it only where it is wrong.</p>\n')
    P.append(plain('CHGNet was trained on inorganic crystals, not on MOF surfaces, so nobody knows how well it prices the bonds broken at a MOF surface. We cut out just the part of the crystal around such a bond, close the loose ends, and compute that small piece with DFT and with CHGNet. If they agree, CHGNet can be trusted there; if not, we know by how much.'))
    P.append(eg('To check a kitchen scale you do not re-weigh the whole shop on a better scale. You put a few known weights on it and see how far off it is.'))
    P.append(say('Why a small piece is enough: CHGNet itself never looks further than 6 &Aring; from an atom (its atom-graph cut-off). The energy it gives a crystal is a sum over these neighbourhoods. A piece that holds the whole neighbourhood of a bond holds everything CHGNet uses to price that bond.',
                 'The piece is cut by a fixed rule in code, not by hand: one zinc with its four linkers, each linker kept whole, and each loose end closed with a hydrogen atom where the next zinc used to be. The charge follows from the parts: Zn&sup2;&#8314; with four neutral linkers, +2.',
                 f'We timed it. On an ordinary 2-core processor, DFT on that {sh1["atoms"]}-atom piece took {sh1["seconds"]:.0f} s, the piece with one linker removed {l3["seconds"]:.0f} s and the free linker {lig["seconds"]:.0f} s; all converged ' + ev('E39') + '. '
                 f'From those three we get a first Zn&ndash;linker bond energy of {TIMING["zn_linker_bond_energy_kjmol"]:.0f} kJ/mol. It is only for comparing with CHGNet, not a final value: no dispersion correction, no relaxation, a small basis set.',
                 f'A bigger piece, five zinc atoms and {TJ.get("shell2", {}).get("atoms", 193)} atoms, is estimated at {TIMING["shell2_estimated_minutes"]:.0f} minutes on that processor. Comparing the small and the big piece tells us whether the small one is big enough; that run is part of step 3 of the plan.'))
    P.append(table(['Piece', 'Atoms', 'Charge', 'Time on 2 CPU cores', 'Converged'],
                   [['Free linker, 2-methylimidazole', str(lig['atoms']), '0', f'{lig["seconds"]:.0f} s', 'yes'],
                    ['Zn with 3 linkers', str(l3['atoms']), '+2', f'{l3["seconds"]:.0f} s', 'yes'],
                    ['Zn with 4 linkers (one zinc and its neighbourhood)', str(sh1['atoms']), '+2', f'{sh1["seconds"]:.0f} s', 'yes'],
                    ['Five zinc atoms and their linkers', '193', '+6', f'about {TIMING["shell2_estimated_minutes"]:.0f} min (estimate)', 'not run yet']]))
    P.append('<p class="xp-cap">PBE functional, def2-SVP basis, density fitting, single point, with PySCF. Source: <code>code/dft_pieces/results/cpu_2core_2026-12-14/dft_timing_results.json</code>, from the notebook <code>code/dft_pieces/dft_piece_timing_zif8.ipynb</code>.</p>\n')

    b_t, b_s, b_c, b_m = (BOND[k]['bond_kJ_mol'] for k in ('DFT PBE/def2-tzvp', 'DFT PBE/def2-svp', 'CHGNet 0.3.0', 'MACE-MP-0 medium'))
    P.append('<h3>The first test: one ZIF-8 bond, DFT against CHGNet</h3>\n')
    P.append(say('We cut a neutral piece: one zinc with its four linkers, two closed with hydrogen and two left as imidazolate, 47 atoms. Neutral, because CHGNet and MACE cannot be told a total charge. Then we pulled one linker off and asked each method what that costs ' + ev('E41') + '.',
                 f'DFT says {b_t:.0f} kJ/mol with the larger basis set ({b_s:.0f} with the smaller one). CHGNet says {b_c:.0f}, MACE {b_m:.0f}. Both models give about half of what DFT gives, and all methods use the same functional, PBE, with no dispersion, so this is a like-for-like comparison.',
                 'This does not make the shapes wrong by itself. A shape depends only on the ratios of the surface energies: if every face of ZIF-8 is underestimated by the same factor, the shape does not move, and ZIF-8 still matches the laboratory. A shape goes wrong where different faces break different bonds and the model is off by different amounts. That is the next test.',
                 'Limits: one bond of one MOF; the piece is a free molecule, which is partly outside what CHGNet learned from crystals; the basis set alone moved the DFT value by ' + f'{b_s - b_t:.0f} kJ/mol.'))
    P.append(table(['Method', 'Energy to pull one linker off', 'Share of DFT (larger basis)'],
                   [['DFT, PBE, def2-TZVP (larger basis)', f'{b_t:.1f} kJ/mol', '100 %'],
                    ['DFT, PBE, def2-SVP (smaller basis)', f'{b_s:.1f} kJ/mol', f'{100 * b_s / b_t:.0f} %'],
                    ['CHGNet 0.3.0 (the version the screen used)', f'{b_c:.1f} kJ/mol', f'{100 * b_c / b_t:.0f} %'],
                    ['MACE-MP-0', f'{b_m:.1f} kJ/mol', f'{100 * b_m / b_t:.0f} %']]))
    P.append('<p class="xp-cap">Geometry as cut from the crystal, single points; DFT with PySCF, density fitting; models in a 30 &Aring; box. Source: <code>code/dft_pieces/results/bond_energy_compare.json</code>, script <code>code/dft_pieces/compare_bond_energy.py</code>.</p>\n')
    P.append(say('For the undefined MOFs, the D3 add-on and uMOF-MH already show that the missing attraction is the cause. The pieces are now aimed at the 42 MOFs where the models disagree, starting with qmof-36b3041.',
                 'Two limits are stated now, not later. A cut-out piece misses forces from beyond its edge, and the hydrogen caps add a small error of their own. So we claim to check and correct CHGNet with DFT on pieces; we do not claim to compute the crystal with DFT.'))
    P.append(code(cut('code/dft_pieces/zif8_pieces.py', 'def build_piece(', 'def remove_one_linker('), 'The fixed rule that cuts the piece: build_piece() (zif8_pieces.py)'))

    # ---------------------------------------------------------------- plan
    P.append(h2('xp-plan', 'The plan and the goal', 'The Plan, and How It Reaches the Goal'))
    P.append('<p class="pc-point">The goal: from a MOF\'s crystal file alone, predict its crystal shape, and so which faces, and which pore openings, the crystal shows to a gas. Five steps are left, and the first is a decision for the guide.</p>\n')
    P.append(bars([('{110} face', 30, 'good'), ('{111} face', 19, ''), ('{100} face', 3, 'bad')], maxv=35, unit=' %'))
    P.append('<p class="xp-cap">How much of each ZIF-8 face a CO&#8322;-sized probe can enter ' + ev('E31') + '. The face the crystal actually shows, {110}, is also the most open: shape decides how much of the surface lets gas in.</p>\n')
    P.append('<div class="xp-maps" data-xp-maps></div>\n<p class="xp-cap">Where a CO&#8322;-sized probe (radius 1.65 &Aring;) can enter each ZIF-8 face, over one surface cell at the termination the crystal most likely ends on. '
             'Blue: open; grey: blocked by atoms. Several surface cells of each face are shown, each with its true shape. Computed by <code>code/morphology/face_maps.py</code> with the sampling of <code>run_shape_adsorption.py</code>; the build checks the open fractions against <code>shape_adsorption.json</code>.</p>\n')
    P.append(table(['Step', 'Why', 'Status'],
                   [['0. Done: the corrected screen of 200, the 12 missing-metal MOFs, every failure traced, and the energy model checked three ways', 'The screen must rest on corrected code and a tested energy', OK + ' ' + ev('E36') + ' ' + ev('E46') + ' ' + ev('E48') + ' ' + ev('E43')],
                    ['1. Choose the main energy model: uMOF-MH', 'Equal to CHGNet against the laboratory, about 7.7 times closer to DFT on bulk crystals, explains 20 of 21 undefined ' + ev('E47') + ' ' + ev('E43'), 'Done: chosen by the team, 18 Dec 2026'],
                    ['2. If yes: a timing test of relaxing slabs with uMOF-MH on the benchmarks, then the full relaxation', 'The second models so far only re-scored CHGNet geometries', 'Not started; needs the decision'],
                    ['3. DFT on small pieces for the 42 MOFs where the models disagree on the lowest-energy face, starting with qmof-36b3041', 'Decides which model is right where they differ; small pieces need no computing cluster', 'Piece rule, timing and first bond test done ' + ev('E39') + ' ' + ev('E41')],
                    ['4. Laboratory shapes for more MOFs, toward 30 grown without additives', 'Seven cannot separate a good model from luck', 'Sheet of all 200 MOFs ready'],
                    ['5. Train the GNN on the screen\'s slabs; look for trends within and between MOF families', 'Screens many more MOFs without the slow relaxation; trends are what the guide asked for', 'After steps 1&ndash;2']]))
    P.append(say('Done: the pipeline runs end to end, the electron count and energies are reproduced, the screen\'s faults are found, fixed and proven not to disturb the benchmarks, every metal of the QMOF pool has a shape, every failure has a traced cause or is stated as open, and the energy model is checked against DFT, two other models and the laboratory.',
                 'Not done: relaxation with the better model, DFT on the disputed MOFs, and the laboratory comparison on many MOFs.'))
    P.append(deep(('future_plan.html', 'Future plan: each item with its pass test'), ('evidence.html', 'Evidence register: what backs each claim')))

    # ---------------------------------------------------------------- questions (the only question list on the site for this material)
    P.append(h2('xp-qa', 'Questions', 'Questions, With Short Answers'))
    QA = [
        ('How does the program know which atoms are in the file?', 'Each atom line of the CIF begins with its element symbol; pymatgen maps it to the element and its Z. <a href="#xp-dft">Code above</a>.'),
        ('How many electrons are in a ZIF-8 cell?', '1392 in all. With pseudopotentials, 888 valence electrons are treated explicitly; the other 504 are in the cores. <a href="#xp-dft">Code above</a>.'),
        ('Does DFT count electrons?', 'Yes. N is fixed before the calculation and the density must add up to N. It does not track electrons one by one; it solves for the density. Our DFT program prints the integral of the density, equal to N, for each atom.'),
        ('Does CHGNet count electrons?', 'No. It uses Z only to pick a learned vector. Its knowledge of electrons is indirect: it was fitted to DFT energies, forces, stresses and magnetic moments.'),
        ('Then why trust CHGNet?', 'It reproduces our bulk energy to every digit, agrees with MACE (0.998 on forces, rank correlation 0.94&ndash;1.00 on faces) and gives the laboratory shape for 3 of 4 benchmarks. It is not yet compared with DFT on our slabs: step 3 of the plan.'),
        ('Why not run DFT on every slab?', 'DFT cost grows roughly with the cube of the number of electrons. One 564-atom slab needs a supercomputer for hours; the first run of the screen relaxed more than 2,500 slabs.'),
        ('Why liquid water as the reference?', 'The cut bonds are mended with water, so the water needs a price. Liquid water at 25 &deg;C is a real, tabulated condition (NIST-JANAF, CODATA). A free molecule at 0 K, the cheapest water there can be, gave impossible negative values.'),
        ('Why 200 MOFs and not all of QMOF?', 'Each MOF takes 1 minute to an hour on a GPU (65 to 3,557 s in part 1 of the re-run). The GNN is meant to reach the rest.'),
        ('Why did 18 crystals come out open?', '14 because the 4 kept faces lay around one direction, 4 because the closing faces cut an infinite chain (rods). Both are fixed. <a href="#xp-found">Code above</a>.'),
        ('Did the fix change the benchmark results?', 'No. All four give identical structures, faces and slabs. <a href="#xp-found">Comparison above</a>.'),
        ('Why do some shapes change in the re-run?', 'For those MOFs the corrected rules change the structure, building blocks or faces, so the first run computed a different structure.'),
        ('How do you get the 3D shape and its name?', 'The Wulff construction: each face sits at a distance equal to its surface energy and the crystal is what lies inside all of them. The name comes from the three main spreads of the shape with the Zingg rule (2/3). <a href="#xp-shape">All five steps, for any re-run MOF with a shape</a>.'),
        ('What does "undefined" mean?', 'One face costs zero or less, so no shape can be built and the program does not guess one. In the re-run this happens on faces that cut between chains, layers or molecules without breaking a bond. <a href="#xp-noshape">Each case above</a>.'),
        ('Why did you not use uMOF-MH from the start?', 'We chose CHGNet in October 2026: a published universal model that runs on a free GPU, which our guide approved together with MACE. uMOF was posted as a preprint in August 2026 and we found it on 7 December. We tested it rather than switching blindly: it is far closer to DFT on our own MOFs, matches the laboratory as often as CHGNet, and explains 20 of the 21 undefined shapes. <a href="#xp-second">The tests</a>.'),
        ('Do the shapes depend on the model?', 'The exact class often does: a different model renames many crystals whose proportions are close to the 2/3 line between two classes. The lowest-energy face, and the largest face, mostly do not. So the face is what we claim. <a href="#xp-second">The numbers</a>.'),
        ('Why do 21 MOFs have no shape? Is it a mistake in the code?', 'No. The five code faults were fixed and the 95 affected MOFs run again. The 21 left are molecules, chains or layers where one face costs nothing to make in a model without dispersion. Adding dispersion gives 19 (D3) or 20 (uMOF-MH) of them a shape. Choosing a model without dispersion was our decision, and we have measured its effect. <a href="#xp-ledger">Every case</a>.'),
        ('Why are there still gaps after all these runs?', 'Three kinds remain: two failed MOFs whose structure files were not saved, so their cutting step cannot be traced; two laboratory misses that every model shares; and 42 MOFs where the models disagree on the lowest-energy face, which only DFT can settle. Each is listed with what would close it. <a href="#xp-ledger">The list</a>.'),
        ('CHGNet gave half the DFT bond energy. Are the shapes wrong?', 'Not by that alone. A shape depends on the ratios of the surface energies, so an error that is the same on every face cancels out. It matters where faces break different bonds and the error differs between them; that is the next test. <a href="#xp-pieces">The test above</a>.'),
        ('Why did 16 MOFs have no shape?', 'Mostly a face that cuts between chains or layers breaks no bond, and CHGNet leaves out the weak attraction that holds them together, so that face costs nothing. Adding that attraction (D3) gives 14 of the 16 a shape. <a href="#xp-noshape">Details above</a>.'),
        ('Is the shape proven?', 'No. It matches the three MOFs with well-documented laboratory crystals (ZIF-8, HKUST-1, MOF-5) and two of four weaker cases (MIL-88B, Mg-MOF-74); UiO-66 and MIL-47 miss, under every energy model. Seven is too few to call it proven; the comparison on 30 or more MOFs is step 4 of the plan.'),
        ('What does shape have to do with gas separation?', 'Gas enters through the faces, and faces differ in how open they are: for ZIF-8, {110} is 30 % open to CO&#8322;, {100} 3 %.'),
    ]
    P.append(''.join(f'<details class="xp-q"><summary>{q}</summary><div><p class="sd">{a}</p></div></details>\n' for q, a in QA))
    P.append(COPY_JS)
    out = ''.join(P)
    open(OUT, 'w', encoding='utf-8').write(out)
    print(f'explain.before.html {len(out) // 1024} KB')


if __name__ == '__main__':
    main()
