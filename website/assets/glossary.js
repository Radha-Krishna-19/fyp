/* =====================================================================
   glossary.js — defines every term at the point it first appears.

   THE PROBLEM
   A reader who does not know what a "labelled quotient graph" is cannot pick
   it up from a sentence that uses the phrase in passing. Putting the
   definitions in an appendix does not help either, because nobody breaks
   their reading to go and find one. The definition has to be where the word
   is, the first time the word is used.

   WHAT THIS DOES
   1. Scans the prose of each page for every term in glossary-data.js.
   2. Marks the FIRST occurrence on that page and attaches its definition,
      shown on hover or tap. Later occurrences are left alone — marking every
      instance would make the page unreadable.
   3. Builds the notation panel listing the symbols that page actually uses.
   4. Renders the full A-Z on glossary.html.

   WHY MARK ONLY THE FIRST
   Underlining "graph" forty times turns the page into a minefield of dotted
   lines. The first occurrence is where a reader who does not know the word
   will stop; after that they either know it or have decided to read on.

   SAFETY
   The scan walks text nodes only, and skips headings, code, tables, existing
   links and anything already marked. Rewriting innerHTML with a regex would
   corrupt attributes and break event handlers — this touches nothing but the
   text it is replacing.
   ===================================================================== */
(function () {
  'use strict';

  if (!window.GLOSSARY) return;

  /* Longest first: "eigenvector centrality" must be matched before
     "centrality", or the shorter term steals the match. */
  var ENTRIES = window.GLOSSARY.slice().sort(function (a, b) {
    return b.term.length - a.term.length;
  });

  var BY_KEY = {};
  ENTRIES.forEach(function (e) {
    BY_KEY[e.term.toLowerCase()] = e;
    (e.aka || []).forEach(function (a) { BY_KEY[a.toLowerCase()] = e; });
  });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  /* -------------------------------------------------------------------
     Which elements must never be touched. Marking a term inside a heading
     wrecks the type; inside code it would be plain wrong; inside an existing
     link it would nest two interactive elements.
     ------------------------------------------------------------------- */
  var SKIP = /^(H1|H2|H3|H4|H5|H6|CODE|PRE|A|BUTTON|SCRIPT|STYLE|TEXTAREA|INPUT|SVG|CANVAS|DFN|TH|SELECT|OPTION|SUMMARY|LABEL)$/;   // SUMMARY, LABEL: a term inside a control would be a control inside a control

  function collectTextNodes(root) {
    var out = [];
    var walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!n.nodeValue || n.nodeValue.trim().length < 3) return NodeFilter.FILTER_REJECT;
        for (var p = n.parentNode; p && p !== root; p = p.parentNode) {
          if (SKIP.test(p.nodeName.toUpperCase())) return NodeFilter.FILTER_REJECT;   // SVG element names are lower case
          if (p.classList && (p.classList.contains('no-gloss') ||
                              p.classList.contains('toc') ||
                              p.classList.contains('site-nav'))) {
            return NodeFilter.FILTER_REJECT;
          }
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var n;
    while ((n = walk.nextNode())) out.push(n);
    return out;
  }

  function makeDfn(entry, matchedText) {
    var d = document.createElement('dfn');
    d.className = 'gloss';
    d.setAttribute('tabindex', '0');
    d.setAttribute('role', 'button');
    d.setAttribute('aria-label', 'Definition of ' + entry.term +
                   ' — click for the full entry');
    d.setAttribute('data-term', slug(entry.term));
    d.textContent = matchedText;

    var pop = document.createElement('span');
    pop.className = 'gloss-pop';
    pop.setAttribute('role', 'tooltip');
    pop.innerHTML =
      '<b>' + escapeHtml(entry.term) + '</b>' +
      '<span class="gloss-short">' + escapeHtml(entry.short) + '</span>' +
      (entry.long ? '<span class="gloss-long">' + entry.long + '</span>' : '') +
      '<a class="gloss-more" href="glossary.html#' + slug(entry.term) + '">Full entry &rarr;</a>';
    d.appendChild(pop);
    return d;
  }

  function slug(t) {
    return t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  }

  /* -------------------------------------------------------------------
     Mark EVERY occurrence of every term in the page's main content.

     This used to mark only the first occurrence per page, on the theory that
     one definition is enough and repeating it is noise. That was wrong for the
     way people actually read: nobody reads a technical page top to bottom, and
     a reader who lands mid-page on the word they do not know found it plain
     while some earlier paragraph they never saw carried the link. Every
     occurrence is now marked, so the definition is reachable from wherever the
     reader happens to be.

     Nesting is impossible by construction: collectTextNodes() skips DFN, and
     the text inside a freshly created dfn is never added back to the queue, so
     a term inside an already-marked term cannot be marked again.
     ------------------------------------------------------------------- */
  function annotate() {
    var main = document.querySelector('main');
    if (!main) return [];

    var seen = {};          // term key -> already recorded in `used`
    var used = [];          // distinct entries found on this page
    var nodes = collectTextNodes(main);

    // Every (entry, form) pair, longest form first — GLOBALLY, across entries,
    // not entry by entry.
    //
    // Ordering by entry was a bug that only bit once every occurrence began to
    // be marked. "metal-organic framework" is a longer TERM than "CoRE MOF", so
    // it was processed first — and it carries "MOF" as an alias. That alias
    // matched the MOF inside "CoRE MOF", leaving the reader hovering the wrong
    // definition and making "CoRE MOF" unmatchable ever after, because its text
    // was by then split across an existing dfn. Sorting the FORMS by length
    // fixes it: "CoRE MOF" (8) is claimed before "MOF" (3) can take part of it.
    // The same ordering protects "labelled quotient graph" from "graph" and
    // "graph Laplacian" from both.
    var PAIRS = [];
    ENTRIES.forEach(function (entry) {
      [entry.term].concat(entry.aka || []).forEach(function (form) {
        // A form that is one or two plain Latin letters is a mathematical
        // symbol — A, q, N, D, r — and scanning English prose for those is
        // worse than useless. Both "adjacency matrix" and "asymmetry" list
        // "A" as an alias, and a case-insensitive \bA\b duly underlined the
        // indefinite article in "A metal-organic framework is a crystal".
        //
        // The restriction is deliberately narrow: only PLAIN LATIN forms are
        // skipped. Greek and composite symbols — α, Δα, τ(q), f(α), R² — carry
        // no risk of colliding with an English word, and they are the symbols a
        // reader most needs a tooltip for, so they are still matched. The Latin
        // ones are defined where they are introduced, in the derivation's
        // "where" tables, so nothing is lost.
        if (/^[A-Za-z]{1,2}$/.test(form)) return;
        PAIRS.push({ entry: entry, form: form });
      });
    });
    PAIRS.sort(function (a, b) { return b.form.length - a.form.length; });

    PAIRS.forEach(function (pair) {
      var entry = pair.entry, form = pair.form;

      // Word-boundary match. \b fails on symbols such as "Δα", so those fall
      // back to a plain indexOf on the exact form.
      var isWordy = /^[a-z0-9 ()'’.-]+$/i.test(form);
      // Case matters once a form contains a capital: "MOF" is a term, "Mof"
      // is not, and neither is the "A" that starts a sentence.
      var flags = /[A-Z]/.test(form) ? '' : 'i';
      var re = isWordy
        ? new RegExp('\\b(' + form.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')\\b', flags)
        : null;

      for (var i = 0; i < nodes.length; i++) {
        var node = nodes[i];

        // Keep splitting this text node until it holds no further match, so
        // a paragraph mentioning the term three times gets three links
        // rather than one. `re` has no /g flag and the text is re-sliced
        // each pass, so there is no lastIndex to reset.
        while (node && node.parentNode) {
          var text = node.nodeValue, idx = -1, matched = form;

          if (re) {
            var m = re.exec(text);
            if (m) { idx = m.index; matched = m[1]; }
          } else {
            idx = text.indexOf(form);
          }
          if (idx < 0 || !matched.length) break;   // length guard: a zero-width
                                                   // match would never advance

          var before = document.createTextNode(text.slice(0, idx));
          var after = document.createTextNode(text.slice(idx + matched.length));
          var dfn = makeDfn(entry, matched);
          var parent = node.parentNode;
          parent.insertBefore(before, node);
          parent.insertBefore(dfn, node);
          parent.insertBefore(after, node);
          parent.removeChild(node);

          // The tail is still scannable — both for further hits of this term
          // and, on later passes, for other terms.
          nodes[i] = after;
          node = after;

          if (!seen[entry.term]) { seen[entry.term] = true; used.push(entry); }
        }
      }
    });
    return used;
  }

  /* -------------------------------------------------------------------
     Keep the popover on screen. A definition that opens off the right edge
     of the viewport is worse than no definition.
     ------------------------------------------------------------------- */
  function keepInView(dfn) {
    var pop = dfn.querySelector('.gloss-pop');
    if (!pop) return;
    pop.style.left = '';
    pop.style.right = '';
    var r = pop.getBoundingClientRect();
    var pad = 12;
    if (r.right > window.innerWidth - pad) {
      pop.style.left = 'auto';
      pop.style.right = '0';
    } else if (r.left < pad) {
      pop.style.left = '0';
      pop.style.right = 'auto';
    }
  }

  /* -------------------------------------------------------------------
     The notation panel: the symbols and terms THIS page uses, in reading
     order, so a reader can check one without leaving the page.
     ------------------------------------------------------------------- */
  /* -------------------------------------------------------------------
     There used to be a "Terms and symbols on this page" panel here, printed
     above every page's first heading. It was removed: it front-loaded a wall
     of definitions before the reader had met any of the ideas, which is the
     opposite of how the site is meant to read, and it duplicated the tooltip
     that is already attached to each term where it actually appears.

     What replaced it is the pair of behaviours below — hover to see the
     definition in place, click to go to the full entry — so a definition is
     never more than one gesture away, and never in the way.
     ------------------------------------------------------------------- */

  /* -------------------------------------------------------------------
     The full A-Z, rendered on glossary.html only.
     ------------------------------------------------------------------- */
  function fullGlossary() {
    var host = document.getElementById('glossary-full');
    if (!host) return;

    var order = ['Chemistry', 'Graph theory', 'Fractals', 'Statistics', 'Crystal shape', 'Energies'];
    var groups = {};
    window.GLOSSARY.forEach(function (e) { (groups[e.group] = groups[e.group] || []).push(e); });

    var html = '';
    order.forEach(function (g) {
      if (!groups[g]) return;
      html += '<h2 class="section-title" id="' + slug(g) + '" data-toc="' + g + '">' +
              '<span class="stitle-num">0</span>' + g + '</h2>';
      groups[g].forEach(function (e) {
        var needs = (e.needs || []).filter(function (n) { return BY_KEY[n.toLowerCase()]; });
        html += '<div class="gloss-entry" id="' + slug(e.term) + '">' +
          '<h3>' + escapeHtml(e.term) +
            ((e.aka && e.aka.length) ? ' <span class="gloss-aka">also: ' +
              e.aka.map(escapeHtml).join(', ') + '</span>' : '') +
          '</h3>' +
          '<p class="gloss-short">' + escapeHtml(e.short) + '</p>' +
          (e.long ? '<p class="gloss-long">' + e.long + '</p>' : '') +
          (needs.length
            ? '<p class="gloss-needs">Understand first: ' + needs.map(function (n) {
                return '<a href="#' + slug(BY_KEY[n.toLowerCase()].term) + '">' +
                       escapeHtml(BY_KEY[n.toLowerCase()].term) + '</a>';
              }).join(' &middot; ') + '</p>'
            : '<p class="gloss-needs">No prerequisites &mdash; start here.</p>') +
          '</div>';
      });
    });
    host.innerHTML = html;
    // Number the generated headings the way build_site.py numbers the others.
    var n = 0;
    host.querySelectorAll('.stitle-num').forEach(function (s) { s.textContent = ++n; });
  }

  /* -------------------------------------------------------------------
     Arriving at glossary.html#some-term: scroll it into view and flash it,
     briefly. Landing on a long A-Z with no indication of which of forty-odd
     entries you were sent to is the failure this prevents. The class is
     removed afterwards so the highlight cannot persist and be mistaken for
     a permanent state.
     ------------------------------------------------------------------- */
  function flashTarget() {
    var id = (window.location.hash || '').slice(1);
    if (!id) return;
    var el = document.getElementById(id);
    if (!el || !el.classList.contains('gloss-entry')) return;
    try { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    catch (e) { el.scrollIntoView(); }
    el.classList.remove('flash');
    void el.offsetWidth;                 // restart the animation on re-click
    el.classList.add('flash');
    setTimeout(function () { el.classList.remove('flash'); }, 2200);
  }

  function boot() {
    try {
      annotate();
      fullGlossary();

      document.querySelectorAll('dfn.gloss').forEach(function (d) {
        d.addEventListener('mouseenter', function () { keepInView(d); });
        d.addEventListener('focus', function () { keepInView(d); });
        d.addEventListener('click', function (ev) {
          if (ev.target.closest('.gloss-more')) return;   // let the link work

          // On a touch screen there is no hover, so the first tap must be
          // allowed to reveal the definition — jumping straight to the
          // glossary would make the tooltip unreachable on a phone. The
          // second tap navigates. On a pointer device the definition is
          // already visible from hover, so one click navigates immediately.
          var canHover = window.matchMedia &&
                         window.matchMedia('(hover: hover)').matches;
          if (!canHover && !d.classList.contains('open')) {
            ev.preventDefault();
            document.querySelectorAll('dfn.gloss.open').forEach(function (o) {
              o.classList.remove('open');
            });
            d.classList.add('open');
            keepInView(d);
            return;
          }
          window.location.href = 'glossary.html#' + d.getAttribute('data-term');
        });
      });
      document.addEventListener('click', function (ev) {
        if (!ev.target.closest('dfn.gloss')) {
          document.querySelectorAll('dfn.gloss.open').forEach(function (o) {
            o.classList.remove('open');
          });
        }
      });
      flashTarget();
      window.addEventListener('hashchange', flashTarget);

      document.addEventListener('keydown', function (ev) {
        if (ev.key === 'Escape') {
          document.querySelectorAll('dfn.gloss.open').forEach(function (o) {
            o.classList.remove('open');
          });
        }
      });
    } catch (e) {
      if (window.console) console.warn('glossary:', e);
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  window.MOFGlossary = { entries: ENTRIES, slug: slug };
})();
