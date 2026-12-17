/* compare.js - two crystals side by side (compare.html).
 * Each side runs the 3D page's pipeline (crystal3d_core.js) on a CIF: a preset (ZIF-8, HKUST-1, MOF-5, UiO-66, with the
 * team's computed energies from crystal3d_data.js) or a CIF the reader loads (energies estimated from broken bonds).
 * The table lines up the numbers of every step; each view shows the building blocks of one cell or the crystal.
 */
(function () {
  'use strict';
  var C3D = window.C3D, DATA = window.CRYSTAL3D_DATA, THREE = window.THREE;
  if (!C3D || !DATA || !document.getElementById('cmp-a')) return;
  var la = C3D.la, NAMES = C3D.NAMES || {};
  function cv(k, d) { return (getComputedStyle(document.documentElement).getPropertyValue(k) || '').trim() || d; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var model = 'CHGNet 0.3.0';
  var sides = { a: { preset: 'ZIF-8' }, b: { preset: 'HKUST-1' } };

  /* ---------------------------------------------------------------- one side */
  function run(side, text, preset, label) {
    var R = C3D.run(text, { name: label });
    var S = sides[side], st = document.querySelector('#cmp-' + side + ' .cmp-status');
    if (R.error) {
      st.textContent = R.error + (S.R ? ' The table still shows ' + S.label + '.' : ''); st.classList.add('bad');
      document.querySelector('#cmp-' + side + ' select').value = S.preset || '';
      return;
    }
    st.classList.remove('bad');
    S.R = R; S.preset = preset; S.label = label;
    analyse(side); draw(side); table();
    st.textContent = preset ? label + ': surface energies from the team\'s Kaggle run.' : label + ': structure from your file; face energies estimated from broken bonds.';
  }
  function energies(S) {
    var P = S.preset && DATA.presets[S.preset];
    return P ? { e: P.energies[model], cubic: true, kind: 'computed' } : { e: S.R.estimate, cubic: false, kind: 'estimate' };
  }
  function analyse(side) {
    var S = sides[side], R = S.R, E = energies(S), W = C3D.wulff(R, E.e, { cubic: E.cubic });
    S.E = E; S.W = W; S.info = null;
    if (W && W.bounded) {
      var pr = C3D.principal(C3D.corners([].concat.apply([], W.faces.map(function (f) { return f.pts; }))));
      var z = C3D.zinggClass(pr.ext);
      S.info = { ba: pr.ext[1] / pr.ext[0], cb: pr.ext[2] / pr.ext[1], zingg: z, name: R.lattice === 'cubic' ? C3D.cubicName(W.share) : z };
    }
  }

  /* ---------------------------------------------------------------- the two views */
  var gl = null; try { var cn = document.createElement('canvas'); gl = THREE && (cn.getContext('webgl') || cn.getContext('experimental-webgl')); } catch (e) { gl = null; }
  var views = {};
  function view(side) {
    if (views[side] || !gl) return views[side];
    var box = document.querySelector('#cmp-' + side + ' .cmp-view'), r = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); box.appendChild(r.domElement); r.domElement.setAttribute('aria-hidden', 'true');
    var V = { r: r, box: box, scene: new THREE.Scene(), cam: new THREE.PerspectiveCamera(30, 1, 0.1, 100), g: new THREE.Group(), yaw: 0.6, pitch: 0.35, mode: 'crystal' };
    V.scene.add(V.g); V.cam.position.set(0, 0, 5.4);
    var el = r.domElement, d = { on: false };
    el.addEventListener('pointerdown', function (e) { d.on = true; d.x = e.clientX; d.y = e.clientY; el.setPointerCapture(e.pointerId); });
    el.addEventListener('pointermove', function (e) { if (!d.on) return; V.yaw += (e.clientX - d.x) * 0.008; V.pitch = Math.max(-1.3, Math.min(1.3, V.pitch + (e.clientY - d.y) * 0.006)); d.x = e.clientX; d.y = e.clientY; render(side); });
    el.addEventListener('pointerup', function () { d.on = false; });
    views[side] = V; size(side);
    return V;
  }
  function size(side) { var V = views[side]; if (!V) return; var w = V.box.clientWidth, h = V.box.clientHeight; V.r.setSize(w, h, false); V.cam.aspect = w / h; V.cam.updateProjectionMatrix(); render(side); }
  window.addEventListener('resize', function () { size('a'); size('b'); });
  function render(side) { var V = views[side]; if (!V) return; V.g.rotation.set(V.pitch, V.yaw, 0); V.r.render(V.scene, V.cam); }
  function clear(V) { while (V.g.children.length) { var c = V.g.children.pop(); if (c.geometry) c.geometry.dispose(); if (c.material) c.material.dispose(); } }
  function draw(side) {
    var V = view(side), S = sides[side]; if (!V || !S.R) return;
    clear(V);
    var acc = cv('--brand', '#1d4ed8'), greys = [cv('--text-3', '#64748b'), cv('--border-strong', '#94a3b8'), '#475569', '#cbd5e1'];
    if (V.mode === 'crystal') {
      if (!S.W || !S.W.bounded) { render(side); return; }
      var rk = Object.keys(S.W.rates).sort(function (a, b) { return S.W.rates[a] - S.W.rates[b]; });
      var P = [].concat.apply([], S.W.faces.map(function (f) { return f.pts; })), Rm = P.reduce(function (m, p) { return Math.max(m, la.len(p)); }, 0) || 1, light = la.unit([0.4, 0.8, 0.6]);
      S.W.faces.forEach(function (f) {
        var pts = f.pts.map(function (p) { return la.sc(p, 1.25 / Rm); }), v = [], i = rk.indexOf(f.tag);
        for (var t = 1; t + 1 < pts.length; t++) v.push.apply(v, pts[0].concat(pts[t], pts[t + 1]));
        var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3));
        var n = la.unit(la.cross(la.sub(pts[1], pts[0]), la.sub(pts[2], pts[0])));
        V.g.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(i === 0 ? acc : greys[(i - 1) % greys.length]).multiplyScalar(0.62 + 0.38 * Math.abs(la.dot(n, light))), side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 })));
        var e = []; for (t = 0; t < pts.length; t++) e.push.apply(e, pts[t].concat(pts[(t + 1) % pts.length]));
        var ge = new THREE.BufferGeometry(); ge.setAttribute('position', new THREE.BufferAttribute(new Float32Array(e), 3));
        V.g.add(new THREE.LineSegments(ge, new THREE.LineBasicMaterial({ color: cv('--page', '#fff') })));
      });
    } else {
      // building blocks of one cell: one bead per block, and the metal-linker bonds between them
      var R = S.R, c0 = R.center, rel = function (p) { return la.sub(p, c0); };
      var Rm2 = la.len(la.add(la.add(R.cell[0], R.cell[1]), R.cell[2])) / 2, k = 1.3 / Rm2;
      var pos = [], col = [], lines = [];
      R.blocks.forEach(function (B) { var p = la.sc(rel(B.centroid), k), c = new THREE.Color(B.type === 'metal' ? cv('--node', '#b91c1c') : cv('--linker', '#1d4ed8')); pos.push(p[0], p[1], p[2]); col.push(c.r, c.g, c.b); });
      R.bonds.forEach(function (b) { if (!b.inter) return; var A = R.atoms[b.a], Bt = R.atoms[b.b], ca = la.sc(rel(R.blocks[A.block].centroid), k), sh = la.sub(la.add(A.pos, b.vec), Bt.pos);
        lines.push.apply(lines, ca.concat(la.sc(la.add(rel(R.blocks[Bt.block].centroid), sh), k))); });
      var gp = new THREE.BufferGeometry(); gp.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); gp.setAttribute('color', new THREE.BufferAttribute(new Float32Array(col), 3));
      V.g.add(new THREE.Points(gp, new THREE.PointsMaterial({ size: 0.16, vertexColors: true, sizeAttenuation: true })));
      var M = R.cell, cn = [], e2 = [];
      for (var q = 0; q < 8; q++) cn.push(la.sc(la.sub(la.add(la.add(la.sc(M[0], q & 1), la.sc(M[1], (q >> 1) & 1)), la.sc(M[2], (q >> 2) & 1)), c0), k));
      [[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]].forEach(function (p) { e2.push.apply(e2, cn[p[0]].concat(cn[p[1]])); });
      var gc = new THREE.BufferGeometry(); gc.setAttribute('position', new THREE.BufferAttribute(new Float32Array(e2), 3));
      V.g.add(new THREE.LineSegments(gc, new THREE.LineBasicMaterial({ color: cv('--border-strong', '#94a3b8'), transparent: true, opacity: 0.6 })));
      var gl2 = new THREE.BufferGeometry(); gl2.setAttribute('position', new THREE.BufferAttribute(new Float32Array(lines), 3));
      V.g.add(new THREE.LineSegments(gl2, new THREE.LineBasicMaterial({ color: cv('--text-3', '#64748b'), transparent: true, opacity: 0.7 })));
    }
    render(side);
  }

  /* ---------------------------------------------------------------- the table */
  // the distance rule also joins metal–carbon and metal–metal pairs, which chemists would not call bonds (as the 3D page says)
  function oddBonds(R) {
    var T = R.pairs.types, odd = Object.keys(T).filter(function (t) { var e = t.split('–'); return C3D.isMetal(e[0]) && (e[1] === 'C' || C3D.isMetal(e[1])); });
    var mc = odd.some(function (t) { return t.split('–')[1] === 'C'; });
    return odd.length ? '; the distance rule also joins ' + odd.map(function (t) { return T[t] + ' ' + t; }).join(' and ') + ' pairs, which chemists would not call bonds' +
      (mc ? ' (a metal–carbon join can fold linkers into a hub, so read the next three rows with care)' : '') : '';
  }
  function rows(S) {
    if (!S.R) return null;
    var R = S.R, E = S.E, W = S.W, P = S.preset && DATA.presets[S.preset];
    var hub = Object.keys(R.conn.hub), lnk = Object.keys(R.conn.linker);
    var fam = R.families.filter(function (f, i, A) { return A.findIndex(function (g) { return g.base === f.base; }) === i; });
    var rates = W && W.rates ? Object.keys(W.rates).sort(function (a, b) { return W.rates[a] - W.rates[b]; }) : [];
    var unit = E.kind === 'computed' ? ' J/m²' : ' per nm²', dig = E.kind === 'computed' ? 4 : 2;
    return [
      ['Formula (one cell)', R.formula],
      ['Lattice, space group', (R.lattice || '') + (R.spaceGroup ? ', ' + R.spaceGroup : '')],
      ['Atoms, bonds', R.atoms.length + ' atoms, ' + R.bonds.length + ' bonds' + oddBonds(R)],
      ['Building blocks', R.nMetalBlocks + (R.nMetalBlocks === 1 ? ' hub, ' : ' hubs, ') + R.nLinkerBlocks + (R.nLinkerBlocks === 1 ? ' linker' : ' linkers')],
      ['Metal–linker bonds per hub', hub.join(' or ')],
      ['Metal–linker bonds per linker', lnk.join(' or ')],
      ['The metal holds', R.shell.n + ' ' + R.shell.el.join('/') + ' at ' + R.shell.dmin.toFixed(2) + (R.shell.dmax - R.shell.dmin > 0.02 ? '–' + R.shell.dmax.toFixed(2) : '') + ' Å'],
      ['Face families (spacing)', fam.map(function (f) { return f.base + ' ' + f.d.toFixed(2) + ' Å'; }).join(', ')],
      ['Cut of the widest family', R.cut.family + ': ' + (R.cut.perArea * 100).toFixed(2) + ' broken bonds per nm²'],
      ['Face energies', rates.map(function (k) { return k + ' ' + W.rates[k].toFixed(dig); }).join(', ') + (rates.length ? unit : '') + (E.kind === 'computed' ? ' (' + model.replace(' 0.3.0', '').replace('-MP-0', '') + ')' : ' (estimate from broken bonds)')],
      ['Cheapest face', rates[0] || '–'],
      ['Crystal shape', S.info ? S.info.name : 'no closed shape'],
      ['Share of the surface', W && W.share ? Object.keys(W.share).sort(function (a, b) { return W.share[b] - W.share[a]; }).filter(function (k) { return W.share[k] >= 0.005; }).map(function (k) { return k + ' ' + Math.round(W.share[k] * 100) + '%'; }).join(', ') : '–'],
      ['b/a, c/b (Zingg)', S.info ? S.info.ba.toFixed(2) + ', ' + S.info.cb.toFixed(2) + ' (' + S.info.zingg + ')' : '–'],
      ['Laboratory crystals', P ? P.lab_shape + (P.lab_face ? ', ' + P.lab_face + ' faces' : '') + ' (' + P.lab_evidence + ' evidence)' : 'no record']
    ];
  }
  function table() {
    var A = rows(sides.a), B = rows(sides.b), box = document.getElementById('cmp-table');
    if (!A || !B) return;
    box.innerHTML = '<table><thead><tr><th scope="col">Step</th><th scope="col">' + esc(sides.a.label) + '</th><th scope="col">' + esc(sides.b.label) + '</th></tr></thead><tbody>' +
      A.map(function (r, i) { var diff = String(r[1]) !== String(B[i][1]); return '<tr' + (diff ? '' : ' class="same"') + '><th scope="row">' + r[0] + '</th><td>' + esc(r[1]) + '</td><td>' + esc(B[i][1]) + '</td></tr>'; }).join('') +
      '</tbody></table>';
  }

  /* ---------------------------------------------------------------- controls */
  ['a', 'b'].forEach(function (side) {
    var root = document.getElementById('cmp-' + side), sel = root.querySelector('select'), file = root.querySelector('input[type=file]');
    sel.innerHTML = Object.keys(DATA.presets).map(function (k) { return '<option value="' + k + '"' + (k === sides[side].preset ? ' selected' : '') + '>' + k + '</option>'; }).join('') + '<option value="" disabled>your CIF</option>';
    sel.addEventListener('change', function () { var P = DATA.presets[sel.value]; if (P) run(side, P.cif_text, sel.value, sel.value); });
    file.addEventListener('change', function () {
      var f = file.files && file.files[0]; if (!f) return;
      if (f.size > 5e6) { root.querySelector('.cmp-status').textContent = 'That file is larger than 5 MB; a CIF for one cell is usually far smaller.'; return; }
      f.text().then(function (t) { sel.value = ''; run(side, t, null, f.name.replace(/\.[^.]+$/, '')); });
    });
    root.querySelectorAll('input[name="cmp-mode-' + side + '"]').forEach(function (r) { r.addEventListener('change', function () { if (r.checked && views[side]) { views[side].mode = r.value; draw(side); } }); });
    if (!gl) root.querySelector('.cmp-view').innerHTML = '<p class="sd" style="padding:12px">This browser cannot draw 3D (WebGL); the table still has every number.</p>';
    var P = DATA.presets[sides[side].preset]; run(side, P.cif_text, sides[side].preset, sides[side].preset);
  });
  document.querySelectorAll('input[name="cmp-model"]').forEach(function (r) { r.addEventListener('change', function () { if (!r.checked) return; model = r.value; ['a', 'b'].forEach(function (s) { if (sides[s].R) { analyse(s); draw(s); } }); table(); }); });
  new MutationObserver(function () { draw('a'); draw('b'); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
})();
