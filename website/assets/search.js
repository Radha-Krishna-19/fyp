/* =====================================================================
   search.js: search every page of the site, in the browser, with no server.

   The index (assets/search-index.js, written by _build/build_search_index.py)
   is loaded the first time the search opens, so a page that is only read never
   downloads it. Works from GitHub Pages and from a file opened on disk.

   Open: the Search button, or press "/" (or Ctrl+K). Close: Esc or a click
   outside. Arrow keys move through the results, Enter opens one.
   Scoring: every word typed must occur in the section; a word in the section
   title counts more than one in the text, and a whole-phrase match counts most.
   ===================================================================== */
(function () {
  'use strict';
  var box, input, list, status, loaded = false, loading = false, hits = [], sel = -1;

  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function norm(s) { return s.toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, ''); }

  function build() {
    box = document.createElement('div');
    box.className = 'search-box'; box.hidden = true;
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Search the site');
    box.innerHTML =
      '<div class="search-panel">' +
      '<label class="search-label" for="search-input">Search every page</label>' +
      '<input id="search-input" class="search-input" type="search" autocomplete="off" spellcheck="false" ' +
      'placeholder="For example: electrons, CHGNet, open shapes, ZIF-8" aria-describedby="search-status" aria-controls="search-results">' +
      '<p id="search-status" class="search-status" role="status" aria-live="polite"></p>' +
      '<ol id="search-results" class="search-results" role="listbox"></ol>' +
      '<p class="search-keys">Enter opens &middot; &uarr; &darr; move &middot; Esc closes</p></div>';
    document.body.appendChild(box);
    input = box.querySelector('input'); list = box.querySelector('ol'); status = box.querySelector('.search-status');
    box.addEventListener('mousedown', function (e) { if (e.target === box) close(); });
    input.addEventListener('input', run);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { move(1); e.preventDefault(); }
      else if (e.key === 'ArrowUp') { move(-1); e.preventDefault(); }
      else if (e.key === 'Enter' && hits.length) { go(sel < 0 ? 0 : sel); e.preventDefault(); }
      else if (e.key === 'Escape') { close(); }
    });
  }

  function load(cb) {
    if (loaded) return cb();
    if (loading) return;
    loading = true; status.textContent = 'Loading the index...';
    var s = document.createElement('script');
    s.src = 'assets/search-index.js';
    s.onload = function () { loaded = true; loading = false; status.textContent = ''; cb(); };
    s.onerror = function () { loading = false; status.textContent = 'The search index could not be loaded.'; };
    document.head.appendChild(s);
  }

  function open() {
    if (!box) build();
    box.hidden = false; document.body.classList.add('search-open');
    input.focus(); input.select();
    load(run);
  }
  function close() {
    if (!box || box.hidden) return;
    box.hidden = true; document.body.classList.remove('search-open');
    var b = document.getElementById('search-btn'); if (b) b.focus();
  }

  function snippet(text, words) {
    var low = norm(text), at = -1;
    for (var i = 0; i < words.length && at < 0; i++) at = low.indexOf(words[i]);
    var a = Math.max(0, at - 70), b = Math.min(text.length, (at < 0 ? 0 : at) + 150);
    var s = (a > 0 ? '... ' : '') + text.slice(a, b) + (b < text.length ? ' ...' : '');
    var out = esc(s);
    words.forEach(function (w) {
      if (w.length < 2) return;
      out = out.replace(new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'ig'), '<mark>$1</mark>');
    });
    return out;
  }

  function run() {
    if (!loaded) return;
    var q = norm(input.value.trim());
    list.innerHTML = ''; hits = []; sel = -1;
    if (q.length < 2) { status.textContent = q ? 'Type at least two letters.' : ''; return; }
    var words = q.split(/\s+/).filter(Boolean);
    (window.SEARCH_INDEX || []).forEach(function (e) {
      var t = norm(e.t), x = norm(e.x), score = 0;
      for (var i = 0; i < words.length; i++) {
        var w = words[i], inT = t.indexOf(w) >= 0, inX = x.indexOf(w) >= 0;
        if (!inT && !inX) return;
        score += (inT ? 10 : 0) + (inX ? 1 + Math.min(4, x.split(w).length - 1) : 0);
      }
      if (words.length > 1 && (t + ' ' + x).indexOf(q) >= 0) score += 15;
      if (!e.id) score -= 2;
      hits.push({ e: e, s: score });
    });
    hits.sort(function (a, b) { return b.s - a.s; });
    hits = hits.slice(0, 30);
    status.textContent = hits.length ? hits.length + (hits.length === 30 ? '+' : '') + ' results' : 'No results. Try another word, or check the Glossary.';
    hits.forEach(function (h, i) {
      var li = document.createElement('li');
      li.setAttribute('role', 'option'); li.id = 'sr-' + i;
      var href = h.e.p + (h.e.id ? '#' + h.e.id : '');
      li.innerHTML = '<a href="' + href + '"><span class="sr-page">' + esc(h.e.pt) + '</span>' +
        (h.e.id ? '<span class="sr-sec">' + esc(h.e.t) + '</span>' : '') +
        '<span class="sr-text">' + snippet(h.e.x, words) + '</span></a>';
      li.addEventListener('mousemove', function () { mark(i); });
      li.querySelector('a').addEventListener('click', function () { close(); });
      list.appendChild(li);
    });
  }

  function mark(i) {
    var items = list.children;
    if (sel >= 0 && items[sel]) items[sel].classList.remove('on');
    sel = i;
    if (items[sel]) { items[sel].classList.add('on'); input.setAttribute('aria-activedescendant', items[sel].id); items[sel].scrollIntoView({ block: 'nearest' }); }
  }
  function move(d) { if (hits.length) mark((sel + d + hits.length) % hits.length); }
  function go(i) { var a = list.children[i] && list.children[i].querySelector('a'); if (a) { close(); location.href = a.getAttribute('href'); } }

  function boot() {
    var b = document.getElementById('search-btn');
    if (b) b.addEventListener('click', open);
    document.addEventListener('keydown', function (e) {
      var tag = (e.target.tagName || '').toLowerCase();
      var typing = tag === 'input' || tag === 'textarea' || tag === 'select' || e.target.isContentEditable;
      if ((e.key === '/' && !typing) || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k')) { e.preventDefault(); open(); }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
