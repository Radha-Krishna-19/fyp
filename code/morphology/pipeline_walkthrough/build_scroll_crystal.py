"""
build_scroll_crystal.py - data and still images for the scroll-driven ZIF-8 crystal on the page
"The pipeline, with its code" (website/pipeline_code.html).

The crystal follows the page in seven states, each built from data the pipeline itself produced for ZIF-8:

  1. the unit cell and its atoms, as read from the CIF           S.atoms, S.lattice
  2. the bonds the pipeline found (the periodic graph)            S.bonds
  3. the building blocks: zinc nodes and imidazolate linkers      S.blocks
  4. one face family, {110}, as a cutting plane through the cell  F.families
  5. the {110} slab, with its water caps                          F.slab (healed)
  6. the surface energy of each family, as planes at distance gamma   T.g_liq, F.families
  7. the Wulff crystal those planes enclose                       the same, intersected

S, F and T are the sections of website/pipeline_code_data.js, written by build_page_data.py from the ZIF-8 CIF and the
pipeline (mofwulff.py). The surface energies are the relaxed CHGNet values at liquid water. The Wulff shape is the
intersection of the half-spaces n.x <= gamma over every member face of every family (scipy HalfspaceIntersection),
the same construction as mofwulff.wulff; the script checks that {110} covers the whole surface, as the pipeline found.

Outputs:
  website/scroll_crystal_data.js                 the seven states, for website/crystal_views.js
  website/_build/fragments/pipeline_code.before.html   a still image with its description at each of the seven steps
                                                 (between <!-- sc-still k --> markers, replaced on every run)
  website/figures/scroll_crystal/stage_<k>.png   one still per state (phones, reduced motion, no JavaScript)
Usage:  python code/morphology/pipeline_walkthrough/build_scroll_crystal.py
"""
import json, os
import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WEB = os.path.join(REPO, 'website')
SRC = 'website/pipeline_code_data.js (written by code/morphology/pipeline_walkthrough/build_page_data.py)'
EL = {'Zn': '#b91c1c', 'N': '#1d4ed8', 'C': '#475569', 'H': '#cbd5e1', 'O': '#b45309'}            # the site's element colours (tokens.css)
FACE = {'{110}': '#047857', '{100}': '#1d4ed8', '{111}': '#b91c1c'}       # the face colours of the site's ZIF-8 figures
NODE, LINK, WATER = '#b91c1c', '#1d4ed8', '#b45309'


def load():
    s = open(os.path.join(WEB, 'pipeline_code_data.js'), encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])


def wulff(families, gamma):
    normals, dist, fam = [], [], []
    for f in families:
        g = gamma[f['name'].strip('{}')]
        for m in f['members']:
            n = np.array(m, float); n /= np.linalg.norm(n)
            normals.append(n); dist.append(g); fam.append(f['name'])
    A = np.array(normals); b = np.array(dist)
    hs = HalfspaceIntersection(np.hstack([A, -b[:, None]]), np.zeros(3))
    V = hs.intersections
    faces, area = [], {}
    for n, dd, name in zip(A, b, fam):
        on = V[np.abs(V @ n - dd) < 1e-6 * max(1, dd)]
        if len(on) < 3:
            continue
        c = on.mean(0); u = on[0] - c; u /= np.linalg.norm(u); w = np.cross(n, u)
        on = on[np.argsort(np.arctan2((on - c) @ w, (on - c) @ u))]
        a = 0.5 * np.linalg.norm(sum(np.cross(on[i], on[(i + 1) % len(on)]) for i in range(len(on))))
        if a < 1e-9:
            continue
        faces.append(dict(k=name, n=np.round(n, 4).tolist(), d=round(float(dd), 5), p=np.round(on, 5).tolist()))
        area[name] = area.get(name, 0) + a
    tot = sum(area.values())
    return faces, {k: round(v / tot, 3) for k, v in area.items()}


def main():
    D = load(); S, F, T = D['S'], D['F'], D['T']
    L = np.array(S['lattice']['matrix'])
    cart = np.array(S['atoms']['cart']); sym = S['atoms']['sym']
    block = ['node' if any(i in b['atoms'] for b in S['blocks'] if b['kind'] == 'node') else 'linker' for i in range(len(sym))]
    kind = {}
    for b in S['blocks']:
        for i in b['atoms']:
            kind[i] = b['kind']
    bonds = []
    for i, j, d, k, img in S['bonds']:
        pj = cart[j] + np.array(img) @ L
        bonds.append([round(float(x), 3) for x in list(cart[i]) + list(pj)])
    corners = np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)]) @ L
    edges = [[i, j] for i in range(8) for j in range(i + 1, 8) if bin(i ^ j).count('1') == 1]
    a = L[0][0]
    plane = [[a, 0, 0], [0, a, 0], [0, a, a], [a, 0, a]]          # x + y = a: a {110} plane through the cell
    sl = F['slab']
    hsym = sl['healed_sym']; hcart = np.array(sl['healed_cart']); nbulk = int(float(sl['n_atoms']))
    nrm = np.array(sl['lattice'][2], float); nrm /= np.linalg.norm(nrm)          # the stacking direction of the slab
    ax1 = np.array(sl['lattice'][0], float); ax1 -= (ax1 @ nrm) * nrm; ax1 /= np.linalg.norm(ax1)
    Rm = np.array([ax1, np.cross(nrm, ax1), nrm])                                    # rows: new x, y, z (z = surface normal)
    hcart = (hcart - hcart.mean(0)) @ Rm.T
    # show the slab as the sheet it is: repeat it along its two in-plane lattice vectors and keep a square window
    # 30 A wide, so the water caps sit on the top and bottom surfaces of a flat sheet (one cell alone is a sheared block)
    va, vb = np.array(sl['lattice'][0], float) @ Rm.T, np.array(sl['lattice'][1], float) @ Rm.T
    tiled, tsym, twat = [], [], []
    for i in (-2, -1, 0, 1, 2):
        for j in (-2, -1, 0, 1, 2):
            sh = i * va + j * vb
            for k, (p_, e_) in enumerate(zip(hcart, hsym)):
                q = p_ + sh
                if abs(q[0]) <= 15 and abs(q[1]) <= 15:
                    tiled.append(q); tsym.append(e_); twat.append(k >= nbulk)
    hcart, hsym = np.array(tiled), tsym
    water_idx = [k for k, w_ in enumerate(twat) if w_]
    fams = F['families']
    faces, frac = wulff(fams, T['g_liq'])
    planes = []                                                     # every member plane of every family, touching the crystal or not
    for f in fams:
        for m in f['members']:
            n = np.array(m, float); n /= np.linalg.norm(n)
            planes.append(dict(k=f['name'], n=np.round(n, 4).tolist(), d=round(float(T['g_liq'][f['name'].strip('{}')]), 5)))
    assert frac.get('{110}', 0) > 0.99, frac                       # the pipeline's ZIF-8 result: {110} 100 %
    g = T['g_liq']
    cell_c = corners.mean(0)
    states = [
        dict(key='cell', anchor='pc-cif', title='The unit cell, as read from the CIF',
             text=f'{len(sym)} atoms in one cubic cell {a:.3f} Å on a side: zinc (red), nitrogen (blue), carbon (grey), hydrogen (light grey).',
             source='S.atoms, S.lattice'),
        dict(key='bonds', anchor='pc-bonds', title='The bonds: a periodic graph',
             text=f'{len(bonds)} bonds found by the pipeline\'s rules; every zinc has four nitrogen neighbours at 1.987 Å. Bonds that leave the cell continue into the next one.',
             source='S.bonds'),
        dict(key='blocks', anchor='blkFig', title='The building blocks',
             text=f'Removing the metal–linker bonds leaves {sum(1 for b in S["blocks"] if b["kind"] == "node")} zinc nodes (red) and {sum(1 for b in S["blocks"] if b["kind"] == "linker")} imidazolate linkers (blue). A cut may separate blocks, never break one.',
             source='S.blocks'),
        dict(key='plane', anchor='pc-faces', title='One face family: {110}',
             text=f'The {{110}} plane through the cell. Its family has the widest spacing, d = {fams[0]["d_hkl"]:.2f} Å, so it is the first face the pipeline cuts.',
             source='F.families'),
        dict(key='slab', anchor='pc-slab', title='The {110} slab, with water caps',
             text=f'Whole blocks stacked into a sheet {float(sl["thickness"]):.1f} Å thick, {nbulk} atoms per repeat (shown: a 30 Å square of the sheet). The cut broke {sum(eval(sl["broken_tot"]).values()) if isinstance(sl["broken_tot"], str) else sum(sl["broken_tot"].values())} zinc–nitrogen bonds per repeat; each is closed by water split in two (amber: water, {int(float(sl["n_water"]))} molecules per repeat).',
             source='F.slab'),
        dict(key='planes', anchor='pc-gamma', title='The surface energies, as planes',
             text=f'Each face family becomes planes at a distance from the centre equal to its surface energy (CHGNet, relaxed, liquid water): {{110}} {g["110"]:.3f}, {{111}} {g["111"]:.3f}, {{100}} {g["100"]:.3f} J/m².',
             source='T.g_liq'),
        dict(key='wulff', anchor='pc-wulff', title='The Wulff crystal',
             text='The space inside all the planes is the crystal. {110} is the cheapest face, so it closes the crystal alone: a rhombic dodecahedron, the shape ZIF-8 grows in the laboratory.',
             source='T.g_liq, F.families; Wulff construction'),
    ]
    data = dict(source=SRC, states=states,
                cell=dict(atoms=np.round(cart, 3).tolist(), el=sym, block=[kind.get(i, 'linker') for i in range(len(sym))],
                          bonds=bonds, corners=np.round(corners, 3).tolist(), edges=edges, plane=plane, center=np.round(cell_c, 3).tolist()),
                slab=dict(atoms=np.round(hcart, 3).tolist(), el=hsym, water=water_idx, n_cell=nbulk),
                wulff=dict(faces=faces, planes=planes, frac={k: float(v) for k, v in frac.items()}, gamma=g),
                colors=dict(el=EL, face=FACE, node=NODE, linker=LINK, water=WATER))
    with open(os.path.join(WEB, 'scroll_crystal_data.js'), 'w', encoding='utf-8') as fh:
        fh.write('/* written by code/morphology/pipeline_walkthrough/build_scroll_crystal.py from ' + SRC + '; do not edit by hand */\n')
        fh.write('window.SCROLL_CRYSTAL = ' + json.dumps(data, separators=(',', ':')) + ';\n')
    stills(data)
    place_stills(states)
    print('states', len(states), '| cell atoms', len(sym), '| bonds', len(bonds), '| slab atoms', len(hsym), '| Wulff faces', len(faces), frac)


def place_stills(states):
    import re
    p = os.path.join(WEB, '_build', 'fragments', 'pipeline_code.before.html')
    html = re.sub(r'\n?[ \t]*<!-- sc-still \d -->.*?<!-- /sc-still \d -->', '', open(p, encoding='utf-8').read(), flags=re.S)
    lines = html.split('\n')
    for k, st in reversed(list(enumerate(states, 1))):
        idx = next(i for i, l in enumerate(lines) if f'id="{st["anchor"]}"' in l)
        esc = lambda t: t.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
        block = (f'      <!-- sc-still {k} --><figure class="fig sc-still"><img src="figures/scroll_crystal/stage_{k}.png" width="440" height="440" loading="lazy" '
                 f'alt="{esc(st["title"])}. {esc(st["text"])}"><figcaption>Step {k} of {len(states)}: {esc(st["title"])}. {esc(st["text"])} '
                 f'Data: {esc(st["source"])}.</figcaption></figure><!-- /sc-still {k} -->')
        lines.insert(idx + 1 if lines[idx].lstrip().startswith('<h2') else idx, block)
    open(p, 'w', encoding='utf-8').write('\n'.join(lines))


def stills(data):
    out = os.path.join(WEB, 'figures', 'scroll_crystal'); os.makedirs(out, exist_ok=True)
    C, Sl, W = data['cell'], data['slab'], data['wulff']
    A = np.array(C['atoms']); col_el = [EL.get(e, '#888') for e in C['el']]
    col_bl = [NODE if b == 'node' else LINK for b in C['block']]
    size = [26 if e == 'Zn' else 8 if e == 'H' else 14 for e in C['el']]
    for k, st in enumerate(data['states'], 1):
        fig = plt.figure(figsize=(4, 4), dpi=110); ax = fig.add_subplot(111, projection='3d'); ax.set_axis_off()
        ax.view_init(elev=18, azim=35)
        if st['key'] in ('cell', 'bonds', 'blocks', 'plane'):
            P = np.array(C['corners'])
            ax.add_collection3d(Line3DCollection([[P[i], P[j]] for i, j in C['edges']], colors='#94a3b8', linewidths=0.8))
            if st['key'] in ('bonds', 'blocks', 'plane'):
                B = np.array(C['bonds']).reshape(-1, 2, 3)
                ax.add_collection3d(Line3DCollection(B, colors='#64748b' if st['key'] == 'bonds' else '#cbd5e1', linewidths=0.6))
            ax.scatter(*A.T, c=col_bl if st['key'] in ('blocks', 'plane') else col_el, s=size, depthshade=False, edgecolors='none')
            if st['key'] == 'plane':
                ax.add_collection3d(Poly3DCollection([C['plane']], facecolors=FACE['{110}'], alpha=0.30, edgecolors=FACE['{110}']))
            lim = (P.min(), P.max())
        elif st['key'] == 'slab':
            S = np.array(Sl['atoms']); wat = set(Sl['water'])
            c = [WATER if i in wat else EL.get(e, '#888') for i, e in enumerate(Sl['el'])]
            s = [40 if i in wat else (18 if e == 'Zn' else 6 if e == 'H' else 10) for i, e in enumerate(Sl['el'])]
            ax.scatter(*S.T, c=c, s=s, depthshade=False, edgecolors='none')
            m = S.mean(0); r = np.abs(S - m).max(); lim = (None, None)
            ax.set_xlim(m[0] - r, m[0] + r); ax.set_ylim(m[1] - r, m[1] + r); ax.set_zlim(m[2] - r, m[2] + r)
        else:
            polys = [f['p'] for f in W['faces']]
            if st['key'] == 'planes':
                sq = []
                for pl in W['planes']:
                    n = np.array(pl['n']); u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
                    h = 0.02; c0 = n * pl['d']
                    sq.append([c0 + h * (a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                ax.add_collection3d(Poly3DCollection(sq, facecolors=[FACE[pl['k']] for pl in W['planes']], alpha=0.45, edgecolors=[FACE[pl['k']] for pl in W['planes']], linewidths=0.6))
                r = max(pl['d'] for pl in W['planes']) * 1.05
            else:
                ax.add_collection3d(Poly3DCollection(polys, facecolors=[FACE[f['k']] for f in W['faces']], alpha=0.85, edgecolors='#1f2937', linewidths=0.6))
            if st['key'] != 'planes':
                r = max(abs(v) for f in W['faces'] for p in f['p'] for v in p)
            lim = (-r, r)
        if lim[0] is not None:
            ax.set_xlim(*lim); ax.set_ylim(*lim); ax.set_zlim(*lim)
        try:
            ax.set_box_aspect((1, 1, 1))
        except Exception:
            pass
        fig.subplots_adjust(0, 0, 1, 1)
        fig.savefig(os.path.join(out, f'stage_{k}.png'), transparent=True)
        plt.close(fig)


if __name__ == '__main__':
    main()
