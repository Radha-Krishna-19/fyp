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
    try { presenter(); } catch (e) { if (window.console) console.warn('xp presenter', e); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
