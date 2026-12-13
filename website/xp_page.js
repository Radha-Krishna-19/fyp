/* =====================================================================
   xp_page.js: the interactive parts of explain.html.

   1. Crystal model   The ZIF-8 crystal shape built in the browser from our CHGNet surface energies
                      (window.XP_DATA.gamma, from pipeline_code_data.js), with MORPH.shape() of
                      mof_morphology.js, the same Wulff construction the morphology pages use.
                      Drawn as SVG in theme colours: drag or arrow keys to turn it, point at a face for
                      its family, energy and share of the surface. Two sliders change the {100} and {111}
                      energies relative to {110}; the marks show the real values and the thresholds
                      sqrt(2) and sqrt(3/2) proved on the Maths page.
                      It turns slowly on its own until the reader touches it, only while it is on screen,
                      and never when the reader's system asks for reduced motion.
   2. DFT replay      Replays the real convergence history of our DFT program (dft_atom.py) round by
                      round, lighting the step of the loop diagram and drawing |dE| on a log scale.
   3. Presenter mode  Press P (or the button): every section becomes one full-screen slide with its
                      heading, point, pictures and lines to say; the code boxes stay one click away.
                      Arrow keys, Page Up/Down or the buttons move; Esc returns to the same place.
   No data here is typed in: every number comes from XP_DATA, written at build time.
   ===================================================================== */
(function () {
  'use strict';
  var D = window.XP_DATA || {}, M = window.MORPH, SVGNS = 'http://www.w3.org/2000/svg';
  var REDUCED = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var UID = 0;
  var COL = { '{100}': 'var(--linker)', '{110}': 'var(--good)', '{111}': 'var(--node)' };

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function mmul(A, B) { var C = [[0,0,0],[0,0,0],[0,0,0]]; for (var i = 0; i < 3; i++) for (var j = 0; j < 3; j++) for (var k = 0; k < 3; k++) C[i][j] += A[i][k] * B[k][j]; return C; }
  function rotZ(t) { var c = Math.cos(t), s = Math.sin(t); return [[c,-s,0],[s,c,0],[0,0,1]]; }
  function rotX(t) { var c = Math.cos(t), s = Math.sin(t); return [[1,0,0],[0,c,-s],[0,s,c]]; }
  function ap(Q, p) { return [Q[0][0]*p[0]+Q[0][1]*p[1]+Q[0][2]*p[2], Q[1][0]*p[0]+Q[1][1]*p[1]+Q[1][2]*p[2], Q[2][0]*p[0]+Q[2][1]*p[1]+Q[2][2]*p[2]]; }
  var LIGHT = (function () { var l = [-0.45, -0.75, 0.5], n = Math.hypot(l[0], l[1], l[2]); return [l[0]/n, l[1]/n, l[2]/n]; })();

  // ------------------------------------------------------------------ 1. crystal model
  function crystal(host, controls) {
    if (!M || !D.gamma) return;
    var g = D.gamma, g110 = g['110'];
    var real = { r100: g['100'] / g110, r111: g['111'] / g110 };
    var st = { r100: real.r100, r111: real.r111, Q: mmul(rotX(0.42), rotZ(0.55)), touched: false, visible: true, S: null };
    var svg = el('svg', { viewBox: '-1.25 -1.25 2.5 2.5', role: 'img' }, host);
    host.tabIndex = 0;
    var tip = document.createElement('div'); tip.className = 'xp-tip'; tip.hidden = true; host.appendChild(tip);

    function build() {
      st.S = M.shape({ '{110}': 1, '{100}': st.r100, '{111}': st.r111 }, 'm-3m');
      var tot = st.S.faces.reduce(function (a, f) { return a + f.area; }, 0), share = {};
      st.S.faces.forEach(function (f) { share[f.tag] = (share[f.tag] || 0) + f.area / tot; });
      st.share = share;
      var R = 0; st.S.V.forEach(function (v) { R = Math.max(R, Math.hypot(v[0], v[1], v[2])); }); st.R = R;
      svg.setAttribute('aria-label', 'Crystal shape for these surface energies: ' + Object.keys(share).map(function (k) { return k + ' ' + Math.round(share[k] * 100) + '% of the surface'; }).join(', ') + '. Drag or use the arrow keys to turn it.');
      if (out) out.innerHTML = Object.keys(share).sort().map(function (k) { return '<span class="xp-chip" style="background:color-mix(in srgb, ' + COL[k] + ' 28%, transparent)">' + k + ' ' + Math.round(share[k] * 100) + '%</span>'; }).join('') +
        '<br>' + (st.S.faces.length === 12 && !share['{100}'] && !share['{111}'] ? 'Only {110}: the rhombic dodecahedron, the shape grown in the laboratory.' : 'Share of the surface for each face family.');
    }
    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var k = 1 / st.R;
      st.S.faces.forEach(function (f, i) {
        var n = ap(st.Q, f.n);
        if (n[1] > -1e-9) return;
        var pts = f.poly.map(function (p) { var q = ap(st.Q, p); return (q[0] * k).toFixed(4) + ',' + (-q[2] * k).toFixed(4); }).join(' ');
        var lam = Math.max(0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]);
        el('polygon', { points: pts, style: 'fill:' + COL[f.tag] + ';stroke:none' }, svg);
        el('polygon', { points: pts, style: 'fill:#000;fill-opacity:' + (0.10 * (1 - lam)).toFixed(3) + ';stroke:none' }, svg);
        el('polygon', { points: pts, 'data-face': i, style: 'fill:#fff;fill-opacity:' + (0.28 * lam * lam).toFixed(3) + ';stroke:var(--text);stroke-width:0.012;stroke-linejoin:round;cursor:pointer' }, svg);
      });
    }
    var out = null;
    if (controls) {
      function slider(key, label, lo, hi, thr, thrLab) {
        var w = document.createElement('div'); w.className = 'xp-sl'; var id = 'xp-' + key + '-' + (++UID);
        var pct = function (v) { return ((v - lo) / (hi - lo) * 100).toFixed(2) + '%'; };
        w.innerHTML = '<label for="' + id + '">' + label + ' <span></span></label>' +
          '<input id="' + id + '" type="range" min="' + lo + '" max="' + hi + '" step="0.001" value="' + st[key].toFixed(3) + '">' +
          '<div class="marks" aria-hidden="true"><i style="left:' + pct(thr) + '">' + thrLab + '</i><i class="real" style="left:' + pct(real[key]) + '">ours ' + real[key].toFixed(3) + '</i></div>';
        var inp = w.querySelector('input'), val = w.querySelector('label span');
        function upd() { st[key] = +inp.value; val.textContent = st[key].toFixed(3) + ' × γ{110}'; build(); draw(); }
        inp.addEventListener('input', function () { st.touched = true; upd(); });
        upd(); controls.appendChild(w);
        return inp;
      }
      var s1 = slider('r100', 'γ{100} relative to γ{110}', 1.0, 1.7, Math.SQRT2, '√2 = 1.414');
      var s2 = slider('r111', 'γ{111} relative to γ{110}', 1.0, 1.5, Math.sqrt(1.5), '√(3/2) = 1.225');
      out = document.createElement('p'); out.className = 'xp-shape-out'; out.setAttribute('aria-live', 'polite'); controls.appendChild(out);
      var reset = document.createElement('button'); reset.type = 'button'; reset.className = 'xp-reset'; reset.textContent = 'Back to our energies';
      reset.addEventListener('click', function () { s1.value = real.r100; s2.value = real.r111; st.r100 = real.r100; st.r111 = real.r111; build(); draw(); s1.dispatchEvent(new Event('input')); s2.dispatchEvent(new Event('input')); });
      controls.appendChild(reset);
    }
    build(); draw();

    // drag, keys, hover
    var drag = null;
    host.addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; st.touched = true; try { host.setPointerCapture(e.pointerId); } catch (x) {} e.preventDefault(); });
    host.addEventListener('pointermove', function (e) {
      if (drag) {
        var s = 3.2 / host.clientWidth;
        st.Q = mmul(rotX((e.clientY - drag[1]) * s), mmul(rotZ((e.clientX - drag[0]) * s), st.Q)); drag = [e.clientX, e.clientY]; draw(); tip.hidden = true; return;
      }
      var t = document.elementFromPoint(e.clientX, e.clientY), i = t && t.getAttribute && t.getAttribute('data-face');
      if (i === null || i === undefined) { tip.hidden = true; return; }
      var f = st.S.faces[+i], key = f.tag.replace(/[{}]/g, '');
      var gam = key === '110' ? g110 : (key === '100' ? st.r100 : st.r111) * g110;
      var r = host.getBoundingClientRect();
      tip.innerHTML = '<b>' + f.tag + '</b> &middot; γ = ' + gam.toFixed(4) + ' J/m² &middot; ' + Math.round(st.share[f.tag] * 100) + '% of the surface';
      tip.style.left = Math.min(e.clientX - r.left + 12, r.width - 10) + 'px'; tip.style.top = (e.clientY - r.top + 12) + 'px'; tip.hidden = false;
    });
    function end() { drag = null; }
    host.addEventListener('pointerup', end); host.addEventListener('pointercancel', end);
    host.addEventListener('pointerleave', function () { tip.hidden = true; });
    host.addEventListener('keydown', function (e) {
      var d = { ArrowLeft: [0, -0.15], ArrowRight: [0, 0.15], ArrowUp: [-0.15, 0], ArrowDown: [0.15, 0] }[e.key];
      if (!d) return; e.preventDefault(); st.touched = true;
      st.Q = mmul(rotX(d[0]), mmul(rotZ(d[1]), st.Q)); draw();
    });
    // slow turn until touched, only while visible
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { st.visible = es[0].isIntersecting; }).observe(host);
    if (!REDUCED) {
      var last = null;
      (function spin(t) {
        if (!st.touched && st.visible && last !== null) { st.Q = mmul(st.Q, rotZ((t - last) * 0.00025)); draw(); }
        last = t;
        if (!st.touched) requestAnimationFrame(spin);
      })(performance.now());
    }
  }


  // ------------------------------------------------------------------ generic polytope viewer
  // faces: [{k: family label, n: outward unit normal, p: [[x,y,z]...] polygon}] scaled to radius ~1.
  // opts: colour(k), tip(face) -> html, spin (bool), Q (initial rotation), label (aria)
  var FAMCOL = ['var(--good)', 'var(--node)', 'var(--linker)', 'var(--brand)', 'var(--warn)', 'var(--accent2)', 'var(--text-3)'];
  function viewer(host, faces, opts) {
    opts = opts || {};
    var st = { Q: opts.Q || mmul(rotX(0.42), rotZ(0.55)), touched: !opts.spin, visible: true };
    host.innerHTML = '';
    var svg = el('svg', { viewBox: '-1.2 -1.2 2.4 2.4', role: 'img', 'aria-label': opts.label || 'crystal shape' }, host);
    if (host.tabIndex < 0) host.tabIndex = 0;
    var tip = document.createElement('div'); tip.className = 'xp-tip'; tip.hidden = true; host.appendChild(tip);
    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      faces.forEach(function (f, i) {
        var n = ap(st.Q, f.n);
        if (n[1] > -1e-9) return;
        var pts = f.p.map(function (p) { var q = ap(st.Q, p); return q[0].toFixed(4) + ',' + (-q[2]).toFixed(4); }).join(' ');
        var lam = Math.max(0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]);
        var open = f.k === 'open';
        el('polygon', { points: pts, style: 'fill:' + (open ? 'var(--bad-soft)' : opts.colour(f.k)) + ';stroke:none' }, svg);
        el('polygon', { points: pts, style: 'fill:#000;fill-opacity:' + (0.10 * (1 - lam)).toFixed(3) + ';stroke:none' }, svg);
        el('polygon', { points: pts, 'data-face': i, style: 'fill:#fff;fill-opacity:' + (0.28 * lam * lam).toFixed(3) + ';stroke:' + (open ? 'var(--bad)' : 'var(--text)') +
          ';stroke-width:' + (opts.thin ? 0.02 : 0.012) + (open ? ';stroke-dasharray:0.05 0.04' : '') + ';stroke-linejoin:round;cursor:pointer' }, svg);
      });
    }
    draw();
    if (opts.static) return { draw: draw };
    var drag = null;
    host.addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; st.touched = true; try { host.setPointerCapture(e.pointerId); } catch (x) {} e.preventDefault(); });
    host.addEventListener('pointermove', function (e) {
      if (drag) { var s = 3.2 / host.clientWidth; st.Q = mmul(rotX((e.clientY - drag[1]) * s), mmul(rotZ((e.clientX - drag[0]) * s), st.Q)); drag = [e.clientX, e.clientY]; draw(); tip.hidden = true; return; }
      if (!opts.tip) return;
      var t = document.elementFromPoint(e.clientX, e.clientY), i = t && t.getAttribute && t.getAttribute('data-face');
      if (i === null || i === undefined) { tip.hidden = true; return; }
      var r = host.getBoundingClientRect();
      tip.innerHTML = opts.tip(faces[+i]); tip.style.left = Math.min(e.clientX - r.left + 12, r.width - 10) + 'px'; tip.style.top = (e.clientY - r.top + 12) + 'px'; tip.hidden = false;
    });
    function end() { drag = null; }
    host.addEventListener('pointerup', end); host.addEventListener('pointercancel', end);
    host.addEventListener('pointerleave', function () { tip.hidden = true; });
    host.addEventListener('keydown', function (e) {
      var d = { ArrowLeft: [0, -0.15], ArrowRight: [0, 0.15], ArrowUp: [-0.15, 0], ArrowDown: [0.15, 0] }[e.key];
      if (!d) return; e.preventDefault(); st.touched = true; st.Q = mmul(rotX(d[0]), mmul(rotZ(d[1]), st.Q)); draw();
    });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { st.visible = es[0].isIntersecting; }).observe(host);
    if (opts.spin && !REDUCED) {
      st.touched = false; var last = null;
      (function spin(t) { if (!st.touched && st.visible && last !== null) { st.Q = mmul(st.Q, rotZ((t - last) * 0.00025)); draw(); } last = t; if (!st.touched) requestAnimationFrame(spin); })(performance.now());
    }
    return { draw: draw };
  }

  // ------------------------------------------------------------------ 4. screen explorer
  function explorer(box) {
    var grid = box.querySelector('.xs-grid'), info = box.querySelector('.xs-info'), count = box.querySelector('.xs-count');
    var fCls = box.querySelector('[data-f="cls"]'), fCs = box.querySelector('[data-f="cs"]'), fRe = box.querySelector('[data-f="re"]'), fQ = box.querySelector('[data-f="q"]');
    var CLS = { 'lath': 'var(--brand)', 'needle/rod': 'var(--brand)', 'plate': 'var(--brand)', 'block/prism': 'var(--brand)', 'undefined': 'var(--warn)', 'open': 'var(--bad)' };
    function colours(m) { var keys = Object.keys(m.frac || {}).filter(function (k) { return k !== 'open'; }); var map = {}; keys.forEach(function (k, i) { map[k] = FAMCOL[Math.min(i, FAMCOL.length - 1)]; }); return map; }
    function famOf(m, k) { return k; }
    function pick(m) {
      Array.prototype.forEach.call(grid.children, function (c) { c.setAttribute('aria-pressed', c.dataset.id === m.id ? 'true' : 'false'); });
      var cm = colours(m), keyName = {};
      (m.faces || []).forEach(function (f) { });
      var fr = m.frac ? Object.keys(m.frac).map(function (k) { return '<span class="xp-chip" style="background:color-mix(in srgb, ' + (k === 'open' ? 'var(--bad)' : cm[k]) + ' 28%, transparent)">' + k + ' ' + Math.round(m.frac[k] * 100) + '%</span>'; }).join('') : '';
      var gam = m.gamma ? Object.keys(m.gamma).map(function (k) { return k + ' ' + (+m.gamma[k]).toFixed(3); }).join(', ') : '';
      var changed = m.rerun ? (m.first === m.cls ? 'same shape as the first run' : 'first run: <b>' + m.first + '</b>, re-run: <b>' + m.cls + '</b>') : (m.rerun === false && m.first !== m.cls ? '' : '');
      info.innerHTML = '<div class="xs-model" tabindex="0" aria-label="3D shape, drag or arrow keys to turn"></div><div class="xs-facts">' +
        '<p class="xs-id">' + m.id + ' <span>' + (m.name || '').replace(/_FSR$/, '') + '</span></p>' +
        '<p class="xs-cls" style="color:' + (CLS[m.cls] || 'var(--text-2)') + '">' + m.cls + '</p>' +
        (m.faces ? fr : '<p class="sd">' + (m.cls === 'undefined' ? 'A face costs zero or less in liquid water, so no shape is drawn.' : 'No shape: ' + (m.status || 'failed') + '.') + '</p>') +
        '<dl class="xs-dl"><dt>Metals</dt><dd>' + m.metals + '</dd><dt>Space group</dt><dd>' + m.sg + ' (' + m.cs + ')</dd><dt>Atoms in the cell</dt><dd>' + m.natoms + '</dd>' +
        (gam ? '<dt>Surface energy, J/m²</dt><dd>' + gam + '</dd>' : '') +
        '<dt>Geometry only (BFDH)</dt><dd>' + (m.bfdh || '').split(':')[0] + '</dd>' +
        '<dt>Run</dt><dd>' + (m.rerun ? 're-run with the corrected code, part 1; ' + changed : 'first run (' + m.who + ')') + '</dd></dl>' +
        (m.now ? '<p class="xs-note">The corrected code, from the same stored energies, reports: ' + m.now.split(':')[0] + ' (' + m.now.split(':').slice(1).join(':').trim() + '). Its re-run is in parts 2 to 4.</p>' : '') +
        (m.bounded === false ? '<p class="xs-note">Open: the faces do not close the crystal. The dashed red faces are the drawing box, not crystal faces.</p>' : '') + '</div>';
      if (m.faces) viewer(info.querySelector('.xs-model'), m.faces, { colour: function (k) { return cm[k]; }, label: m.id + ' crystal shape', tip: function (f) { return f.k === 'open' ? 'open: not a crystal face' : '<b>' + f.k + '</b>' + (m.gamma && m.gamma[f.k] != null ? ' &middot; γ = ' + (+m.gamma[f.k]).toFixed(4) + ' J/m²' : '') + (m.frac && m.frac[f.k] != null ? ' &middot; ' + Math.round(m.frac[f.k] * 100) + '% of the surface' : ''); } });
      else info.querySelector('.xs-model').innerHTML = '<p class="xs-none">no shape</p>';
    }
    function render() {
      var L = window.SCREEN_SHAPES || [], q = (fQ.value || '').trim().toLowerCase();
      var sel = L.filter(function (m) {
        if (fCls.value && (fCls.value === 'named' ? !/^(lath|needle\/rod|plate|block\/prism)$/.test(m.cls) : m.cls !== fCls.value)) return false;
        if (fCs.value && m.cs !== fCs.value) return false;
        if (fRe.value === 're' && !m.rerun) return false;
        if (fRe.value === 'changed' && !(m.rerun && m.first !== m.cls)) return false;
        if (q && (m.id + ' ' + m.metals + ' ' + (m.name || '')).toLowerCase().indexOf(q) < 0) return false;
        return true;
      });
      count.textContent = sel.length + ' of ' + L.length + ' MOFs';
      grid.innerHTML = '';
      sel.forEach(function (m) {
        var b = document.createElement('button'); b.type = 'button'; b.className = 'xs-card'; b.dataset.id = m.id; b.setAttribute('aria-pressed', 'false');
        b.setAttribute('aria-label', m.id + ', ' + m.metals + ', ' + m.cls);
        b.innerHTML = '<span class="xs-thumb"></span><span class="xs-m">' + m.metals + '</span><span class="xs-c" style="color:' + (CLS[m.cls] || 'var(--text-3)') + '">' + m.cls + (m.rerun ? ' •' : '') + '</span>';
        grid.appendChild(b);
        var th = b.querySelector('.xs-thumb');
        if (m.faces) { var cm = colours(m); viewer(th, m.faces, { colour: function (k) { return cm[k]; }, static: true, thin: true }); th.removeAttribute('tabindex'); }
        else th.innerHTML = '<span class="xs-none">' + (m.now ? m.now.split(':')[0] + ' (corrected)' : m.cls === 'undefined' ? 'γ ≤ 0' : 'no shape') + '</span>';
        b.addEventListener('click', function () { pick(m); });
      });
      if (sel.length) pick(sel[0]); else info.innerHTML = '<p class="sd">No MOF matches these filters.</p>';
    }
    [fCls, fCs, fRe].forEach(function (f) { f.addEventListener('change', render); });
    fQ.addEventListener('input', render);
    function load() {
      if (window.SCREEN_SHAPES) return render();
      count.textContent = 'Loading the 199 shapes...';
      var s = document.createElement('script'); s.src = 'screen_shapes.js'; s.onload = render;
      s.onerror = function () { count.textContent = 'The shapes could not be loaded.'; };
      document.head.appendChild(s);
    }
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); load(); } }, { rootMargin: '600px' });
      io.observe(box);
    } else load();
  }


  // ------------------------------------------------------------------ 5. atoms viewer (ZIF-8 cell, slab)
  var ECOL = { Zn: 'var(--node)', N: 'var(--brand)', C: 'var(--text-2)', H: 'var(--surface-2)', O: 'var(--bad)' };
  var ZN = { H: 1, C: 6, N: 7, O: 8, Zn: 30 }, VAL = { H: 1, C: 4, N: 5, O: 6, Zn: 12 };
  var RAD = { Zn: 0.62, N: 0.42, C: 0.42, O: 0.42, H: 0.26 };
  var CUT = { 'C-C': 1.7, 'C-N': 1.7, 'C-H': 1.2, 'H-N': 1.15, 'H-O': 1.15, 'N-Zn': 2.3, 'O-Zn': 2.3 };
  function bondsByDistance(sym, xyz) {
    var B = [];
    for (var i = 0; i < sym.length; i++) for (var j = i + 1; j < sym.length; j++) {
      var c = CUT[[sym[i], sym[j]].sort().join('-')]; if (!c) continue;
      var dx = xyz[i][0] - xyz[j][0], dy = xyz[i][1] - xyz[j][1], dz = xyz[i][2] - xyz[j][2];
      if (dx * dx + dy * dy + dz * dz < c * c) B.push([i, j]);
    }
    return B;
  }
  function molecule(box) {
    var which = box.getAttribute('data-xp-mol'), modes = box.getAttribute('data-modes').split(',');
    var NAMES = { element: 'Elements', block: 'Building blocks', all: 'All electrons (1392)', valence: 'Valence electrons (888)', cut: 'As cut', healed: 'Mended with water' };
    box.innerHTML = '<div class="xp-mol-bar" role="group" aria-label="Colour the atoms by">' + modes.map(function (m, i) { return '<button type="button" data-m="' + m + '" aria-pressed="' + (i === 0) + '">' + NAMES[m] + '</button>'; }).join('') +
      '<span class="lg"></span></div><div class="xp-mol-view" tabindex="0" role="img"></div>';
    var view = box.querySelector('.xp-mol-view'), lg = box.querySelector('.lg');
    var C = D.cell, SL = D.slab, mode = modes[0];
    var st = { Q: which === 'slab' ? mmul(rotX(-0.25), rotZ(0.35)) : mmul(rotX(0.35), rotZ(0.6)) };
    var bondsSlab = null, bondsHealed = null;
    function dataset() {
      if (which === 'cell') {
        var B = C.bonds.map(function (b) { var j = C.xyz[b[1]], im = b[2]; var M = C.M;
          return [b[0], [j[0] + im[0] * M[0][0] + im[1] * M[1][0] + im[2] * M[2][0], j[1] + im[0] * M[0][1] + im[1] * M[1][1] + im[2] * M[2][1], j[2] + im[0] * M[0][2] + im[1] * M[1][2] + im[2] * M[2][2]]]; });
        return { sym: C.sym, xyz: C.xyz, bonds: B };
      }
      var heal = mode === 'healed', sym = heal ? SL.hsym : SL.sym, xyz = heal ? SL.hxyz : SL.xyz;
      if (heal && !bondsHealed) bondsHealed = bondsByDistance(sym, xyz);
      if (!heal && !bondsSlab) bondsSlab = bondsByDistance(sym, xyz);
      return { sym: sym, xyz: xyz, bonds: (heal ? bondsHealed : bondsSlab).map(function (b) { return [b[0], xyz[b[1]]]; }) };
    }
    var cache = {};
    function draw() {
      var Dt = cache[mode] || (cache[mode] = dataset());
      var n = Dt.xyz.length, c = [0, 0, 0];
      Dt.xyz.forEach(function (p) { c[0] += p[0] / n; c[1] += p[1] / n; c[2] += p[2] / n; });
      var R = 0; Dt.xyz.forEach(function (p) { R = Math.max(R, Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2])); });
      var W = 1.6, H = 1.0, k = 0.95 * H / R;
      var P = Dt.xyz.map(function (p) { var q = ap(st.Q, [p[0] - c[0], p[1] - c[1], p[2] - c[2]]); return [q[0] * k, -q[2] * k, q[1]]; });
      var s = '<svg viewBox="' + (-W) + ' ' + (-H) + ' ' + (2 * W) + ' ' + (2 * H) + '">';
      Dt.bonds.forEach(function (b) {
        var a = P[b[0]], q = ap(st.Q, [b[1][0] - c[0], b[1][1] - c[1], b[1][2] - c[2]]);
        s += '<line x1="' + a[0].toFixed(4) + '" y1="' + a[1].toFixed(4) + '" x2="' + (q[0] * k).toFixed(4) + '" y2="' + (-q[2] * k).toFixed(4) + '" style="stroke:var(--text-3);stroke-width:' + (0.18 * k).toFixed(4) + ';stroke-opacity:.55"/>';
      });
      var order = P.map(function (_, i) { return i; }).sort(function (a, b) { return P[b][2] - P[a][2]; });
      var broken = {}; if (which === 'slab' && mode === 'cut') SL.broken.forEach(function (i) { broken[i] = 1; });
      order.forEach(function (i) {
        var e = Dt.sym[i], r, col;
        if (mode === 'all') r = 0.16 * Math.sqrt(ZN[e]); else if (mode === 'valence') r = 0.16 * Math.sqrt(VAL[e] || 1); else r = RAD[e] || 0.4;
        col = mode === 'block' ? (C.block[i] === 0 ? 'var(--node)' : 'var(--linker)') : ECOL[e] || 'var(--text-3)';
        var isNew = which === 'slab' && mode === 'healed' && i >= 552;
        if (isNew) col = e === 'O' ? 'var(--bad)' : 'var(--warn)';
        s += '<circle cx="' + P[i][0].toFixed(4) + '" cy="' + P[i][1].toFixed(4) + '" r="' + (r * k).toFixed(4) + '" style="fill:' + col + ';stroke:var(--text);stroke-width:' + (0.04 * k).toFixed(4) + '"/>';
        if (broken[i] || isNew) s += '<circle cx="' + P[i][0].toFixed(4) + '" cy="' + P[i][1].toFixed(4) + '" r="' + ((r + 0.9) * k).toFixed(4) + '" style="fill:none;stroke:var(--warn);stroke-width:' + (0.22 * k).toFixed(4) + '"/>';
      });
      view.innerHTML = s + '</svg>';
      var legend = { element: [['Zn', ECOL.Zn], ['N', ECOL.N], ['C', ECOL.C], ['H', ECOL.H]], block: [['Zn node', 'var(--node)'], ['linker', 'var(--linker)']],
        all: [['Zn 30', ECOL.Zn], ['N 7', ECOL.N], ['C 6', ECOL.C], ['H 1', ECOL.H]], valence: [['Zn 12', ECOL.Zn], ['N 5', ECOL.N], ['C 4', ECOL.C], ['H 1', ECOL.H]],
        cut: [['Zn', ECOL.Zn], ['N', ECOL.N], ['C', ECOL.C], ['ringed: bond broken by the cut', 'var(--warn)']], healed: [['water O', 'var(--bad)'], ['water H', 'var(--warn)']] }[mode];
      lg.innerHTML = legend.map(function (l) { return '<i style="background:' + l[1] + '"></i>' + l[0]; }).join('');
      view.setAttribute('aria-label', (which === 'cell' ? 'ZIF-8 unit cell, 276 atoms' : 'ZIF-8 {110} slab') + ', ' + NAMES[mode] + '. Drag or use the arrow keys to turn.');
    }
    box.querySelectorAll('[data-m]').forEach(function (b) { b.addEventListener('click', function () {
      mode = b.getAttribute('data-m'); box.querySelectorAll('[data-m]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }); draw(); }); });
    var drag = null, raf = 0;
    function later() { if (!raf) raf = requestAnimationFrame(function () { raf = 0; draw(); }); }
    view.addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; try { view.setPointerCapture(e.pointerId); } catch (x) {} e.preventDefault(); });
    view.addEventListener('pointermove', function (e) { if (!drag) return; var sc = 3.2 / view.clientWidth; st.Q = mmul(rotX((e.clientY - drag[1]) * sc), mmul(rotZ((e.clientX - drag[0]) * sc), st.Q)); drag = [e.clientX, e.clientY]; later(); });
    view.addEventListener('pointerup', function () { drag = null; }); view.addEventListener('pointercancel', function () { drag = null; });
    view.addEventListener('keydown', function (e) { var d = { ArrowLeft: [0, -0.15], ArrowRight: [0, 0.15], ArrowUp: [-0.15, 0], ArrowDown: [0.15, 0] }[e.key]; if (!d) return; e.preventDefault(); st.Q = mmul(rotX(d[0]), mmul(rotZ(d[1]), st.Q)); draw(); });
    draw();
  }

  // ------------------------------------------------------------------ 6. the shape forming plane by plane
  function grow(box) {
    if (!M || !D.gamma) return;
    var g = D.gamma, host = box.querySelector('.xp-grow-model'), msg = box.querySelector('.xp-grow-step');
    var fam = [['{110}', [1, 1, 0], g['110']], ['{100}', [1, 0, 0], g['100']], ['{111}', [1, 1, 1], g['111']]];
    var planes = [];
    fam.forEach(function (f) { M.members(f[1], 'm-3m').forEach(function (v) { planes.push({ n: v, d: f[2] / g['110'], tag: f[0] }); }); });
    var box0 = [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]].map(function (n) { return { n: n, d: 1.9, tag: 'box' }; });
    var k = 0, timer = null, Q = mmul(rotX(0.42), rotZ(0.55));
    var COLG = { '{110}': 'var(--good)', '{100}': 'var(--linker)', '{111}': 'var(--node)', 'box': 'var(--surface-2)' };
    function show() {
      var S = M.polytope(box0.concat(planes.slice(0, k)));
      var faces = S.faces.map(function (f) { return { k: f.tag, n: f.n, p: f.poly.map(function (p) { return [p[0] / 1.9, p[1] / 1.9, p[2] / 1.9]; }) }; });
      var v = viewer(host, faces, { colour: function (t) { return COLG[t]; }, Q: Q, label: 'Wulff shape after ' + k + ' planes' });
      var last = planes[k - 1];
      if (k === 0) msg.textContent = 'Start: a box around the crystal. Press Play.';
      else if (k < planes.length) msg.innerHTML = 'Plane ' + k + ' of ' + planes.length + ': ' + last.tag + ' at distance ' + last.d.toFixed(3) + ' (its surface energy relative to {110}).';
      else msg.innerHTML = 'All ' + planes.length + ' planes placed. Only the 12 {110} planes touch the crystal: the rhombic dodecahedron.';
    }
    function step() { if (k < planes.length) { k++; show(); } else { clearInterval(timer); timer = null; } }
    box.querySelector('[data-play]').addEventListener('click', function () { clearInterval(timer); if (k >= planes.length) k = 0; if (REDUCED) { k = planes.length; show(); return; } timer = setInterval(step, 420); });
    box.querySelector('[data-stepb]').addEventListener('click', function () { clearInterval(timer); timer = null; step(); });
    box.querySelector('[data-reset]').addEventListener('click', function () { clearInterval(timer); timer = null; k = 0; show(); });
    show();
  }

  // ------------------------------------------------------------------ 7. where gas can enter each face
  function maps(box) {
    var keys = ['110', '111', '100'];
    box.innerHTML = keys.map(function (k) { return '<figure class="xp-map"><canvas data-k="' + k + '" role="img" aria-label="Open and blocked points of the ZIF-8 {' + k + '} face"></canvas><b>{' + k + '}</b><span>' + (D.maps[k].open_fraction * 100).toFixed(1) + '% open to CO₂</span></figure>'; }).join('');
    function rgb(c) { var d = document.createElement('div'); d.style.color = c; document.body.appendChild(d); var r = getComputedStyle(d).color.match(/\d+/g).map(Number); d.remove(); return r; }
    var o = rgb('var(--brand)'), sh = rgb('var(--surface-2)');
    keys.forEach(function (k) {
      var m = D.maps[k], cv = box.querySelector('canvas[data-k="' + k + '"]');
      // the open/blocked map of one surface cell (i along U, j along V), drawn with the true cell shape:
      // V across, U at the real angle, 3 x 2 cells so the pattern reads as a surface
      var off = document.createElement('canvas'); off.width = m.nu; off.height = m.nv;
      var oc = off.getContext('2d'), img = oc.createImageData(m.nu, m.nv);
      for (var i = 0; i < m.nu; i++) for (var j = 0; j < m.nv; j++) {
        var on = m.open.charCodeAt(i * m.nv + j) === 49, px = (j * m.nu + i) * 4, c = on ? o : sh;
        img.data[px] = c[0]; img.data[px + 1] = c[1]; img.data[px + 2] = c[2]; img.data[px + 3] = 255;
      }
      oc.putImageData(img, 0, 0);
      var th = m.angle * Math.PI / 180, nV = 3, nU = Math.max(2, Math.min(12, Math.round(0.42 * nV * m.lv / (m.lu * Math.sin(th))))), sc = 640 / (nV * m.lv + nU * m.lu * Math.abs(Math.cos(th)));
      var Ux = m.lu * Math.cos(th) * sc, Uy = m.lu * Math.sin(th) * sc, Vx = m.lv * sc;
      var W = Math.ceil(nV * Vx + nU * Math.abs(Ux)), H = Math.ceil(nU * Uy), x0 = Ux < 0 ? -nU * Ux : 0;
      cv.width = W; cv.height = H;
      var ctx = cv.getContext('2d'); ctx.imageSmoothingEnabled = false;
      for (var a = 0; a < nU; a++) for (var b2 = 0; b2 < nV; b2++) {
        // pixel (i, j) -> origin + i/nu * U + j/nv * V
        ctx.setTransform(Ux / m.nu, Uy / m.nu, Vx / m.nv, 0, x0 + a * Ux + b2 * Vx, a * Uy);
        ctx.drawImage(off, 0, 0);
      }
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      cv.style.aspectRatio = W + ' / ' + H;
      cv.title = 'Surface cell ' + m.lu.toFixed(1) + ' \u00c5 \u00d7 ' + m.lv.toFixed(1) + ' \u00c5 at ' + m.angle.toFixed(0) + '\u00b0; ' + (nU * nV) + ' cells shown';
    });
  }

  function showInExplorer(kind) {
    var ex = document.querySelector('#main [data-xp-explorer]'); if (!ex) return;
    var s = ex.querySelector('[data-f="cls"]'); s.value = kind; s.dispatchEvent(new Event('change'));
    ex.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'start' });
  }

  // ------------------------------------------------------------------ 2. DFT replay
  function dft(box) {
    var sel = box.querySelector('[data-el]'), run = box.querySelector('[data-run]'), out = box.querySelector('.xp-dftrun-out');
    var conv = box.querySelector('.xp-conv'), boxes = box.querySelectorAll('.scf-box'), timer = null;
    function plot(H, upto) {
      var W = 640, Hh = 190, L = 54, B = 28, T = 10, Rr = 12;
      var lo = -10, hi = Math.ceil(Math.log10(Math.max.apply(null, H.map(function (h) { return h[2]; }))));
      var x = function (i) { return L + (W - L - Rr) * (i - 1) / Math.max(1, H.length - 1); };
      var y = function (v) { return T + (Hh - T - B) * (hi - Math.log10(Math.max(v, 1e-10))) / (hi - lo); };
      var s = '<svg viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="Change in energy per round of the DFT loop, log scale">';
      for (var e = lo; e <= hi; e += 2) s += '<line x1="' + L + '" x2="' + (W - Rr) + '" y1="' + y(Math.pow(10, e)) + '" y2="' + y(Math.pow(10, e)) + '" style="stroke:var(--border);stroke-width:1"/>' +
        '<text x="' + (L - 6) + '" y="' + (y(Math.pow(10, e)) + 4) + '" text-anchor="end" style="fill:var(--text-3);font:11px var(--sans,sans-serif)">10' + (e < 0 ? '⁻' : '') + String(Math.abs(e)).split('').map(function (c) { return '⁰¹²³⁴⁵⁶⁷⁸⁹'[+c]; }).join('') + '</text>';
      s += '<line x1="' + L + '" x2="' + (W - Rr) + '" y1="' + y(1e-9) + '" y2="' + y(1e-9) + '" style="stroke:var(--good);stroke-width:1.5;stroke-dasharray:5 4"/>' +
        '<text x="' + (W - Rr) + '" y="' + (y(1e-9) - 5) + '" text-anchor="end" style="fill:var(--good-ink);font:11.5px var(--sans,sans-serif)">stop: 10⁻⁹ hartree</text>';
      var pts = H.slice(0, upto).map(function (h) { return x(h[0]).toFixed(1) + ',' + y(h[2]).toFixed(1); });
      if (pts.length > 1) s += '<polyline points="' + pts.join(' ') + '" style="fill:none;stroke:var(--brand);stroke-width:2.2"/>';
      H.slice(0, upto).forEach(function (h) { s += '<circle cx="' + x(h[0]).toFixed(1) + '" cy="' + y(h[2]).toFixed(1) + '" r="3" style="fill:var(--brand)"/>'; });
      s += '<text x="' + ((L + W) / 2) + '" y="' + (Hh - 6) + '" text-anchor="middle" style="fill:var(--text-3);font:11.5px var(--sans,sans-serif)">round of the loop</text></svg>';
      conv.innerHTML = s;
    }
    function light(k) { boxes.forEach(function (b, i) { b.classList.toggle('on', i === k); }); }
    function show() { var d = D.dft[sel.value]; plot(d.hist, 0); light(-1); out.textContent = sel.value + ': ' + d.N + ' electron' + (d.N > 1 ? 's' : '') + '. Press Run.'; }
    function go() {
      clearInterval(timer);
      var d = D.dft[sel.value], H = d.hist, i = 0, phase = 0;
      run.disabled = true;
      var stepMs = REDUCED ? 0 : 90;
      function finish() {
        clearInterval(timer); light(4); plot(H, H.length); run.disabled = false;
        out.innerHTML = 'Settled after <b>' + H.length + ' rounds</b>: E = ' + d.E.toFixed(6) + ' Ha. NIST: ' + d.nist.toFixed(6) + ' Ha' +
          (sel.value === 'Zn' ? '; PySCF, same functional: ' + D.pyscf_zn.toFixed(6) + ' Ha.' : '.');
      }
      if (!stepMs) return finish();
      timer = setInterval(function () {
        light(phase);
        if (phase === 3) { i++; plot(H, i); out.textContent = 'Round ' + H[i - 1][0] + ': E = ' + H[i - 1][1].toFixed(6) + ' Ha, change ' + H[i - 1][2].toExponential(1) + ' Ha'; }
        phase = (phase + 1) % 4;
        if (i >= H.length) finish();
      }, stepMs);
    }
    sel.addEventListener('change', show); run.addEventListener('click', go); show();
  }

  // ------------------------------------------------------------------ 3. presenter mode
  function presenter() {
    var main = document.getElementById('main'); if (!main) return;
    var heads = Array.prototype.slice.call(main.querySelectorAll('h2.section-title'));
    if (!heads.length) return;
    var deck = null, cur = 0, slides = [], back = 0;
    function collect() {
      slides = [{ title: 'The Project, Explained', nodes: [document.querySelector('.xp-hero')] }];
      heads.forEach(function (h, k) {
        var nodes = [], n = h.nextElementSibling;
        while (n && n !== heads[k + 1] && !(n.tagName === 'NAV' && n.classList.contains('page-nav'))) { nodes.push(n); n = n.nextElementSibling; }
        var hc = h.cloneNode(true);
        hc.querySelectorAll('.stitle-num, a, .anchor, button').forEach(function (x) { x.remove(); });
        slides.push({ title: hc.textContent.replace(/#\s*$/, '').trim(), nodes: nodes });
      });
    }
    function build() {
      deck = document.createElement('div'); deck.className = 'xp-deck'; deck.hidden = true;
      deck.setAttribute('role', 'dialog'); deck.setAttribute('aria-modal', 'true'); deck.setAttribute('aria-label', 'Presenter mode');
      deck.innerHTML = '<div class="xp-deck-top"><span class="n"></span><span class="bar"><i></i></span>' +
        '<button type="button" data-prev>&larr; Previous</button><button type="button" data-next>Next &rarr;</button><button type="button" data-close>Close (Esc)</button></div>' +
        '<div class="xp-slide" tabindex="-1"></div>';
      document.body.appendChild(deck);
      deck.querySelector('[data-prev]').addEventListener('click', function () { go(cur - 1); });
      deck.querySelector('[data-next]').addEventListener('click', function () { go(cur + 1); });
      deck.querySelector('[data-close]').addEventListener('click', close);
    }
    function go(i) {
      cur = Math.max(0, Math.min(slides.length - 1, i));
      var S = slides[cur], box = deck.querySelector('.xp-slide');
      box.innerHTML = '';
      var h = document.createElement('h2'); h.textContent = S.title; box.appendChild(h);
      var codes = [];
      S.nodes.forEach(function (n) {
        if (!n) return;
        if (n.classList && n.classList.contains('xp-code')) { codes.push(n.cloneNode(true)); return; }
        var c = n.cloneNode(true);
        c.querySelectorAll('[id]').forEach(function (x) { x.removeAttribute('id'); });
        if (c.removeAttribute) c.removeAttribute('id');
        box.appendChild(c);
      });
      if (codes.length) {
        var d = document.createElement('details'); d.className = 'xp-q xp-code-list';
        d.innerHTML = '<summary>The code for this part (' + codes.length + ')</summary><div></div>';
        codes.forEach(function (c) { d.querySelector('div').appendChild(c); });
        box.appendChild(d);
      }
      // live parts in the slide get their own instances
      box.querySelectorAll('[data-xp3d]').forEach(function (m) { m.innerHTML = ''; var ctl = m.closest('.xp-hero') && m.closest('.xp-hero').querySelector('[data-xp3d-controls]'); if (ctl) ctl.innerHTML = ''; crystal(m, ctl); });
      box.querySelectorAll('[data-xp-dft]').forEach(dft);
      box.querySelectorAll('[data-xp-explorer]').forEach(explorer);
      box.querySelectorAll('[data-xp-mol]').forEach(molecule);
      box.querySelectorAll('[data-xp-grow]').forEach(grow);
      box.querySelectorAll('[data-xp-maps]').forEach(maps);
      box.querySelectorAll('[data-xp-present]').forEach(function (b) { b.closest('.xp-present-cta').remove(); });
      deck.querySelector('.n').textContent = (cur + 1) + ' / ' + slides.length;
      deck.querySelector('.bar i').style.width = ((cur + 1) / slides.length * 100) + '%';
      box.scrollTop = 0; box.focus({ preventScroll: true });
    }
    function open(at) {
      if (!deck) { collect(); build(); }
      back = window.scrollY;
      deck.hidden = false; document.body.classList.add('search-open');
      go(at || 0);
    }
    function close() {
      if (!deck || deck.hidden) return;
      deck.hidden = true; document.body.classList.remove('search-open');
      var h = cur > 0 ? heads[cur - 1] : null;
      if (h) h.scrollIntoView(); else window.scrollTo(0, back);
    }
    document.querySelectorAll('[data-xp-present]').forEach(function (b) { b.addEventListener('click', function () { open(0); }); });
    document.addEventListener('keydown', function (e) {
      var tag = (e.target.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'select' || tag === 'textarea') return;
      if (deck && !deck.hidden) {
        if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { e.preventDefault(); go(cur + 1); }
        else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); go(cur - 1); }
        else if (e.key === 'Escape') { e.preventDefault(); close(); }
        else if (e.key === 'Home') { go(0); } else if (e.key === 'End') { go(slides.length - 1); }
        return;
      }
      if ((e.key === 'p' || e.key === 'P') && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        // start at the section the reader is looking at
        var at = 0; heads.forEach(function (h, k) { if (h.getBoundingClientRect().top < window.innerHeight * 0.4) at = k + 1; });
        open(at);
      }
    });
  }

  function boot() {
    document.querySelectorAll('#main [data-xp3d]').forEach(function (m) {
      var ctl = document.querySelector('[data-xp3d-controls="' + m.getAttribute('data-xp3d') + '"]');
      try { crystal(m, ctl); } catch (e) { if (window.console) console.warn('xp crystal', e); }
    });
    document.querySelectorAll('#main [data-xp-dft]').forEach(function (b) { try { dft(b); } catch (e) { if (window.console) console.warn('xp dft', e); } });
    document.querySelectorAll('#main [data-xp-explorer]').forEach(function (b) { try { explorer(b); } catch (e) { if (window.console) console.warn('xp explorer', e); } });
    document.querySelectorAll('#main [data-xp-mol]').forEach(function (b) { try { molecule(b); } catch (e) { if (window.console) console.warn('xp mol', e); } });
    document.querySelectorAll('#main [data-xp-grow]').forEach(function (b) { try { grow(b); } catch (e) { if (window.console) console.warn('xp grow', e); } });
    document.querySelectorAll('#main [data-xp-maps]').forEach(function (b) { try { maps(b); } catch (e) { if (window.console) console.warn('xp maps', e); } });
    document.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('[data-xp-show]'); if (b) showInExplorer(b.getAttribute('data-xp-show')); });
    try { presenter(); } catch (e) { if (window.console) console.warn('xp presenter', e); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
