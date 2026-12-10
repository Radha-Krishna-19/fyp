/* pipeline_code_page.js: figures and code panels of pipeline_code.html.
   Data: pipeline_code_data.js (written by code/morphology/pipeline_walkthrough/build_page_data.py). */
{
const RO = window.ResizeObserver || class { constructor(f) { this.f = f; } observe() { try { this.f(); } catch (e) {} } };
const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const press = (q, b) => $$(q).forEach(x => { const on = x === b; x.setAttribute("aria-pressed", on); x.classList.toggle("active", on); });
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim() || "#888";
const COL = {Zn: "#8a82b8", N: "#3b62e0", C: "#4b4f55", H: "#e9ecef", O: "#e0352b"};
const RAD = {Zn: 0.62, N: 0.46, C: 0.44, H: 0.28, O: 0.48};
const f = (x, d = 3) => Number(x).toFixed(d);
const KW = /\b(def|return|for|in|if|elif|else|import|from|as|class|while|with|not|and|or|is|None|True|False|lambda|try|except|raise|yield|break|continue|pass|assert|self)\b/g;
function hl(src) {
  return src.split("\n").map(line => {
    let out = "", rest = line, m;
    const ci = (() => { let q = null; for (let i = 0; i < line.length; i++) { const ch = line[i]; if (q) { if (ch === q) q = null; } else if (ch === "'" || ch === '"') q = ch; else if (ch === "#") return i; } return -1; })();
    let code = ci >= 0 ? line.slice(0, ci) : line, com = ci >= 0 ? line.slice(ci) : "";
    code = esc(code).replace(/(&quot;|&#39;)(.*?)\1/g, '<span class="pc-s">$&</span>').replace(KW, '<span class="pc-k">$1</span>').replace(/\b(\d+\.?\d*(e-?\d+)?)\b/g, '<span class="pc-d">$1</span>');
    return code + (com ? '<span class="pc-c">' + esc(com) + "</span>" : "");
  }).join("\n");
}
function svgFig(id, draw) {
  const box = document.getElementById(id); if (!box) return; const s = box.querySelector("svg");
  const run = () => { const W = box.clientWidth, H = box.clientHeight; if (W > 0) { s.setAttribute("viewBox", `0 0 ${W} ${H}`); s.innerHTML = draw(W, H); } };
  const ro = new RO(run); ro.observe(box); box._redraw = run;
}
const T = (x, y, t, o = {}) => `<text x="${x}" y="${y}" font-family="system-ui,Segoe UI,Roboto,Arial,sans-serif" font-size="${o.s || 12}" fill="${o.c || "currentColor"}" text-anchor="${o.a || "start"}" ${o.b ? 'font-weight="600"' : ""}>${esc(t)}</text>`;

/* ---------- 3D viewer on canvas ---------- */
function Viewer(id, opts = {}) {
  const box = document.getElementById(id), cv = box.querySelector("canvas"), ctx = cv.getContext("2d");
  const V = {atoms: [], bonds: [], col: [], size: [], box: null, rx: opts.rx ?? -0.5, ry: opts.ry ?? 0.6, zoom: 1, auto: opts.auto ?? false, labels: []};
  let drag = null;
  function rot(p) { const [x, y, z] = p, cy = Math.cos(V.ry), sy = Math.sin(V.ry), cx = Math.cos(V.rx), sx = Math.sin(V.rx);
    const x1 = cy * x + sy * z, z1 = -sy * x + cy * z, y1 = cx * y - sx * z1, z2 = sx * y + cx * z1; return [x1, y1, z2]; }
  V.set = (atoms, bonds, col, size, cell) => { V.atoms = atoms; V.bonds = bonds; V.col = col; V.size = size || atoms.map(() => 1); V.box = cell || null;
    const c = [0, 1, 2].map(k => atoms.reduce((s, a) => s + a[k], 0) / atoms.length); V.c = c;
    V.R = Math.max(...atoms.map(a => Math.hypot(a[0] - c[0], a[1] - c[1], a[2] - c[2]))) || 1; V.draw(); };
  V.draw = () => {
    const W = box.clientWidth, H = box.clientHeight, dpr = window.devicePixelRatio || 1;
    if (cv.width !== Math.round(W * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    if (!ctx || !W) return; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H); if (!V.atoms.length) return;
    const sc = Math.min(W, H) / (2.25 * V.R) * V.zoom, cx = W / 2, cy = H / 2;
    const P = V.atoms.map(a => rot([a[0] - V.c[0], a[1] - V.c[1], a[2] - V.c[2]]));
    const sx = p => cx + p[0] * sc, sy = p => cy - p[1] * sc;
    if (V.box) { ctx.strokeStyle = css("--mut"); ctx.globalAlpha = .5; ctx.lineWidth = 1; const [A, B, C] = V.box, o = [0, 0, 0];
      const corner = (i, j, k) => rot([i * A[0] + j * B[0] + k * C[0] - V.c[0], i * A[1] + j * B[1] + k * C[1] - V.c[1], i * A[2] + j * B[2] + k * C[2] - V.c[2]]);
      const E = [[[0,0,0],[1,0,0]],[[0,0,0],[0,1,0]],[[0,0,0],[0,0,1]],[[1,1,0],[0,1,0]],[[1,1,0],[1,0,0]],[[1,1,0],[1,1,1]],[[1,0,1],[1,0,0]],[[1,0,1],[0,0,1]],[[1,0,1],[1,1,1]],[[0,1,1],[0,1,0]],[[0,1,1],[0,0,1]],[[0,1,1],[1,1,1]]];
      ctx.beginPath(); for (const [p, q] of E) { const a = corner(...p), b = corner(...q); ctx.moveTo(sx(a), sy(a)); ctx.lineTo(sx(b), sy(b)); } ctx.stroke(); ctx.globalAlpha = 1; }
    const items = [];
    V.bonds.forEach(([i, j]) => items.push([(P[i][2] + P[j][2]) / 2 - 0.01, 0, i, j]));
    P.forEach((p, i) => items.push([p[2], 1, i]));
    items.sort((a, b) => a[0] - b[0]);
    const zmin = -V.R, zr = 2 * V.R;
    for (const it of items) {
      if (it[1] === 0) { const a = P[it[2]], b = P[it[3]]; ctx.strokeStyle = css("--mut"); ctx.lineWidth = Math.max(1, sc * 0.09); ctx.globalAlpha = .75;
        ctx.beginPath(); ctx.moveTo(sx(a), sy(a)); ctx.lineTo(sx(b), sy(b)); ctx.stroke(); ctx.globalAlpha = 1; continue; }
      const i = it[2], p = P[i], r = Math.max(1.6, sc * 0.42 * V.size[i]), shade = 0.55 + 0.45 * (p[2] - zmin) / zr;
      ctx.beginPath(); ctx.arc(sx(p), sy(p), r, 0, 6.2832); ctx.fillStyle = V.col[i]; ctx.globalAlpha = 0.35 + 0.65 * shade; ctx.fill(); ctx.globalAlpha = 1;
      ctx.lineWidth = 0.8; ctx.strokeStyle = "rgba(0,0,0,.35)"; ctx.stroke(); }
  };
  const pt = e => e.touches ? e.touches[0] : e;
  cv.addEventListener("pointerdown", e => { drag = [e.clientX, e.clientY]; V.auto = false; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", e => { if (!drag) return; V.ry += (e.clientX - drag[0]) * 0.01; V.rx += (e.clientY - drag[1]) * 0.01; drag = [e.clientX, e.clientY]; V.draw(); });
  cv.addEventListener("pointerup", () => drag = null); cv.style.touchAction = "none"; cv.style.cursor = "grab";
  cv.addEventListener("wheel", e => { e.preventDefault(); V.zoom = Math.min(4, Math.max(0.5, V.zoom * (e.deltaY < 0 ? 1.1 : 0.9))); V.draw(); }, {passive: false});
  new RO(() => V.draw()).observe(box);
  return V;
}
function distBonds(sym, xyz, cell) {
  const cov = {H: 0.32, C: 0.75, N: 0.71, O: 0.66, Zn: 1.22}, out = [];
  for (let i = 0; i < xyz.length; i++) for (let j = i + 1; j < xyz.length; j++) {
    const d = Math.hypot(xyz[i][0] - xyz[j][0], xyz[i][1] - xyz[j][1], xyz[i][2] - xyz[j][2]);
    if (d < 1.18 * ((cov[sym[i]] || .8) + (cov[sym[j]] || .8)) && !(sym[i] === "H" && sym[j] === "H")) out.push([i, j]); }
  return out;
}

function init(D) {
  const S = D.S, F = D.F, M = D.M, DD = D.D, C = D.C, TT = D.T;
  C.pyscf_run = `from pyscf import gto, dft\n# atoms of one linker, positions taken from the ZIF-8 cell\nmol = gto.M(atom=linker_atoms, basis="def2-svp", charge=-1)\nprint(mol.nelectron)          # ${DD.linker.nelectron}: sum of Z over the atoms, plus 1 for the charge\nmf = dft.RKS(mol)\nmf.xc = "pbe"\nE = mf.kernel()               # self-consistent field loop\nrho = dft.numint.eval_rho(mol, ao_on_plane, mf.make_rdm1())   # density map`;
  C.cif = S.cif_text.split("\n").slice(0, 60).join("\n");
  $$("[data-code]").forEach(el => { const k = el.dataset.code; if (C[k]) el.innerHTML = (k === "cp2k_slab" || k === "s0_out") ? esc(C[k]) : hl(C[k]); });
  $$(".pc-copy").forEach(b => b.addEventListener("click", async () => { try { await navigator.clipboard.writeText(C[b.dataset.c]); b.textContent = "Copied"; } catch (e) { b.textContent = "Select and copy"; } }));

  /* hero + blocks viewers */
  const sym = S.atoms.sym, cart = S.atoms.cart, Lm = S.lattice.matrix;
  const inBonds = S.bonds.filter(b => b[4].every(v => v === 0)).map(b => [b[0], b[1]]);
  const hero = Viewer("hero", {auto: true}); hero.set(cart, inBonds, sym.map(s => COL[s]), sym.map(s => RAD[s]), Lm);
  const blk = Viewer("blkFig");
  const blockOf = new Array(sym.length).fill(-1); S.blocks.forEach((b, k) => b.atoms.forEach(a => blockOf[a] = k));
  const colEl = sym.map(s => COL[s]), colBl = sym.map((s, i) => { const b = S.blocks[blockOf[i]]; return !b ? "#999" : b.kind === "node" ? css("--node") : css("--linker"); });
  blk.set(cart, inBonds, colEl, sym.map(s => RAD[s]), Lm);
  $$("[data-bm]").forEach(b => b.addEventListener("click", () => { press("[data-bm]", b); blk.col = b.dataset.bm === "el" ? colEl : colBl; blk.draw(); }));
  let t0 = performance.now(); const reduce = !window.matchMedia || matchMedia("(prefers-reduced-motion: reduce)").matches || !window.requestAnimationFrame;
  const spin = t => { if (hero.auto && !reduce) { hero.ry += 0.004; hero.draw(); if (!reduce) requestAnimationFrame(spin); } }; if (!reduce) requestAnimationFrame(spin);

  /* 1 CIF */
  $("#cifText").textContent = C.cif + "\n...";
  const L = S.lattice; $("#cellTab").innerHTML = [["a, b, c (Å)", L.abc.map(v => f(v, 3)).join(", ")], ["α, β, γ", L.angles.map(v => f(v, 1) + "°").join(", ")], ["Volume", f(L.volume, 1) + " Å³"], ["Space group (no H)", S.space_group], ["Atoms in cell", sym.length]].map(r => `<tr><th>${r[0]}</th><td class="n">${esc(r[1])}</td></tr>`).join("");
  const pick = $("#atomPick"); const firsts = ["Zn", "N", "C", "H"].map(e => sym.indexOf(e)).concat([5, 40, 150]);
  pick.innerHTML = [...new Set(firsts)].map(i => `<option value="${i}">${sym[i]} atom #${i}</option>`).join("");
  const showFrac = () => { const i = +pick.value, x = S.atoms.frac[i], r = [0, 1, 2].map(k => x[0] * Lm[0][k] + x[1] * Lm[1][k] + x[2] * Lm[2][k]);
    $("#fracCalc").textContent = `fractional (x, y, z) = (${x.map(v => f(v, 5)).join(", ")})\n\nX = ${f(x[0], 5)} × ${f(Lm[0][0], 3)} + ${f(x[1], 5)} × ${f(Lm[1][0], 3)} + ${f(x[2], 5)} × ${f(Lm[2][0], 3)} = ${f(r[0], 4)} Å\nY = ${f(x[0], 5)} × ${f(Lm[0][1], 3)} + ${f(x[1], 5)} × ${f(Lm[1][1], 3)} + ${f(x[2], 5)} × ${f(Lm[2][1], 3)} = ${f(r[1], 4)} Å\nZ = ${f(x[0], 5)} × ${f(Lm[0][2], 3)} + ${f(x[1], 5)} × ${f(Lm[1][2], 3)} + ${f(x[2], 5)} × ${f(Lm[2][2], 3)} = ${f(r[2], 4)} Å\n\nelement "${sym[i]}" -> Z = ${S.element_table.find(e => e.el === sym[i]).Z}`; };
  pick.addEventListener("change", showFrac); showFrac();

  /* 2 atoms */
  const et = S.element_table; const tot = et.reduce((s, e) => s + e.e_all, 0), totv = et.reduce((s, e) => s + e.e_val, 0);
  $("#elTab").innerHTML = et.map(e => `<tr><td>${e.el}</td><td class="n">${e.n}</td><td class="n">${e.Z}</td><td class="n">${e.n} × ${e.Z} = ${e.e_all}</td><td class="n">${e.n} × ${e.val} = ${e.e_val}</td><td><code>${esc(e.config)}</code></td></tr>`).join("") + `<tr><td><b>Cell</b></td><td class="n"><b>${sym.length}</b></td><td></td><td class="n"><b>${tot}</b></td><td class="n"><b>${totv}</b></td><td></td></tr>`;
  // Horizontal bars, one per element. Light bar: all electrons; dark bar: the valence electrons a pseudopotential DFT keeps.
  const key = (x, y, op, txt, col) => `<rect x="${x}" y="${y - 10}" width="14" height="12" fill="${col || css("--text-3")}" opacity="${op}"/>` + T(x + 20, y, txt, {s: 12});
  svgFig("elFig", (W, H) => { const mx = Math.max(...et.map(e => e.e_all)), l = 44, top = 34, bot = 30, bw = (H - top - bot) / et.length - 10, sc = (W - l - 170) / mx;
    let s = key(l, 14, .35, "all electrons") + key(l + 120, 14, 1, "valence electrons DFT keeps");
    et.forEach((e, k) => { const y = top + k * (bw + 10);
      s += `<rect x="${l}" y="${y}" width="${e.e_all * sc}" height="${bw}" fill="${COL[e.el]}" opacity=".35"/><rect x="${l}" y="${y}" width="${e.e_val * sc}" height="${bw}" fill="${COL[e.el]}" stroke="#0004"/>` + T(l - 8, y + bw / 2 + 5, e.el, {a: "end", s: 14, b: 1}) + T(l + e.e_all * sc + 6, y + bw / 2 + 5, `${e.e_all} in total, ${e.e_val} kept`, {s: 13}); });
    return s + T(l, H - 8, `Electrons in one ZIF-8 cell, by element. Sum: ${tot} in total, ${totv} kept.`, {s: 12, c: css("--text-3")}); });

  /* 3 bonds */
  const bc = S.bonds.reduce((m, b) => (m[b[3]] = (m[b[3]] || 0) + 1, m), {});
  $("#bondCount").textContent = `${bc.org} organic bonds and ${bc.ML} Zn–N bonds`;

  /* 4 faces */
  $("#famTab").innerHTML = F.families.map(r => `<tr><td>${r.name}</td><td class="n">${r.n}</td><td class="n">${f(r.d_hkl, 3)}</td><td class="n">${r.order}</td><td class="n"><b>${f(r.d_eff, 3)}</b></td></tr>`).join("");
  // Bars: light = spacing from equation (2); dark = true repeat after the body-centring test. Axis in angstrom.
  svgFig("famFig", (W, H) => { const fs = F.families, mx = 17.5, l = 56, top = 34, bot = 44, bw = (H - top - bot) / fs.length - 12, sc = (W - l - 200) / mx;
    let s = key(l, 14, .22, "spacing from equation (2)", css("--acc")) + key(l + 190, 14, 1, "true repeat d_eff", css("--acc"));
    fs.forEach((r, k) => { const y = top + k * (bw + 12), same = Math.abs(r.d_hkl - r.d_eff) < 1e-6;
      s += `<rect x="${l}" y="${y}" width="${r.d_hkl * sc}" height="${bw}" fill="${css("--acc")}" opacity=".22"/><rect x="${l}" y="${y}" width="${r.d_eff * sc}" height="${bw}" fill="${css("--acc")}"/>` + T(l - 8, y + bw / 2 + 5, r.name, {a: "end", s: 14, b: 1}) + T(l + r.d_hkl * sc + 6, y + bw / 2 + 5, same ? `${f(r.d_eff, 2)} Å, unchanged` : `${f(r.d_eff, 2)} Å, halved from ${f(r.d_hkl, 2)}`, {s: 13}); });
    const ax = H - bot + 6; s += `<line x1="${l}" y1="${ax}" x2="${l + mx * sc}" y2="${ax}" stroke="${css("--border")}"/>`;
    [0, 5, 10, 15].forEach(v => s += T(l + v * sc, ax + 14, String(v), {a: "middle", s: 11, c: css("--text-3")}));
    return s + T(l, H - 4, "Spacing between identical layers (Å). Wider spacing: the face grows slower and ends up larger.", {s: 12, c: css("--text-3")}); });

  /* 5 slab */
  const sl = F.slab; $("#slabT").textContent = f(sl.thickness, 1); $("#slabN").textContent = sl.n_atoms; $("#slabA").textContent = f(sl.area, 2);
  const sv = Viewer("slabFig", {rx: -0.15, ry: 0.35}), brk = new Set(sl.broken_atoms);
  const bondsCut = distBonds(sl.sym, sl.cart), bondsHeal = distBonds(sl.healed_sym, sl.healed_cart);
  const setSlab = m => { if (m === "cut") sv.set(sl.cart.map(p => [p[0], p[2], p[1]]), bondsCut, sl.sym.map((s, i) => brk.has(i) ? "#e0352b" : COL[s]), sl.sym.map((s, i) => brk.has(i) ? 1.15 : RAD[s]));
    else sv.set(sl.healed_cart.map(p => [p[0], p[2], p[1]]), bondsHeal, sl.healed_sym.map((s, i) => i >= sl.n_atoms ? (s === "O" ? "#e0352b" : "#ffd23f") : COL[s]), sl.healed_sym.map((s, i) => i >= sl.n_atoms ? 1.1 : RAD[s]));
    $("#slabCap").textContent = m === "cut" ? "Just cut: a sheet of ZIF-8 with a {110} face on top and bottom. The 8 atoms drawn large in red (4 zinc, 4 nitrogen) each lost a Zn–N bond in the cut. Press \"After healing\" to see them mended." : "After healing: each broken bond is mended by one water molecule split in two, OH (red oxygen) on the zinc and H (yellow) on the nitrogen. 4 waters in all; no atom is left with a broken bond."; };
  setSlab("cut"); $$("[data-sm]").forEach(b => b.addEventListener("click", () => { press("[data-sm]", b); setSlab(b.dataset.sm); }));

  /* 6 SCF diagram */
  svgFig("scfFig", (W, H) => { const steps = ["1. Guess the density ρ", "2. Build the potential v_nuc + v_H[ρ] + v_xc[ρ]", "3. Solve for orbitals, fill N electrons", "4. New density ρ = Σ|φ|²", "Changed? Mix and go to 2.  Same? Done: energy E[ρ]"];
    const bh = Math.min(48, (H - 30) / steps.length - 10), bw = Math.min(W - 60, 420), x = (W - bw) / 2; let s = `<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="${css("--mut")}" stroke-width="1.6"/></marker></defs>`;
    steps.forEach((t, k) => { const y = 14 + k * (bh + 10), last = k === steps.length - 1;
      s += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="8" fill="${last ? css("--acc") : css("--bg")}" stroke="${css("--line")}"/>` + T(W / 2, y + bh / 2 + 5, t, {a: "middle", s: W < 420 ? 12 : 14, c: last ? "#fff" : null, b: k === 2});
      if (!last) s += `<line x1="${W / 2}" y1="${y + bh}" x2="${W / 2}" y2="${y + bh + 9}" stroke="${css("--mut")}" marker-end="url(#ah)"/>`; });
    const yb = 14 + 1 * (bh + 10) + bh / 2, ye = 14 + 4 * (bh + 10) + bh / 2;
    s += `<path d="M${x + bw} ${ye} H${x + bw + 18} V${yb} H${x + bw + 4}" fill="none" stroke="${css("--warm")}" stroke-width="1.6" marker-end="url(#ah)"/>`; return s; });

  /* 6b toy DFT */
  const toy = DD.toy, elPick = $("#elPick");
  const showToy = () => { const t = toy[elPick.value];
    $("#toyTab").innerHTML = [["Electrons N = Z", t.N], ["∫ρ dV after the loop", f(t.counted, 6)], ["Kinetic T", f(t.parts.kinetic, 5) + " Ha"], ["Nucleus–electron", f(t.parts.nucleus_electron, 5) + " Ha"], ["Hartree (cloud–cloud)", f(t.parts.hartree, 5) + " Ha"], ["Exchange–correlation", f(t.parts.xc, 5) + " Ha"], ["Total E", `<b>${f(t.E, 6)} Ha</b> = ${f(t.E * 27.211386, 2)} eV`], ["Orbital energies (Ha)", Object.entries(t.eigen).map(([k, v]) => k + " " + f(v, 4)).join(", ")], ["Iterations, time", `${t.history.length}, ${t.seconds} s`]].map(r => `<tr><th>${r[0]}</th><td class="n" style="white-space:normal">${r[1]}</td></tr>`).join("");
    $("#radFig")._redraw(); $("#convFig")._redraw(); };
  svgFig("radFig", (W, H) => { const t = toy[elPick.value], l = 44, b = 34, r = 12, top = 14; const xs = t.r.map(v => Math.log10(v)), ys = t.radial;
    const x0 = -3, x1 = 1.3, ym = Math.max(...ys) * 1.08, X = v => l + (v - x0) / (x1 - x0) * (W - l - r), Y = v => H - b - v / ym * (H - b - top);
    let p = ""; xs.forEach((x, i) => { if (x >= x0 && x <= x1) p += (p ? "L" : "M") + X(x).toFixed(1) + " " + Y(ys[i]).toFixed(1); });
    let s = `<path d="${p}" fill="none" stroke="${css("--acc")}" stroke-width="2"/>`;
    for (let e = -3; e <= 1; e++) s += `<line x1="${X(e)}" x2="${X(e)}" y1="${top}" y2="${H - b}" stroke="${css("--line")}"/>` + T(X(e), H - b + 16, e === 0 ? "1" : "10" + (e < 0 ? "⁻" + "¹²³"[ -e - 1] : e === 1 ? "" : ""), {a: "middle"});
    s += T(W / 2, H - 4, "distance from nucleus r (bohr, log scale)", {a: "middle"}) + T(l, top + 2, `${elPick.value}: 4πr²ρ, area = ${t.N} electrons`, {s: 13, b: 1});
    return s; });
  svgFig("convFig", (W, H) => { const t = toy[elPick.value], h = t.history.slice(1), l = 44, b = 30, top = 10, r = 10; const n = h.length;
    const ys = h.map(e => Math.log10(Math.max(e.dE, 1e-13))), y0 = -12, y1 = Math.max(4, ...ys), X = i => l + i / Math.max(1, n - 1) * (W - l - r), Y = v => H - b - (v - y0) / (y1 - y0) * (H - b - top);
    let s = ""; for (let e = y0; e <= y1; e += 4) s += `<line x1="${l}" x2="${W - r}" y1="${Y(e)}" y2="${Y(e)}" stroke="${css("--line")}"/>` + T(l - 6, Y(e) + 4, "1e" + e, {a: "end", s: 11});
    s += `<path d="${ys.map((v, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1)).join("")}" fill="none" stroke="${css("--warm")}" stroke-width="2"/>` + T(W / 2, H - 6, "iteration", {a: "middle"}); return s; });
  elPick.addEventListener("change", showToy); showToy();

  /* 6c pyscf */
  const lk = DD.linker;
  $("#pyTab").innerHTML = [["Atoms", lk.sym.join(" ")], ["Electrons (mol.nelectron)", lk.nelectron], ["Basis functions (def2-SVP)", lk.nbasis], ["SCF iterations", lk.scf.length], ["Total energy", `${f(lk.E_Ha, 6)} Ha = ${f(lk.E_eV, 2)} eV`], ["Highest occupied / lowest empty", `${f(lk.homo_eV, 2)} / ${f(lk.lumo_eV, 2)} eV`], ["Time on this laptop", lk.seconds + " s"]].map(r => `<tr><th>${r[0]}</th><td class="n" style="white-space:normal">${esc(r[1])}</td></tr>`).join("");
  const pbox = $("#planeFig"), pcv = pbox.querySelector("canvas"); let pmode = "rho";
  const drawPlane = () => { const W = pbox.clientWidth, H = pbox.clientHeight, dpr = devicePixelRatio || 1; const c = pcv.getContext && pcv.getContext("2d"); if (!c || !W) return; pcv.width = W * dpr; pcv.height = H * dpr; c.setTransform(dpr, 0, 0, dpr, 0, 0);
    const P = lk.plane, n = P.n, side = Math.min(W, H) - 16, ox = (W - side) / 2, oy = (H - side) / 2, cell = side / n, vals = pmode === "rho" ? P.log10rho : P.homo;
    const mx = pmode === "rho" ? 2 : Math.max(...vals.map(Math.abs)), mn = pmode === "rho" ? -4 : -mx;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const v = vals[j * n + i];
      if (pmode === "rho") { const t = Math.min(1, Math.max(0, (v - mn) / (mx - mn))); c.fillStyle = `hsl(${230 - 190 * t} ${55 + 35 * t}% ${12 + 70 * t}%)`; }
      else { const t = v / mx; c.fillStyle = t > 0 ? `rgba(220,60,40,${Math.min(1, Math.abs(t) * 1.4)})` : `rgba(40,90,220,${Math.min(1, Math.abs(t) * 1.4)})`; }
      c.fillRect(ox + i * cell, oy + (n - 1 - j) * cell, cell + 0.6, cell + 0.6); }
    lk.sym.forEach((s, k) => { const [u, v] = P.atoms2d[k], x = ox + (u + P.ext) / (2 * P.ext) * side, y = oy + side - (v + P.ext) / (2 * P.ext) * side;
      c.font = "600 12px system-ui,Segoe UI,Roboto,Arial,sans-serif"; c.fillStyle = pmode === "rho" ? "#fff" : css("--ink"); c.textAlign = "center"; c.fillText(s, x, y - 7); c.beginPath(); c.arc(x, y, 2.5, 0, 6.3); c.fill(); }); };
  new RO(drawPlane).observe(pbox); $("#planeCap").textContent = "Electron density in the plane of the ring (log scale). The bright spots are the atomic cores; the density between atoms is the bonds.";
  $$("[data-pm]").forEach(b => b.addEventListener("click", () => { press("[data-pm]", b); pmode = b.dataset.pm; drawPlane();
    $("#planeCap").textContent = pmode === "rho" ? "Electron density in the plane of the ring (log scale). The bright spots are the atoms' cores; the density between atoms is the bonds." : "The highest occupied orbital in the same plane: red and blue are the two signs of the wavefunction. This orbital holds the electrons that bind to zinc in the crystal."; }));
  svgFig("moFig", (W, H) => { const e = lk.mo_energy_eV, no = lk.n_occupied, lo = -32, hi = 12, l = 46, X = v => l + (v - lo) / (hi - lo) * (W - l - 12); let s = "";
    for (let v = -30; v <= 10; v += 10) s += `<line x1="${X(v)}" x2="${X(v)}" y1="16" y2="${H - 30}" stroke="${css("--line")}"/>` + T(X(v), H - 14, v + " eV", {a: "middle", s: 11});
    e.forEach((v, i) => { if (v < lo || v > hi) return; const occ = i < no; s += `<line x1="${X(v)}" x2="${X(v)}" y1="${occ ? 30 : 50}" y2="${occ ? H - 62 : H - 42}" stroke="${occ ? css("--acc") : css("--warm")}" stroke-width="2"/>`; });
    s += T(l, 12, `occupied: ${no} (blue)   empty (orange)`, {s: 12}); return s; });

  /* 7 CHGNet */
  const g = M.graph; $("#gEdges").textContent = `${g.n_atom_edges.toLocaleString()} directed atom-graph edges and ${g.n_bond_edges.toLocaleString()} bond-graph entries for 276 atoms`;
  svgFig("nbFig", (W, H) => { const nb = g.zn_neighbours, l = 30, r = 16, X = d => l + d / 6.2 * (W - l - r), yb = H - 34; let s = "";
    s += `<rect x="${X(0)}" y="18" width="${X(3) - X(0)}" height="${yb - 18}" fill="${css("--acc")}" opacity=".08"/>`;
    [0, 1, 2, 3, 4, 5, 6].forEach(d => s += `<line x1="${X(d)}" x2="${X(d)}" y1="18" y2="${yb}" stroke="${css("--line")}"/>` + T(X(d), yb + 16, d + " Å", {a: "middle", s: 11}));
    const cnt = {}; nb.forEach(([el, d]) => { const key = d.toFixed(1); cnt[key] = (cnt[key] || 0) + 1; const yy = yb - 10 - (cnt[key] - 1) * 11; s += `<circle cx="${X(d)}" cy="${yy}" r="${el === "H" ? 3.5 : 5}" fill="${COL[el]}" stroke="#0005"/>`; });
    s += `<circle cx="${X(0)}" cy="${yb - 10}" r="7" fill="${COL.Zn}" stroke="#0007"/>` + T(X(3) - 4, 32, "bond graph ≤ 3 Å", {a: "end", s: 12}) + T(X(6) - 2, 32, "atom graph ≤ 6 Å", {a: "end", s: 12}); return s; });
  svgFig("embFig", (W, H) => { const E = M.embedding_cos, n = E.labels.length, l = 36, top = 26, side = Math.min(W - l - 10, H - top - 10), c = side / n; let s = "";
    E.M.forEach((row, i) => row.forEach((v, j) => { const t = (v + 1) / 2; s += `<rect x="${l + j * c}" y="${top + i * c}" width="${c - 1}" height="${c - 1}" fill="${v >= 0 ? `rgba(36,73,184,${v})` : `rgba(180,70,26,${-v})`}"/>`;
      if (c > 30) s += T(l + j * c + c / 2, top + i * c + c / 2 + 4, v.toFixed(2), {a: "middle", s: 10, c: v > 0.55 ? "#fff" : null}); }));
    E.labels.forEach((t, i) => { s += T(l - 5, top + i * c + c / 2 + 4, t, {a: "end", s: 12, b: 1}) + T(l + i * c + c / 2, top - 8, t, {a: "middle", s: 12, b: 1}); }); return s; });
  const cb = M.chgnet_bulk, rl = M.relax;
  $("#chgTab").innerHTML = [["Unrelaxed cell (CIF positions)", `${f(cb.e_per_atom, 4)} eV/atom, largest force ${f(cb.fmax, 2)} eV/Å, ${cb.seconds} s`], ["Sum of the 276 atom energies", `${f(cb.sum_site, 2)} eV = 276 × ${f(cb.sum_site / 276, 4)}`], ["Relaxed (FIRE, fmax 0.05)", `<b>${f(rl.energies[rl.energies.length - 1], 7)} eV/atom</b> after ${rl.steps} steps, ${rl.seconds} s on CPU`], ["Team's e_bulk (GPU screen)", "−6.2795401 eV/atom"]].map(r => `<tr><th>${r[0]}</th><td class="n" style="white-space:normal">${r[1]}</td></tr>`).join("");
  svgFig("siteFig", (W, H) => { const els = ["Zn", "N", "C", "H"], l = 40, mx = 9.5, bw = (H - 30) / 4 - 10; let s = "";
    els.forEach((el, k) => { const y = 10 + k * (bw + 10), tot = -cb.site_energy_by_el[el], ref = -M.atomref[el], sc = (W - l - 120) / mx;
      s += `<rect x="${l}" y="${y}" width="${ref * sc}" height="${bw}" fill="${COL[el]}" opacity=".4" stroke="#0003"/><rect x="${l + ref * sc}" y="${y}" width="${Math.max(0, (tot - ref) * sc)}" height="${bw}" fill="${css("--acc")}"/>` + T(l - 6, y + bw / 2 + 5, el, {a: "end", s: 14, b: 1}) + T(l + tot * sc + 6, y + bw / 2 + 5, `${f(-tot, 2)} (ref ${f(-ref, 2)})`, {s: 12}); });
    return s; });
  svgFig("relaxFig", (W, H) => { const e = rl.energies, fm = rl.fmax, n = e.length, l = 54, r = 44, top = 14, b = 32, X = i => l + i / (n - 1) * (W - l - r);
    const e0 = Math.min(...e), e1 = Math.max(...e), Y = v => top + (e1 - v) / (e1 - e0) * (H - top - b), F0 = Math.log10(0.02), F1 = Math.log10(10), YF = v => top + (F1 - Math.log10(v)) / (F1 - F0) * (H - top - b); let s = "";
    [e0, (e0 + e1) / 2, e1].forEach(v => s += `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${css("--line")}"/>` + T(l - 6, Y(v) + 4, f(v, 3), {a: "end", s: 11}));
    [0.05, 1, 10].forEach(v => s += T(W - r + 6, YF(v) + 4, v + "", {s: 11, c: css("--warm")}));
    s += `<line x1="${l}" x2="${W - r}" y1="${YF(0.05)}" y2="${YF(0.05)}" stroke="${css("--warm")}" stroke-dasharray="4 4"/>`;
    s += `<path d="${e.map((v, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1)).join("")}" fill="none" stroke="${css("--acc")}" stroke-width="2.2"/>`;
    fm.forEach((v, i) => s += `<circle cx="${X(i)}" cy="${YF(v)}" r="2.6" fill="${css("--warm")}"/>`);
    s += T(W / 2, H - 8, "FIRE step", {a: "middle"}) + T(l, top + 2, "eV/atom", {s: 11, c: css("--acc")}) + T(W - r + 4, top + 2, "fmax", {s: 11, c: css("--warm")}); return s; });

  /* 8 MACE */
  const mb = M.mace_bulk, mi = M.mace_info;
  $("#maceTab").innerHTML = [["Model", mb.model + `, ${(mi.params / 1e6).toFixed(2)} M parameters`], ["Cutoff, layers", `${mi.r_max} Å, ${mi.num_interactions} interaction layers`], ["Unrelaxed ZIF-8 cell", `${f(mb.e_per_atom, 4)} eV/atom (CHGNet ${f(cb.e_per_atom, 4)}), ${mb.seconds} s`], ["Force agreement with CHGNet", `r = ${f(M.force_corr, 4)}`]].map(r => `<tr><th>${r[0]}</th><td class="n" style="white-space:normal">${esc(r[1])}</td></tr>`).join("");
  svgFig("parFig", (W, H) => { const a = cb.forces.flat(), b = mb.forces.flat(), m = 7, l = 44, bt = 34, side = Math.min(W - l - 10, H - bt - 10), X = v => l + (v + m) / (2 * m) * side, Y = v => 10 + side - (v + m) / (2 * m) * side; let s = "";
    [-6, -3, 0, 3, 6].forEach(v => s += `<line x1="${X(v)}" x2="${X(v)}" y1="10" y2="${10 + side}" stroke="${css("--line")}"/><line x1="${l}" x2="${l + side}" y1="${Y(v)}" y2="${Y(v)}" stroke="${css("--line")}"/>` + T(X(v), 10 + side + 15, v, {a: "middle", s: 11}) + T(l - 6, Y(v) + 4, v, {a: "end", s: 11}));
    s += `<line x1="${X(-m)}" y1="${Y(-m)}" x2="${X(m)}" y2="${Y(m)}" stroke="${css("--mut")}" stroke-dasharray="4 4"/>`;
    a.forEach((v, i) => s += `<circle cx="${X(v).toFixed(1)}" cy="${Y(b[i]).toFixed(1)}" r="2" fill="${css("--acc")}" opacity=".55"/>`);
    s += T(l + side / 2, H - 4, "CHGNet force (eV/Å)", {a: "middle"}) + T(l + 4, 22, "MACE force (eV/Å)", {s: 12}); return s; });

  /* 9 gamma */
  const dmu = $("#dmu");
  const showG = () => { const d = +dmu.value; $("#dmuV").textContent = f(d, 3); const t = TT;
    const num = t.E_slab - t.N * t.e_bulk - t.n_w * (t.E_w + d), g = num / (2 * t.A) * 16.0218;
    $("#gCalc").textContent = `E_slab           = ${f(t.E_slab, 5)} eV\nN × e_bulk       = ${t.N} × ${f(t.e_bulk, 7)} = ${f(t.N * t.e_bulk, 5)} eV\nn × (E_H2O + Δμ) = ${t.n_w} × (${f(t.E_w, 6)} + ${f(d, 4)}) = ${f(t.n_w * (t.E_w + d), 5)} eV\n\nnumerator        = ${f(num, 5)} eV\n2A               = 2 × ${f(t.A, 2)} = ${f(2 * t.A, 2)} Å²\nγ{110}           = ${f(num, 5)} / ${f(2 * t.A, 2)} × 16.0218\n                 = ${f(g, 4)} J/m²`; };
  dmu.addEventListener("input", showG); showG();
  $("#gTab").innerHTML = ["110", "111", "100"].map(k => `<tr><td>{${k}}</td><td class="n">${f(TT.g_free[k], 4)}</td><td class="n">${f(TT.g_liq[k], 4)}</td></tr>`).join("");

  /* 10 Wulff */
  const fams = F.families.map(r => ({name: r.name, key: r.rep.map(Math.abs).sort().join(""), normals: r.members.map(m => { const q = Math.hypot(...m); return m.map(v => v / q); })}));
  const keyOf = {"{100}": "100", "{110}": "110", "{111}": "111"};
  const FC = {"100": "#3b62e0", "110": "#1e9e8f", "111": "#e0352b"};
  let G = {...TT.g_liq};
  const presets = {liq: {...TT.g_liq}, free: {...TT.g_free}, bfdh: {}}; F.families.forEach(r => presets.bfdh[keyOf[r.name]] = 1 / r.d_eff);
  const wbox = $("#wFig"), wcv = wbox.querySelector("canvas"); let wr = {rx: -0.45, ry: 0.55}, wdrag = null;
  function wulff() { const planes = []; fams.forEach(fm => { const k = keyOf[fm.name]; fm.normals.forEach(n => planes.push({n, d: G[k], k})); });
    const V = [], eps = 1e-7;
    for (let i = 0; i < planes.length; i++) for (let j = i + 1; j < planes.length; j++) for (let k = j + 1; k < planes.length; k++) {
      const a = planes[i].n, b = planes[j].n, c = planes[k].n, det = a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]);
      if (Math.abs(det) < 1e-9) continue; const d1 = planes[i].d, d2 = planes[j].d, d3 = planes[k].d;
      const x = [ (d1 * (b[1] * c[2] - b[2] * c[1]) - a[1] * (d2 * c[2] - b[2] * d3) + a[2] * (d2 * c[1] - b[1] * d3)) / det,
                  (a[0] * (d2 * c[2] - b[2] * d3) - d1 * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * d3 - d2 * c[0])) / det,
                  (a[0] * (b[1] * d3 - d2 * c[1]) - a[1] * (b[0] * d3 - d2 * c[0]) + d1 * (b[0] * c[1] - b[1] * c[0])) / det ];
      if (planes.every(p => p.n[0] * x[0] + p.n[1] * x[1] + p.n[2] * x[2] <= p.d + 1e-6) && !V.some(v => Math.hypot(v[0] - x[0], v[1] - x[1], v[2] - x[2]) < 1e-6)) V.push(x); }
    const faces = []; planes.forEach(p => { const on = V.filter(v => Math.abs(p.n[0] * v[0] + p.n[1] * v[1] + p.n[2] * v[2] - p.d) < 1e-6); if (on.length < 3) return;
      const c = [0, 1, 2].map(q => on.reduce((s, v) => s + v[q], 0) / on.length), u0 = [on[0][0] - c[0], on[0][1] - c[1], on[0][2] - c[2]], un = Math.hypot(...u0), u = u0.map(v => v / un);
      const w = [p.n[1] * u[2] - p.n[2] * u[1], p.n[2] * u[0] - p.n[0] * u[2], p.n[0] * u[1] - p.n[1] * u[0]];
      on.sort((A, B) => Math.atan2((A[0] - c[0]) * w[0] + (A[1] - c[1]) * w[1] + (A[2] - c[2]) * w[2], (A[0] - c[0]) * u[0] + (A[1] - c[1]) * u[1] + (A[2] - c[2]) * u[2]) - Math.atan2((B[0] - c[0]) * w[0] + (B[1] - c[1]) * w[1] + (B[2] - c[2]) * w[2], (B[0] - c[0]) * u[0] + (B[1] - c[1]) * u[1] + (B[2] - c[2]) * u[2]));
      let area = 0; for (let q = 0; q < on.length; q++) { const A = on[q], B = on[(q + 1) % on.length]; const cr = [(A[1] - c[1]) * (B[2] - c[2]) - (A[2] - c[2]) * (B[1] - c[1]), (A[2] - c[2]) * (B[0] - c[0]) - (A[0] - c[0]) * (B[2] - c[2]), (A[0] - c[0]) * (B[1] - c[1]) - (A[1] - c[1]) * (B[0] - c[0])]; area += 0.5 * Math.hypot(...cr); }
      if (area > 1e-9) faces.push({poly: on, n: p.n, k: p.k, area}); });
    return faces; }
  function drawW() { const W = wbox.clientWidth, H = wbox.clientHeight, dpr = devicePixelRatio || 1; const c = wcv.getContext && wcv.getContext("2d");
    const faces = wulff(), cy = Math.cos(wr.ry), sy = Math.sin(wr.ry), cx = Math.cos(wr.rx), sx = Math.sin(wr.rx);
    const rot = p => { const x1 = cy * p[0] + sy * p[2], z1 = -sy * p[0] + cy * p[2]; return [x1, cx * p[1] - sx * z1, sx * p[1] + cx * z1]; };
    const R = Math.max(...faces.flatMap(fc => fc.poly.map(v => Math.hypot(...v)))), sc = Math.min(W, H) / (2.3 * R), light = [0.4, 0.6, 0.7];
    if (c && W) { wcv.width = W * dpr; wcv.height = H * dpr; c.setTransform(dpr, 0, 0, dpr, 0, 0); }
    if (c && W) faces.map(fc => ({...fc, rn: rot(fc.n), rp: fc.poly.map(rot)})).filter(fc => fc.rn[2] > 0).sort((a, b) => a.rn[2] - b.rn[2]).forEach(fc => {
      const sh = 0.55 + 0.45 * Math.max(0, fc.rn[0] * light[0] + fc.rn[1] * light[1] + fc.rn[2] * light[2]);
      c.beginPath(); fc.rp.forEach((p, i) => (i ? c.lineTo : c.moveTo).call(c, W / 2 + p[0] * sc, H / 2 - p[1] * sc)); c.closePath();
      c.fillStyle = FC[fc.k]; c.globalAlpha = sh; c.fill(); c.globalAlpha = 1; c.strokeStyle = "rgba(0,0,0,.45)"; c.lineWidth = 1; c.stroke(); });
    const tot = faces.reduce((s, fc) => s + fc.area, 0), fr = {}; faces.forEach(fc => fr[fc.k] = (fr[fc.k] || 0) + fc.area / tot);
    const pct = k => Math.round(100 * (fr[k] || 0)), only = k => pct(k) >= 99;
    const name = only("110") ? "rhombic dodecahedron" : only("100") ? "cube" : only("111") ? "octahedron" : pct("110") === 0 && pct("100") > 0 && pct("111") > 0 ? (pct("111") > pct("100") ? "truncated octahedron" : "truncated cube") : "mixed polyhedron";
    $("#wCap").innerHTML = `<b>${name}</b>: {110} ${pct("110")}%, {100} ${pct("100")}%, {111} ${pct("111")}% of the surface. Blue {100}, teal {110}, red {111}. Drag to turn.`; }
  wcv.style.touchAction = "none"; wcv.style.cursor = "grab";
  wcv.addEventListener("pointerdown", e => { wdrag = [e.clientX, e.clientY]; wcv.setPointerCapture(e.pointerId); });
  wcv.addEventListener("pointermove", e => { if (!wdrag) return; wr.ry += (e.clientX - wdrag[0]) * 0.01; wr.rx += (e.clientY - wdrag[1]) * 0.01; wdrag = [e.clientX, e.clientY]; drawW(); });
  wcv.addEventListener("pointerup", () => wdrag = null); new RO(drawW).observe(wbox);
  const sliders = () => { $("#wSl").innerHTML = ["110", "100", "111"].map(k => `<div class="pc-ctl"><label for="w${k}" style="width:7.5em">γ{${k}} / γ{110}</label><input id="w${k}" type="range" min="0.5" max="2.2" step="0.005" value="${(G[k] / G["110"]).toFixed(3)}" ${k === "110" ? "disabled" : ""} ><span class="sans" id="v${k}" >${(G[k] / G["110"]).toFixed(3)}</span></div>`).join("");
    ["100", "111"].forEach(k => $("#w" + k).addEventListener("input", e => { G[k] = G["110"] * +e.target.value; $("#v" + k).textContent = (+e.target.value).toFixed(3); $$("[data-wp]").forEach(x => { x.setAttribute("aria-pressed", "false"); x.classList.remove("active"); }); drawW(); })); };
  presets.hk = {"100": 0.2279, "110": 0.2639, "111": 0.1698}; presets.uio = {"100": 0.2674, "110": 0.2997, "111": 0.2011};
  const PN = [["liq", "ZIF-8, CHGNet, liquid water"], ["free", "ZIF-8, CHGNet, water molecule"], ["bfdh", "ZIF-8, BFDH (1/d_eff)"], ["hk", "HKUST-1, CHGNet"], ["uio", "UiO-66, CHGNet"]];
  $("#wPre").innerHTML = PN.map(([k, t], i) => `<button class="mode-btn${i ? "" : " active"}" data-wp="${k}" aria-pressed="${!i}">${esc(t)}</button>`).join("");
  $$("[data-wp]").forEach(b => b.addEventListener("click", () => { press("[data-wp]", b); G = {...presets[b.dataset.wp]}; sliders(); drawW(); }));
  sliders(); drawW();


  /* 15 other MOFs */
  const DM = D.M2 || {}, names = Object.keys(DM);
  if (names.length) {
    $("#mofPick").innerHTML = names.map((n, i) => `<button class="mode-btn${i ? "" : " active"}" data-mof="${esc(n)}" aria-pressed="${!i}">${esc(n)}</button>`).join("");
    const mv = Viewer("mofFig"); let cur = names[0], mm = "el";
    const showM = () => { const R = DM[cur], cE = R.sym.map(s => COL[s] || "#999"), cB = R.block_of.map(k => k < 0 ? "#999" : R.block_kind[k] === "node" ? css("--node") : css("--linker"));
      mv.set(R.cart, R.bonds_in, mm === "el" ? cE : cB, R.sym.map(s => RAD[s] || 0.5), R.matrix);
      const te = R.element_table.reduce((s, e) => s + e.e_all, 0), tv = R.element_table.reduce((s, e) => s + e.e_val, 0), bc = R.bond_counts, c = R.chgnet;
      $("#mofTab").innerHTML = [["Space group", `${R.space_group} (${R.crystal_system})`], ["Cell edge", f(R.abc[0], 3) + " Å"], ["Atoms in cell", R.sym.length], ["Electrons (all / valence)", `${te} / ${tv}`],
        ["Bonds", `${bc.org || 0} organic, ${bc.ML || 0} metal–ligand${bc.MO ? ", " + bc.MO + " metal–oxo" : ""}${bc.MM ? ", " + bc.MM + " metal–metal" : ""}`], ["Building blocks", Object.entries(R.blocks).map(([k, v]) => v + " × " + k).join(", ")],
        ["CHGNet", `${f(c.e0, 4)} → ${f(c.e_relaxed, 4)} eV/atom after ${c.steps} FIRE steps (${c.seconds} s)`]].map(r => `<tr><td class="dt-label">${r[0]}</td><td class="dt-note">${esc(r[1])}</td></tr>`).join("");
      $("#mofEl").innerHTML = R.element_table.map(e => `<tr><td>${e.el}</td><td>${e.n}</td><td>${e.Z}</td><td>${e.n} × ${e.Z} = ${e.e_all}</td><td>${e.n} × ${e.val} = ${e.e_val}</td></tr>`).join("");
      $("#mofFam").innerHTML = R.families.map(r => `<tr><td>${r.name}</td><td>${r.n}</td><td>${f(r.d_hkl, 3)}</td><td>${r.order}</td><td><b>${f(r.d_eff, 3)}</b></td></tr>`).join("");
      $("#mofCap").textContent = `${cur}: ${R.sym.length} atoms in the conventional cell, read from its CIF. Drag to turn it.`; };
    $$("[data-mof]").forEach(b => b.addEventListener("click", () => { press("[data-mof]", b); cur = b.dataset.mof; showM(); }));
    $$("[data-mm]").forEach(b => b.addEventListener("click", () => { press("[data-mm]", b); mm = b.dataset.mm; showM(); }));
    showM();
  }

  /* 11 openness */
  // Bars: share of each face's area that a CO2-sized probe can enter. Right-hand text: the face's share of the predicted crystal.
  svgFig("openFig", (W, H) => { const ks = ["110", "111", "100"], l = 54, top = 16, bot = 26, bw = (H - top - bot) / 3 - 14, sc = (W - l - 260) / 0.35; let s = "";
    ks.forEach((k, i) => { const y = top + i * (bw + 14), share = k === "110" ? 100 : 0;
      s += `<rect x="${l}" y="${y}" width="${TT.open_frac[k] * sc}" height="${bw}" fill="${FC[k]}"/>` + T(l - 6, y + bw / 2 + 5, `{${k}}`, {a: "end", s: 14, b: 1}) + T(l + TT.open_frac[k] * sc + 8, y + bw / 2 + 5, `${Math.round(TT.open_frac[k] * 100)}% open; ${share}% of the crystal's surface`, {s: 13}); });
    return s + T(l, H - 6, "Bar: share of the face a CO₂ molecule can enter. Only {110} appears on the predicted crystal.", {s: 12, c: css("--text-3")}); });
}
const load = window.PIPELINE_CODE_DATA ? Promise.resolve(window.PIPELINE_CODE_DATA) : Promise.reject(new Error("pipeline_code_data.js did not load"));
load.then(init).catch(e => { document.getElementById("main").insertAdjacentHTML("afterbegin", `<p class="note warm">The data file could not be loaded (${esc(e.message)}). The text is complete; the figures need data.json beside this page.</p>`); });
}
