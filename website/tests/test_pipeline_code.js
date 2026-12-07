// test_pipeline_code.js — pipeline_code.html, the ZIF-8 walkthrough from the CIF to the shape.
// Loads the built page with its two scripts and checks that every code panel is filled, that the
// tables show the numbers written by code/morphology/pipeline_walkthrough/build_page_data.py,
// and that the electron counts and the Wulff shape agree with an independent calculation here.
const path = require('path'), fs = require('fs');
const { JSDOM, VirtualConsole } = require('jsdom');
const SITE = path.join(__dirname, '..');
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS  ' : 'FAIL  ') + m); if (!c) fails++; };

// jsdom has no canvas: the 3D views stay empty here and the page skips drawing them, so that
// message is expected; every other console error is reported.
const quiet = new VirtualConsole();
quiet.on('jsdomError', e => { if (!/HTMLCanvasElement/.test(e.message)) console.log('jsdom: ' + e.message); });
const html = fs.readFileSync(path.join(SITE, 'pipeline_code.html'), 'utf8');
const body = html.replace(/<script src="[a-zA-Z0-9_./]+\.js"><\/script>/g, '').replace(/^[\s\S]*<body>/, '').replace(/<\/body>[\s\S]*$/, '');
const dom = new JSDOM(`<!DOCTYPE html><html><body>${body}</body></html>`, { runScripts: 'outside-only', virtualConsole: quiet });
const errors = [];
dom.window.addEventListener('error', e => errors.push(e.message));
for (const s of ['pipeline_code_data.js', 'pipeline_code_page.js']) dom.window.eval(fs.readFileSync(path.join(SITE, s), 'utf8'));
const D = dom.window.document, DATA = dom.window.PIPELINE_CODE_DATA;

setTimeout(() => {
  ok(errors.length === 0, `no script errors (${errors.join('; ') || 'none'})`);
  ok(!!DATA, 'pipeline_code_data.js defines PIPELINE_CODE_DATA');

  // every code panel shows code
  const panels = [...D.querySelectorAll('pre.code-block code')];
  ok(panels.length >= 15, `${panels.length} code panels on the page`);
  panels.forEach(c => ok(c.textContent.trim().split('\n').length >= 3, `code panel ${c.dataset.code || c.id || '(commands)'} is filled`));
  ok(/def bond_kind|ORGANIC/.test(D.querySelector('[data-code="rules"]').textContent), 'bonding rules panel shows mofwulff.py');
  ok(/self\.atom_embedding\(\s*g\.atomic_numbers - 1/.test(D.querySelector('[data-code="chgnet_forward"]').textContent), 'CHGNet panel shows the embedding line');
  const s0 = D.querySelector('[data-code="s0_out"]').textContent;
  ok(/periodic_table\.json\.gz/.test(s0) && /NUC\['Zn'\] = 30/.test(s0) && /converter\.py:122/.test(s0) && /N = 1392/.test(s0), 'periodic-table proof shows pymatgen, PySCF, CHGNet lines and N = 1392');
  ok(/def lda_xc/.test(D.querySelector('[data-code="dft_atom"]').textContent), 'DFT panel shows the whole program');

  // electron count, computed independently from the atom list
  const Z = { H: 1, C: 6, N: 7, O: 8, Zn: 30 }, V = { H: 1, C: 4, N: 5, O: 6, Zn: 12 };
  const sym = DATA.S.atoms.sym;
  const all = sym.reduce((s, e) => s + Z[e], 0), val = sym.reduce((s, e) => s + V[e], 0);
  ok(sym.length === 276 && all === 1392 && val === 888, `ZIF-8 cell: ${sym.length} atoms, ${all} electrons, ${val} valence`);
  const elText = D.getElementById('elTab').textContent;
  ok(elText.includes('1392') && elText.includes('888'), 'electron table shows 1392 and 888');

  // the DFT program's results are on the page and agree with NIST / PySCF
  const nist = { H: -0.445671, He: -2.834836, C: -37.425749, N: -54.025016 };
  Object.entries(nist).forEach(([el, e]) => ok(Math.abs(DATA.D.toy[el].E - e) < 2e-4, `DFT program, ${el}: ${DATA.D.toy[el].E.toFixed(6)} vs NIST ${e}`));
  ok(Math.abs(DATA.D.toy.Zn.E - DATA.D.pyscf_atom_check.Zn.E) < 1e-3, 'DFT program, Zn: agrees with PySCF to 1 mHa');
  Object.entries(DATA.D.toy).forEach(([el, t]) => ok(Math.abs(t.counted - t.N) < 1e-4, `${el}: integral of the density = N = ${t.N}`));
  ok(DATA.D.linker.nelectron === 44, 'PySCF linker: 44 electrons');
  ok(D.getElementById('pyTab').textContent.includes('44'), 'PySCF table shows 44 electrons');

  // CHGNet reproduces the team's bulk energy
  const r = DATA.M.relax.energies, eb = DATA.T.e_bulk;
  ok(Math.abs(r[r.length - 1] - eb) < 1e-6, `CHGNet relaxed ${r[r.length - 1].toFixed(7)} = team e_bulk ${eb.toFixed(7)}`);
  ok(D.getElementById('chgTab').textContent.includes('-6.2795401') || D.getElementById('chgTab').textContent.includes('−6.2795401'), 'CHGNet table shows the relaxed energy');
  ok(DATA.M.graph.atom_cutoff === 6 && DATA.M.graph.bond_cutoff === 3, 'CHGNet cutoffs as loaded: 6 and 3 Å');

  // surface energy from the formula and the Wulff shape
  const T = DATA.T, g = (T.E_slab - T.N * T.e_bulk - T.n_w * (T.E_w + T.dmu_liq)) / (2 * T.A) * 16.0218;
  ok(Math.abs(g - 0.0565) < 2e-4, `gamma{110} in liquid water = ${g.toFixed(4)} J/m2`);
  ok(D.getElementById('gCalc').textContent.includes(g.toFixed(4)), 'surface-energy working shows the same value');
  ok(/rhombic dodecahedron/.test(D.getElementById('wCap').textContent), `Wulff caption: ${D.getElementById('wCap').textContent.slice(0, 60)}`);

  // the other three MOFs
  ['MOF-5', 'HKUST-1', 'UiO-66'].forEach(n => ok(!!DATA.M2[n] && DATA.M2[n].sym.length > 100, `${n}: ${DATA.M2[n] ? DATA.M2[n].sym.length : 0} atoms read`));
  ok(D.getElementById('mofTab').textContent.includes('Fm-3m'), 'other-MOF table filled');

  console.log(fails ? `\n${fails} FAILURES` : '\nALL PIPELINE-CODE CHECKS PASSED');
  process.exit(fails ? 1 : 0);
}, 300);
