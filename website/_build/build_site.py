#!/usr/bin/env python3
"""
build_site.py — splits the original single-page site into a multi-page
documentation portal, without changing a byte of the section content.

WHY A SCRIPT AND NOT HAND-EDITING
The source page carries ~95 KB of reviewed technical prose across 19
sections. Re-typing it into eight files is how content gets silently lost or
subtly altered. This script slices at the <h2> boundaries and re-emits the
slices verbatim, so the only things that change are the shell around them,
the per-page section numbering, and cross-page link targets. The assertions
at the end verify that every section survived and that no anchor dangles.

Run:  python3 _build/build_site.py     (from anywhere)
"""
import re, os, sys, json, html

# Paths are resolved relative to THIS file, not the shell's working directory,
# so the build works from anywhere.
HERE  = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)            # figure_sources.py lives beside this script
SRC   = os.path.join(HERE, 'content_source.html')   # all 19 sections, one file
OUT   = os.path.abspath(os.path.join(HERE, '..'))   # the served folder
FRAG  = os.path.join(HERE, 'fragments')

# ---------------------------------------------------------------------------
# PAGE PLAN
# Sections are grouped by the question a reader is asking, not by the order
# they were written in. `network_page.js` drives both the network and the
# spectrum sections, so those two pages both load it.
# ---------------------------------------------------------------------------
PAGES = [
    dict(file='index.html',        nav='Overview',      sections=[],
         title='Overview',
         desc='What a metal-organic framework is, the question this project asks, and the honest answer so far.'),

    dict(file='explain.html',      nav='Explain the project', sections=[],
         title='The Project, Explained Step by Step With Its Code',
         desc='The whole project in the order to present it: from one crystal file to the 200-MOF screen, what its check found and fixed, the test of the energy model behind it, and the plan. Each step has the result, what to say and the code that produced it.'),

    dict(file='journey.html',      nav='How We Got Here', sections=[],
         title='How We Got Here: The Whole Project in Order',
         desc='From the papers we read to where the project is now: what was built from each, which code and notebooks produced which results, every mistake and its correction, and why each method was chosen over the alternatives.'),

    dict(file='methodology.html',  nav='Methodology',   sections=['problem', 'question', 'why', 'parts', 'implementation', 'roadmap'],
         title='Methodology and Architecture',
         desc='The full workflow, the system architecture, the datasets, the evaluation strategy, and the justification for each choice.'),

    dict(file='decomposition.html', nav='Decomposition', sections=['walkthrough'],
         title='The Decomposition Algorithm',
         desc='The published metal-oxo decomposition, module by module, with the real code beside a live 3D model.'),

    dict(file='network.html',      nav='Network',       sections=['primer', 'graph', 'influence', 'defect', 'fingerprint'],
         title='From Crystal to Network',
         desc='Every graph-theory term defined from scratch, the periodic quotient graph, centrality, defects, and the Laplacian spectrum.'),

    dict(file='spectrum.html',     nav='Spectrum',      sections=['paper-use', 'multifractal', 'paper'],
         title='The Multifractal Spectrum',
         desc='What the parabola on every chart here actually means, the published method we build on, the mathematics, and all 61 real spectra as computed.'),

    dict(file='results.html',      nav='Results',       sections=['band', 'reproduce-band'],
         title='Results: The Band',
         desc='The multifractal band across 77 frameworks, the size confound that killed the pore-size claim, and what survives.'),

    dict(file='learn_shape.html', nav='Learn from zero', sections=[],
         title='Learn From Zero: Crystals, Shapes and Energies',
         desc='Everything needed to follow the shape work, from scratch, with a picture for each idea. Part 1: unit cells, Miller planes, symmetry, how crystals grow, shape rules, measuring shape and periodic graphs. Part 2: surface and cleavage energy, slabs and terminations, where energies come from (force field, CHGNet, DFT), combining two shape methods, the statistics used, finite particles and the software tools.'),


    dict(file='morph_math.html',   nav='Maths',         sections=[],
         title='Phase 2: The Mathematics of Crystal Shape',
         desc='Every rule used by the morphology work stated as a proposition and proved, with each proposition checked numerically in your browser.'),

    dict(file='cif_to_shape.html', nav='CIF to Shape',  sections=[],
         title='From a CIF File to a Crystal Shape',
         desc='Every step from the numbers in a CIF file to the crystal shape, computed in your browser with the full working shown: lattice, metric tensor, centring and point group found from the atoms, structure factors, face spacings, the BFDH rule, the shape built plane by plane, and the map of every shape a cubic crystal can take.'),

    dict(file='morphology.html', nav='Earlier shape methods', sections=[],
         title='Shape Methods Before the Pipeline: Phases 1 to 4',
         desc='The methods that came before the CHGNet pipeline, on one page. Part 1: crystal shapes from the unit cell, with a live shape explorer. Part 2: changing the unit-cell parameters (plates, crystals and rods). Part 3: crystal faces from the periodic graph. Part 4: surface energies from a force field and the Wulff shapes that follow. Part 5: blending the geometric (BFDH) and energetic (Wulff) methods, and why no best weight is claimed.'),





    dict(file='experiment.html',   nav='Experiment',    sections=[],
         title='Experiment, CHGNet and Every Method Compared',
         desc='Real crystals of these MOFs and the conditions they were grown under, the machine-learned (CHGNet) surface energies, the chemistry problems found in the slabs, every shape method scored against experiment, and the pipeline run on CoRE MOF structures.'),

    dict(file='morphology_map.html', nav='Morphology map', sections=[],
         title='The Morphology Map: Models, Conditions and Possible Shapes',
         desc='One map on which every shape a cubic crystal can take has its own region: every model of the project placed on it, laboratory series tested against it, the possible morphologies of a given CIF, the graph measurement read along it, and a check of the team\'s CIF-to-Wulff pipeline.'),

    dict(file='ml_energies.html',  nav='ML energies', sections=[],
         title='Machine-Learned Surface Energies, Water and Negative Values',
         desc="The team's CHGNet pipeline and GNN surrogate (notebook of 14 November): why six faces came out with a negative surface energy, the three causes found, the corrected energies for every MOF, and what changes for the GNN."),

    dict(file='crystal3d.html',    nav='3D crystal', sections=[], immersive=True,
         title='From a CIF to a Crystal, in 3D',
         desc='Scroll to build a MOF crystal from its CIF file, atom by atom: the unit cell, the bonds, the building blocks, the cut of a face, the water caps, the surface energy and the crystal shape, then the 200 MOFs of the screen. Works on any CIF you load.'),

    dict(file='pipeline_code.html', nav='Pipeline code', sections=[],
         title='Inside the Pipeline: From a CIF to a Shape, With the Code',
         desc='Every step of the pipeline on ZIF-8, from the CIF to the crystal shape: the code of each step, a live picture of it and the real numbers. How atoms are recognised and electrons counted, and the energy computed three ways: DFT (theory, our own DFT program and PySCF), CHGNet and MACE.'),

    dict(file='periodic.html',     nav='Screen by metal', sections=[],
         title='The Screen by Metal: 63 Metals, 212 MOFs',
         desc='A periodic table of the QMOF screen: for each of the 63 metals, how many MOFs contain it and how they came out (named shape, undefined, failed); choose a metal to list its MOFs.'),

    dict(file='questions.html',    nav='Panel questions', sections=[],
         title='Questions the Panel Will Ask: Short Answers With Their Evidence',
         desc='The questions a review panel is most likely to ask about the MOF crystal-shape project, each with a short answer and the evidence register entry or page that backs it.'),

    dict(file='compare.html',      nav='Compare two', sections=[],
         title='Two Crystals Side by Side: Any Two CIFs Through the Same Steps',
         desc='Two MOF structures run through the same steps of the pipeline together: building blocks, bonds, face families, the cut, face energies and the crystal shape, lined up row by row.'),

    dict(file='models.html',       nav='Model explorer', sections=[],
         title='Three Energy Models, One Shape? The Model Explorer',
         desc='Every MOF of the second-model run under CHGNet, MACE-MP-0 and uMOF-MH: its crystal shape morphing between the models, where the shape classes go, and every face energy under two models.'),

    dict(file='advisor.html',      nav='Shape advisor', sections=[],
         title='The MOF Shape Advisor: Ten MOFs, Steering and Gas Access',
         desc='For ten MOFs: the shape predicted from the structure alone, what laboratories saw, how far each face must be stabilised to change the shape, what each shape exposes to CO2 and N2, and the structure-only steps run on all 138 dataset structures.'),

    dict(file='bridge.html',       nav='Why Shape', sections=[],
         title='Why Shape Matters, and How the Two Halves Connect',
         desc='Why the project changes the shape of MOFs, how the earlier spectrum-based classification relates to morphology, a new test of whether the spectrum sees particle shape, and how the first half can be reused.'),

    dict(file='relation.html',     nav='Spectrum ↔ Shape', sections=[],
         title='Spectrum and Crystal Shape: Testing the Relation',
         desc='Four calculations that test whether the spectrum width of the first half of the project, and the related mass-radius dimension profile, carry information about the crystal shapes predicted in the second half.'),

    dict(file='lessons.html',      nav='Mistakes',      sections=[],
         title='What We Got Wrong and How We Fixed It',
         desc='Every mistake made so far, in plain words and in technical words: what we did, why we chose it, why it was wrong, and what we did to fix it.'),

    dict(file='code.html',         nav='Source',        sections=['source'],
         title='Every Line of Source Code',
         desc='Every source file of the project, readable in the browser with no download and no web server.'),

    dict(file='resources.html',    nav='Resources',     sections=[],
         title='Resources: Paper, Reports, Notebooks and Data',
         desc='The team paper, the reports and slides, every notebook (in the repository and in Google Colab), the datasets, the certifications and a map of the repository.'),

    dict(file='references.html',   nav='References',    sections=['references'],
         title='References',
         desc='Every paper, dataset and tool this project builds on.'),

    dict(file='evidence.html',     nav='Evidence',      sections=[],
         title='Evidence Register: What Backs Each Claim',
         desc='Every claim on the pipeline page with its source, the line of code that does it, the number our run produced, and the test that checks it. Each claim is labelled by how far the evidence goes.'),

    dict(file='future_plan.html', nav='Status and plan', sections=[],
         title='Status and Plan: Where the Project Stands and How the Team Will Close Each Open Question',
         desc='What is done, what is open and where every deliverable lives, then six items, each with its goal, the reason, the method, what counts as a pass, what it needs and a time estimate. Every item settles a claim in the Evidence register.'),

    dict(file='glossary.html',     nav='Glossary',      sections=[],
         title='Glossary',
         desc='Every term and symbol used anywhere on this site, defined from first principles and ordered so each one only depends on earlier ones.'),

]

# Which engine scripts each page needs. Loading only what a page uses keeps
# code_sources.js (a large embedded source bundle) off the seven pages that
# do not have a code browser on them.
SCRIPTS = {
    'index.html':         ['default_cif_data.js', 'mof_decompose.js', 'mof_network.js', 'overview_page.js'],
    'explain.html':       ['mof_morphology.js', 'xp_page.js', 'model_morph_data.js', 'crystal_views.js'],
    'journey.html':       [],
    'methodology.html':   ['default_cif_data.js', 'mof_decompose.js', 'mof_network.js', 'overview_page.js'],
    'decomposition.html': ['THREE', 'mof_decompose.js', 'mof_render.js', 'mof_stages.js', 'mof_controls.js',
                           'default_cif_data.js', 'pipeline_walkthrough.js', 'app.js'],
    'network.html':       ['THREE', 'mof_decompose.js', 'mof_render.js', 'mof_network.js',
                           'mof_multifractal.js', 'default_cif_data.js', 'network_page.js'],
    'spectrum.html':      ['mof_decompose.js', 'mof_network.js', 'mof_multifractal.js',
                           'default_cif_data.js', 'network_page.js'],
    'results.html':       ['band_data.js', 'band_page.js',
                           'real_band_data.js', 'real_band_page.js'],
    'learn_shape.html':   [],
    'morph_math.html':    ['mof_morphology.js', 'mof_deform.js', 'morph_math_page.js'],
    'cif_to_shape.html':  ['face_card.js', 'default_cif_data.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'general_shape_data.js', 'cif_shape_data.js', 'cif_shape_page.js'],
    'morphology.html':    ['face_card.js', 'mof_morphology.js', 'morphology_page.js', 'mof_deform.js', 'deform_page.js', 'phase3_data.js', 'graph_faces_page.js'],
    'experiment.html':    [],
    'morphology_map.html': [],
    'ml_energies.html':   [],
    'crystal3d.html':     ['THREE', 'mof_decompose.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'crystal3d_core.js', 'crystal3d_data.js',
                           'screen_shapes.js', 'crystal3d.js'],
    'pipeline_code.html': ['pipeline_code_data.js', 'pipeline_code_page.js'],
    'questions.html':     [],
    'compare.html':       ['THREE', 'mof_decompose.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'crystal3d_core.js', 'crystal3d_data.js',
                           'compare.js'],
    'periodic.html':      ['periodic_data.js', 'periodic.js'],
    'models.html':        ['THREE', 'mof_decompose.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'crystal3d_core.js',
                           'model_explorer_data.js', 'models.js'],
    'advisor.html':       ['face_card.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'advisor_data.js', 'advisor_page.js'],
    'bridge.html':        [],
    'relation.html':      [],
    'lessons.html':       [],
    'code.html':          ['code_sources.js', 'code_viewer.js', 'single_page.js'],
    'resources.html':     [],
    'references.html':    [],
    'evidence.html':      [],
    'future_plan.html':   [],
    'glossary.html':      [],
}

# The contents rail groups the pages into the parts a reader moves through. Each entry is
# (file, label in the rail). The labels are longer and plainer than the old one-word menu.
PARTS = [
    ('Start', [('index.html', 'Overview'), ('explain.html', 'The project explained, with code'), ('journey.html', 'How we got here'),
               ('methodology.html', 'Methodology'), ('questions.html', 'Questions the panel will ask')]),
    ('Part I. Graphs and the spectrum', [('decomposition.html', 'Decomposition'),
               ('network.html', 'From crystal to network'), ('spectrum.html', 'The multifractal spectrum'),
               ('results.html', 'Results: the band')]),
    ('Part II. Crystal shape', [('bridge.html', 'Why crystal shape'), ('learn_shape.html', 'Learn from zero'),
               ('morph_math.html', 'The mathematics'),
               ('cif_to_shape.html', 'From a CIF to a shape'), ('crystal3d.html', 'From a CIF to a crystal, in 3D'), ('compare.html', 'Two crystals side by side'), ('morphology.html', 'Earlier shape methods'),
               ('experiment.html', 'Against experiment'), ('morphology_map.html', 'The morphology map'),
               ('ml_energies.html', 'ML energies and water'), ('models.html', 'Three models, one shape?'), ('periodic.html', 'The screen by metal'), ('pipeline_code.html', 'The pipeline, with its code'), ('advisor.html', 'The shape advisor')]),
    ('Connecting the two parts', [('relation.html', 'Spectrum and shape')]),
    ('Reference', [('lessons.html', 'Mistakes and fixes'), ('code.html', 'Source code'),
               ('resources.html', 'Resources'), ('references.html', 'References'),
               ('evidence.html', 'Evidence register'), ('future_plan.html', 'Status and plan'), ('glossary.html', 'Glossary')]),
]
# The reading order is the order of PARTS: sort PAGES to match, so chapter numbers and the
# Previous/Next links follow the sidebar.
_ORDER = [f for _, items in PARTS for f, _ in items]
PAGES.sort(key=lambda p: _ORDER.index(p['file']))

# Pages outside the numbered reading sequence.
REFERENCE = ('lessons.html', 'code.html', 'resources.html', 'references.html', 'evidence.html', 'future_plan.html', 'glossary.html')

# Pages merged into another (December 2026): their fragments are appended to the survivor, each under a part
# divider whose id is the old page's name, and the old file becomes a short page that forwards to it.
MERGED = {
    'learn_shape.html': [('learn_energy', 'Part 2', 'Energies, statistics and tools')],
    'morphology.html':  [('deform', 'Part 2', 'Changing the unit cell: plates, crystals and rods'),
                         ('graph_faces', 'Part 3', 'Crystal faces from the periodic graph'),
                         ('surface_energy', 'Part 4', 'Surface energies from a force field'),
                         ('hybrid', 'Part 5', 'Blending BFDH and Wulff')],
    'future_plan.html': [('team', 'Part 2', 'Progress and deliverables')],
}
MOVED = {f'{old}.html': new for new, parts in MERGED.items() for old, _, _ in parts}


def forward_links(html):
    """Point every link to a merged page at its survivor: old.html#x -> new.html#x, old.html -> new.html#old."""
    def repl(m):
        old, frag = m.group(1), m.group(2)
        new = MOVED[old]
        return f'href="{new}#{frag}"' if frag else f'href="{new}#{old[:-5]}"'
    return re.sub(r'href="(' + '|'.join(re.escape(k) for k in MOVED) + r')(?:#([^"]*))?"', repl, html)


def stub(old, new):
    anchor = old[:-5]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Moved</title>
<meta http-equiv="refresh" content="0; url={new}#{anchor}"><link rel="canonical" href="{new}#{anchor}">
<script>location.replace('{new}' + (location.hash || '#{anchor}'));</script></head>
<body><p>This page is now part of <a href="{new}#{anchor}">{new}</a>.</p></body></html>
"""


# Short labels used when a cross-page link's visible text said "Section 7".
LABELS = {
    'problem': 'the problem', 'question': 'the question', 'why': 'why this path',
    'parts': 'what we built', 'implementation': 'the implementation map',
    'roadmap': 'the roadmap', 'walkthrough': 'the pipeline walkthrough',
    'primer': 'the graph primer', 'graph': 'building the network',
    'influence': 'influential blocks', 'defect': 'defects',
    'fingerprint': 'the Laplacian fingerprint', 'multifractal': 'the spectrum',
    'paper': 'box-growing', 'band': 'the band', 'reproduce-band': 'reproducing the band',
    'realband': 'the synthesised-MOF comparison', 'references': 'the references',
    'source': 'the source code',
}


def slice_sections(src):
    """Cut the source page into {id: html} at the <h2> boundaries."""
    body = src[src.index('<body>'):]
    pat = re.compile(r'<h2 class="(?:st|section-title)" id="([a-z-]+)">')
    marks = list(pat.finditer(body))
    if not marks:
        sys.exit('no sections found — has the source markup changed?')
    end = body.index('  <footer>') if '  <footer>' in body else len(body)
    out = {}
    for i, m in enumerate(marks):
        stop = marks[i + 1].start() if i + 1 < len(marks) else end
        out[m.group(1)] = body[m.start():stop].rstrip() + '\n'
    return out


def renumber(chunk, n):
    """Rewrite the section's display number for its position on the new page."""
    chunk = re.sub(r'(<span class="stitle-num">)\d+(</span>)', rf'\g<1>{n}\g<2>', chunk, count=1)
    chunk = re.sub(r'(<span class="n">)\d+(</span>)',          rf'\g<1>{n}\g<2>', chunk, count=1)
    return chunk


def fix_links(chunk, home, where):
    """Point every anchor at the page that now owns its target."""
    def repl(m):
        tid, attrs, text = m.group(1), m.group(2), m.group(3)
        if tid not in where:
            return m.group(0)                       # unknown id — leave untouched
        page = where[tid]
        href = f'#{tid}' if page == home else f'{page}#{tid}'
        # "Section 7" was a number into the old single page and is now wrong.
        if re.fullmatch(r'\s*Section\s+\d+\s*', re.sub(r'<[^>]+>', '', text)):
            text = LABELS.get(tid, text)
        return f'<a href="{href}"{attrs}>{text}</a>'
    return re.sub(r'<a href="#([a-z-]+)"([^>]*)>(.*?)</a>', repl, chunk, flags=re.S)


THEME_INIT = (
    '<script>(function(){try{var t=localStorage.getItem("mof-theme");'
    'if(!t)t="light";'
    'document.documentElement.setAttribute("data-theme",t);}catch(e){}})();</script>'
)


def script_tags(names):
    out = []
    for n in names:
        if n == 'THREE':
            # Local copy first so a fresh clone works with no network at all;
            # the CDN is only a fallback if the vendored file is missing.
            out.append('<script src="three.min.js"></script>\n'
                       '<script>if(!window.THREE){document.write('
                       '\'<script src="https:\\/\\/cdnjs.cloudflare.com\\/ajax\\/libs\\/three.js'
                       '\\/r128\\/three.min.js"><\\/script>\');}</script>')
        else:
            out.append(f'<script src="{n}"></script>')
    return '\n'.join(out)


def sidebar(page):
    """The contents rail: every page, grouped into parts, the reading steps numbered."""
    steps = [p['file'] for p in PAGES if p['file'] not in REFERENCE]
    files = [f for _, items in PARTS for f, _ in items]
    assert sorted(files) == sorted(p['file'] for p in PAGES), 'PARTS must list every page exactly once'
    out = []
    for part, items in PARTS:
        lis = []
        for f, label in items:
            cur = ' aria-current="page"' if f == page['file'] else ''
            num = f'<span class="nav-n">{steps.index(f) + 1}</span>' if f in steps else '<span class="nav-n"></span>'
            lis.append(f'        <li><a href="{f}"{cur}>{num}<span class="nav-t">{label}</span></a></li>')
        out.append(f'      <div class="nav-part">\n        <p class="nav-part-title">{part}</p>\n'
                   f'        <ol>\n' + '\n'.join(lis) + '\n        </ol>\n      </div>')
    return '\n'.join(out)


def shared(html):
    """Text that appears on more than one page lives once, in fragments/shared/<name>.html, and is put in place
    of the marker <!-- shared:<name> --> in each page's fragment."""
    def put(m):
        f = os.path.join(FRAG, 'shared', m.group(1) + '.html')
        if not os.path.exists(f):
            sys.exit(f'shared fragment missing: {f}')
        return open(f, encoding='utf-8').read().strip()
    return re.sub(r'<!-- shared:([a-z0-9_-]+) -->', put, html)


def body_block(page, idx, body_html, masthead_html, prev_a, next_a):
    """The page column: masthead, text and on-this-page list; an immersive page fills the column itself."""
    nav = f'<nav class="page-nav" aria-label="Previous and next page">{prev_a}{next_a}</nav>'
    if page.get('immersive'):
        return f'<main id="main">\n{body_html}\n<div class="container">{step_of(idx)}{nav}</div>\n</main>'
    return (f'{masthead_html}\n    <div class="container">\n      <div class="with-toc">\n        <main id="main">\n'
            f'{body_html}\n          {nav}\n        </main>\n'
            f'        <aside id="toc" class="toc" aria-label="On this page"></aside>\n      </div>\n    </div>')


def shell(page, idx, body_html, masthead_html):
    prev_a = next_a = ''
    if idx > 0:
        p = PAGES[idx - 1]
        prev_a = (f'<a class="prev" href="{p["file"]}"><div class="dir">Previous</div>'
                  f'<div class="ttl">{p["title"]}</div></a>')
    if idx < len(PAGES) - 1:
        p = PAGES[idx + 1]
        next_a = (f'<a class="next" href="{p["file"]}"><div class="dir">Next</div>'
                  f'<div class="ttl">{p["title"]}</div></a>')

    # team members are named only on the Overview page
    author_meta = ('<meta name="author" content="P. M. Radha Krishna, P. Kshitij Varma, G. Rohith Abhinav, J. Keerthi Sree, Isha Sri Prakash">\n'
                   if page['file'] == 'index.html' else '')
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page['title']} &middot; MOF Graphs and Crystal Morphology</title>
<meta name="description" content="{html.escape(page['desc'], quote=True)}">
{author_meta}<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Crect x='3' y='3' width='18' height='18' rx='3' fill='%2324459a'/%3E%3Cpath d='M8 16V8l4 5 4-5v8' fill='none' stroke='white' stroke-width='2' stroke-linejoin='round'/%3E%3C/svg%3E">
<link rel="preload" href="assets/fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
{THEME_INIT}
<link rel="stylesheet" href="assets/tokens.css">
<link rel="stylesheet" href="assets/base.css">
<link rel="stylesheet" href="assets/design.css">
<link rel="stylesheet" href="assets/study.css">
{'<link rel="stylesheet" href="assets/crystal3d.css">' + chr(10) if page.get('immersive') else ''}</head>
<body{' class="immersive"' if page.get('immersive') else ''}>

<a class="skip-link" href="#main">Skip to content</a>

<header class="site-header">
  <button class="nav-toggle" id="nav-toggle" type="button" aria-label="Contents" aria-controls="sidebar" aria-expanded="false">
    <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5.5h14M3 10h14M3 14.5h9" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>
    <span>Contents</span>
  </button>
  <a class="brand" href="index.html" aria-label="MOF Graphs and Crystal Morphology: home"><span class="b-full" aria-hidden="true">MOF Graphs and Crystal Morphology</span><span class="b-short" aria-hidden="true">MOF Crystal Morphology</span></a>
  <div class="header-tools">
    <button id="search-btn" class="search-btn" type="button" aria-label="Search every page (shortcut: /)">
      <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12.6 12.6 17 17" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
      <span>Search</span><kbd>/</kbd>
    </button>
    <button id="theme-btn" class="icon-btn" type="button" aria-label="Toggle colour theme"></button>
  </div>
</header>

<div class="layout">
  <aside class="sidebar" id="sidebar" aria-label="Contents">
    <nav class="site-nav" aria-label="All pages">
{sidebar(page)}
    </nav>
  </aside>
  <div class="sidebar-scrim" id="sidebar-scrim" hidden></div>

  <div class="page-col">
{body_block(page, idx, body_html, masthead_html, prev_a, next_a)}

    <footer class="site-footer">
      <div class="container">
        The network, spectrum and shape-explorer numbers are computed in your browser from the CIF
        files when the page loads; the other pages are generated from the result files of the Python
        code by <code>website/_build/</code>, and the test suites in <code>website/tests/</code> check every
        page against those files. Each figure names the script that produced it.
        23CSE498 Final Year Project, Amrita Vishwa Vidyapeetham, Coimbatore.
        <a href="https://github.com/Radha-Krishna-19/fyp">Source repository</a>
      </div>
    </footer>
  </div>
</div>

<script src="assets/palette.js"></script>
<script src="assets/glossary-data.js"></script>
<script src="assets/glossary.js"></script>
<script src="assets/site.js"></script>
<script src="assets/search.js"></script>
{script_tags(SCRIPTS[page['file']])}
</body>
</html>
"""


def read_minutes(body_html):
    """Reading time at 200 words a minute; code listings, scripts and styles are not counted."""
    t = re.sub(r'<(script|style|pre)\b.*?</\1>', ' ', body_html, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    return max(1, round(len(html.unescape(t).split()) / 200))


def step_of(idx, minutes=None):
    """Where this page sits: its part, and its place in the reading sequence."""
    here = PAGES[idx]['file']
    rt = f' <span class="read-time">About {minutes} min to read.</span>' if minutes else ''
    part = next(name for name, items in PARTS if here in [f for f, _ in items])
    steps = [p for p in PAGES if p['file'] not in REFERENCE]
    names = [p['file'] for p in steps]
    if here not in names:
        return f'<div class="place ref">{part}. Reference material, outside the reading sequence.{rt}</div>'
    n = names.index(here) + 1
    return f'<div class="place">{part}. Chapter {n} of {len(steps)}.{rt}</div>'


def masthead(page, idx, extra='', minutes=None):
    return f"""<div class="masthead">
  <div class="container">
{step_of(idx, minutes)}
    <h1>{page['title']}</h1>
    <p class="lead">{page['desc']}</p>
{extra}  </div>
</div>
"""


def add_figure_sources(html, page):
    """Add a Source line (script and data) under every figure image that has none."""
    from figure_sources import FIGURE_SOURCES, source_line
    def repl(m):
        fig = m.group(0)
        if 'class="provenance' in fig:
            return fig
        srcs = re.findall(r'<img[^>]*src="(figures/[^"]+)"', fig)
        if not srcs:
            return fig
        missing = [x for x in srcs if x not in FIGURE_SOURCES]
        if missing:
            sys.exit(f'{page}: no source recorded for {missing} in _build/figure_sources.py')
        lines = ''.join(source_line(x) for x in dict.fromkeys(srcs))
        return fig.replace('</figure>', lines + '</figure>')
    out, pos = [], 0
    for m in re.finditer(r'<figure\b.*?</figure>', html, flags=re.S):
        out.append(html[pos:m.start()])
        following = html[m.end():m.end() + 300]
        out.append(m.group(0) if 'class="provenance' in following.split('<figure')[0] else repl(m))
        pos = m.end()
    out.append(html[pos:])
    return ''.join(out)


def main():
    src = open(SRC, encoding='utf-8').read()
    sec = slice_sections(src)
    where = {}
    for p in PAGES:
        for s in p['sections']:
            where[s] = p['file']

    missing = [s for p in PAGES for s in p['sections'] if s not in sec]
    if missing:
        sys.exit(f'sections in the plan but not in the source: {missing}')
    orphan = [s for s in sec if s not in where]
    if orphan:
        sys.exit(f'sections in the source but not placed on any page: {orphan}')

    # Hand-authored additions live as plain HTML fragments in _fragments/ so
    # they can be edited as HTML rather than as escaped strings inside JSON.
    # <page>.<slot>.html is picked up automatically; slots are masthead,
    # before and after.
    import build_evidence           # writes fragments/evidence.before.html; stops on a broken code reference
    build_evidence.write()
    import build_explain_fragment   # writes fragments/explain.before.html; stops if a result file disagrees with the text
    build_explain_fragment.main()
    extras = {}
    for p in PAGES:
        stem = p['file'].replace('.html', '')
        for slot in ('masthead', 'before', 'after'):
            frag = os.path.join(FRAG, f'{stem}.{slot}.html')
            if os.path.exists(frag):
                extras.setdefault(p['file'], {})[slot] = shared(open(frag, encoding='utf-8').read())
        for old, part, title in MERGED.get(p['file'], []):
            add = ''.join(open(os.path.join(FRAG, f'{old}.{slot}.html'), encoding='utf-8').read()
                          for slot in ('before', 'after') if os.path.exists(os.path.join(FRAG, f'{old}.{slot}.html')))
            div = f'<div class="part-divider no-gloss" id="{old}"><span>{part}</span>{title}</div>\n'
            # inside a combined page the former page's opening section introduces a part, not the page,
            # and its entry in the on-this-page list names the part
            add = add.replace('What This Page Does', 'What This Part Does').replace('This page adds', 'This part adds')
            add = re.sub(r'data-toc="[^"]*"', f'data-toc="{part}: {title.split(":")[0]}"', add, count=1)
            if not extras.get(p['file'], {}).get('before') and not add:
                continue
            extras.setdefault(p['file'], {})
            extras[p['file']]['after'] = extras[p['file']].get('after', '') + div + add
        if MERGED.get(p['file']):
            first = '<div class="part-divider no-gloss" id="part-1"><span>Part 1</span>' + {'learn_shape.html': 'Crystals and their shapes', 'morphology.html': 'Crystal shapes from the unit cell',
                     'future_plan.html': 'Where we stand and the plan'}[p['file']] + '</div>\n'
            extras[p['file']]['before'] = first + extras[p['file']].get('before', '')

    for i, p in enumerate(PAGES):
        parts = []
        if extras.get(p['file'], {}).get('before'):
            parts.append(extras[p['file']]['before'])
        for n, sid in enumerate(p['sections'], 1):
            parts.append(fix_links(renumber(sec[sid], n), p['file'], where))
        if extras.get(p['file'], {}).get('after'):
            parts.append(extras[p['file']]['after'])

        # Number the sections in the order they finally appear on the page.
        # Doing it here rather than per-slice means hand-written fragments and
        # sliced sections are numbered by one rule, so a fragment inserted
        # between two sections cannot desynchronise the sequence.
        assembled = '\n'.join(parts)
        counter = [0]
        def bump(m):
            counter[0] += 1
            return f'{m.group(1)}{counter[0]}{m.group(2)}'
        assembled = re.sub(r'(<span class="(?:stitle-num|n)">)\d+(</span>)', bump, assembled)

        assembled = add_figure_sources(assembled, p['file'])

        from reading_guides import guide_html
        head_extra = extras.get(p['file'], {}).get('masthead', '') + guide_html(p['file'])
        out = forward_links(shell(p, i, assembled, masthead(p, i, head_extra, read_minutes(assembled))))
        open(os.path.join(OUT, p['file']), 'w', encoding='utf-8').write(out)
        print(f'{p["file"]:20s} {len(out)//1024:4d} KB  {len(p["sections"])} sections')

    for old, new in MOVED.items():
        open(os.path.join(OUT, old), 'w', encoding='utf-8').write(stub(old, new))
    import build_search_index       # writes assets/search-index.js from the pages just written
    build_search_index.write(PAGES)
    print(f'\n{len(PAGES)} pages, all {len(sec)} source sections placed.')


if __name__ == '__main__':
    main()
