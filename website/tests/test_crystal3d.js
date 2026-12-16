// test_crystal3d.js: the 3D page "From a CIF to a crystal" (crystal3d.html, crystal3d_core.js, crystal3d_data.js).
// The browser pipeline is checked against the Python pipeline's own ZIF-8 numbers (pipeline_code_data.js), the
// preset energies against the formula and the laboratory record, and the page against its own structure.
const path = require('path'), fs = require('fs');
const { JSDOM } = require('jsdom');
const SITE = path.join(__dirname, '..'), REPO = path.join(SITE, '..');
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS  ' : 'FAIL  ') + m); if (!c) fails++; };
const near = (a, b, tol) => Math.abs(a - b) <= tol;
const read = f => fs.readFileSync(path.join(SITE, f), 'utf8');
const json = t => JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1));

global.window = global;
['mof_decompose.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js'].forEach(f => require(path.join(SITE, f)));
const C3D = require(path.join(SITE, 'crystal3d_core.js'));
const PIPE = json(read('pipeline_code_data.js'));
const DATA = json(read('crystal3d_data.js'));

// ---- ZIF-8 in the browser = ZIF-8 in the pipeline
const Z = C3D.run(read('ZIF-8.cif'), { name: 'ZIF-8' });
ok(!Z.error, 'ZIF-8 runs');
ok(Z.atoms.length === PIPE.M.graph.n_atoms, `ZIF-8: ${Z.atoms.length} atoms (pipeline ${PIPE.M.graph.n_atoms})`);
const kinds = {}; PIPE.S.bonds.forEach(b => kinds[b[3]] = (kinds[b[3]] || 0) + 1);
ok(Z.bonds.length === kinds.org + kinds.ML, `ZIF-8: ${Z.bonds.length} bonds (pipeline ${kinds.org} + ${kinds.ML})`);
ok(Z.bonds.filter(b => b.inter).length === kinds.ML, `ZIF-8: ${Z.bonds.filter(b => b.inter).length} metal-linker bonds (pipeline ${kinds.ML})`);
ok(Z.nMetalBlocks === 12 && Z.nLinkerBlocks === 24, `ZIF-8: ${Z.nMetalBlocks} hubs and ${Z.nLinkerBlocks} linkers`);
const zn = PIPE.M.graph.zn_neighbours.filter(x => x[0] === 'N' && x[1] < PIPE.M.graph.zn_neighbours[0][1] + 0.5);   // the first shell
ok(Z.shell.n === zn.length && Z.shell.el.join() === 'N' && near(Z.shell.dmin, zn[0][1], 0.002),
   `ZIF-8: the zinc holds ${Z.shell.n} N at ${Z.shell.dmin.toFixed(3)} Å (pipeline ${zn.length} at ${zn[0][1]})`);
ok(Z.families[0].label === '{110}' && near(Z.families[0].d, 12.01, 0.01), `ZIF-8: widest family ${Z.families[0].label}, d = ${Z.families[0].d.toFixed(3)} Å`);
ok(Z.families[0].normals.length === 12, `ZIF-8: {110} has ${Z.families[0].normals.length} planes`);
const slab = PIPE.F.slab, perFace = Z.cut.perArea * slab.area;
ok(near(perFace, slab.broken_tot.ML / 2, 1e-6), `ZIF-8 cut: ${perFace.toFixed(3)} broken bonds per face per ${slab.area.toFixed(2)} Å² (pipeline ${slab.broken_tot.ML} per slab, 2 faces)`);
const capsM = Z.cut.caps.filter(c => c.role && /OH/.test(c.role) && c.el === 'O').length, capsD = Z.cut.broken.filter(b => !b.keep.metal).length;
ok(Z.cut.broken.filter(b => b.keep.metal).length + capsD === Z.cut.broken.length, 'ZIF-8 cut: every broken bond keeps either its metal or its linker atom');
ok(Z.cut.caps.every(c => ['O', 'H'].includes(c.el)), 'ZIF-8 cut: caps are O and H only');
ok(Z.cifLines.length === Z.atoms.length && Z.cifLines.every(l => l.atom != null), `ZIF-8: all ${Z.cifLines.length} CIF atom lines map to an atom`);

// ---- the new steps, against the pipeline and the site's own rules
const pf = PIPE.F.families.map(f => f.name + ' ' + f.d_eff.toFixed(2)).join(', ');
const bf = Z.families.filter((f, i, A) => A.findIndex(g => g.base === f.base) === i).map(f => f.base + ' ' + f.d.toFixed(2)).join(', ');
ok(bf === pf, `ZIF-8 face families as the pipeline ranks them: ${bf} (pipeline ${pf})`);
const tsum = Object.values(Z.pairs.types).reduce((a, b) => a + b, 0);
ok(tsum === Z.bonds.length && Z.pairs.types['C–H'] === 120 && Z.pairs.types['C–N'] === 96 && Z.pairs.types['C–C'] === 48 && Z.pairs.types['Zn–N'] === 48,
   `ZIF-8 bond types ${JSON.stringify(Z.pairs.types)} add up to the ${Z.bonds.length} bonds`);
ok(/Zn/.test(Z.pairs.longestBondPair) && /N/.test(Z.pairs.longestBondPair) && near(Z.pairs.longestBond, Z.shell.dmax, 0.01), `ZIF-8: the longest bond is ${Z.pairs.longestBondPair} at ${Z.pairs.longestBond.toFixed(2)} Å, the zinc's first shell`);
const rr = require(path.join(SITE, 'mof_decompose.js')).COVALENT_RADII, [e1, e2] = Z.pairs.shortestOtherPair.split('…');
ok(Z.pairs.shortestOther >= (rr[e1] + rr[e2]) * 1.15, `ZIF-8: the closest pair left apart (${Z.pairs.shortestOtherPair} at ${Z.pairs.shortestOther.toFixed(2)} Å) is beyond its own limit`);
ok(JSON.stringify(Z.conn.hub) === '{"4":12}' && JSON.stringify(Z.conn.linker) === '{"2":24}', 'ZIF-8: every zinc has 4 metal–linker bonds, every linker 2');
ok(Z.cut.scan.length === 96 && near(Math.min(...Z.cut.scan), Z.cut.perArea * 100, 1e-9), `ZIF-8 scan: the fewest crossings (${Math.min(...Z.cut.scan).toFixed(3)} per nm²) is where the cut is placed`);
const U = C3D.run(read('UiO-66.cif'));
ok(U.pairs.types['Zr–C'] === 24, 'UiO-66: the distance rule joins 24 Zr–C pairs (the page says so in a note)');
const rd = C3D.wulff(Z, DATA.presets['ZIF-8'].energies['CHGNet 0.3.0'], { cubic: true });
const V = C3D.corners([].concat(...rd.faces.map(f => f.pts))), pr = C3D.principal(V);
ok(V.length === 14 && near(pr.ext[2] / pr.ext[0], 1, 1e-6), `ZIF-8 CHGNet: a rhombic dodecahedron has ${V.length} corners and equal principal lengths`);
ok(C3D.cubicName(rd.share) === 'rhombic dodecahedron', 'ZIF-8 CHGNet named a rhombic dodecahedron by the pipeline rule');
const lab3 = o => Object.fromEntries(Object.entries(o).map(([k, v]) => ['{' + k + '}', v]));
const wf = C3D.wulff(Z, lab3(DATA.zif8.gamma_free), { cubic: true });
ok(C3D.cubicName(wf.share) === 'rhombic dodecahedron', 'ZIF-8 with the lone-molecule water reference: still a rhombic dodecahedron (as the page says)');
const g0 = (DATA.zif8.E_slab - DATA.zif8.N * DATA.zif8.e_bulk - DATA.zif8.n_w * DATA.zif8.E_w) / (2 * DATA.zif8.A) * 16.0218;
ok(near(g0, DATA.zif8.gamma_free['110'], 2e-4), `ZIF-8 γ{110} with Δμ = 0 from the slab terms: ${g0.toFixed(4)} (data ${DATA.zif8.gamma_free['110']})`);
global.window = global; eval(read('screen_shapes.js'));
let zcount = 0, zsame = 0;
window.SCREEN_SHAPES.forEach(sh => { if (!sh.faces || !sh.faces.length || !['lath', 'needle/rod', 'plate', 'block/prism'].includes(sh.cls)) return;
  zcount++; if (C3D.zinggClass(C3D.principal(C3D.corners([].concat(...sh.faces.map(f => f.p)))).ext) === sh.cls) zsame++; });
ok(zcount === 170 && zsame === zcount, `Zingg diagram: ${zsame} of ${zcount} shapes sit in the region of their class`);

// ---- the ZIF-8 formula on the page reproduces the pipeline's gamma
const z = DATA.zif8;
const g = (z.E_slab - z.N * z.e_bulk - z.n_w * (z.E_w + z.dmu_liq)) / (2 * z.A) * 16.0218;
ok(near(g, z.gamma_check, 5e-5) && near(g, DATA.presets['ZIF-8'].energies['CHGNet 0.3.0']['{110}'], 5e-5),
   `ZIF-8 formula: γ{110} = ${g.toFixed(5)} J/m² (data ${z.gamma_check}, CHGNet preset ${DATA.presets['ZIF-8'].energies['CHGNet 0.3.0']['{110}']})`);
ok(z.N === slab.n_atoms && near(z.A, slab.area, 0.005) && z.n_w === slab.n_water && z.broken_bonds === slab.broken_tot.ML,
   `ZIF-8 slab terms match the pipeline (N ${z.N}, A ${z.A.toFixed(2)}, ${z.n_w} waters, ${z.broken_bonds} broken bonds)`);

// ---- presets: energies, cheapest face, laboratory record, Wulff shapes
const LAB = JSON.parse(fs.readFileSync(path.join(REPO, 'code/morphology/rescoring/results/rescoring_extra_summary.json'), 'utf8')).laboratory;
['ZIF-8', 'HKUST-1', 'MOF-5', 'UiO-66'].forEach(name => {
  const P = DATA.presets[name];
  ok(!!P && fs.existsSync(path.join(SITE, P.cif)), `${name}: preset and its CIF ${P && P.cif}`);
  ok(P.cif_text === read(P.cif), `${name}: the CIF text in the data file is the file ${P.cif}`);
  const R = C3D.run(P.cif_text, { name });
  ok(!R.error, `${name}: runs (${R.error || R.atoms.length + ' atoms, ' + R.formula})`);
  ok(R.shell && R.shell.n >= 4 && R.shell.dmax < 2.6, `${name}: first shell ${R.shell && R.shell.n} ${R.shell && R.shell.el.join('/')} at ${R.shell && R.shell.dmin.toFixed(2)}–${R.shell && R.shell.dmax.toFixed(2)} Å`);
  Object.entries(P.energies).forEach(([model, E]) => {
    const labs = Object.keys(E), min = labs.reduce((a, b) => E[a] <= E[b] ? a : b);
    ok(P.cheapest[model] === min, `${name} ${model}: cheapest face ${P.cheapest[model]}`);
    const W = C3D.wulff(R, E, { cubic: true });
    const tot = Object.values(W.share).reduce((a, b) => a + b, 0);
    ok(W.bounded && near(tot, 1, 1e-9), `${name} ${model}: closed Wulff shape, shares sum to 1`);
  });
  const L = LAB[name] || LAB[P.run_name];
  ok(!!L && P.lab_shape === L.lab_shape, `${name}: laboratory shape "${P.lab_shape}" from rescoring_extra_summary.json`);
});
const zw = mdl => C3D.wulff(C3D.run(read('ZIF-8.cif')), DATA.presets['ZIF-8'].energies[mdl], { cubic: true }).share;
ok(near(zw('CHGNet 0.3.0')['{110}'], 1, 1e-6), 'ZIF-8 CHGNet: a rhombic dodecahedron, {110} 100%');
ok(zw('MACE-MP-0')['{110}'] > 0.95 && zw('MACE-MP-0')['{111}'] > 0, 'ZIF-8 MACE-MP-0: {110} with small {111} corners');

// ---- any lattice: a hexagonal and a monoclinic MOF run through every step with the estimate
[['data/structures/general_lattice/MgMOF-74.cif', 'Mg-MOF-74'], ['data/structures/general_lattice/MIL-53Cr-lt.cif', 'MIL-53']].forEach(([f, name]) => {
  const R = C3D.run(fs.readFileSync(path.join(REPO, f), 'utf8'), { name });
  ok(!R.error, `${name}: runs (${R.error || R.lattice})`);
  if (R.error) return;
  ok(R.families.length >= 3 && R.families.every(F => F.normals.length > 0 && F.d > 0), `${name}: ${R.families.length} face families with planes`);
  ok(R.cut.broken.length > 0 && R.cut.caps.length > 0, `${name}: the cut breaks ${R.cut.broken.length} bonds and caps them`);
  const W = C3D.wulff(R, R.estimate, {});
  ok(W && W.bounded, `${name}: the broken-bond estimate closes into a shape`);
});

// ---- files that are not MOF crystals get a message, not a crash
const bad = [['hello, not a crystal', /no cell size/], [read('ZIF-8.cif').split('\n').filter(l => !/^\s*Zn/.test(l)).join('\n'), /metal/i]];
bad.forEach(([t, re], i) => { const R = C3D.run(t); ok(R.error && re.test(R.error), `bad file ${i + 1}: "${R.error}"`); });

// ---- the page
const D = new JSDOM(read('crystal3d.html')).window.document;
const caps = [...D.querySelectorAll('.c3d-cap')], rail = [...D.querySelectorAll('.c3d-rail button')];
ok(caps.length === 22 && rail.length === 22, `${caps.length} steps and ${rail.length} rail entries`);
['pairs', 'conn', 'bfdh', 'scan', 'waterfall', 'models', 'zingg1', 'vacuum'].forEach(k => ok(!!D.querySelector(`[data-chart="${k}"]`), `chart ${k} has its place on the page`));
caps.forEach(c => {
  const how = c.querySelector('.c3d-how-btn');
  ok(!!c.querySelector('h2') && how && !!D.getElementById('how-' + how.dataset.how), `step ${c.dataset.step}: heading and its explanation panel`);
});
[...D.querySelectorAll('.c3d-still')].forEach(img => ok(fs.existsSync(path.join(SITE, img.getAttribute('src'))) && img.alt.length > 20, `still ${img.getAttribute('src')} exists and has alt text`));
const scripts = [...D.querySelectorAll('script[src]')].map(s => s.getAttribute('src'));
['three.min.js', 'mof_general_shape.js', 'crystal3d_core.js', 'crystal3d_data.js', 'screen_shapes.js', 'crystal3d.js'].forEach(s =>
  ok(scripts.some(x => x.split('?')[0].endsWith(s)), `loads ${s}`));
ok(scripts.findIndex(x => /crystal3d_core/.test(x)) < scripts.findIndex(x => /crystal3d\.js/.test(x)), 'the core loads before the page script');
ok(D.body.classList.contains('immersive') && !D.querySelector('.masthead') && !D.getElementById('toc'), 'immersive page: no masthead, no on-this-page list');
ok(!!D.querySelector('.own-split') && /Built by the team/.test(D.querySelector('.own-split').textContent), 'what we built and what we used');
ok([...D.querySelectorAll('.sidebar a')].some(a => a.getAttribute('href') === 'crystal3d.html'), 'the page is in the contents');
const ix = new JSDOM(read('index.html')).window.document;
ok([...ix.querySelectorAll('main a')].some(a => a.getAttribute('href') === 'crystal3d.html'), 'the Overview links to the page from its text');
ok(/Built by the team/.test(ix.querySelector('main').textContent), 'the Overview says what the team built and what it used');

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
