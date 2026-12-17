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
const XT = [...doc('explain.html').querySelectorAll('a.ev')];
XT.forEach(a => { const id = a.getAttribute('href').split('#')[1]; ok(ids.has(id) && a.textContent === id, `explain.html: tag ${a.textContent} opens entry ${id}`); });
const used = new Set(tags.concat(XT).map(a => a.textContent));
entries.forEach(e => ok(used.has(e.id), `${e.id} is used on the pipeline page or the explain page`));
[...R.querySelectorAll('.ev-dl a')].filter(a => /, line \d+$/.test(a.textContent)).forEach(a => ok(/#L\d+$/.test(a.href), `code link has a line number: ${a.textContent}`));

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


// round 2: numbers for E25, E26, E29, E31, recomputed from the stored results
const fc = DATA.M.chgnet_bulk.forces.flat(), fm = DATA.M.mace_bulk.forces.flat();
const mean = a => a.reduce((x, y) => x + y, 0) / a.length, mc = mean(fc), mm = mean(fm);
const r = fc.reduce((s, v, i) => s + (v - mc) * (fm[i] - mm), 0) / Math.sqrt(fc.reduce((s, v) => s + (v - mc) ** 2, 0) * fm.reduce((s, v) => s + (v - mm) ** 2, 0));
ok(fc.length === 828 && Math.abs(r - 0.998) < 5e-4, `E25: ${fc.length} force components, r = ${r.toFixed(4)}`);
const REPO = path.join(SITE, '..');
const csv = fs.readFileSync(path.join(REPO, 'code/morphology/steps1_8_check/nb_2026-11-14/colab_run_2026-11-15/validation_mace.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.split(','));
const rank = a => { const o = a.map((v, i) => [v, i]).sort((x, y) => x[0] - y[0]), rk = []; o.forEach(([, i], k) => rk[i] = k); return rk; };
const spear = (a, b) => { const ra = rank(a), rb = rank(b), n = a.length; return 1 - 6 * ra.reduce((s, v, i) => s + (v - rb[i]) ** 2, 0) / (n * (n * n - 1)); };
const by = {}; csv.forEach(c => (by[c[0]] = by[c[0]] || []).push([+c[4], +c[5]]));
ok(csv.length === 20, `E26: ${csv.length} slabs re-scored by MACE`);
Object.entries(by).forEach(([m, v]) => { const rho = spear(v.map(x => x[0]), v.map(x => x[1])); ok(rho >= 0.94 - 1e-3, `E26: ${m} rank correlation ${rho.toFixed(3)}`); });
const G = DATA.T.g_liq;
ok(G['100'] / G['110'] >= Math.SQRT2 && G['111'] / G['110'] >= Math.sqrt(1.5), `E29: ratios ${(G['100'] / G['110']).toFixed(3)} >= 1.414 and ${(G['111'] / G['110']).toFixed(3)} >= 1.225`);
const sa = JSON.parse(fs.readFileSync(path.join(REPO, 'code/morphology/results/shape_adsorption.json'), 'utf8')).mofs['ZIF-8'].faces;
ok(Math.abs(sa['110'].CO2.open_fraction - 0.299) < 1e-3 && Math.abs(sa['111'].CO2.open_fraction - 0.186) < 1e-3 && Math.abs(sa['100'].CO2.open_fraction - 0.031) < 1e-3, 'E31: open fractions 0.299, 0.186, 0.031');

// round 3: the check of the QMOF-200 screen and the re-run (E33-E35), from the stored results
const CHKR = f => JSON.parse(fs.readFileSync(path.join(REPO, 'code/morphology/screen_check_2026_12/results', f), 'utf8'));
const bench = CHKR('benchmark_compare.json');
ok(['ZIF-8', 'HKUST-1', 'Mg-MOF-74', 'UiO-66'].every(k => bench[k] && bench[k].identical === true), 'E33: four benchmarks identical with the corrected module');
const unb = CHKR('unbonded_compare.json');
ok(Object.keys(unb).length === 32 && Object.values(unb).every(v => v.free_new === 0), `E34: ${Object.keys(unb).length} MOFs, every metal bonded with the corrected rules`);
const rc = CHKR('rerun_compare.json').rows, cnt = k => rc.filter(r => r.new === k).length, cold = k => rc.filter(r => r.old === k).length;
const named = f => ['lath', 'needle/rod', 'plate', 'block/prism'].reduce((s, k) => s + f(k), 0);
ok(rc.length === 95 && cnt('open') === 0 && cold('open') === 17 && named(cnt) === 74 && named(cold) === 40 && cnt('undefined') === 16 && cnt('failed') === 5,
   `E35: re-run ${rc.length} MOFs, open ${cold('open')} -> ${cnt('open')}, named ${named(cold)} -> ${named(cnt)}, undefined ${cnt('undefined')}, failed ${cnt('failed')}`);
const X = doc('explain.html');
ok(/no open shape is left, and named shapes went from 40 to 74/.test(X.body.textContent), 'explain.html states the re-run result as stored');

// E37: every named shape of the re-run rebuilds, step by step, to the name the run reported
const STEPS = (() => { const t = fs.readFileSync(path.join(REPO, 'website/shape_steps.js'), 'utf8'); return JSON.parse(t.slice(t.indexOf('['), t.lastIndexOf(']') + 1)); })();
const zingg = m => (m.ratio_ba < 2 / 3 ? (m.ratio_cb < 2 / 3 ? 'lath' : 'needle/rod') : (m.ratio_cb < 2 / 3 ? 'plate' : 'block/prism'));
ok(STEPS.length === 74 && STEPS.every(m => zingg(m) === m.habit.split(':')[0] && rc.find(r => r.id === m.id).new === zingg(m)),
   `E37: ${STEPS.length} shapes, the 2/3 rule on their spreads gives the reported name for every one`);

// E38: the cause of every undefined and failed MOF of the re-run, from the stored analysis
const WR = CHKR('wrong_results.json'), WU = WR.rows.filter(r => r.result === 'undefined'), WF = WR.rows.filter(r => r.result === 'failed');
ok(WU.length === 16 && WF.length === 5 && WU.filter(r => r.water_on_those_faces === 0 && r.bonds_broken_on_those_faces === 0).length === 14,
   `E38: ${WU.length} undefined (${WU.filter(r => r.water_on_those_faces === 0).length} with no water on the zero face), ${WF.length} failed`);
ok(WU.filter(r => r.dimensionality === 3).map(r => r.id).join() === 'qmof-36b3041' && WR.dimensionality_named['3'] === 33 && WU.every(r => rc.find(x => x.id === r.id).new === 'undefined'),
   'E38: only qmof-36b3041 of the undefined is connected in 3D; 33 of the named are; ids agree with the comparison');
// E36: the final table joins 104 first-run rows and 95 re-run rows
const FIN = fs.readFileSync(path.join(REPO, 'data/qmof_screen/QMOF200_results_final.csv'), 'utf8').trim().split('\n').slice(1);
ok(FIN.length === 200 && FIN.filter(l => l.includes('corrected re-run, part')).length === 95 && FIN.filter(l => l.includes('separate run of the 200th MOF')).length === 1, `E36: final table ${FIN.length} rows, 95 from the re-run, 1 separate run`);
// E39: the DFT timing test on a small ZIF-8 piece
const TM = JSON.parse(fs.readFileSync(path.join(REPO, 'code/dft_pieces/results/cpu_2core_2026-12-14/dft_timing_results.json'), 'utf8'));
ok(TM.jobs.length === 3 && TM.jobs.every(j => j.converged) && TM.jobs.find(j => j.name === 'shell1_ZnHmIm4').atoms === 49, 'E39: three DFT jobs converged, shell 1 has 49 atoms');

// E40-E42: dispersion, the first DFT-against-CHGNet bond test, and three more laboratory MOFs
const DISP = CHKR('dispersion_check.json'), cls = h => h.split(':')[0].trim();
const DU = Object.values(DISP).filter(v => v.table.startsWith('undefined')), DN = Object.values(DISP).filter(v => !v.table.startsWith('undefined'));
ok(Object.values(DISP).every(v => cls(v.chgnet.habit) === cls(v.table)) && DU.length === 16 && DU.filter(v => !cls(v.chgnet_d3.habit).startsWith('undefined')).length === 14 && DN.length === 74 && DN.filter(v => cls(v.chgnet_d3.habit) === cls(v.table)).length === 40,
   'E40: rebuild without D3 reproduces the run; with D3 14 of 16 undefined get a shape and 40 of 74 keep their class');
const DB = CHKR('dispersion_benchmarks.json'), top = f => Object.entries(f).sort((a, b) => b[1] - a[1])[0][0];
ok(['ZIF-8', 'HKUST-1', 'Mg-MOF-74', 'UiO-66'].every(m => top(DB[m].chgnet.frac) === top(DB[m].chgnet_d3.frac)) && cls(DB['IRMOF-1'].chgnet.habit) === 'cube' && cls(DB['MIL-88B-open'].chgnet.habit) === 'needle/rod' && cls(DB['MIL-47'].chgnet.habit) === 'block/prism',
   'E40/E42: benchmark main faces unchanged by D3; MOF-5 cube, MIL-88B rod, MIL-47 block');
const L16 = CHKR('lab16_module_check.json');
ok(Object.values(L16).filter(v => v.identical === true).length === 15 && L16['MIL-140A-DFT'].identical === false, 'E42: 15 of 16 laboratory MOFs identical under the corrected module');
const BOND = JSON.parse(fs.readFileSync(path.join(REPO, 'code/dft_pieces/results/bond_energy_compare.json'), 'utf8')).methods;
ok(BOND['DFT PBE/def2-tzvp'].all_converged && Math.round(BOND['DFT PBE/def2-tzvp'].bond_kJ_mol) === 128 && Math.round(BOND['CHGNet 0.3.0'].bond_kJ_mol) === 67, 'E41: DFT 128 kJ/mol, CHGNet 67 kJ/mol');

// E43-E46: the second-model check, the hydrogen-bonded MOF, the missing metals
const RSUM = JSON.parse(fs.readFileSync(path.join(REPO, 'code/morphology/rescoring/results/rescoring_summary.json'), 'utf8'));
const PAa = RSUM.partA.all_frames;
ok(RSUM.partA.mofs === 189 && PAa['uMOF-MH'].force_MAE_eV_A < PAa['MACE-MP-0'].force_MAE_eV_A && PAa['MACE-MP-0'].force_MAE_eV_A < PAa['CHGNet 0.3.0'].force_MAE_eV_A && Math.round(PAa['uMOF-MH'].energy_difference_MAE_meV_atom * 10) === 26,
   'E43: uMOF-MH closest to DFT on 189 MOFs (2.6 meV/atom)');
ok(RSUM.control.same_class === 195 && RSUM['uMOF-MH'].undefined_now_named.length === 20 && RSUM['MACE-MP-0'].undefined_now_named.length === 5 && RSUM['uMOF-MH'].undefined_still.join() === 'qmof-36b3041',
   'E44: control 195 of 195; uMOF-MH 20 of 21 undefined get a shape, MACE 5; 36b3041 left');
const C36 = CHKR('check_36b3041.json');
ok(C36.dimensionality_crystalnn === 3 && C36.dimensionality_without_hydrogen_bonds === 2, 'E44: 36b3041 is 3D only through hydrogen bonds');
ok(RSUM['uMOF-MH'].same_class === 99 && RSUM['MACE-MP-0'].same_class === 110 && RSUM.all_three_same_class_named === 75 && RSUM['uMOF-MH'].same_cheapest_face_named === 133 && RSUM['uMOF-MH'].same_largest_area_face_named === 138 && RSUM.priority_for_DFT.cheapest_face_differs_uMOF_MH.length === 41,
   'E45: 99 / 110 same class, 75 all three, 133 same lowest-energy face, 138 same largest face, 41 flagged');
const MMr = ['gpu0', 'gpu1'].flatMap(g => fs.readFileSync(path.join(REPO, `data/qmof_screen/missing_metals/tierA_summary_${g}.csv`), 'utf8').trim().split('\n').slice(1));
ok(MMr.length === 12, `E46: ${MMr.length} missing-metal MOFs in the run`);

// E47-E49: laboratory and missing-metal re-scoring, the ledger, the symmetry trend
const RXS = JSON.parse(fs.readFileSync(path.join(REPO, 'code/morphology/rescoring/results/rescoring_extra_summary.json'), 'utf8'));
ok(RXS.control_same_class === 28 && RXS.lab_same_largest_face_uMOF_MH_as_CHGNet === 7 && RXS.missing_metals.uMOF_MH_same_class === 9 && RXS.missing_metals.uMOF_MH_same_largest_face === 11,
   'E47: 7 of 7 laboratory MOFs keep the largest face with uMOF-MH; missing metals 9 class, 11 face');
const LGJ = CHKR('wrong_results_ledger.json');
ok(LGJ.n === 31 && LGJ.counts.undefined === 21 && LGJ.counts.failed === 5 && LGJ.dft_targets.length === 42 && LGJ.class_change_test['uMOF-MH'].mann_whitney_p < 0.01,
   'E48: ledger of 31 rows; 42 DFT targets; class changes near the 2/3 limits');
const SYMJ = JSON.parse(fs.readFileSync(path.join(REPO, 'docs/paper/paper5_figures/paper5_numbers.json'), 'utf8'));
ok(SYMJ.symmetry.low.join() === '129,159' && SYMJ.symmetry.high.join() === '6,12' && SYMJ.symmetry_uMOF_MH.low.join() === '129,177' && SYMJ.symmetry_uMOF_MH.high.join() === '8,11',
   'E49: the symmetry trend with CHGNet and with uMOF-MH');

// numbers quoted in the glossary must match the result files
const GLO = fs.readFileSync(path.join(__dirname, '..', 'assets', 'glossary-data.js'), 'utf8');
ok(GLO.includes(`For ${RSUM.chgnet_lowest_energy_face_is_largest} of the ${RSUM['uMOF-MH'].named_in_table} named CHGNet shapes`) && GLO.includes(`${RSUM.partA.mofs} of our MOFs are in it`) && GLO.includes(`gives ${RSUM['uMOF-MH'].undefined_now_named.length} of the ${RSUM['uMOF-MH'].undefined_in_table} undefined MOFs a shape`),
   'glossary numbers match the second-model results');

// the 3D views: their data must match the result files they were built from
const jsData = (f, v) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', f), 'utf8').split(`window.${v} = `)[1].trim().replace(/;$/, ''));
const SCD = jsData('scroll_crystal_data.js', 'SCROLL_CRYSTAL'), PCD = jsData('pipeline_code_data.js', 'PIPELINE_CODE_DATA');
ok(SCD.states.length === 7 && SCD.cell.atoms.length === PCD.S.atoms.cart.length && SCD.cell.bonds.length === PCD.S.bonds.length &&
   ['100', '110', '111'].every(k => SCD.wulff.gamma[k] === PCD.T.g_liq[k]) && SCD.wulff.frac['{110}'] > 0.99 &&
   SCD.slab.water.length > 0 && SCD.states.every(st => st.source && st.anchor),
   'scroll crystal: atoms, bonds and surface energies are those of the pipeline data; Wulff shape all {110}');
const MMJ = jsData('model_morph_data.js', 'MODEL_MORPH');
const FINC = fs.readFileSync(path.join(REPO, 'data/qmof_screen/QMOF200_results_final.csv'), 'utf8').trim().split('\n');
const FH = FINC[0].split(','); const clsCol = FH.indexOf('cls');
ok(MMJ.mofs.length === 4 && MMJ.mofs.every(m => m.frames.length === 11 && m.frames[0].cls === m.chgnet.cls && m.frames[10].cls === m.umof.cls && m.chgnet.lowest === m.umof.lowest &&
   FINC.some(l => l.startsWith(m.id + ',') && l.includes(',' + m.chgnet.cls + ','))),
   'model slider: ends are the CHGNet (final table) and uMOF-MH classes; lowest-energy face unchanged');

// ---- Readability pass (16 Dec 2026): At a glance numbers, no unfilled placeholders in prose
(() => {
  const D = new JSDOM(fs.readFileSync(path.join(SITE, 'explain.html'), 'utf8')).window.document;
  const ROOTDIR = path.join(SITE, '..');
  const FC = JSON.parse(fs.readFileSync(path.join(ROOTDIR, 'code/morphology/screen_check_2026_12/results/final_counts.json'), 'utf8'));
  const RSX = JSON.parse(fs.readFileSync(path.join(ROOTDIR, 'code/morphology/rescoring/results/rescoring_summary.json'), 'utf8'));
  const LGX = JSON.parse(fs.readFileSync(path.join(ROOTDIR, 'code/morphology/screen_check_2026_12/results/wrong_results_ledger.json'), 'utf8'));
  const cards = [...D.querySelectorAll('.xp-glance li')].map(li => li.textContent.replace(/\s+/g, ' '));
  const t = (s, m) => { const c = cards.some(x => x.includes(s)); console.log((c ? 'PASS  ' : 'FAIL  ') + m); if (!c) fails++; };
  t(`${FC.named_final} of ${FC.n}`, 'at a glance: named shapes from final_counts.json');
  const AF = RSX.partA.not_trained_on_by_uMOF_MH;   // the fair figure: copies uMOF-MH did not train on
  t(`${(AF['CHGNet 0.3.0'].force_MAE_eV_A / AF['uMOF-MH'].force_MAE_eV_A).toFixed(1)}×`, 'at a glance: force-error ratio (unseen copies) from rescoring_summary.json');
  t(`on the ${AF['uMOF-MH'].frames} copies`, 'at a glance: names the unseen copies and the bulk limit');
  t(`${RSX['uMOF-MH'].undefined_now_named.length} of ${LGX.counts.undefined}`, 'at a glance: undefined that get a shape');
  t(`${LGX.dft_targets.length}MOFs go to DFT`, 'at a glance: DFT targets from the ledger');
  const prose = [...D.querySelectorAll('main p, main td, main li, main h2, main h3')].filter(el => !el.closest('pre, code, details.xp-code')).map(el => el.textContent).join('\n');
  const bad = prose.match(/\{(len\(|[A-Z]{1,4}\[|status\[)[^}]*\}/g);
  const c2 = !bad; console.log((c2 ? 'PASS  ' : 'FAIL  ') + 'explain: no unfilled {…} placeholders in the text' + (bad ? ' ' + bad.slice(0, 3) : '')); if (!c2) fails++;
})();

// ---- Site audit, 16 Dec 2026: numbers on the Overview recomputed from their files
(() => {
  const R = p => JSON.parse(fs.readFileSync(path.join(SITE, '..', p), 'utf8').replace(/\bNaN\b/g, 'null'));  // Python writes NaN for missing values
  const okk = (c, m) => { console.log((c ? 'PASS  ' : 'FAIL  ') + m); if (!c) fails++; };
  const hyp = Object.values(R('notebooks/spectrum/results.json')), real = Object.values(R('notebooks/spectrum/real_results.json'));
  const W = hyp.map(v => v.width), A = real.map(v => v.width), L = hyp.map(v => v.lcd), N = hyp.map(v => v.N);
  const mean = x => x.reduce((a, b) => a + b, 0) / x.length;
  const r = (x, y) => { const mx = mean(x), my = mean(y); let sxy = 0, sx = 0, sy = 0; x.forEach((v, i) => { sxy += (v - mx) * (y[i] - my); sx += (v - mx) ** 2; sy += (y[i] - my) ** 2; }); return sxy / Math.sqrt(sx * sy); };
  const pc = (x, y, z) => (r(x, y) - r(x, z) * r(y, z)) / Math.sqrt((1 - r(x, z) ** 2) * (1 - r(y, z) ** 2));
  const f2 = v => v.toFixed(2), f3 = v => v.toFixed(3);
  const idx = fs.readFileSync(path.join(SITE, 'index.html'), 'utf8').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').replace(/&ndash;/g, '–').replace(/&minus;/g, '−').replace(/&nbsp;/g, ' ');
  okk(idx.includes(`${f2(Math.min(...A))}–${f2(Math.max(...A))}`) && idx.includes(`${f2(Math.min(...W))}–${f2(Math.max(...W))}`), 'overview: synthesised and hypothetical Δα ranges from the result files');
  okk(idx.includes(`differ by ${f3(Math.abs(mean(A) - mean(W)))}`), 'overview: difference of the means');
  okk(idx.includes(`r = −${f3(-r(W, L))}`) && idx.includes(`r = +${f3(pc(W, L, N))}`) && idx.includes(`+${f3(pc(W, N, L))}`), 'overview: pore-size correlation and partial correlations');
  const man = fs.readFileSync(path.join(SITE, '..', 'data/qmof_screen/qmof_eligible_manifest.csv'), 'utf8').trim().split('\n');
  okk(man[0].includes('synthesized') && man.length - 1 === 16229 && man.slice(1).every(l => /,True,(CSD|CoRE|Pyrene),/.test(l)), 'QMOF manifest: 16,229 eligible MOFs, every one marked synthesised');
  const pcode = fs.readFileSync(path.join(SITE, 'pipeline_code.html'), 'utf8');
  const RS2 = R('code/morphology/rescoring/results/rescoring_summary.json');
  okk(pcode.includes(`same lowest-energy face for ${RS2['MACE-MP-0'].same_cheapest_face_named} of the 171`) && pcode.includes(`same shape class for only ${RS2['MACE-MP-0'].same_class}`), 'pipeline page: MACE agreement numbers from rescoring_summary.json');
})();

console.log(fails ? `\n${fails} FAILURES` : '\nALL EVIDENCE CHECKS PASSED');
process.exit(fails ? 1 : 0);
