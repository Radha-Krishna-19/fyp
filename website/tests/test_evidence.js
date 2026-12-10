// test_evidence.js: the evidence register (evidence.html) and the evidence tags on pipeline_code.html.
// Every tag must open an entry that exists; every entry must name a source or a line of code; the
// numbers the entries quote are checked here against the page data written by build_page_data.py.
const path = require('path'), fs = require('fs');
const { JSDOM } = require('jsdom');
const SITE = path.join(__dirname, '..');
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS  ' : 'FAIL  ') + m); if (!c) fails++; };
const doc = f => new JSDOM(fs.readFileSync(path.join(SITE, f), 'utf8')).window.document;
const R = doc('evidence.html'), P = doc('pipeline_code.html');

const entries = [...R.querySelectorAll('.ev-entry')];
const ids = new Set(entries.map(e => e.id));
ok(entries.length >= 15, `${entries.length} entries in the register`);
ok(ids.size === entries.length, 'no duplicate entry ids');
entries.forEach(e => {
  const dts = [...e.querySelectorAll('dt')].map(d => d.textContent);
  ok(dts.includes('Source') || dts.includes('Our code'), `${e.id}: has a source or a code reference`);
  ok(dts.includes('Checked by'), `${e.id}: names its check`);
  ok(!!e.querySelector('.ev-status'), `${e.id}: has a status label`);
});
const tags = [...P.querySelectorAll('a.ev')];
ok(tags.length >= 15, `${tags.length} evidence tags on the pipeline page`);
tags.forEach(a => { const id = a.getAttribute('href').split('#')[1]; ok(ids.has(id) && a.textContent === id, `tag ${a.textContent} opens entry ${id}`); });
const used = new Set(tags.map(a => a.textContent));
entries.forEach(e => ok(used.has(e.id), `${e.id} is used on the pipeline page`));
R.querySelectorAll('.ev-dl a[href*="github.com"]').forEach(a => ok(/#L\d+$/.test(a.href), `code link has a line number: ${a.textContent}`));

// the numbers quoted in the register, against the page data
const t = fs.readFileSync(path.join(SITE, 'pipeline_code_data.js'), 'utf8');
const DATA = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1));
const S = DATA.S, F = DATA.F;
ok(S.cif_text.startsWith('data_ZIF-8'), 'E1: the CIF text is the ZIF-8 file');
ok(Math.abs(S.lattice.abc[0] - 16.991) < 1e-3, `E2: a = ${S.lattice.abc[0]} Å`);
ok(S.space_group === 'I-43m' && S.crystal_system === 'cubic', `E3: ${S.space_group}, ${S.crystal_system}`);
const kinds = {}; S.bonds.forEach(b => kinds[b[3]] = (kinds[b[3]] || 0) + 1);
ok(kinds.org === 264 && kinds.ML === 48, `E8/E9: ${kinds.org} organic and ${kinds.ML} Zn-N bonds`);
const zn = DATA.M.graph.zn_neighbours;
ok(zn.slice(0, 4).every(n => n[0] === 'N' && Math.abs(n[1] - 1.987) < 1e-3) && zn[4][1] > 2.55, `E9: Zn has 4 N at 1.987 Å, next atom at ${zn[4][1]} Å`);
const nb = S.blocks.filter(b => b.kind === 'node').length, nl = S.blocks.filter(b => b.kind === 'linker' && b.formula === 'H5C4N2').length;
ok(nb === 12 && nl === 24, `E10: ${nb} nodes, ${nl} linkers`);
const d = Object.fromEntries(F.families.map(f => [f.name, f.d_eff]));
ok(Math.abs(d['{110}'] - 12.014) < 1e-3 && Math.abs(d['{100}'] - 8.496) < 1e-3 && Math.abs(d['{111}'] - 4.905) < 1e-3, 'E11: d_eff 12.014, 8.496, 4.905 Å');
ok(F.slab.n_atoms === 552 && Math.abs(F.slab.area - 408.28) < 0.01 && F.slab.n_water === 4 && F.slab.broken_atoms.length === 8, 'E12: slab 552 atoms, 408.28 Å2, 8 broken bonds, 4 waters');
ok(Math.abs(DATA.T.dmu_liq - (-0.5695)) < 1e-3, `E14: the page uses dmu = ${DATA.T.dmu_liq.toFixed(4)} eV`);

console.log(fails ? `\n${fails} FAILURES` : '\nALL EVIDENCE CHECKS PASSED');
process.exit(fails ? 1 : 0);
