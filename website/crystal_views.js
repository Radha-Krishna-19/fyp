/* crystal_views.js - two calm 3D views drawn on a 2D canvas (no library):

   1. The scroll crystal (pipeline_code.html). On wide screens a panel stays in the right-hand column while the page
      scrolls; as each step of the page comes into view, the ZIF-8 model changes to that step: unit cell -> bonds ->
      building blocks -> {110} plane -> slab with water -> surface-energy planes -> Wulff crystal. The data are
      window.SCROLL_CRYSTAL, written by code/morphology/pipeline_walkthrough/build_scroll_crystal.py. The page scrolls
      normally; nothing is hijacked. On narrow screens, with reduced motion, or without JavaScript, the still images
      placed at each step are shown instead.

   2. The model slider (explain.html, "Checking the energy model"). For a few MOFs, a slider moves the surface
      energies from CHGNet's to uMOF-MH's and shows the Wulff shape at each step. Data: window.MODEL_MORPH, written
      by code/morphology/rescoring/build_model_morph.py.

   Colours come from the site's CSS variables, so both views follow the light and dark themes. */
(function () {
  'use strict';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function css(v, fb) { var s = getComputedStyle(document.documentElement).getPropertyValue(v).trim(); return s || fb; }
  function rot(rx, ry) {
    var cx = Math.cos(rx), sx = Math.sin(rx), cy = Math.cos(ry), sy = Math.sin(ry);
    return function (p) { var x1 = cy * p[0] + sy * p[1], y1 = -sy * p[0] + cy * p[1], z1 = p[2];
      return [x1, cx * y1 - sx * z1, sx * y1 + cx * z1]; };          // turn about z, then tilt about x; returns [x, depth, up]
  }
  function ease(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function fit(cv) {
    var dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    var ctx = cv.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); return [ctx, w, h];
  }
  function shadeHex(hex, f) {               // darken or lighten a #rrggbb colour by factor f (lambert shading of faces)
    var m = /^#?([0-9a-f]{6})$/i.exec(hex); if (!m) return hex;
    var n = parseInt(m[1], 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    function c(x) { return Math.max(0, Math.min(255, Math.round(x * f))); }
    return 'rgb(' + c(r) + ',' + c(g) + ',' + c(b) + ')';
  }
  function drawPolys(ctx, faces, R, s, cx, cy, col, alpha, fill) {
    var light = [0.35, -0.55, 0.75], L = Math.hypot(light[0], light[1], light[2]);
    var items = faces.map(function (f) {
      var P = f.p.map(R), z = P.reduce(function (a, q) { return a + q[1]; }, 0) / P.length;
      var a = P[0], b = P[1], c = P[2], u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
      var n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], nl = Math.hypot(n[0], n[1], n[2]) || 1;
      var lam = Math.abs((n[0] * light[0] + n[1] * light[1] + n[2] * light[2]) / (nl * L));
      return { P: P, z: z, k: f.k, lam: lam };
    }).sort(function (a, b) { return b.z - a.z; });
    items.forEach(function (it) {
      ctx.beginPath();
      it.P.forEach(function (q, i) { var x = cx + q[0] * s, y = cy - q[2] * s; if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); });
      ctx.closePath();
      var c = col(it.k);
      ctx.globalAlpha = alpha * (fill ? 0.92 : 0.28); ctx.fillStyle = fill ? shadeHex(c, 0.72 + 0.4 * it.lam) : c; ctx.fill();
      ctx.globalAlpha = alpha * 0.9; ctx.strokeStyle = fill ? css('--text', '#0f172a') : c; ctx.lineWidth = fill ? 0.7 : 1; ctx.stroke();
    });
    ctx.globalAlpha = 1;
  }

  // ------------------------------------------------------------------------------------------ 1. scroll crystal
  function scrollCrystal() {
    var D = window.SCROLL_CRYSTAL, toc = document.getElementById('toc');
    if (!D || !toc) return;
    var wide = window.matchMedia('(min-width: 1100px)');
    var anchors = D.states.map(function (s) { return document.getElementById(s.anchor); });
    if (anchors.some(function (a) { return !a; })) return;
    var panel = document.createElement('section');
    panel.className = 'sc-panel'; panel.setAttribute('aria-label', 'ZIF-8, from the crystal file to the crystal, step by step');
    panel.innerHTML = '<canvas class="sc-cv" role="img"></canvas><p class="sc-step"></p><p class="sc-title"></p>' +
      '<p class="sc-text" aria-live="polite"></p><p class="sc-src"></p><div class="sc-dots" role="group" aria-label="Go to a step"></div>';
    toc.insertBefore(panel, toc.firstChild);
    var cv = panel.querySelector('canvas'), dots = panel.querySelector('.sc-dots');
    D.states.forEach(function (s, i) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'sc-dot'; b.setAttribute('aria-label', 'Step ' + (i + 1) + ': ' + s.title);
      b.addEventListener('click', function () { anchors[i].scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); });
      dots.appendChild(b);
    });
    var cur = -1, prev = -1, t0 = 0, view = { rx: 0.42, ry: 0.62 }, raf = 0;
    var C = D.cell, S = D.slab, W = D.wulff, wat = {}; S.water.forEach(function (i) { wat[i] = 1; });
    function elCol(e) { return { Zn: css('--node', '#b91c1c'), N: css('--brand', '#1d4ed8'), C: css('--text-2', '#475569'), H: css('--border-strong', '#cbd5e1'), O: css('--warn', '#b45309') }[e] || '#888'; }
    function faceCol(k) { return { '{110}': css('--good', '#047857'), '{100}': css('--linker', '#1d4ed8'), '{111}': css('--node', '#b91c1c') }[k] || '#888'; }
    function sq(pl) {                      // a small square on each surface-energy plane, at distance gamma from the centre
      var n = pl.n, a = Math.abs(n[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
      var u = [n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0]], ul = Math.hypot(u[0], u[1], u[2]); u = u.map(function (x) { return x / ul; });
      var v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]], h = 0.02, c = n.map(function (x) { return x * pl.d; });
      return { k: pl.k, p: [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(function (ab) { return [0, 1, 2].map(function (j) { return c[j] + h * (ab[0] * u[j] + ab[1] * v[j]); }); }) };
    }
    var SQ = W.planes.map(sq);
    function drawState(ctx, w, h, k, alpha) {
      var key = D.states[k].key, R = rot(view.rx, view.ry), cx = w / 2, cy = h / 2;
      if (key === 'cell' || key === 'bonds' || key === 'blocks' || key === 'plane') {
        var c0 = C.center, half = Math.max(C.corners[7][0], 1) * 0.92, s = Math.min(w, h) / (2 * half);
        var T = function (p) { return R([p[0] - c0[0], p[1] - c0[1], p[2] - c0[2]]); };
        ctx.globalAlpha = alpha; ctx.strokeStyle = css('--border-strong', '#cbd5e1'); ctx.lineWidth = 1;
        C.edges.forEach(function (e) { var a = T(C.corners[e[0]]), b = T(C.corners[e[1]]); ctx.beginPath(); ctx.moveTo(cx + a[0] * s, cy - a[2] * s); ctx.lineTo(cx + b[0] * s, cy - b[2] * s); ctx.stroke(); });
        if (key !== 'cell') {
          ctx.strokeStyle = key === 'bonds' ? css('--text-3', '#556070') : css('--border-strong', '#cbd5e1'); ctx.lineWidth = key === 'bonds' ? 1 : 0.7;
          C.bonds.forEach(function (b) { var a = T(b.slice(0, 3)), q = T(b.slice(3)); ctx.beginPath(); ctx.moveTo(cx + a[0] * s, cy - a[2] * s); ctx.lineTo(cx + q[0] * s, cy - q[2] * s); ctx.stroke(); });
        }
        if (key === 'plane') {
          var P = C.plane.map(T); ctx.beginPath(); P.forEach(function (q, i) { var x = cx + q[0] * s, y = cy - q[2] * s; if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.closePath();
          ctx.globalAlpha = alpha * 0.22; ctx.fillStyle = faceCol('{110}'); ctx.fill(); ctx.globalAlpha = alpha; ctx.strokeStyle = faceCol('{110}'); ctx.stroke();
        }
        var pts = C.atoms.map(function (p, i) { var q = T(p); return [q, i]; }).sort(function (a, b) { return b[0][1] - a[0][1]; });
        pts.forEach(function (pi) {
          var q = pi[0], i = pi[1], e = C.el[i], r = (e === 'Zn' ? 3.4 : e === 'H' ? 1.4 : 2.2) * s / 9;
          ctx.globalAlpha = alpha; ctx.beginPath(); ctx.arc(cx + q[0] * s, cy - q[2] * s, Math.max(1, r), 0, 6.2832);
          ctx.fillStyle = (key === 'blocks' || key === 'plane') ? (C.block[i] === 'node' ? css('--node', '#b91c1c') : css('--linker', '#1d4ed8')) : elCol(e); ctx.fill();
        });
      } else if (key === 'slab') {
        var A = S.atoms, rr = 0; A.forEach(function (p) { rr = Math.max(rr, Math.hypot(p[0], p[1], p[2])); });
        var s2 = Math.min(w, h) / (2 * rr * 1.08), R2 = rot(0.18, view.ry);
        var pts2 = A.map(function (p, i) { return [R2(p), i]; }).sort(function (a, b) { return b[0][1] - a[0][1]; });
        pts2.forEach(function (pi) {
          var q = pi[0], i = pi[1], e = S.el[i], isw = wat[i], r = (isw ? 3.2 : e === 'Zn' ? 2.6 : e === 'H' ? 1.1 : 1.7) * s2 / 5;
          ctx.globalAlpha = alpha; ctx.beginPath(); ctx.arc(cx + q[0] * s2, cy - q[2] * s2, Math.max(1, r), 0, 6.2832);
          ctx.fillStyle = isw ? css('--warn', '#b45309') : elCol(e); ctx.fill();
        });
      } else {
        var rm = 0; W.planes.forEach(function (p) { rm = Math.max(rm, p.d); });
        var s3 = Math.min(w, h) / (2 * rm * (key === 'planes' ? 1.15 : 0.95));
        if (key === 'planes') drawPolys(ctx, SQ, R, s3, cx, cy, faceCol, alpha, false);
        else drawPolys(ctx, W.faces, R, s3, cx, cy, faceCol, alpha, true);
      }
      ctx.globalAlpha = 1;
    }
    function frame(now) {
      raf = 0; var ctxwh = fit(cv), ctx = ctxwh[0], w = ctxwh[1], h = ctxwh[2];
      ctx.clearRect(0, 0, w, h);
      var t = reduce || prev < 0 ? 1 : Math.min(1, (now - t0) / 650), e = ease(t);
      if (prev >= 0 && t < 1) drawState(ctx, w, h, prev, 1 - e);
      drawState(ctx, w, h, cur, e);
      if (t < 1) raf = requestAnimationFrame(frame);
    }
    function go(k) {
      if (k === cur) return;
      prev = cur; cur = k; t0 = performance.now();
      var st = D.states[k];
      panel.querySelector('.sc-step').textContent = 'Step ' + (k + 1) + ' of ' + D.states.length;
      panel.querySelector('.sc-title').textContent = st.title;
      panel.querySelector('.sc-text').textContent = st.text;
      panel.querySelector('.sc-src').textContent = 'Data: ' + st.source + ', from ' + D.source.split(' (')[0];
      cv.setAttribute('aria-label', st.title + '. ' + st.text);
      dots.querySelectorAll('button').forEach(function (b, i) { b.setAttribute('aria-current', i === k ? 'step' : 'false'); });
      if (!raf) raf = requestAnimationFrame(frame);
    }
    function onScroll() {
      var mid = window.innerHeight * 0.45, k = 0;
      anchors.forEach(function (a, i) { if (a.getBoundingClientRect().top < mid) k = i; });
      go(k);
    }
    var drag = null;
    cv.addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; try { cv.setPointerCapture(e.pointerId); } catch (x) {} });
    cv.addEventListener('pointermove', function (e) { if (!drag) return; view.ry += (e.clientX - drag[0]) * 0.01; view.rx = Math.max(-1.4, Math.min(1.4, view.rx + (e.clientY - drag[1]) * 0.01)); drag = [e.clientX, e.clientY]; prev = -1; if (!raf) raf = requestAnimationFrame(frame); });
    cv.addEventListener('pointerup', function () { drag = null; }); cv.addEventListener('pointercancel', function () { drag = null; });
    function mode() {
      var on = wide.matches;
      document.body.classList.toggle('sc-on', on); panel.hidden = !on;
      if (on) { onScroll(); prev = -1; if (!raf) raf = requestAnimationFrame(frame); }
    }
    var ticking = false;
    window.addEventListener('scroll', function () { if (!wide.matches || ticking) return; ticking = true; requestAnimationFrame(function () { ticking = false; onScroll(); }); }, { passive: true });
    window.addEventListener('resize', function () { prev = -1; if (wide.matches && !raf) raf = requestAnimationFrame(frame); });
    if (wide.addEventListener) wide.addEventListener('change', mode); else wide.addListener(mode);
    new MutationObserver(function () { prev = -1; if (wide.matches && !raf) raf = requestAnimationFrame(frame); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'class'] });
    mode();

    // narrow screens: one play button cycles the first still through every step (images only, no canvas)
    var first = document.querySelector('.sc-still');
    if (first && !reduce) {
      var btn = document.createElement('button'); btn.type = 'button'; btn.className = 'sc-play'; btn.textContent = 'Play all seven steps';
      first.appendChild(btn);
      var img = first.querySelector('img'), cap = first.querySelector('figcaption'), timer = 0, orig = [img.src, img.alt, cap.innerHTML];
      btn.addEventListener('click', function () {
        if (timer) { clearInterval(timer); timer = 0; img.src = orig[0]; img.alt = orig[1]; cap.innerHTML = orig[2]; btn.textContent = 'Play all seven steps'; return; }
        var k = 0; btn.textContent = 'Stop';
        function show() { var st = D.states[k]; img.src = 'figures/scroll_crystal/stage_' + (k + 1) + '.png'; img.alt = st.title + '. ' + st.text; cap.textContent = 'Step ' + (k + 1) + ': ' + st.title + '. ' + st.text; }
        show(); timer = setInterval(function () { k++; if (k >= D.states.length) { clearInterval(timer); timer = 0; btn.textContent = 'Play all seven steps'; return; } show(); }, 1800);
      });
    }
  }

  // ------------------------------------------------------------------------------------------ 2. model slider
  function modelMorph() {
    var D = window.MODEL_MORPH, host = document.querySelector('[data-xp-morph]');
    if (!D || !host) return;
    host.innerHTML = '<div class="mm-head"><label class="mm-lab">MOF <select class="mm-sel"></select></label>' +
      '<label class="mm-lab mm-range">CHGNet <input type="range" min="0" max="10" step="1" value="0" class="mm-t" aria-describedby="mm-out"> uMOF-MH</label></div>' +
      '<canvas class="mm-cv" role="img"></canvas><p class="mm-out" id="mm-out" aria-live="polite"></p><p class="mm-leg"></p>';
    var sel = host.querySelector('select'), rng = host.querySelector('input'), cv = host.querySelector('canvas'), out = host.querySelector('.mm-out'), leg = host.querySelector('.mm-leg');
    D.mofs.forEach(function (m, i) { var o = document.createElement('option'); o.value = i; o.textContent = m.id + ' (' + m.chgnet.cls + ' → ' + m.umof.cls + ')'; sel.appendChild(o); });
    var view = { rx: 0.35, ry: 0.7 }, shown = 0, target = 0, raf = 0;
    function cols(m) {
      var order = Object.keys(m.chgnet.gamma).sort(function (a, b) { return m.chgnet.gamma[a] - m.chgnet.gamma[b]; });
      var pal = [css('--good', '#047857'), css('--node', '#b91c1c'), css('--linker', '#1d4ed8'), css('--accent2', '#6d28d9'), css('--text-3', '#556070')];
      var map = {}; order.forEach(function (k, i) { map[k] = pal[Math.min(i, pal.length - 1)]; }); return map;
    }
    function draw() {
      raf = 0; var m = D.mofs[+sel.value], cm = cols(m), wh = fit(cv), ctx = wh[0], w = wh[1], h = wh[2];
      ctx.clearRect(0, 0, w, h);
      var d = target - shown; shown = reduce ? target : shown + d * 0.25; if (Math.abs(target - shown) < 0.01) shown = target;
      var i0 = Math.floor(shown), i1 = Math.min(10, i0 + 1), f = shown - i0, R = rot(view.rx, view.ry), s = Math.min(w, h) * 0.42;
      var col = function (k) { return cm[k] || '#888'; };
      if (f > 0.001) drawPolys(ctx, m.frames[i0].faces, R, s, w / 2, h / 2, col, 1 - f, true);
      drawPolys(ctx, m.frames[f > 0.001 ? i1 : i0].faces, R, s, w / 2, h / 2, col, f > 0.001 ? f : 1, true);
      var fr = m.frames[Math.round(shown)];
      out.textContent = (fr.t === 0 ? 'CHGNet energies' : fr.t === 1 ? 'uMOF-MH energies' : Math.round(fr.t * 100) + '% of the way to uMOF-MH') + ': ' + fr.cls + '. Largest faces: ' +
        Object.keys(fr.frac).slice(0, 3).map(function (k) { return k + ' ' + Math.round(fr.frac[k] * 100) + '%'; }).join(', ') + '.';
      cv.setAttribute('aria-label', m.id + ', ' + out.textContent);
      if (shown !== target) raf = requestAnimationFrame(draw);
    }
    function legend() {
      var m = D.mofs[+sel.value], cm = cols(m);
      leg.innerHTML = 'Colour by CHGNet surface energy, lowest first: ' + Object.keys(cm).sort(function (a, b) { return m.chgnet.gamma[a] - m.chgnet.gamma[b]; })
        .map(function (k) { return '<i style="background:' + cm[k] + '"></i>' + k; }).join(' ') + '. Lowest-energy face: ' + m.chgnet.lowest + ' (CHGNet), ' + m.umof.lowest + ' (uMOF-MH).';
    }
    rng.addEventListener('input', function () { target = +rng.value; if (!raf) raf = requestAnimationFrame(draw); });
    sel.addEventListener('change', function () { rng.value = 0; target = shown = 0; legend(); draw(); });
    var drag = null;
    cv.addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; try { cv.setPointerCapture(e.pointerId); } catch (x) {} });
    cv.addEventListener('pointermove', function (e) { if (!drag) return; view.ry += (e.clientX - drag[0]) * 0.01; view.rx = Math.max(-1.4, Math.min(1.4, view.rx + (e.clientY - drag[1]) * 0.01)); drag = [e.clientX, e.clientY]; if (!raf) raf = requestAnimationFrame(draw); });
    cv.addEventListener('pointerup', function () { drag = null; });
    window.addEventListener('resize', function () { if (!raf) raf = requestAnimationFrame(draw); });
    new MutationObserver(function () { legend(); if (!raf) raf = requestAnimationFrame(draw); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'class'] });
    legend(); draw();
  }

  function start() { scrollCrystal(); modelMorph(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
