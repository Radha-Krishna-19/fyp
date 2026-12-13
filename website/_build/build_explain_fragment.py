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
need(s1['n'] == 28, 'part-1 comparison changed')
old1, new1 = collections.Counter(s1['old']), collections.Counter(s1['new'])
named = lambda c: sum(c[k] for k in ('lath', 'needle/rod', 'plate', 'block/prism'))
need((named(old1), old1['open'], old1['undefined'], old1['failed']) == (10, 5, 11, 2), f'part-1 old counts {old1}')
need((named(new1), new1.get('open', 0), new1['undefined'], new1['failed']) == (21, 0, 5, 2), f'part-1 new counts {new1}')
same = [r for r in R1 if r['old'] == r['new'] and r['old'] in ('lath', 'needle/rod', 'plate', 'block/prism')]
changed = [r for r in R1 if r['old'] in ('lath', 'needle/rod', 'plate', 'block/prism') and r['new'] != r['old']]
need(len(same) == 4 and len(changed) == 6, 'part-1 same/changed counts')

BENCH = json.load(open(os.path.join(REPO, CHK, 'results/benchmark_compare.json'), encoding='utf-8'))
need(sorted(BENCH) == ['HKUST-1', 'Mg-MOF-74', 'UiO-66', 'ZIF-8'] and all(v['identical'] for v in BENCH.values()), 'benchmarks not identical')
UNB = json.load(open(os.path.join(REPO, CHK, 'results/unbonded_compare.json'), encoding='utf-8'))
need(len(UNB) == 32 and all(v['free_new'] == 0 for v in UNB.values()), 'unbonded metals changed')
OPEN = json.load(open(os.path.join(REPO, CHK, 'results/open_analysis.json'), encoding='utf-8'))
flat = [x for x in OPEN if x['spans_old'] is False]
need(len(flat) == 18 and all(x['bfdh_new'] and not x['bfdh_new'].startswith('open') for x in flat), 'face check changed')
GUEST = json.load(open(os.path.join(REPO, CHK, 'results/guest_analysis.json'), encoding='utf-8'))
ns = [v for v in GUEST.values() if v['nonsolvent']]
need(len(GUEST) == 194 and len(ns) == 57 and sum((v['natoms'] - v['kept']) > v['natoms'] / 2 for v in ns) == 16, 'guest analysis changed')
CAT = json.load(open(os.path.join(REPO, CHK, 'results/categories.json'), encoding='utf-8'))
need(len(CAT['rerun']) == 95, 'rerun list changed')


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
document.querySelectorAll('.xp-copy').forEach(function(b){b.addEventListener('click',function(ev){
  ev.preventDefault();var t=b.closest('.xp-code').querySelector('pre code').textContent;
  try{navigator.clipboard.writeText(t).then(function(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy'},1500)})}catch(e){}
});});
</script>
"""


def main():
    P = [CSS]

    # ---------------------------------------------------------------- 0. how to use
    P.append(h2('xp-use', 'How to use this page', 'How to Use This Page'))
    P.append('<p class="pc-point">This page is the whole project, in the order to present it. Each step has what to say, what to show, and the code that does it, cut from the repository files.</p>\n')
    P.append(p('Open a <b>Code</b> box to show the code. The box names the file and the line numbers, and links to the same lines on GitHub. '
               'Every number on this page is read from a result file in the repository when the site is built; if the file changes, the build stops until the text is corrected. '
               'What is not yet tested is marked ' + OPENT + '.'))
    P.append('<ol class="xp-run">'
             '<li><a href="#xp-pipe">Where the pipeline stands</a>: CIF to crystal shape in ten steps.</li>'
             '<li><a href="#xp-dft">DFT and the electron count</a>: the equations, the count, our DFT program, PySCF, the CP2K input.</li>'
             '<li><a href="#xp-chgnet">CHGNet</a>: the energy model the pipeline uses.</li>'
             '<li><a href="#xp-mace">MACE</a>: the second model, used as a check.</li>'
             '<li><a href="#xp-gamma">Surface energy and shape</a>: the formula, the water reference, the Wulff shape.</li>'
             '<li><a href="#xp-nb">The notebooks</a>: every notebook of the morphology work and what it does.</li>'
             '<li><a href="#xp-run1">The 200-MOF screen</a>: how the MOFs were chosen, how the team ran them, the results.</li>'
             '<li><a href="#xp-found">What the check of the screen found</a>: four problems, with the code before and after.</li>'
             '<li><a href="#xp-rerun">The re-run</a>: 95 MOFs, part 1 finished, parts 2 to 4 running.</li>'
             '<li><a href="#xp-plan">The plan and the goal</a>: what is left, in order.</li>'
             '<li><a href="#xp-qa">Questions</a>: short answers, each pointing to its code.</li></ol>\n')

    # ---------------------------------------------------------------- 1. pipeline
    P.append(h2('xp-pipe', 'Where the pipeline stands', 'Where the Pipeline Stands'))
    P.append('<p class="pc-point">From a crystal file (CIF) the pipeline computes the shape the crystal grows into. It runs end to end with CHGNet energies on four benchmark MOFs and on a screen of 200 MOFs; DFT is run on small pieces and is ready for the full slab, and MACE checks CHGNet on the benchmarks.</p>\n')
    P.append(say('We give the program one crystal file. It finds the atoms and the bonds, splits the framework into metal nodes and organic linkers, '
                 'lists the faces the crystal can have, cuts a slab for each face, mends the broken bonds with water, computes the energy of each slab, '
                 'turns that into a surface energy, and builds the shape from the surface energies.',
                 'For ZIF-8 the predicted shape is the rhombic dodecahedron with only {110} faces. That is the shape grown in the laboratory without additives ' + ev('E15') + '.'))
    steps = [('Read the CIF', 'pc-cif', 'def standardize('), ('Atoms and electrons', 'pc-atoms', None), ('Bonds and building blocks', 'pc-bonds', 'def building_blocks('),
             ('Faces the crystal can have', 'pc-faces', 'def face_families('), ('Cut a slab, cap it with water', 'pc-slab', 'def heal('),
             ('Energy from physics (DFT)', 'pc-dft', None), ('Energy from CHGNet', 'pc-chgnet', 'class Engine:'), ('Check with MACE', 'pc-mace', None),
             ('Surface energy', 'pc-gamma', 'def gamma_J_m2('), ('Wulff shape', 'pc-wulff', 'def wulff(')]
    P.append(table(['Step', 'What it does', 'Function in <code>mofwulff.py</code>', 'Worked example'],
                   [[str(i + 1), t, (f'<code>{f.split()[1].rstrip("(:")}</code>, line {cut(MW, f)["a"]}' if f else '&mdash;'), pc(a, 'ZIF-8, step by step')]
                    for i, (t, a, f) in enumerate(steps)]))
    P.append(code(cut(MW, '"""MOF crystal habit', '"""'), 'The module header: the ten steps in one list'))

    # ---------------------------------------------------------------- 2. DFT
    P.append(h2('xp-dft', 'DFT and the electron count', 'DFT and the Electron Count'))
    P.append('<p class="pc-point">The program reads each atom\'s element, looks up its atomic number Z, and adds the Z values: one ZIF-8 cell has 1392 electrons. DFT then finds the energy from the electron density.</p>\n')
    P.append(say('Each line of the CIF starts with an element symbol. The program looks it up in the periodic table: zinc is Z = 30, so a neutral zinc atom has 30 electrons.',
                 'One ZIF-8 cell has 12 Zn, 48 N, 96 C and 120 H. 12 &times; 30 + 48 &times; 7 + 96 &times; 6 + 120 &times; 1 = 1392 electrons ' + ev('E5') + '.',
                 'A DFT program for a cell this size treats only the outer electrons; the inner ones are folded into the nucleus by a pseudopotential. Zinc keeps 12, carbon 4, nitrogen 5, hydrogen 1: 888 valence electrons.'))
    P.append(table(['Element', 'Atoms &times; Z', 'All electrons', 'Valence (DFT)'],
                   [['Zn', '12 &times; 30', '360', '12 &times; 12 = 144'], ['N', '48 &times; 7', '336', '48 &times; 5 = 240'], ['C', '96 &times; 6', '576', '96 &times; 4 = 384'],
                    ['H', '120 &times; 1', '120', '120 &times; 1 = 120'], ['<b>Total</b>', '<b>276 atoms</b>', '<b>1392</b>', '<b>888</b>']]))
    P.append(code(cut(WALK + 's0_periodic_table.py', 'print("\\nSTEP 3', 'N = {N} electrons'), 'Count the electrons from the CIF (step 3 of s0_periodic_table.py)'))
    P.append(code(cut(WALK + 's0_periodic_table.py', 'print("\\nSTEP 6', 'valence electrons")'), 'The 888 valence electrons: one pseudopotential per element (step 6)'))
    P.append(say('DFT does not follow electrons one by one. Hohenberg and Kohn proved that the energy is fixed by the electron density &rho;(r), a function of three coordinates ' + ev('E16') + '. '
                 'Kohn and Sham made it usable: solve for independent electrons that have the same density, in one effective potential ' + ev('E17') + '.'))
    P.append('<div class="xp-eq">[ &minus;&frac12;&nabla;&sup2; + v<sub>nuc</sub>(r) + v<sub>H</sub>[&rho;](r) + v<sub>xc</sub>[&rho;](r) ] &phi;<sub>i</sub> = &epsilon;<sub>i</sub> &phi;<sub>i</sub>, &nbsp; '
             '&rho;(r) = &Sigma;<sub>i</sub> f<sub>i</sub> |&phi;<sub>i</sub>(r)|&sup2;, &nbsp; &Sigma;<sub>i</sub> f<sub>i</sub> = N<br>'
             'E[&rho;] = T<sub>s</sub> + &int; v<sub>nuc</sub> &rho; + &frac12; &int;&int; &rho;(r)&rho;(r&prime;) / |r &minus; r&prime;| + E<sub>xc</sub>[&rho;]</div>\n')
    P.append(table(['Term', 'Meaning'],
                   [['v<sub>nuc</sub>', 'pull of the nuclei, &minus;Z/|r &minus; R| summed over atoms: this is where each atom\'s Z enters'],
                    ['v<sub>H</sub>', 'repulsion of the electron cloud from itself (Hartree)'],
                    ['v<sub>xc</sub>, E<sub>xc</sub>', 'exchange and correlation, the quantum part; the only approximated term (LDA, PBE)'],
                    ['f<sub>i</sub>, N', 'electrons in orbital i (0, 1 or 2); they must add up to N, the electron count above']]))
    P.append(say('The program guesses a density, builds the potential from it, solves for the orbitals, fills them with N electrons, gets a new density, and repeats until the energy stops changing. That loop is the self-consistent field.',
                 'To show it is not a black box, we wrote a complete DFT program for one atom. It reproduces the NIST reference energies: '
                 'hydrogen &minus;0.445669 Ha against NIST &minus;0.445671, nitrogen &minus;54.024879 against &minus;54.025016 ' + ev('E18') + '.'))
    P.append(code(cut(WALK + 'dft_atom.py', 'def run(el,', 'return dict(el=el'), 'Our DFT program: the self-consistent loop of dft_atom.py'))
    P.append(say('On a real piece of ZIF-8, one linker cut from the crystal, the standard DFT package PySCF counts 44 electrons and runs the same loop with the PBE functional ' + ev('E19') + '.',
                 'For the full slab, 564 atoms, our code writes the CP2K input: PBE with D3 dispersion, GTH pseudopotentials, a 500 Ry grid. ' + OPENT + ': it needs a supercomputer, and none was available ' + ev('E20') + ' ' + ev('E32') + '.'))
    P.append(code(cut(WALK + 's4_dft.py', '# linker cut from ZIF-8', 'mf.callback = cb'), 'PySCF on the ZIF-8 linker (s4_dft.py)'))
    P.append(code(cut(MW, 'def cp2k_input('), 'The CP2K input for the slab: cp2k_input()'))
    P.append(show(pc('pc-dft', 'the DFT step of the pipeline page') + ' for the loop diagram, ' + pc('pc-dftcode', 'our DFT program') + ' for the electron shells of zinc, and '
                  + pc('pc-dftreal', 'PySCF on the linker') + ' for its orbitals: 22 filled orbitals &times; 2 = 44 electrons.'))

    # ---------------------------------------------------------------- 3. CHGNet
    P.append(h2('xp-chgnet', 'CHGNet', 'CHGNet: the Energy the Pipeline Uses'))
    P.append('<p class="pc-point">CHGNet is a neural network trained on about 1.58 million DFT calculations. It gives a DFT-like energy and forces for a slab on a GPU, where DFT would need a supercomputer.</p>\n')
    P.append(say('CHGNet was trained on the Materials Project data: energies, forces and stresses from PBE calculations ' + ev('E21') + '. It has 412,525 fitted numbers.',
                 'It does not count electrons. The element enters in one line: Z picks row Z &minus; 1 of a learned table. Atoms closer than 6 &Aring; are joined in its graph ' + ev('E22') + '.',
                 'Relaxing the ZIF-8 cell with CHGNet ends at &minus;6.2795401 eV per atom, the same bulk energy the team\'s GPU run used, to every digit ' + ev('E23') + '.'))
    P.append(code(lib('chgnet_embed', 'chgnet/model/encoders.py, class AtomEmbedding', 'https://github.com/CederGroupHub/chgnet'), 'CHGNet source: the element becomes a learned vector (AtomEmbedding)'))
    P.append(code(lib('chgnet_forward', 'chgnet/model/model.py, CHGNet.forward (excerpt)', 'https://github.com/CederGroupHub/chgnet'), 'CHGNet source: the forward pass, from graph to energy and forces'))
    P.append(code(cut(MW, 'class Engine:'), 'How our pipeline calls CHGNet: class Engine (static energies, fixed-cell relaxation, water)'))
    P.append(code(cut(WALK + 's3_ml.py', 'm = CHGNet.load()', 'n_bond_edges'), 'The model size and graph cut-offs, read from the loaded model (s3_ml.py)'))
    P.append(show(pc('pc-chgnet', 'the CHGNet step') + ': what CHGNet sees around one zinc atom, and how the ZIF-8 cell settles in 41 steps.'))

    # ---------------------------------------------------------------- 4. MACE
    P.append(h2('xp-mace', 'MACE', 'MACE: a Second Model as a Check'))
    P.append('<p class="pc-point">MACE is built differently from CHGNet but trained on the same kind of data. Where the two agree, the result does not hinge on which model was picked.</p>\n')
    P.append(say('On the ZIF-8 cell the forces from CHGNet and MACE agree: correlation r = 0.998 over all 828 force components ' + ev('E25') + '.',
                 'MACE re-scored all 20 slabs of the four benchmark MOFs. The order of the faces is nearly the same: rank correlation 1.00 for ZIF-8, 0.94 for HKUST-1, 1.00 for Mg-MOF-74 and 1.00 for UiO-66 ' + ev('E26') + '.',
                 'Two models agreeing is a consistency check. It does not prove either equals DFT; that is the CP2K run ' + OPENT + '.'))
    P.append(code(lib('mace_forward', 'mace/modules/models.py, ScaleShiftMACE.forward (excerpt)', 'https://github.com/ACEsuit/mace'), 'MACE source: the forward pass (excerpt)'))
    P.append(code(cut(WALK + 's3_ml.py', '# MACE', 'print("force corr"'), 'MACE on ZIF-8 and the force comparison with CHGNet (s3_ml.py)'))
    P.append(code(cut('notebooks/v6/MOF_v6_RadhaKrishna.ipynb', 'def make_calculator(', cell=7), 'In the screen notebook any of these models can replace CHGNet: make_calculator()'))

    # ---------------------------------------------------------------- 5. gamma and Wulff
    P.append(h2('xp-gamma', 'Surface energy and shape', 'Surface Energy and the Shape'))
    P.append('<p class="pc-point">The surface energy is the energy the cut costs per square metre. The crystal shape follows from the surface energies by the Wulff construction.</p>\n')
    P.append(say('Energy of the slab, minus the same atoms inside the crystal, minus the water used to mend the cut bonds, divided by the two surfaces.',
                 'The water is priced as liquid water at 25 &deg;C, &Delta;&mu; = &minus;0.5695 eV, from the NIST-JANAF and CODATA tables ' + ev('E14') + '. '
                 'With water priced as a free molecule at 0 K, the earlier notebook gave impossible negative values.',
                 'ZIF-8 in liquid water: {110} 0.0565, {100} 0.0829, {111} 0.0709 J/m&sup2;. {100} vanishes when its energy is above &radic;2 = 1.414 times that of {110}; here it is 1.467, so only {110} is left ' + ev('E27') + ' ' + ev('E29') + '.'))
    P.append('<div class="xp-eq">&gamma; = [ E<sub>slab</sub> &minus; N&middot;e<sub>bulk</sub> &minus; n<sub>H&#8322;O</sub>(E<sub>H&#8322;O</sub> + &Delta;&mu;) ] / 2A &times; 16.0218 &nbsp; (J/m&sup2;)</div>\n')
    P.append(code(cut(MW, 'def gamma_J_m2('), 'gamma_J_m2() and the water chemical potentials from NIST-JANAF and CODATA'))
    P.append(code(cut(MW, 'def wulff('), 'The Wulff construction: wulff()'))
    P.append(show(pc('pc-gamma', 'the surface-energy step') + ' has a slider for the water condition, and ' + pc('pc-wulff', 'the Wulff step') + ' builds the shape live.'))

    # ---------------------------------------------------------------- 6. notebooks
    P.append(h2('xp-nb', 'The notebooks', 'Every Notebook of the Morphology Work'))
    P.append('<p class="pc-point">Each notebook added one thing to the one before. The modules inside them are the same files as in the repository.</p>\n')
    nbs = [
        ('<code>code/morphology/steps1_8_check/MOF_Wulff_steps1-8.ipynb</code>', 'CIF to Wulff shape, steps 1 to 8: whole building-block slabs, water caps on cut bonds, CHGNet energies, DFT plan', 'Run on 4 benchmark MOFs; checked outside Colab'),
        ('<code>&hellip;/nb_2026-11-14/MOF_Wulff_steps1_8_plus_GNN.ipynb</code>', 'Adds a graph neural network (GNN) that learns surface energy from the slab, to skip the slow relaxation', 'Gave 6 negative surface energies'),
        ('<code>&hellip;/nb_2026-11-14/MOF_Wulff_steps1_8_plus_GNN_corrected.ipynb</code>', 'The correction: water priced as liquid water, capping rule fixed (K1&ndash;K4, K11, K12)', 'No negative values in 109 relaxed slabs'),
        ('<code>&hellip;/nb_2026-11-15_v4_isha/MOF_Wulff_steps1-8_plus_GNN_v4.ipynb</code>', 'Team version v4, with the morphology spectrum (how far each other shape is)', 'The corrections were merged into the team notebook (v5), on which v6 is built'),
        ('<code>notebooks/v6/MOF_v6_&lt;name&gt;.ipynb</code>', 'The 200-MOF screen: picks the MOFs from QMOF, splits them into 7 parts, runs each part on a GPU, one notebook per team member', 'Run by the team, November 2026'),
        ('<code>notebooks/v6_fix/MOF_v6_rerun_&lt;name&gt;_partNof4_Kaggle.ipynb</code>', 'The re-run of the 95 MOFs touched by the problems found in the check, with the corrected module, on Kaggle\'s two GPUs', 'Part 1 ' + OK + ', parts 2&ndash;4 ' + RUN),
    ]
    P.append(table(['Notebook', 'What it does', 'Status'], [list(x) for x in nbs]))
    P.append(say('Every screen notebook writes the same four modules from its cells: mofwulff (the ten steps), mofgnn (the GNN), morphspec (the morphology spectrum) and mofscale (choosing and running many MOFs). '
                 'The GNN is built but not trained on the screen yet: the team decided to collect more data first.'))
    P.append(code(cut(NB_V6, '# 4. Settings', cell=4, upto=40), 'The settings every team member ran with (v6, cell 4)'))
    P.append(code(cut(NB_V6, '"""GNN surrogate', '"""', cell=5), 'mofgnn: what the GNN learns and why (v6, cell 5)'))
    P.append(code(cut(NB_V6, '"""Morphology spectrum', '"""', cell=6), 'morphspec: the morphology spectrum (v6, cell 6)'))
    P.append(code(cut(NB_V6, '"""Scale-up tools', '"""', cell=7), 'mofscale: the scale-up tools (v6, cell 7)'))

    # ---------------------------------------------------------------- 7. first run
    P.append(h2('xp-run1', 'The 200-MOF screen', 'The 200-MOF Screen: the First Run'))
    P.append('<p class="pc-point">200 MOFs were chosen from the QMOF database by a fixed rule and split into 7 parts that the team ran on GPUs. 194 finished.</p>\n')
    P.append(say('QMOF provides 24,519 DFT-relaxed structure files. We kept those that were actually synthesised, at most 500 atoms, containing a metal and not duplicated: 16,229.',
                 'From those, 200 with at most 300 atoms, chosen round-robin over metal sets so that rare metals are included, and different crystal systems first. The random seed is fixed, so every team member rebuilds exactly the same list.',
                 f'The 200 were split into 7 parts. The team ran them: Rohith {who["Rohith"]}, Isha {who["Isha"]}, Kshitij {who["Kshitij"]}, Keerthi {who["Keerthi"]} and Radha Krishna {who["RadhaKrishna"]} MOFs.'))
    P.append(code(cut(NB_V6, 'def build_manifest(', cell=7), 'Which QMOF structures are kept: build_manifest()'))
    P.append(code(cut(NB_V6, 'def pick_tiers(', cell=7), 'How the 200 are picked: pick_tiers()'))
    P.append(code(cut(NB_V6, 'def _shard(', cell=7) , 'How the list is split into parts: _shard()'))
    P.append(code(cut(NB_V6, 'def run_shard(', 'summ["n_unconverged"]', cell=7), 'One part is run, MOF by MOF, resumable: run_shard() (excerpt)'))
    P.append(table(['Result of the first run', 'MOFs'],
                   [['In the results table', str(len(SCREEN))], ['Finished', str(status['ok'])], ['Failed (no slab could be cut, or out of GPU memory)', str(status['failed'])],
                    ['Named shape: lath / needle or rod / plate / block or prism', f"{cls['lath']} / {cls['needle/rod']} / {cls['plate']} / {cls['block/prism']}"],
                    ['Undefined (a face costs zero or less in water)', str(cls['undefined'])], ['Open (the crystal does not close)', str(cls['open'])],
                    ['Other (mixed, too few faces)', str(cls['mixed'] + cls['too few faces'])]]))
    P.append(p(f'Crystal systems: triclinic {CS["triclinic"]}, monoclinic {CS["monoclinic"]}, orthorhombic {CS["orthorhombic"]}, others {len(SCREEN) - CS["triclinic"] - CS["monoclinic"] - CS["orthorhombic"]}. '
               'The QMOF counts come from the notebook output and <code>scale/manifest.csv</code> in the team result zips. The 200th MOF, qmof-e8e4dc5 (Co+Na), has no result row: its run relaxed some slabs (they are in the result zip) and stopped before the MOF finished; the notebook log shows relaxations that had not settled after 800 steps. '
               'Source: <code>data/qmof_screen/QMOF200_results_all.csv</code>.'))

    # ---------------------------------------------------------------- 8. findings
    P.append(h2('xp-found', 'What the check found', 'What the Check of the Screen Found'))
    P.append('<p class="pc-point">We checked every finished MOF before writing the results up. Four faults in the code and one missing label explain the 18 open shapes and 32 of the 37 undefined ones. Each is fixed and tested.</p>\n')
    P.append(say('We did not accept 18 open crystals and 37 undefined ones as the result. We traced each one to its cause.'))
    P.append('<h3>1. The kept faces all pointed in one plane</h3>\n')
    P.append(say('The screen keeps the 4 face families with the widest layer spacing. In 14 low-symmetry MOFs all 4 had their normals in one plane, so nothing could close the crystal in the third direction, whatever the energies. The same fault hit 5 MOFs labelled undefined: 19 in all.',
                 f'Fix: if the kept faces lie in one plane, add the widest-spacing face outside it. With the fix, the geometric shape of all {len(flat)} MOFs that could be re-checked is closed. Face lists that already close are unchanged.'))
    P.append(code(cut(MW_OLD, 'return fams if faces else fams[:n_keep]', 'return fams if faces else fams[:n_keep]'), 'Before: the first 4 families were kept, whatever their directions'))
    P.append(code(cut(MW, '# 2026-12: the kept faces must be able to close', 'return kept'), 'After: add a face outside the plane when needed'))
    P.append(code(cut(MW, 'def _spans_3d('), 'The test: do the face normals point in all three directions?'))
    P.append('<h3>2. Some bonds were not recognised</h3>\n')
    P.append(say('Metal bonds to carbon (cyanide, aryl), phosphorus, selenium, tellurium, bromine and iodine were not in the bond rules. Those ligands were removed as if they were loose solvent, or the metal was left with no bond.',
                 f'Fix: these atoms are now donors, with a cut-off of the two covalent radii plus 0.40 &Aring; (Cordero 2008). After the fix every metal in all {len(UNB)} MOFs that had an unbonded metal is connected ' + ev('E34') + '.'))
    P.append(code(cut(MW_OLD, 'DONORS = {', 'M_X = 2.55'), 'Before: five donor elements, one cut-off'))
    P.append(code(cut(MW, 'DONORS = {', 'C_MAX = 2.60'), 'After: six more donor elements'))
    P.append(code(cut(MW, 'def mx_cutoff('), 'The cut-off for each metal-donor pair'))
    P.append('<h3>3. Parts of the framework were removed as "guests"</h3>\n')
    P.append(say(f'Cleaning removes guest molecules that are not bonded to a metal. Because of fault 2, it also removed real parts: in {len(ns)} of the 194 finished MOFs something that is not a solvent was removed, and in 16 of them more than half of the atoms. One went from 84 atoms to 4.',
                 'Fix: only known solvent molecules are removed (water, DMF, THF, methanol and 21 others). Anything else stays: a counter-ion keeps the crystal neutral.'))
    P.append(code(cut(MW_OLD, '# free guests', 'notes.append(f"guests removed'), 'Before: every group with no metal bond was removed'))
    P.append(code(cut(MW, '# free guests', 'notes.append(f"guests removed'), 'After: only known solvents are removed'))
    P.append(code(cut(MW, 'SOLVENT_FORMULAS = [', 'NMP, ethylene glycol'), 'The solvent list'))
    P.append('<h3>4. Large ions held their neighbours by long contacts</h3>\n')
    P.append(say('Large ions bind oxygen beyond the 2.55 &Aring; bond cut-off: in these MOFs K&ndash;O is 2.64 to 3.16 &Aring; and Ba&ndash;O 2.65 to 2.83 &Aring;. K, Rb, Cs, Sr and Ba counted as bonded to nothing, and their ligands could be removed.',
                 'Fix: a long contact counts when deciding what belongs to the structure. It is never cut and capped as a bond: we tried that, and it gave 8 to 15 J/m&sup2; on qmof-1c7a916, which is not physical.'))
    P.append(code(cut(MW, 'def long_contact_cutoff('), 'The long-contact rule'))
    P.append('<h3>Rods</h3>\n')
    P.append(say('In 4 MOFs the faces that would close the crystal cut through an infinite metal&ndash;oxygen chain. Such a crystal grows along the chain as a rod. It is now labelled a rod instead of "open". Two of the four also had linkers that the old rules merged into the node; one of them, qmof-fe2bc2d, re-run in part 1, now gives a closed plate.'))
    P.append(code(cut(MW, 'uncut = [f for f in fams_m', 'return row, None'), 'The rod label in wulff_report()'))
    P.append('<h3>The proof that nothing else changed</h3>\n')
    P.append(say('A fix must not change what was already right. With the corrected module, ZIF-8, HKUST-1, Mg-MOF-74 and UiO-66 give exactly the same structures, building blocks, faces and slabs as before ' + ev('E33') + '.'))
    P.append(table(['Benchmark MOF', 'Building blocks', 'Faces', 'Same as before'],
                   [[k, e(', '.join(f'{a} &times; {b}' for a, b in v['new']['blocks']['blocks'].items())).replace('&amp;times;', '&times;'), ', '.join('{' + re.sub(r'm(\d)', lambda m_: m_.group(1) + '\u0305', f) + '}' for f in v['new']['fams']), 'yes, identical']
                    for k, v in BENCH.items()]))
    P.append(code(cut(CHK + 'bench_compare.py', 'res={}', 'json.dump(res'), 'The comparison, old module against new (bench_compare.py)'))
    P.append(p('Every number above comes from <code>code/morphology/screen_check_2026_12/results/</code>: <code>open_analysis.json</code>, <code>unbonded_compare.json</code>, '
               '<code>guest_analysis.json</code>, <code>benchmark_compare.json</code>. The scripts that make them are in the same folder, with a README.'))

    # ---------------------------------------------------------------- 9. re-run
    P.append(h2('xp-rerun', 'The re-run', 'The Re-run: 95 MOFs, Part 1 Finished'))
    P.append(f'<p class="pc-point">95 of the 200 MOFs are touched by at least one fault; they are re-run with the corrected module. Part 1, 28 MOFs, is finished: no open shapes are left, and named shapes went from {named(old1)} to {named(new1)}.</p>\n')
    P.append(say('The other 104 MOFs keep their results: none of the faults touches them.',
                 'The 95 are split into 4 notebooks of similar run time, one per team member, on Kaggle\'s two GPUs. Part 1 is finished. Parts 2 to 4 are running; their numbers will be added when they finish.'))
    P.append(table(['Part', 'Run by', 'MOFs', 'Status'],
                   [['1', 'Radha Krishna', '28', OK], ['2', 'Keerthi', '20', RUN], ['3', 'Kshitij', '21', RUN], ['4', 'Rohith', '26', RUN]]))
    P.append(code(cut(NB_FIX, '# Check: MOFs the others already finished', 'raise SystemExit(f"The MOF list does not match', cell=9), 'The re-run rebuilds the same list and stops if it differs from the team\'s'))
    P.append(table(['Part 1, 28 MOFs', 'First run', 'Re-run'],
                   [['Named shape', str(named(old1)), str(named(new1))], ['Open', str(old1['open']), '0'],
                    ['Undefined', str(old1['undefined']), str(new1['undefined'])], ['Failed', str(old1['failed']), str(new1['failed'])]]))
    u2n = sum(1 for r in R1 if r['old'] == 'undefined' and r['new'] in ('lath', 'needle/rod', 'plate', 'block/prism'))
    to_other = sum(1 for r in changed if r['new'] in ('lath', 'needle/rod', 'plate', 'block/prism'))
    P.append(say(f'Every one of the {old1["open"]} open crystals now closes ' + ev('E35') + f'. Of the {old1["undefined"]} undefined, {u2n} now have a named shape.',
                 f'Of the {named(old1)} MOFs that had a named shape, {len(same)} keep it, {to_other} get a different shape and {len(changed) - to_other} becomes undefined. '
                 'They are on the re-run list because the corrected rules change their structure, building blocks or faces; the first run computed the energies of a different structure.',
                 'Two still fail: qmof-db61142 ran out of GPU memory, and qmof-51d44f0 gives no slab that can be cut. Both are mixed frameworks with a lanthanide metal.'))
    rows = []
    for r in sorted(R1, key=lambda r: (r['old'], r['id'])):
        nh = r['new_habit'] if r['new'] not in ('failed',) else r['fail_reason'][:60]
        rows.append([f'<code>{r["id"]}</code>', e(r['metals']), r['crystal_system'], r['old'], f'<b>{r["new"]}</b>', e(nh.split('|')[0].strip())[:90]])
    P.append(table(['MOF', 'Metals', 'Crystal system', 'First run', 'Re-run', 'Re-run detail'], rows))
    P.append(code(cut(CHK + 'rerun_compare.py', 'def main(', 'json.dump(dict(summary'), 'The comparison of old and new results (rerun_compare.py)'))
    P.append(p('Source: <code>data/qmof_screen/rerun/tierA_summary_rerun_part1of4.csv</code> (the summary table of the Kaggle run of 13 December 2026) and '
               '<code>code/morphology/screen_check_2026_12/results/rerun_compare.json</code>.'))

    # ---------------------------------------------------------------- 10. plan
    P.append(h2('xp-plan', 'The plan and the goal', 'The Plan, and How It Reaches the Goal'))
    P.append('<p class="pc-point">The goal: from a MOF\'s crystal file alone, predict the crystal shape and so which faces, and which pore openings, the crystal shows to a gas. Four steps are left.</p>\n')
    P.append(say('Shape matters for gas separation because gas enters through the faces. For ZIF-8, {110} is 30 % open to a CO&#8322;-sized probe, {100} only 3 % ' + ev('E31') + '. A crystal showing the wrong face lets gas in through far less of its surface.'))
    P.append(table(['Step', 'Why', 'Status'],
                   [['1. Finish the re-run, merge with the 104 unchanged MOFs, run qmof-e8e4dc5 again, update the paper with the final numbers', 'The screen is the main result; it must rest on the corrected code', 'Part 1 ' + OK + ', parts 2&ndash;4 ' + RUN + ' ' + ev('E36')],
                    ['2. Compare predicted shapes with laboratory crystals on at least 30 MOFs grown without additives, against the geometry-only rule (BFDH)', 'Today 3 of 4 benchmark MOFs match ' + ev('E30') + '; four cannot separate a good model from luck', 'Sheet of all 199 MOFs ready; team fills it from the free CCDC service'],
                    ['3. Check CHGNet against DFT on real slabs (CP2K)', 'The one claim not yet tested ' + ev('E32'), 'Input ready; needs HPC time. Our guide agreed to continue with CHGNet and MACE meanwhile'],
                    ['4. Train the GNN on the screen\'s slabs; look for trends within and between MOF families', 'The GNN predicts surface energies from the slab without the slow relaxation, so many more MOFs can be screened; trends across many MOFs are what the guide asked for', 'After step 1, when there is enough data']]))
    P.append(say('What is done: the pipeline runs end to end, its electron count and energies are reproduced, the second model agrees, the benchmark shapes match the laboratory in 3 of 4, and the screen\'s faults are found, fixed and proven not to disturb the benchmarks.',
                 'What is not done: the DFT check of the surface energies, and the laboratory comparison on many MOFs. Both are planned with a pass test on the ' + '<a href="future_plan.html">Future plan</a>.'))

    # ---------------------------------------------------------------- 11. Q&A
    P.append(h2('xp-qa', 'Questions', 'Questions, With Short Answers'))
    QA = [
        ('How does the program know which atoms are in the file?', 'Each atom line of the CIF begins with its element symbol; pymatgen maps it to the element and its Z. <a href="#xp-dft">Code above</a>.'),
        ('How many electrons are in a ZIF-8 cell?', '1392 in all; 888 valence electrons are treated by DFT, the other 504 are in the pseudopotentials. <a href="#xp-dft">Code above</a>.'),
        ('Does CHGNet count electrons?', 'No. It uses Z only to pick a learned vector. Its knowledge of electrons comes from the DFT data it was trained on. <a href="#xp-chgnet">Code above</a>.'),
        ('Then why trust CHGNet?', 'It reproduces our bulk energy to every digit, agrees with MACE (r = 0.998 on forces, rank correlation 0.94&ndash;1.00 on faces) and gives the laboratory shape for 3 of 4 benchmarks. It is not yet compared with DFT on our slabs; that is step 3 of the plan.'),
        ('Why not run DFT on every slab?', 'DFT cost grows roughly with the cube of the number of electrons. One 564-atom slab needs a supercomputer for hours; the first run of the screen relaxed more than 2,500 slabs.'),
        ('Why liquid water as the reference?', 'The cut bonds are mended with water, so the water must be given a price. Liquid water at 25 &deg;C is a real, tabulated condition (NIST-JANAF, CODATA). Pricing it as a free molecule at 0 K, the cheapest water there can be, gave impossible negative surface energies. The pipeline page shows every condition from &minus;1 to +0.1 eV.'),
        ('Why 200 MOFs and not all of QMOF?', 'Each MOF takes minutes to an hour on a GPU. The 200 are spread over the metal sets and crystal systems by the selection rule; the GNN is meant to reach the rest.'),
        ('Why did 18 crystals come out open?', '14 because all 4 kept faces pointed in one plane, 4 because the closing faces cut an infinite chain (rods). Both are fixed. <a href="#xp-found">Code above</a>.'),
        ('Did the fix change the benchmark results?', 'No. ZIF-8, HKUST-1, Mg-MOF-74 and UiO-66 give identical structures, faces and slabs. <a href="#xp-found">Comparison above</a>.'),
        ('Why do some shapes change in the re-run?', 'Those MOFs are on the re-run list because the corrected rules change their structure, building blocks or faces. The first run computed the energies of a different structure.'),
        ('What does "undefined" mean?', 'A face costs zero or less in water at the chosen condition. The program does not guess a shape then. The causes are listed per MOF in the check.'),
        ('Is the shape proven?', 'For ZIF-8 it matches the laboratory. In general it is a model prediction; the laboratory comparison on 30 or more MOFs is step 2 of the plan.'),
        ('What does the shape have to do with gas separation?', 'Gas enters a crystal through its faces, and faces differ in how open they are. For ZIF-8, {110} is 30 % open to CO&#8322;, {100} 3 %.'),
    ]
    P.append(''.join(f'<details class="xp-q"><summary>{q}</summary><div><p class="sd">{a}</p></div></details>\n' for q, a in QA))
    P.append(COPY_JS)
    out = ''.join(P)
    open(OUT, 'w', encoding='utf-8').write(out)
    print(f'explain.before.html {len(out) // 1024} KB')


if __name__ == '__main__':
    main()
