// test_new_pages.js: the model explorer (models.html), the screen by metal (periodic.html), the panel questions
// (questions.html), two crystals side by side (compare.html) and the steer-the-shape slider of the 3D page.
// Every number the pages show is recomputed here from the data files and checked against the evidence register.
const path = require('path'), fs = require('fs');
const { JSDOM } = require('jsdom');
const SITE = path.join(__dirname, '..');
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS  ' : 'FAIL  ') + m); if (!c) fails++; };
const read = f => fs.readFileSync(path.join(SITE, f), 'utf8');

global.window = global;
['mof_decompose.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'model_explorer_data.js', 'periodic_data.js', 'crystal3d_data.js']
  .forEach(f => require(path.join(SITE, f)));
const C3D = require(path.join(SITE, 'crystal3d_core.js'));
const X = global.MODEL_EXPLORER, PT = global.PERIODIC, DATA = global.CRYSTAL3D_DATA;

// ---- 1. the model explorer: the counts of evidence entry E45 -----------------------------------------
const NAMED = ['lath', 'needle/rod', 'plate', 'block/prism'];
ok(X.mofs.length === 195, `explorer: ${X.mofs.length} MOFs in the second-model run`);
const base = X.mofs.filter(m => NAMED.includes(m.models['CHGNet 0.3.0'].cls));
const agree = model => ({ face: base.filter(m => m.models[model].lowest === m.models['CHGNet 0.3.0'].lowest).length,
                          cls: base.filter(m => m.models[model].cls === m.models['CHGNet 0.3.0'].cls).length });
const A = agree('MACE-MP-0'), U = agree('uMOF-MH');
ok(base.length === 171, `explorer: ${base.length} MOFs with a named CHGNet shape (E45: 171)`);
ok(A.face === 147 && A.cls === 110, `explorer: MACE keeps the lowest-energy face for ${A.face} and the class for ${A.cls} (E45: 147, 110)`);
ok(U.face === 133 && U.cls === 99, `explorer: uMOF-MH keeps the lowest-energy face for ${U.face} and the class for ${U.cls} (E45: 133, 99)`);
ok(X.mofs.filter(m => !m.fams.length).map(m => m.id).join() === (X.missing_lattice || []).join(), `explorer: MOFs without a lattice are listed (${(X.missing_lattice || []).join(', ')})`);
ok(X.check.shapes_rebuilt === 582 && X.check.same_class_as_recorded === 519, `explorer: ${X.check.shapes_rebuilt} shapes rebuilt, ${X.check.same_class_as_recorded} with the recorded class`);
// the rebuilt classes in the browser equal the recorded ones for a sample of MOFs (with faces that close)
let tried = 0, same = 0;
X.mofs.filter(m => m.fams.length && m.cs !== 'cubic').slice(0, 40).forEach(m => {
  const g = m.models['CHGNet 0.3.0'].gamma, fams = [], rates = {};
  if (!NAMED.includes(m.models['CHGNet 0.3.0'].cls)) return;
  m.fams.forEach(F => { if (g[F.name] > 0) { fams.push({ label: F.name, members: F.normals }); rates[F.name] = g[F.name]; } });
  const W = C3D.wulffFams(fams, rates); if (!W || !W.bounded) return;
  tried++; if (C3D.zinggClass(C3D.principal(C3D.corners([].concat(...W.faces.map(f => f.pts)))).ext) === m.models['CHGNet 0.3.0'].cls) same++;
});
ok(tried >= 30 && same >= tried - 2, `explorer: the browser rebuilds the recorded class for ${same} of ${tried} sampled MOFs`);
const mhtml = read('models.html');
ok(/id="mx-keys"/.test(mhtml) && /lowest-energy face/.test(mhtml + read('models.js')) && !/largest face/.test(read('models.js')), 'models page: says "lowest-energy face", not "largest face"');

// ---- 2. the screen by metal ---------------------------------------------------------------------------
ok(PT.mofs.length === 212, `periodic: ${PT.mofs.length} MOFs (200 + 12)`);
const metals = new Set(); PT.mofs.forEach(m => m.metals.forEach(e => metals.add(e)));
ok(metals.size === 63 && PT.n_metals === 63, `periodic: ${metals.size} metals`);
const m200 = new Set(); PT.mofs.filter(m => m.run === 'screen of 200').forEach(m => m.metals.forEach(e => m200.add(e)));
ok(m200.size === 58 && PT.n_metals_200 === 58, `periodic: ${m200.size} metals among the 200`);
const oc = {}; PT.mofs.forEach(m => oc[m.outcome] = (oc[m.outcome] || 0) + 1);
ok(oc.named === 183 && oc.other === 3 && oc.undefined === 21 && oc.failed === 5, `periodic: outcomes ${JSON.stringify(oc)} (183, 3, 21, 5)`);
ok(PT.mofs.filter(m => m.run === 'screen of 200' && m.outcome === 'named').length === 171, 'periodic: 171 named among the 200, as the Overview');
const ids = new Set(X.mofs.map(m => m.id));
ok(PT.mofs.every(m => !m.explorer || ids.has(m.id)), 'periodic: every MOF marked "in the explorer" is in it');

// ---- 3. the panel questions ---------------------------------------------------------------------------
const qd = new JSDOM(read('questions.html')).window.document;
const ev = new JSDOM(read('evidence.html')).window.document;
const qs = qd.querySelectorAll('main h3, main details summary');
ok(qs.length >= 12, `questions: ${qs.length} questions`);
const refs = [...qd.querySelectorAll('a[href*="evidence.html#"]')].map(a => a.getAttribute('href').split('#')[1]);
ok(refs.length >= 10 && refs.every(r => ev.getElementById(r)), `questions: all ${refs.length} evidence links point to an entry`);

// ---- 4. steer the shape (3D page): lowering one face, as the page does it ----------------------------------
function path_(preset, face, model) {
  const R = C3D.run(DATA.presets[preset].cif_text, { name: preset }), e0 = DATA.presets[preset].energies[model || 'CHGNet 0.3.0'];
  const name = x => { const e = {}; Object.keys(e0).forEach(k => e[k] = e0[k] * (k === face ? 1 - x / 100 : 1));
    const w = C3D.wulff(R, e, { cubic: true }); return w && w.bounded ? C3D.cubicName(w.share) : 'no closed shape'; };
  const out = []; let prev = name(0);
  for (let x = 1; x <= 60; x++) { const n = name(x); if (n !== prev) { out.push(x + ' ' + n); prev = n; } }
  return out;
}
const zp = path_('ZIF-8', '{111}'), hp = path_('HKUST-1', '{100}');
ok(zp.join('|') === '4 truncated rhombic dodecahedron|27 mixed shape, mostly {111}|35 octahedron', `steer ZIF-8 {111}: ${zp.join('; ')}`);
ok(hp[hp.length - 1] === '45 cube' && hp.some(s => /truncated octahedron/.test(s)), `steer HKUST-1 {100}: ${hp.join('; ')}`);
ok(C3D.article('octahedron') === 'an octahedron' && C3D.article('cube') === 'a cube', 'articles: "an octahedron", "a cube"');

// ---- 5. two crystals side by side ---------------------------------------------------------------------
const html = read('compare.html');
ok(/compare\.js/.test(html) && /crystal3d_core\.js/.test(html), 'compare page loads the 3D page core and compare.js');
const body = html.replace(/<script src="[a-zA-Z0-9_./]+\.js"><\/script>/g, '').replace(/^[\s\S]*<body[^>]*>/, '').replace(/<\/body>[\s\S]*$/, '');
const dom = new JSDOM(`<!DOCTYPE html><html><body>${body}</body></html>`, { runScripts: 'outside-only' });
['mof_decompose.js', 'mof_morphology.js', 'mof_cif_shape.js', 'mof_general_shape.js', 'crystal3d_core.js', 'crystal3d_data.js', 'compare.js']
  .forEach(s => dom.window.eval(read(s)));
const D = dom.window.document, cell = (r, c) => D.querySelectorAll('#cmp-table tbody tr')[r].querySelectorAll('td')[c].textContent;
const rowOf = t => [...D.querySelectorAll('#cmp-table tbody th')].findIndex(th => th.textContent === t);
ok(D.querySelectorAll('#cmp-table tbody tr').length === 15, 'compare: 15 rows');
ok(cell(rowOf('Building blocks'), 0) === '12 hubs, 24 linkers', 'compare: ZIF-8 has 12 hubs and 24 linkers');
ok(cell(rowOf('Crystal shape'), 0) === 'rhombic dodecahedron' && cell(rowOf('Crystal shape'), 1) === 'mixed shape, mostly {111}', 'compare: ZIF-8 rhombic dodecahedron; HKUST-1 mostly {111} with a sliver of {110} (CHGNet, pipeline naming rule)');
ok(cell(rowOf('Cheapest face'), 1) === '{111}', 'compare: HKUST-1 cheapest face {111}');
ok(/no cell size/.test((() => { dom.window.eval(''); return C3D.run('data_x\nloop_\n').error || ''; })()), 'compare: a file without a cell is refused with a reason');

console.log(fails ? `\n${fails} failed` : '\nall passed');
process.exit(fails ? 1 : 0);
