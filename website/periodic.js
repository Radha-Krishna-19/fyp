/* periodic.js - the screen by metal (periodic.html).
 * Data: periodic_data.js (code/morphology/screen_check_2026_12/build_periodic_data.py): every MOF of the screen of 200
 * and of the 12 added for the five missing metals, with its metals and its outcome. A MOF with two metals counts
 * for both. Each tile is shaded by how many MOFs contain the metal; the bar under it splits them by outcome.
 */
(function () {
  'use strict';
  var D = window.PERIODIC, box = document.getElementById('pt-table');
  if (!D || !box) return;
  // the periodic table, row by row: symbols in order of atomic number (lanthanides and actinides in their own rows)
  var ROWS = [
    ['H', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 'He'],
    ['Li', 'Be', '', '', '', '', '', '', '', '', '', '', 'B', 'C', 'N', 'O', 'F', 'Ne'],
    ['Na', 'Mg', '', '', '', '', '', '', '', '', '', '', 'Al', 'Si', 'P', 'S', 'Cl', 'Ar'],
    ['K', 'Ca', 'Sc', 'Ti', 'V', 'Cr', 'Mn', 'Fe', 'Co', 'Ni', 'Cu', 'Zn', 'Ga', 'Ge', 'As', 'Se', 'Br', 'Kr'],
    ['Rb', 'Sr', 'Y', 'Zr', 'Nb', 'Mo', 'Tc', 'Ru', 'Rh', 'Pd', 'Ag', 'Cd', 'In', 'Sn', 'Sb', 'Te', 'I', 'Xe'],
    ['Cs', 'Ba', '*', 'Hf', 'Ta', 'W', 'Re', 'Os', 'Ir', 'Pt', 'Au', 'Hg', 'Tl', 'Pb', 'Bi', 'Po', 'At', 'Rn'],
    ['Fr', 'Ra', '**', 'Rf', 'Db', 'Sg', 'Bh', 'Hs', 'Mt', 'Ds', 'Rg', 'Cn', 'Nh', 'Fl', 'Mc', 'Lv', 'Ts', 'Og'],
    ['', '', '*', 'La', 'Ce', 'Pr', 'Nd', 'Pm', 'Sm', 'Eu', 'Gd', 'Tb', 'Dy', 'Ho', 'Er', 'Tm', 'Yb', 'Lu'],
    ['', '', '**', 'Ac', 'Th', 'Pa', 'U', 'Np', 'Pu', 'Am', 'Cm', 'Bk', 'Cf', 'Es', 'Fm', 'Md', 'No', 'Lr']];
  var OUT = [['named', 'a named shape'], ['other', 'mixed, open or too few faces'], ['undefined', 'undefined'], ['failed', 'failed run']];
  function cv(k, d) { return (getComputedStyle(document.documentElement).getPropertyValue(k) || '').trim() || d; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var by = {};
  D.mofs.forEach(function (m) { m.metals.forEach(function (el) { (by[el] = by[el] || []).push(m); }); });
  var max = Math.max.apply(null, Object.keys(by).map(function (k) { return by[k].length; }));

  // tile colours are mixed here, so the text colour can be chosen by its contrast (WCAG 2.1) with the tile
  function rgb(c) {
    c = String(c).trim(); var m = c.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (m) { var h = m[1].length === 3 ? m[1].replace(/./g, '$&$&') : m[1]; return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
    m = c.match(/rgba?\(([^)]+)\)/); if (m) return m[1].split(/[ ,]+/).slice(0, 3).map(Number);
    return [128, 128, 128];
  }
  function mix(a, b, t) { var A = rgb(a), B = rgb(b); return 'rgb(' + A.map(function (x, i) { return Math.round(x * t + B[i] * (1 - t)); }).join(',') + ')'; }
  function lum(c) { return rgb(c).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }).reduce(function (s, v, i) { return s + v * [0.2126, 0.7152, 0.0722][i]; }, 0); }
  function contrast(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  // the nearest shade to the wanted one at which the tile's text reaches 4.5:1 against it
  function readable(C, shade) {
    for (var dv = 0; dv <= 1; dv += 0.01) {
      var tries = dv ? [shade - dv, shade + dv] : [shade];
      for (var i = 0; i < tries.length; i++) {
        var t = tries[i]; if (t < 0 || t > 1) continue;
        var bg = mix(C.named, C.surface, t), a = contrast(C.text, bg), b = contrast(C.surface, bg);
        if (Math.max(a, b) >= 4.6) return { bg: bg, ink: a >= b ? C.text : C.surface };
      }
    }
    return { bg: C.surface, ink: C.text };
  }
  function colours() {
    return { surface: cv('--surface-0', '#ffffff'), text: cv('--text', '#111827'), named: cv('--brand', '#1d4ed8'), other: cv('--text-3', '#64748b'), undefined: cv('--warn', '#b45309'), failed: cv('--bad', '#b91c1c') };
  }
  function render() {
    var C = colours(), html = '';
    ROWS.forEach(function (row, r) {
      row.forEach(function (el, c) {
        var st = 'grid-row:' + (r + 1 + (r >= 7 ? 1 : 0)) + ';grid-column:' + (c + 1);
        if (!el) return;
        if (el === '*' || el === '**') { html += '<div class="pt-ph" style="' + st + '" aria-hidden="true">' + el + '</div>'; return; }
        var L = by[el];
        if (!L) { html += '<div class="pt-el pt-none" style="' + st + '" aria-hidden="true">' + el + '</div>'; return; }
        var cnt = {}; L.forEach(function (m) { cnt[m.outcome] = (cnt[m.outcome] || 0) + 1; });
        var bar = OUT.map(function (o) { return cnt[o[0]] ? '<i style="flex:' + cnt[o[0]] + ';background:' + C[o[0]] + '"></i>' : ''; }).join('');
        var shade = 0.12 + 0.55 * Math.sqrt(L.length / max);
        var tile = readable(C, shade), bg = tile.bg, ink = tile.ink;
        html += '<button type="button" class="pt-el" data-el="' + el + '" style="' + st + ';background:' + bg + ';color:' + ink + '" aria-label="' + el + ': ' + L.length + ' MOFs, ' + (cnt.named || 0) + ' with a named shape">' +
          '<b>' + el + '</b><span>' + L.length + '</span><em class="pt-bar">' + bar + '</em></button>';
      });
    });
    box.innerHTML = html;
    var key = document.getElementById('pt-key');
    if (key) key.innerHTML = OUT.map(function (o) { return '<span><i style="background:' + C[o[0]] + '"></i>' + o[1] + '</span>'; }).join('') +
      '<span>Tile shade: number of MOFs with the metal (up to ' + max + ').</span>';
  }
  var list = document.getElementById('pt-list');
  function show(el) {
    var L = (by[el] || []).slice().sort(function (a, b) { return a.outcome < b.outcome ? -1 : a.outcome > b.outcome ? 1 : a.id < b.id ? -1 : 1; });
    var cnt = {}; L.forEach(function (m) { if (m.outcome === 'named') cnt[m.cls] = (cnt[m.cls] || 0) + 1; });
    list.innerHTML = '<h3 class="sub-title" id="pt-sel" tabindex="-1">' + esc(el) + ': ' + L.length + ' MOF' + (L.length === 1 ? '' : 's') + '</h3>' +
      '<p class="sd">' + (Object.keys(cnt).length ? 'Named shapes: ' + Object.keys(cnt).map(function (k) { return k + ' ' + cnt[k]; }).join(', ') + '.' : 'No named shape.') + '</p>' +
      '<table class="pt-mofs"><thead><tr><th>MOF</th><th>Metals</th><th>Crystal system</th><th>Shape</th><th>Run</th></tr></thead><tbody>' +
      L.map(function (m) {
        var id = m.explorer ? '<a href="models.html?mof=' + encodeURIComponent(m.id) + '#mx-one">' + esc(m.id) + '</a>' : esc(m.id);
        return '<tr><td>' + id + '</td><td>' + esc(m.metals.join(' + ')) + '</td><td>' + esc(m.cs) + '</td><td>' + esc(m.cls.replace(/_/g, ' ')) + '</td><td>' + esc(m.run) + '</td></tr>';
      }).join('') + '</tbody></table>' +
      '<p class="sd" style="font-size:14px">A linked MOF opens in the model explorer, which draws its crystal in 3D under the three energy models.</p>';
    document.getElementById('pt-sel').focus({ preventScroll: true });
    list.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  box.addEventListener('click', function (e) { var b = e.target.closest('[data-el]'); if (b) show(b.getAttribute('data-el')); });
  render();
  new MutationObserver(render).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  // the totals
  var tot = {}; D.mofs.forEach(function (m) { tot[m.outcome] = (tot[m.outcome] || 0) + 1; });
  var sum = document.getElementById('pt-sum');
  if (sum) sum.textContent = D.mofs.length + ' MOFs with ' + D.n_metals + ' metals: ' + (tot.named || 0) + ' with a named shape, ' + (tot.other || 0) + ' with another result (mixed faces, open or too few faces), ' +
    (tot.undefined || 0) + ' undefined and ' + (tot.failed || 0) + ' failed runs.';
})();
