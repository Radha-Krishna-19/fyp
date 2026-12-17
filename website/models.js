/* models.js - the model explorer (models.html).
 * Data: model_explorer_data.js (code/morphology/rescoring/build_model_explorer.py): for each MOF of the second-model
 * run, its face families as plane normals and each family's surface energy under CHGNet (the screen's values),
 * MACE-MP-0 and uMOF-MH, with the class and lowest-energy face each model's run recorded.
 * Shapes are built with the site's Wulff code (crystal3d_core.js, C3D.wulffFams) and named with the pipeline's rules
 * (C3D.zinggClass, C3D.cubicName). The counts are the run's own: lowest-energy face and class, over the MOFs CHGNet names.
 */
(function () {
  'use strict';
  var D = window.MODEL_EXPLORER, C3D = window.C3D, THREE = window.THREE;
  if (!D || !C3D || !document.getElementById('mx-mof')) return;
  var MODELS = ['CHGNet 0.3.0', 'MACE-MP-0', 'uMOF-MH'], SHORT = { 'CHGNet 0.3.0': 'CHGNet', 'MACE-MP-0': 'MACE-MP-0', 'uMOF-MH': 'uMOF-MH' };
  var NAMED = ['lath', 'needle/rod', 'plate', 'block/prism'];
  var la = C3D.la;
  function cv(k, d) { return (getComputedStyle(document.documentElement).getPropertyValue(k) || '').trim() || d; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var byId = {}; D.mofs.forEach(function (m) { byId[m.id] = m; });
  var differ = {}; (D.check.differ || []).forEach(function (t) { var p = t.split(': ')[0].split(' '); differ[p[0] + '|' + p.slice(1).join(' ')] = t.split(': ')[1]; });

  /* ---------------------------------------------------------------- the run's counts */
  var base = D.mofs.filter(function (m) { return NAMED.indexOf(m.models['CHGNet 0.3.0'].cls) >= 0; });
  function agree(model) {
    var f = 0, c = 0;
    base.forEach(function (m) { if (m.models[model].lowest === m.models['CHGNet 0.3.0'].lowest) f++; if (m.models[model].cls === m.models['CHGNet 0.3.0'].cls) c++; });
    return { n: base.length, face: f, cls: c };
  }
  var A = agree('MACE-MP-0'), U = agree('uMOF-MH');
  var keys = document.getElementById('mx-keys');
  if (keys) keys.innerHTML = '<div><b>' + A.face + ' of ' + A.n + '</b>MOFs keep their lowest-energy face under MACE-MP-0</div>' +
    '<div><b>' + A.cls + ' of ' + A.n + '</b>keep their shape class under MACE-MP-0</div>' +
    '<div><b>' + U.cls + ' of ' + U.n + '</b>keep their shape class under uMOF-MH</div>';

  /* ---------------------------------------------------------------- choosing a MOF */
  var sel = document.getElementById('mx-mof'), find = document.getElementById('mx-find'), only = document.getElementById('mx-only');
  var filterIds = null, current = null;
  function changes(m) { return MODELS.some(function (k) { return m.models[k].cls !== m.models['CHGNet 0.3.0'].cls; }); }
  function label(m) { return m.id + ' · ' + (m.formula || '') + ' · ' + MODELS.map(function (k) { return m.models[k].cls; }).join(' / '); }
  function fillList() {
    var q = (find.value || '').toLowerCase(), keep = D.mofs.filter(function (m) {
      if (filterIds && filterIds.indexOf(m.id) < 0) return false;
      if (only.checked && !changes(m)) return false;
      return !q || label(m).toLowerCase().indexOf(q) >= 0;
    });
    sel.innerHTML = keep.map(function (m) { return '<option value="' + m.id + '"' + (current && m.id === current.id ? ' selected' : '') + '>' + esc(label(m)) + (m.fams.length ? '' : ' (no lattice)') + '</option>'; }).join('');
    if (!keep.length) sel.innerHTML = '<option value="">no MOF matches</option>';
    if (keep.length && (!current || keep.indexOf(current) < 0)) choose(keep[0].id);
  }
  find.addEventListener('input', fillList); only.addEventListener('change', function () { filterIds = null; markCell(null); fillList(); });
  sel.addEventListener('change', function () { if (sel.value) choose(sel.value); });

  /* ---------------------------------------------------------------- the shape at position t (0 CHGNet, 1 MACE, 2 uMOF-MH) */
  // the pipeline writes cubic names with underscores (rhombic_dodecahedron, mixed_dominant_{100}); the page with words
  function nice(c) { return String(c).replace(/^mixed_dominant_(.*)$/, 'mixed shape, mostly $1').replace(/_/g, ' '); }
  function same(a, b) { a = nice(a); b = nice(b); return a === b || (a === 'mixed' && b.indexOf('mixed') === 0); }
  function energiesAt(m, t) {
    var a = Math.min(1, Math.floor(t)), f = t - a, A0 = m.models[MODELS[a]].gamma, B0 = m.models[MODELS[Math.min(2, a + 1)]].gamma, e = {};
    m.fams.forEach(function (F) { var x = A0[F.name], y = B0[F.name]; if (x == null || y == null) return; e[F.name] = x + (y - x) * f; });
    return e;
  }
  function shapeAt(m, t) {
    var e = energiesAt(m, t), fams = [], rates = {}, neg = [];
    m.fams.forEach(function (F) { var g = e[F.name]; if (g == null) return; if (!(g > 0)) { neg.push(F.name); return; } fams.push({ label: F.name, members: F.normals }); rates[F.name] = g; });
    if (neg.length) return { undefined: true, neg: neg, e: e };
    var W = C3D.wulffFams(fams, rates);
    if (!W || !W.bounded) return { open: true, e: e };
    var V = C3D.corners([].concat.apply([], W.faces.map(function (f) { return f.pts; })));
    var pr = C3D.principal(V), cls = C3D.zinggClass(pr.ext);
    return { W: W, e: e, cls: m.cs === 'cubic' ? C3D.cubicName(W.share) : cls, ext: pr.ext };
  }

  /* ---------------------------------------------------------------- the 3D view */
  var view = document.getElementById('mx-view'), msg = document.getElementById('mx-msg'), gl = null, renderer, scene, camera, group, drag = { on: false, yaw: 0.6, pitch: 0.35 };
  try { var cnv = document.createElement('canvas'); gl = THREE && (cnv.getContext('webgl') || cnv.getContext('experimental-webgl')); } catch (e) { gl = null; }
  if (gl) {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    view.insertBefore(renderer.domElement, msg);
    renderer.domElement.setAttribute('aria-hidden', 'true');
    scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100); camera.position.set(0, 0, 5.2);
    group = new THREE.Group(); scene.add(group);
    var size = function () { var w = view.clientWidth, h = view.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); draw(); };
    window.addEventListener('resize', size); setTimeout(size, 0);
    var el = renderer.domElement;
    el.addEventListener('pointerdown', function (e) { drag.on = true; drag.x = e.clientX; drag.y = e.clientY; el.setPointerCapture(e.pointerId); });
    el.addEventListener('pointermove', function (e) { if (!drag.on) return; drag.yaw += (e.clientX - drag.x) * 0.008; drag.pitch = Math.max(-1.3, Math.min(1.3, drag.pitch + (e.clientY - drag.y) * 0.006)); drag.x = e.clientX; drag.y = e.clientY; draw(); });
    el.addEventListener('pointerup', function () { drag.on = false; });
  } else msg.textContent = 'This browser cannot draw 3D (WebGL); the tables still show every number.';
  var famColour = {};
  function colours(m) {
    // the CHGNet cheapest family gets the accent, the others greys from dark to light by CHGNet energy
    var g = m.models['CHGNet 0.3.0'].gamma, names = m.fams.map(function (f) { return f.name; }).sort(function (a, b) { return (g[a] || 9) - (g[b] || 9); });
    var greys = [cv('--text-3', '#64748b'), cv('--border-strong', '#94a3b8'), '#475569', '#cbd5e1', '#334155', '#e2e8f0'];
    famColour = {}; names.forEach(function (n, i) { famColour[n] = i === 0 ? cv('--brand', '#1d4ed8') : greys[(i - 1) % greys.length]; });
  }
  var last = null;
  function draw() {
    if (!renderer) return;
    group.rotation.set(drag.pitch, drag.yaw, 0);
    renderer.render(scene, camera);
  }
  function show(S) {
    if (!renderer) return;
    while (group.children.length) { var c = group.children.pop(); c.geometry.dispose(); c.material.dispose(); }
    if (!S.W) { draw(); return; }
    var V = [].concat.apply([], S.W.faces.map(function (f) { return f.pts; })), R = V.reduce(function (r, p) { return Math.max(r, la.len(p)); }, 0) || 1;
    var light = la.unit([0.4, 0.8, 0.6]);
    S.W.faces.forEach(function (f) {
      var pts = f.pts.map(function (p) { return la.sc(p, 1.25 / R); }), v = [];
      for (var t = 1; t + 1 < pts.length; t++) v.push.apply(v, pts[0].concat(pts[t], pts[t + 1]));
      var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3));
      var n = la.unit(la.cross(la.sub(pts[1], pts[0]), la.sub(pts[2], pts[0]))), shade = 0.62 + 0.38 * Math.abs(la.dot(n, light));
      var col = new THREE.Color(famColour[f.tag] || '#888').multiplyScalar(shade);
      group.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 })));
      var e = []; for (t = 0; t < pts.length; t++) e.push.apply(e, pts[t].concat(pts[(t + 1) % pts.length]));
      var ge = new THREE.BufferGeometry(); ge.setAttribute('position', new THREE.BufferAttribute(new Float32Array(e), 3));
      group.add(new THREE.LineSegments(ge, new THREE.LineBasicMaterial({ color: cv('--page', '#fff') })));
    });
    draw();
  }

  /* ---------------------------------------------------------------- one MOF */
  var tIn = document.getElementById('mx-t'), side = document.getElementById('mx-side'), note = document.getElementById('mx-note');
  function choose(id) {
    current = byId[id]; if (!current) return;
    sel.value = id; colours(current); update();
  }
  function update() {
    var m = current, t = +tIn.value; if (!m) return;
    if (!m.fams.length) { msg.textContent = 'The rescoring input has no lattice for this MOF, so its shape cannot be drawn; its numbers are in the table.'; show({}); }
    else {
      var S = shapeAt(m, t);
      var end = Math.abs(t - Math.round(t)) < 1e-6 ? MODELS[Math.round(t)] : null;
      if (S.undefined) { msg.textContent = 'No shape here: ' + S.neg.join(', ') + ' would cost less than nothing (a negative surface energy), so the Wulff construction is undefined.'; show({}); }
      else if (S.open) { msg.textContent = 'The faces do not close here: the crystal would grow without end in some direction.'; show({}); }
      else {
        var rec = end ? m.models[end].cls : null;
        msg.textContent = end ? SHORT[end] + ': ' + nice(rec) + (same(rec, S.cls) ? '' : ' (the run\'s class; the rounded energies stored give ' + S.cls + ')')
          : 'Between ' + SHORT[MODELS[Math.floor(t)]] + ' and ' + SHORT[MODELS[Math.min(2, Math.floor(t) + 1)]] + ': ' + S.cls + ' (energies in between, computed here)';
        show(S);
      }
    }
    // the table: every family's energy under each model, the lowest in bold
    var rows = m.fams.length ? m.fams.map(function (F) { return F.name; }) : Object.keys(m.models['CHGNet 0.3.0'].gamma);
    var low = {}; MODELS.forEach(function (k) { var g = m.models[k].gamma, best = null; rows.forEach(function (r) { if (g[r] != null && (best == null || g[r] < g[best])) best = r; }); low[k] = best; });
    var fmt = function (v) { return v == null ? '–' : v.toFixed(4); };
    side.innerHTML = '<table><thead><tr><th>Face</th>' + MODELS.map(function (k) { return '<th>' + SHORT[k] + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr><td><span style="display:inline-block;width:10px;height:10px;margin-right:6px;background:' + (famColour[r] || '#888') + '"></span>' + r + '</td>' +
        MODELS.map(function (k) { var v = m.models[k].gamma[r]; return '<td' + (low[k] === r ? ' class="low"' : '') + '>' + fmt(v) + '</td>'; }).join('') + '</tr>'; }).join('') +
      '</tbody></table><p class="sd" style="font-size:13.5px;margin:6px 0 0">Surface energies in J/m²; bold is each model\'s cheapest face.</p>' +
      '<div class="mx-cls">' + MODELS.map(function (k, i) { return '<div' + (Math.round(t) === i ? ' class="on"' : '') + '>' + SHORT[k] + '<b>' + esc(nice(m.models[k].cls)) + '</b>cheapest face ' + esc(m.models[k].lowest || '–') + '</div>'; }).join('') + '</div>' +
      '<p class="sd" style="font-size:13.5px">' + esc(m.id) + (m.formula ? ', ' + esc(m.formula) : '') + (m.sg ? ', ' + esc(m.sg) + ' (' + esc(m.cs) + ')' : '') + '.</p>';
    var notes = MODELS.filter(function (k) { return differ[m.id + '|' + k]; });
    note.textContent = notes.length ? 'Note: for ' + notes.map(function (k) { return SHORT[k]; }).join(' and ') + ' this MOF sits on a class border; the stored energies are rounded to 4 decimals, and rebuilt from them its shape gets another class than the run recorded. The run\'s class is shown.' : '';
    scatter();
  }
  tIn.addEventListener('input', update);
  document.querySelectorAll('.mx-ticks button').forEach(function (b) { b.addEventListener('click', function () { glide(+b.getAttribute('data-t')); }); });
  var glideId = 0;
  function glide(to) {
    var from = +tIn.value, id = ++glideId, n = 24, i = 0;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { tIn.value = to; update(); return; }
    (function step() { if (id !== glideId) return; i++; var f = i / n; tIn.value = from + (to - from) * (f * f * (3 - 2 * f)); update(); if (i < n) requestAnimationFrame(step); })();
  }

  /* ---------------------------------------------------------------- the class matrix */
  var matrixBox = document.getElementById('mx-matrix'), selCell = null;
  function matrix(model) {
    var cls = NAMED.concat(['other']), M = {};
    var key = function (c) { return NAMED.indexOf(c) >= 0 ? c : 'other'; };
    base.forEach(function (m) { var r = key(m.models['CHGNet 0.3.0'].cls), c = key(m.models[model].cls); (M[r + '|' + c] = M[r + '|' + c] || []).push(m.id); });
    return '<table class="mx-matrix"><caption class="sd" style="text-align:left;caption-side:top">CHGNet (rows) against ' + SHORT[model] + ' (columns), ' + base.length + ' MOFs. "other" is undefined, open or a cubic polyhedron name.</caption><thead><tr><th></th>' +
      cls.map(function (c) { return '<th scope="col">' + c + '</th>'; }).join('') + '</tr></thead><tbody>' +
      NAMED.map(function (r) { return '<tr><th scope="row">' + r + '</th>' + cls.map(function (c) { var l = M[r + '|' + c] || [];
        return '<td class="' + (r === c ? 'diag' : '') + '" data-cell="' + model + '|' + r + '|' + c + '">' + (l.length ? '<button type="button" aria-label="' + l.length + ' MOFs: ' + r + ' under CHGNet, ' + c + ' under ' + SHORT[model] + '">' + l.length + '</button>' : '') + '</td>'; }).join('') + '</tr>'; }).join('') +
      '</tbody></table>';
  }
  matrixBox.innerHTML = matrix('MACE-MP-0') + matrix('uMOF-MH');
  matrixBox.addEventListener('click', function (e) {
    var td = e.target.closest('td[data-cell]'); if (!td || !td.querySelector('button')) return;
    var p = td.getAttribute('data-cell').split('|'), model = p[0], r = p[1], c = p[2];
    var key = function (x) { return NAMED.indexOf(x) >= 0 ? x : 'other'; };
    filterIds = base.filter(function (m) { return key(m.models['CHGNet 0.3.0'].cls) === r && key(m.models[model].cls) === c; }).map(function (m) { return m.id; });
    only.checked = false; find.value = ''; markCell(td); current = null; fillList();
    document.getElementById('mx-one').scrollIntoView({ behavior: 'smooth' });
  });
  function markCell(td) { if (selCell) selCell.classList.remove('sel'); selCell = td; if (td) td.classList.add('sel'); }

  /* ---------------------------------------------------------------- every face, two models */
  var scBox = document.getElementById('mx-scatter'), second = 'MACE-MP-0';
  document.querySelectorAll('input[name="mx-second"]').forEach(function (r) { r.addEventListener('change', function () { if (r.checked) { second = r.value; scatter(); } }); });
  function scatter() {
    var pts = [], mine = [];
    D.mofs.forEach(function (m) { var a = m.models['CHGNet 0.3.0'].gamma, b = m.models[second].gamma; Object.keys(a).forEach(function (k) { if (a[k] == null || b[k] == null) return; (m === current ? mine : pts).push([a[k], b[k]]); }); });
    var all = pts.concat(mine), lo = Math.min(0, Math.min.apply(null, all.map(function (p) { return Math.min(p[0], p[1]); }))), hi = Math.max.apply(null, all.map(function (p) { return Math.max(p[0], p[1]); }));
    var W = 520, H = 400, x0 = 54, x1 = 500, y0 = 14, y1 = 350, X = function (v) { return x0 + (v - lo) / (hi - lo) * (x1 - x0); }, Y = function (v) { return y1 - (v - lo) / (hi - lo) * (y1 - y0); };
    var ink = cv('--text', '#111'), mute = cv('--border-strong', '#999'), acc = cv('--brand', '#1d4ed8'), b = '';
    b += '<line x1="' + X(lo) + '" y1="' + Y(lo) + '" x2="' + X(hi) + '" y2="' + Y(hi) + '" stroke="' + mute + '" stroke-dasharray="4 4"/>';
    if (lo < 0) b += '<line x1="' + X(0) + '" y1="' + y0 + '" x2="' + X(0) + '" y2="' + y1 + '" stroke="' + mute + '" stroke-width="0.6"/><line x1="' + x0 + '" y1="' + Y(0) + '" x2="' + x1 + '" y2="' + Y(0) + '" stroke="' + mute + '" stroke-width="0.6"/>';
    pts.forEach(function (p) { b += '<circle cx="' + X(p[0]).toFixed(1) + '" cy="' + Y(p[1]).toFixed(1) + '" r="2.2" fill="' + ink + '" fill-opacity="0.35"/>'; });
    mine.forEach(function (p) { b += '<circle cx="' + X(p[0]).toFixed(1) + '" cy="' + Y(p[1]).toFixed(1) + '" r="5.5" fill="' + acc + '" stroke="' + cv('--page', '#fff') + '" stroke-width="1.5"/>'; });
    b += '<line x1="' + x0 + '" y1="' + y1 + '" x2="' + x1 + '" y2="' + y1 + '" stroke="' + ink + '"/><line x1="' + x0 + '" y1="' + y0 + '" x2="' + x0 + '" y2="' + y1 + '" stroke="' + ink + '"/>';
    var ticks = [lo, lo + (hi - lo) / 2, hi];
    ticks.forEach(function (v) { b += '<text x="' + X(v) + '" y="' + (y1 + 16) + '" text-anchor="middle" font-size="12" fill="' + cv('--text-2', '#555') + '">' + v.toFixed(2) + '</text><text x="' + (x0 - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end" font-size="12" fill="' + cv('--text-2', '#555') + '">' + v.toFixed(2) + '</text>'; });
    b += '<text x="' + ((x0 + x1) / 2) + '" y="' + (y1 + 36) + '" text-anchor="middle" font-size="13" fill="' + ink + '">CHGNet surface energy (J/m²)</text>';
    b += '<text transform="translate(14,' + ((y0 + y1) / 2) + ') rotate(-90)" text-anchor="middle" font-size="13" fill="' + ink + '">' + SHORT[second] + ' (J/m²)</text>';
    var above = all.filter(function (p) { return p[1] > p[0]; }).length;
    scBox.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + all.length + ' face energies, CHGNet across and ' + SHORT[second] + ' up; ' + above + ' lie above the line of agreement.">' + b + '</svg>' +
      '<p class="sd">' + all.length + ' faces; ' + SHORT[second] + ' gives the higher energy for ' + above + ' of them (' + Math.round(above / all.length * 100) + '%).</p>';
  }

  document.getElementById('mx-source').innerHTML = 'Source: energies and classes from <code>' + esc(D.source.energies) + '</code>; lattices and face families from the team\'s rescoring input; built by <code>code/morphology/rescoring/build_model_explorer.py</code>, which also rebuilds every shape with the pipeline\'s own functions: ' +
    D.check.same_class_as_recorded + ' of ' + D.check.shapes_rebuilt + ' get the recorded class; the others are undefined or open shapes and the three borderline cases noted above.';
  // a link from another page can name the MOF: models.html?mof=qmof-...
  var want = (location.search.match(/[?&]mof=([^&#]+)/) || [])[1];
  if (want && byId[decodeURIComponent(want)]) current = byId[decodeURIComponent(want)];
  fillList();
  if (current) choose(current.id);
  new MutationObserver(function () { if (current) { colours(current); update(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
})();
