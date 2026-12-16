/* crystal_views.js - a calm 3D view drawn on a 2D canvas (no library):

   The model slider (explain.html, "Checking the energy model"). For a few MOFs, a slider moves the surface
      energies from CHGNet's to uMOF-MH's and shows the Wulff shape at each step. Data: window.MODEL_MORPH, written
      by code/morphology/rescoring/build_model_morph.py.

   Colours come from the site's CSS variables, so the view follows the light and dark themes.
   (The scroll panel that used to sit beside pipeline_code.html was replaced in December 2026 by the full 3D page,
   crystal3d.html; the pipeline page keeps its still pictures.) */
(function () {
  'use strict';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function css(v, fb) { var s = getComputedStyle(document.documentElement).getPropertyValue(v).trim(); return s || fb; }
  function rot(rx, ry) {
    var cx = Math.cos(rx), sx = Math.sin(rx), cy = Math.cos(ry), sy = Math.sin(ry);
    return function (p) { var x1 = cy * p[0] + sy * p[1], y1 = -sy * p[0] + cy * p[1], z1 = p[2];
      return [x1, cx * y1 - sx * z1, sx * y1 + cx * z1]; };          // turn about z, then tilt about x; returns [x, depth, up]
  }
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

  function start() { modelMorph(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
