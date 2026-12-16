/* crystal3d.js - the 3D page "From a CIF to a crystal" (crystal3d.html).
 *
 * One fixed stage, one camera and one set of particles. Scrolling moves through the steps; every step is a
 * complete arrangement of the particles (position, colour, size) and the camera, and the page blends between
 * neighbouring steps as the reader scrolls, so nothing jumps and scrolling back plays it in reverse.
 * The arrangements are computed from the CIF by crystal3d_core.js (the site's own CIF, bond and building-block
 * code); the surface energies of the preset MOFs come from crystal3d_data.js (the team's Kaggle run), and the
 * 200 shapes of the last step from screen_shapes.js.
 *
 * Needs three.js r128 (three.min.js, a copy kept in the site) and WebGL. Without them the page stays the plain
 * text-and-pictures version that the HTML holds.
 */
(function () {
  'use strict';
  var root = document.getElementById('c3d');
  if (!root || !window.THREE || !window.C3D) return;
  var THREE = window.THREE, C3D = window.C3D, DATA = window.CRYSTAL3D_DATA, SHAPES = window.SCREEN_SHAPES || [];
  var la = C3D.la;
  var canvas = document.getElementById('c3d-canvas');
  var gl; try { gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl'); } catch (e) { gl = null; }
  if (!gl) return;
  document.documentElement.classList.add('c3d-on');

  var REDUCED = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var STEPS = Array.prototype.slice.call(root.querySelectorAll('.c3d-cap')).map(function (el) { return el.getAttribute('data-step'); });
  var NS = STEPS.length;
  root.style.height = (NS * 85 + 100) + 'vh';         // the scroll length: a little under one screen per step

  /* ------------------------------------------------------------------ colours */
  // Colour carries meaning only: the metal is the one accent; the other elements are greys that differ in lightness
  // (N lightest, then O, C, other elements, H darkest and smallest); amber marks water and broken bonds, and nothing else.
  // The site's own colour rule (tokens.css): the metal is --node (red), a linker is --linker (blue), water and broken bonds
  // are --warn (amber), the winning face is --brand. The other elements are greys that differ in lightness, darkest on
  // the light theme for nitrogen and lightest for hydrogen (reversed on the dark theme). The page follows the site's theme.
  var EL, OTHER, METAL, WATER, BLOCK_M, BLOCK_L, FACE_ACC, FACE_GREYS, CLASS, LINE_CELL, LINE_BOND, LINE_PLANE, BG;
  function applyTheme() {
    var cs = getComputedStyle(document.documentElement), v = function (k, d) { return (cs.getPropertyValue(k) || '').trim() || d; };
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    METAL = BLOCK_M = v('--node', '#b91c1c'); BLOCK_L = v('--linker', '#1d4ed8'); WATER = v('--warn', '#b45309');
    FACE_ACC = v('--brand', '#1d4ed8'); BG = v('--page', '#fbfcfd');
    if (dark) {
      EL = { N: '#e2e8f0', O: '#b8c2cf', C: '#8794a6', H: '#596476' }; OTHER = '#a3aebd';
      FACE_GREYS = ['#94a0b2', '#6b778a', '#c0c9d5', '#55606f'];
      CLASS = { 'block/prism': '#b9d0ff', 'plate': '#7aa5ff', 'lath': '#4a78d8', 'needle/rod': '#2c4f9e' };
      LINE_CELL = '#6b778a'; LINE_BOND = '#8794a6'; LINE_PLANE = '#b8c2cf';
    } else {
      EL = { N: '#1e293b', O: '#475569', C: '#7c8798', H: '#b6bfcb' }; OTHER = '#5b6677';
      FACE_GREYS = ['#7c8798', '#a3adba', '#4b5567', '#c3cad4'];
      CLASS = { 'block/prism': '#1e3a8a', 'plate': '#2f5fd0', 'lath': '#7da2ec', 'needle/rod': '#bfd2f7' };
      LINE_CELL = '#9aa4b2'; LINE_BOND = '#8590a0'; LINE_PLANE = '#64748b';
    }
  }
  applyTheme();
  function elColor(a) { return a.metal ? METAL : (EL[a.el] || OTHER); }
  // the face that wins (cheapest) gets the accent; the others are greys
  function faceColor(lab, i) { return i === 0 ? FACE_ACC : FACE_GREYS[(i - 1) % FACE_GREYS.length]; }
  function rgb(hex) { var c = new THREE.Color(hex); return [c.r, c.g, c.b]; }
  function toBg(col, k) { var b = rgb(BG); return [col[0] + (b[0] - col[0]) * k, col[1] + (b[1] - col[1]) * k, col[2] + (b[2] - col[2]) * k]; }
  function elSize(a) { return a.metal ? 1.15 : a.el === 'H' ? 0.4 : 0.72; }

  /* ------------------------------------------------------------------ renderer and scene */
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  var scene = new THREE.Scene();
  var world = new THREE.Group(); scene.add(world);
  var camera = new THREE.PerspectiveCamera(36, 1, 0.1, 5000);

  var NMAX = 26000;
  var geo = new THREE.BufferGeometry();
  var A = {};
  ['aPosA', 'aPosB', 'aMid', 'aColA', 'aColB'].forEach(function (k) { A[k] = new THREE.BufferAttribute(new Float32Array(NMAX * 3), 3); geo.setAttribute(k, A[k]); });
  ['aSizeA', 'aSizeB', 'aUseMid'].forEach(function (k) { A[k] = new THREE.BufferAttribute(new Float32Array(NMAX), 1); geo.setAttribute(k, A[k]); });
  geo.setAttribute('position', A.aPosA);
  geo.setDrawRange(0, 0);
  var mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.NormalBlending,
    uniforms: { uT: { value: 0 }, uScale: { value: 600 } },
    vertexShader: [
      'attribute vec3 aPosA; attribute vec3 aPosB; attribute vec3 aMid; attribute vec3 aColA; attribute vec3 aColB;',
      'attribute float aSizeA; attribute float aSizeB; attribute float aUseMid;',
      'uniform float uT; uniform float uScale; varying vec3 vCol; varying float vA;',
      'void main(){',
      '  vec3 p; float s;',
      '  if (aUseMid > 0.5) { float h = uT * 2.0; p = h < 1.0 ? mix(aPosA, aMid, h) : mix(aMid, aPosB, h - 1.0); s = mix(aSizeA, aSizeB, clamp(h, 0.0, 1.0)); }',
      '  else { p = mix(aPosA, aPosB, uT); s = mix(aSizeA, aSizeB, uT); }',
      '  vCol = mix(aColA, aColB, uT); vA = clamp(s * 4.0, 0.0, 1.0);',
      '  vec4 mv = modelViewMatrix * vec4(p, 1.0);',
      '  gl_PointSize = max(s * uScale / -mv.z, 0.0);',
      '  gl_Position = projectionMatrix * mv;',
      '}'].join('\n'),
    fragmentShader: [
      'varying vec3 vCol; varying float vA;',
      'void main(){',
      '  float r = length(gl_PointCoord - 0.5) * 2.0;',
      '  if (r > 1.0) discard;',
      '  gl_FragColor = vec4(vCol, smoothstep(1.0, 0.84, r) * vA);',
      '}'].join('\n')
  });
  var points = new THREE.Points(geo, mat); points.frustumCulled = false; world.add(points);

  // line sets and planes whose opacity follows the steps: each has an opacity per step
  var LAYERS = [];
  function layer(obj, ops) { obj.userData.ops = ops; LAYERS.push(obj); world.add(obj); return obj; }
  function lineSet(pairs, color, ops, width) {
    var g = new THREE.BufferGeometry(), arr = new Float32Array(pairs.length * 6);
    pairs.forEach(function (p, i) { arr.set(p[0], i * 6); arr.set(p[1], i * 6 + 3); });
    g.setAttribute('position', new THREE.BufferAttribute(arr, 3));
    var m = new THREE.LineBasicMaterial({ color: color, transparent: true, opacity: 0, depthWrite: false });
    var L = new THREE.LineSegments(g, m); L.frustumCulled = false;
    return layer(L, ops);
  }
  function planeQuad(normal, dist, size, color, ops0, center) {
    var ops = ops0;
    var pg = new THREE.PlaneGeometry(size, size);
    var fill = new THREE.Mesh(pg, new THREE.MeshBasicMaterial({ color: color, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false }));
    fill.userData.ops = ops0.map(function (v) { return v * 0.16; });
    var g = new THREE.EdgesGeometry(pg);
    var m = new THREE.LineBasicMaterial({ color: color, transparent: true, opacity: 0, depthWrite: false });
    var q = new THREE.LineSegments(g, m);
    q.add(fill); fill.userData.child = true; LAYERS.push(fill);
    var n = new THREE.Vector3(normal[0], normal[1], normal[2]).normalize();
    q.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n);
    var c = center || [0, 0, 0];
    q.position.set(c[0] + n.x * dist, c[1] + n.y * dist, c[2] + n.z * dist);
    q.userData.maxOpacity = 1;
    return layer(q, ops);
  }
  function clearLayers() {
    LAYERS.forEach(function (o) { if (o.parent) o.parent.remove(o); if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
    LAYERS = [];
  }
  function ops(map) { var a = new Array(NS).fill(0); Object.keys(map).forEach(function (k) { a[STEPS.indexOf(k)] = map[k]; }); return a; }

  /* ------------------------------------------------------------------ the model and its states */
  var M = null, STATES = [], LABELS = [], CAMS = [], field = null, current = { preset: 'ZIF-8', model: 'CHGNet 0.3.0' };

  function build(R, preset) {
    M = R; M.preset = preset;
    var n = R.atoms.length;
    var c0 = R.center;
    function rel(p) { return [p[0] - c0[0], p[1] - c0[1], p[2] - c0[2]]; }
    // copies: the 27 cells around the middle one (fewer for very large cells)
    var allCopies = R.cut.copies, tiles = [];
    var per = n * 27 <= 16000 ? 27 : n * 8 <= 16000 ? 8 : 1;
    allCopies.forEach(function (t, ci) {
      if (per === 27 || (per === 8 && [Math.floor(ci / 9), Math.floor(ci / 3) % 3, ci % 3].every(function (v) { return v >= 1; })) || (per === 1 && ci === 13)) tiles.push(ci);
    });
    var mid = 13;                                           // the copy with zero translation
    tiles.sort(function (a, b) { return (a === mid ? -1 : 0) - (b === mid ? -1 : 0); });
    var close = [].concat(R.linker.node.map(function (x) { return { j: x.j, pos: x.pos, part: 'node' }; }),
                          R.linker.atoms.map(function (x) { return { j: x.j, pos: x.pos, part: 'linker' }; }),
                          (R.linker.node2 || []).map(function (x) { return { j: x.j, pos: x.pos, part: 'node2' }; }));
    var caps = R.cut.caps;
    // particle layout: [cell copies (tile order)] [close-up atoms] [caps] [3 water atoms of the close-up]
    var oCopies = 0, oClose = tiles.length * n, oCaps = oClose + close.length, oWater = oCaps + caps.length, N = oWater + 3;
    if (N > NMAX) { N = NMAX; }
    M.N = N; M.layout = { tiles: tiles, close: close, oClose: oClose, oCaps: oCaps, oWater: oWater, n: n };

    function blank() {
      return { pos: new Float32Array(N * 3), mid: new Float32Array(N * 3), col: new Float32Array(N * 3), size: new Float32Array(N), useMid: new Float32Array(N) };
    }
    function set(S, i, p, col, size) { if (i >= N) return; S.pos[i * 3] = p[0]; S.pos[i * 3 + 1] = p[1]; S.pos[i * 3 + 2] = p[2]; if (col) { S.col[i * 3] = col[0]; S.col[i * 3 + 1] = col[1]; S.col[i * 3 + 2] = col[2]; } S.size[i] = size; }
    function cellIndex(ci, j) { return tiles.indexOf(ci) * n + j; }
    var tr = function (ci) { return allCopies[ci]; };
    var colEl = R.atoms.map(function (a) { return rgb(elColor(a)); }), szEl = R.atoms.map(elSize);
    var focusPos = rel(R.atoms[R.focus].pos);

    // base: every particle parked, invisible, at its cell position (so a fade-in grows in place)
    function base(visibleMid, sizeK) {
      var S = blank();
      tiles.forEach(function (ci, ti) {
        for (var j = 0; j < n; j++) set(S, ti * n + j, rel(la.add(R.atoms[j].pos, tr(ci))), colEl[j], (visibleMid && ci === mid) || (sizeK && sizeK(ci)) ? szEl[j] : 0);
      });
      close.forEach(function (x, k) { set(S, oClose + k, rel(x.pos), colEl[x.j], 0); });
      caps.forEach(function (c, k) { var p = rel(c.pos); set(S, oCaps + k, p, rgb(WATER), 0); });
      for (var w = 0; w < 3; w++) set(S, oWater + w, focusPos, rgb(WATER), 0);
      return S;
    }
    var states = {}, labels = {}, cams = {};
    var cellR = 0.5 * la.len(la.add(la.add(R.cell[0], R.cell[1]), R.cell[2]));
    var iso = la.unit([1.0, 0.62, 1.35]);
    function cam(target, dist, dir, up) { var d = dir || iso; return { pos: la.add(target, la.sc(d, dist)), target: target, up: up || [0, 1, 0] }; }
    var closeCentroid = close.length ? la.sc(close.reduce(function (s, x) { return la.add(s, rel(x.pos)); }, [0, 0, 0]), 1 / close.length) : focusPos;
    var closeR = close.reduce(function (m, x) { return Math.max(m, la.len(la.sub(rel(x.pos), closeCentroid))); }, 4);

    // 1 atom
    var S = base(false);
    set(S, oClose, rel(close[0] ? close[0].pos : R.atoms[R.focus].pos), rgb(METAL), 1.6);
    states.atom = S; cams.atom = cam(focusPos, 20); labels.atom = [{ at: focusPos, t: R.atoms[R.focus].name + ', the metal hub' }];
    // 2 hub and linker
    S = base(false);
    close.forEach(function (x, k) { set(S, oClose + k, rel(x.pos), colEl[x.j], szEl[x.j] * 0.75); });
    states.hub = S; cams.hub = cam(closeCentroid, closeR * 3.9 + 6, ringView(close.map(function (x) { return rel(x.pos); })));
    var linkC = R.linker.atoms.length ? la.sc(R.linker.atoms.reduce(function (s, x) { return la.add(s, rel(x.pos)); }, [0, 0, 0]), 1 / R.linker.atoms.length) : closeCentroid;
    labels.hub = [{ at: focusPos, t: 'metal hub' }, { at: linkC, t: 'linker' }];
    if (R.linker.node2 && R.linker.node2.length) labels.hub.push({ at: rel(R.linker.node2[0].pos), t: 'next hub' });
    // 3 cell
    S = base(true);
    close.forEach(function (x, k) { set(S, oClose + k, rel(la.add(R.atoms[x.j].pos, [0, 0, 0])), colEl[x.j], 0); });
    states.cell = S; cams.cell = cam([0, 0, 0], cellR * 3.2);
    labels.cell = [];
    // 4 tiling
    S = base(true, function () { return true; });
    tiles.forEach(function (ci, ti) {
      if (ci === mid) return;
      for (var j = 0; j < n; j++) { var q = (ti * n + j), f = toBg(colEl[j], 0.55); S.size[q] *= 0.7; S.col[q * 3] = f[0]; S.col[q * 3 + 1] = f[1]; S.col[q * 3 + 2] = f[2]; }
    });
    states.tile = S; cams.tile = cam([0, 0, 0], cellR * (per === 27 ? 10.5 : per === 8 ? 7 : 3.4));
    // 5 bonds (the middle cell again, the copies folding back onto it)
    S = base(true);
    tiles.forEach(function (ci, ti) { if (ci === mid) return; for (var j = 0; j < n; j++) set(S, ti * n + j, rel(R.atoms[j].pos), colEl[j], 0); });
    states.bonds = S; cams.bonds = cam([0, 0, 0], cellR * 3.0);
    // 6 building blocks: each atom moves to its block's centre, coloured by block type
    S = base(false);
    var bshade = {};
    R.blocks.forEach(function (b, bi) { bshade[bi] = rgb(b.type === 'metal' ? BLOCK_M : BLOCK_L); });
    for (var j = 0; j < n; j++) {
      var b = R.atoms[j].block, cen = R.blocks[b].centroid;
      set(S, cellIndex(mid, j), rel(cen), bshade[b], R.blocks[b].type === 'metal' ? 1.5 : 1.05);
    }
    tiles.forEach(function (ci, ti) { if (ci === mid) return; for (var j = 0; j < n; j++) set(S, ti * n + j, rel(R.blocks[R.atoms[j].block].centroid), bshade[R.atoms[j].block], 0); });
    states.blocks = S; cams.blocks = cam([0, 0, 0], cellR * 3.0);
    // 7 faces: the cell, dimmed
    S = base(true);
    for (j = 0; j < n; j++) { set(S, cellIndex(mid, j), rel(R.atoms[j].pos), toBg(colEl[j], 0.45), szEl[j] * 0.85); }
    var fN = R.families[0].normal, fS = la.unit(la.cross(fN, Math.abs(fN[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]));
    states.faces = S; cams.faces = cam([0, 0, 0], cellR * 3.6, la.unit(la.add(la.add(fS, la.sc(fN, 0.55)), la.sc(la.cross(fN, fS), 0.45))));
    // 8 the cut: the kept blocks of the 3x3x3 window stay, the others move away along the normal and fade
    var nrm = R.cut.normal, s0 = R.cut.s0, T = R.cut.thickness, sMid = s0 + T / 2;
    var slabCenter = la.sub(la.add(la.sc(nrm, sMid - la.dot(c0, nrm)), [0, 0, 0]), [0, 0, 0]);
    S = base(false);
    var keptAtoms = [], DISC = cellR * 1.45;
    M.disc = DISC;
    tiles.forEach(function (ci, ti) {
      for (var j = 0; j < n; j++) {
        var p = rel(la.add(R.atoms[j].pos, tr(ci)));
        var keep = R.cut.kept[ci * R.blocks.length + R.atoms[j].block];
        var lat = la.sub(p, la.sc(nrm, la.dot(p, nrm)));      // in-plane distance from the axis
        var inView = la.len(lat) < DISC;
        if (keep && inView) { set(S, ti * n + j, p, colEl[j], szEl[j]); keptAtoms.push(ti * n + j); }
        else {
          var side = la.dot(p, nrm) + la.dot(c0, nrm) > sMid ? 1 : -1;
          set(S, ti * n + j, la.add(p, la.sc(nrm, side * 26)), colEl[j], 0);
        }
      }
    });
    var upN = nrm, side0 = la.unit(la.cross(nrm, Math.abs(nrm[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]));
    var slabDir = la.unit(la.add(la.add(la.sc(side0, 1.0), la.sc(nrm, 0.3)), la.sc(la.cross(nrm, side0), 0.38)));
    states.cut = S; cams.cut = cam(slabCenter, DISC * 4.0, slabDir, upN);
    // 9 water close-up: one metal-side and the nearest linker-side broken bond; a water molecule splits between them
    var drawn = function (o) { return o.x.copy !== undefined && tiles.indexOf(o.x.copy) >= 0; };
    var lateral = function (p) { return la.len(la.sub(p, la.sc(nrm, la.dot(p, nrm)))); };
    var mside = R.cut.broken.map(function (x, i) { return { x: x, i: i }; }).filter(function (o) { return o.x.keep.metal && drawn(o); });
    var dside = R.cut.broken.map(function (x, i) { return { x: x, i: i }; }).filter(function (o) { return !o.x.keep.metal && drawn(o); });
    var pick = null, best = 1e9;
    mside.forEach(function (m) {
      var pm = rel(m.x.keep.pos);
      dside.forEach(function (d) {
        var pd = rel(d.x.keep.pos);
        if (la.dot(pd, nrm) * la.dot(pm, nrm) < 0) return;            // the same face of the slab
        var score = la.len(la.sub(pd, pm)) + 0.35 * lateral(pm);
        if (score < best) { best = score; pick = [m, d]; }
      });
    });
    var capIdx = function (brokenIndex, role) {         // caps are pushed in broken-bond order: metal side O,H; donor side H
      var k = 0; for (var i = 0; i < brokenIndex; i++) k += R.cut.broken[i].keep.metal ? 2 : 1;
      return k + (role || 0);
    };
    S = clone(states.cut);
    var closeT = slabCenter;
    if (pick) {
      var pM = rel(pick[0].x.keep.pos), pD = rel(pick[1].x.keep.pos);
      var o1 = capIdx(pick[0].i), h1 = capIdx(pick[0].i, 1), h2 = capIdx(pick[1].i);
      var cO = rel(caps[o1].pos), cH1 = rel(caps[h1].pos), cH2 = rel(caps[h2].pos);
      var away = la.dot(la.sub(pM, slabCenter), nrm) >= 0 ? 1 : -1;
      var wmid = la.add(la.sc(la.add(cO, cH2), 0.5), la.sc(nrm, away * 4.5));
      var e1 = la.unit(la.cross(nrm, la.sub(cH2, cO))), e2 = la.unit(la.sub(cH2, cO));
      // the intact molecule (O-H 0.96 A, angle 104.5 degrees) at mid-transition, split at the end
      var ang = 104.5 * Math.PI / 360, hA = la.add(wmid, la.sc(la.add(la.sc(e2, -Math.sin(ang)), la.sc(e1, Math.cos(ang))), 0.96)), hB = la.add(wmid, la.sc(la.add(la.sc(e2, Math.sin(ang)), la.sc(e1, Math.cos(ang))), 0.96));
      var wat = [[wmid, cO, rgb(WATER), 0.8], [hA, cH1, rgb(WATER), 0.45], [hB, cH2, rgb(WATER), 0.45]];
      wat.forEach(function (w, k) {
        set(S, oWater + k, w[1], w[2], w[3]);
        S.mid[(oWater + k) * 3] = w[0][0]; S.mid[(oWater + k) * 3 + 1] = w[0][1]; S.mid[(oWater + k) * 3 + 2] = w[0][2]; S.useMid[oWater + k] = 1;
      });
      closeT = la.sc(la.add(pM, pD), 0.5);
      labels.water = [{ at: pM, t: 'metal that lost its bond' }, { at: pD, t: (R.atoms[pick[1].x.keep.atom].name) + ' that lost its metal' }, { at: cO, t: 'OH⁻', cls: 'w', late: true }, { at: cH2, t: 'H⁺', cls: 'w', late: true }];
      // the water starts out in the liquid, away from the surface
      var start = la.add(wmid, la.sc(nrm, away * 10));
      states.cut.pos.set(start, (oWater) * 3); states.cut.pos.set(la.add(start, la.sub(hA, wmid)), (oWater + 1) * 3); states.cut.pos.set(la.add(start, la.sub(hB, wmid)), (oWater + 2) * 3);
      M.water = { pM: pM, pD: pD, broken: pick.map(function (p) { return p.i; }) };
    }
    var wDir = la.unit(la.add(la.sc(side0, 1), la.sc(nrm, M.water ? 0.25 * (la.dot(M.water.pM, nrm) >= 0 ? 1 : -1) : 0.25)));
    // the close-up keeps only the neighbourhood of the two broken bonds, so the water can be seen
    for (var q = 0; q < oWater; q++) {
      if (!S.size[q]) continue;
      var dq = la.len(la.sub([S.pos[q * 3], S.pos[q * 3 + 1], S.pos[q * 3 + 2]], closeT));
      if (dq > 7.5) S.size[q] = 0; else S.size[q] *= 0.8;
    }
    states.water = S; cams.water = cam(closeT, 24, wDir, upN);
    // 10 all caps
    S = clone(states.cut);
    caps.forEach(function (c, k) { var p = rel(c.pos); var inView = lateral(p) < DISC; set(S, oCaps + k, p, rgb(WATER), inView ? (c.el === 'O' ? 0.8 : 0.45) : 0); });
    for (var w2 = 0; w2 < 3; w2++) S.size[oWater + w2] = 0;
    states.caps = S; cams.caps = cam(slabCenter, DISC * 4.2, slabDir, upN);
    // 11 the energy: the capped slab, seen a little farther out and from above its face
    states.energy = clone(states.caps); cams.energy = cam(slabCenter, DISC * 4.6, la.unit(la.add(slabDir, la.sc(nrm, 0.6))), upN);
    // 12 planes, 13 crystal, 14 field: built per energy model in shape()
    STATES_BASE = states; LABELS_BASE = labels; CAMS_BASE = cams;
    shape();
  }
  var STATES_BASE, LABELS_BASE, CAMS_BASE;
  // the direction that sees a set of atoms flattest-on: the axis of least spread, tilted a little so it is not edge-on to anything
  function ringView(pts) {
    var c = la.sc(pts.reduce(function (s, p) { return la.add(s, p); }, [0, 0, 0]), 1 / pts.length), C = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    pts.forEach(function (p) { var d = la.sub(p, c); for (var i = 0; i < 3; i++) for (var j = 0; j < 3; j++) C[i][j] += d[i] * d[j]; });
    var tr = C[0][0] + C[1][1] + C[2][2], v = [0.3, 0.5, 0.8];
    for (var it = 0; it < 60; it++) {                 // power iteration on (trace - C): its top vector is C's smallest
      var w = [0, 1, 2].map(function (i) { return tr * v[i] - (C[i][0] * v[0] + C[i][1] * v[1] + C[i][2] * v[2]); });
      v = la.unit(w);
    }
    if (v[2] < 0) v = la.sc(v, -1);
    return la.unit(la.add(v, [0.12, 0.18, 0]));
  }

  function clone(S) { return { pos: S.pos.slice(), mid: S.mid.slice(), col: S.col.slice(), size: S.size.slice(), useMid: new Float32Array(S.useMid.length) }; }

  // the energy-dependent steps: planes at distance gamma, the Wulff crystal, the 200 shapes
  var W = null;
  function energiesNow() {
    var P = DATA && DATA.presets[M.preset];
    if (P && current.model !== 'estimate') return { e: P.energies[current.model], cubic: true, kind: 'computed' };
    return { e: M.estimate, cubic: false, kind: 'estimate' };
  }
  function shape() {
    var R = M, N = M.N, E = energiesNow();
    W = C3D.wulff(R, E.e, { cubic: E.cubic });
    var states = STATES_BASE, cams = CAMS_BASE, labels = LABELS_BASE;
    var Rw = 17;                                       // the crystal drawn 17 A from centre to its nearest face
    // 12 planes: the material gathers into a ball; planes appear around it
    var S = clone(states.energy);
    var rnd = mulberry(7);
    for (var i = 0; i < N; i++) {
      var v = [rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1]; while (la.len(v) > 1) v = [rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1];
      var r = Math.cbrt(rnd()) * Rw * 0.82;
      var p = la.sc(la.unit(v), r);
      S.pos[i * 3] = p[0]; S.pos[i * 3 + 1] = p[1]; S.pos[i * 3 + 2] = p[2];
      S.size[i] = i < Math.min(N, 5200) ? 0.3 : 0;
      S.col[i * 3] = 0.56; S.col[i * 3 + 1] = 0.59; S.col[i * 3 + 2] = 0.64;
    }
    states.planes = S; cams.planes = cam0([0, 0, 0], Rw * 6.6);
    var minG = 1e9; Object.keys(W && W.rates || {}).forEach(function (k) { minG = Math.min(minG, W.rates[k]); });
    labels.planes = [];
    // 13 crystal: particles spread over the faces of the Wulff shape, area-weighted, coloured by family
    S = clone(states.planes);
    var famIndex = {};
    if (W && W.bounded) {
      var faces = W.faces, scale = Rw / 1, areas = [], tot = 0;
      // CIFSHAPE.build puts the nearest family at distance = its rate; rescale so the cheapest face sits at Rw
      var k0 = Rw / minG;
      faces.forEach(function (f) { var a = f.area; areas.push(a); tot += a; });
      var cum = []; var acc = 0; areas.forEach(function (a) { acc += a / tot; cum.push(acc); });
      var nShow = Math.min(N, 1800);
      for (i = 0; i < N; i++) {
        if (i >= nShow) { S.size[i] = 0; continue; }
        var u = rnd(), fi = 0; while (fi < cum.length - 1 && cum[fi] < u) fi++;
        var f = faces[fi], pts = f.pts, c = pts.reduce(function (s, q) { return la.add(s, q); }, [0, 0, 0]);
        c = la.sc(c, 1 / pts.length);
        var t = Math.floor(rnd() * pts.length), a0 = pts[t], b0 = pts[(t + 1) % pts.length];
        var x = rnd(), y = rnd(); if (x + y > 1) { x = 1 - x; y = 1 - y; }
        var q = la.add(c, la.add(la.sc(la.sub(a0, c), x), la.sc(la.sub(b0, c), y)));
        q = la.sc(q, k0);
        S.pos[i * 3] = q[0]; S.pos[i * 3 + 1] = q[1]; S.pos[i * 3 + 2] = q[2];
        var col = rgb(faceColor(f.tag, rankOf(f.tag)));
        col = toBg(col, 0.25); S.col[i * 3] = col[0]; S.col[i * 3 + 1] = col[1]; S.col[i * 3 + 2] = col[2]; S.size[i] = 0.3;
      }
    }
    states.crystal = S; cams.crystal = cam0([0, 0, 0], Rw * 6.4);
    // 14 field: the particles fade; the 200 shapes take over
    S = clone(states.crystal); for (i = 0; i < N; i++) { S.size[i] = 0; S.pos[i * 3] *= 0.4; S.pos[i * 3 + 1] *= 0.4; S.pos[i * 3 + 2] *= 0.4; }
    states.field = S; cams.field = cam0([0, 0, 0], 300, la.unit([0, 0.2, 1]));
    STATES = STEPS.map(function (k) { return states[k]; });
    CAMS = STEPS.map(function (k) { return cams[k]; });
    layers(minG, Rw);
    LABELS = STEPS.map(function (k) { return labels[k] || []; });
    fillText();
    loadPair(-1);
  }
  function rankOf(lab) { var r = (W && W.rates) || {}; return Object.keys(r).sort(function (a, b) { return r[a] - r[b]; }).indexOf(lab); }
  function cam0(target, dist, dir) { var d = dir || la.unit([1.0, 0.62, 1.35]); return { pos: la.add(target, la.sc(d, dist)), target: target, up: [0, 1, 0] }; }
  function mulberry(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  /* ------------------------------------------------------------------ lines, planes and meshes */
  function layers(minG, Rw) {
    clearLayers();
    var R = M, c0 = R.center, n = R.atoms.length;
    function rel(p) { return [p[0] - c0[0], p[1] - c0[1], p[2] - c0[2]]; }
    var Cm = R.cell;
    // cell edges
    var o = rel([0, 0, 0]), e = [];
    var corners = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]].map(function (f) { return la.add(o, la.add(la.add(la.sc(Cm[0], f[0]), la.sc(Cm[1], f[1])), la.sc(Cm[2], f[2]))); });
    [[0, 1], [0, 2], [0, 3], [1, 4], [1, 5], [2, 4], [2, 6], [3, 5], [3, 6], [4, 7], [5, 7], [6, 7]].forEach(function (p) { e.push([corners[p[0]], corners[p[1]]]); });
    lineSet(e, LINE_CELL, ops({ cell: 0.6, tile: 0.2, bonds: 0.45, blocks: 0.35, faces: 0.45 }));
    // tiling: edges of every copy
    var te = [];
    M.layout.tiles.forEach(function (ci) { var t = R.cut.copies[ci]; e.forEach(function (s) { te.push([la.add(s[0], t), la.add(s[1], t)]); }); });
    lineSet(te, LINE_CELL, ops({ tile: 0.22 }));
    // bonds of the cell: inside a block, and between blocks (metal-linker)
    var intra = [], inter = [];
    R.bonds.forEach(function (b) { var pa = rel(R.atoms[b.a].pos), pb = la.add(pa, b.vec); (b.inter ? inter : intra).push([pa, pb]); });
    lineSet(intra, LINE_BOND, ops({ bonds: 0.6, faces: 0.15 }));
    lineSet(inter, METAL, ops({ bonds: 0.8, blocks: 0.12, faces: 0.12 }));
    // close-up bonds
    var cl = [], cpos = {};
    M.layout.close.forEach(function (x) { cpos[x.part + ':' + x.j] = rel(x.pos); });
    var closeList = M.layout.close.map(function (x) { return rel(x.pos); });
    for (var i = 0; i < closeList.length; i++) for (var j = i + 1; j < closeList.length; j++) {
      var d = la.len(la.sub(closeList[i], closeList[j]));
      var ai = M.layout.close[i], aj = M.layout.close[j];
      var lim = (R.atoms[ai.j].metal || R.atoms[aj.j].metal) ? 2.6 : 1.75;
      if (d > 0.4 && d < lim && !(R.atoms[ai.j].metal && R.atoms[aj.j].metal)) cl.push([closeList[i], closeList[j]]);
    }
    lineSet(cl, LINE_BOND, ops({ hub: 0.75 }));
    // block graph: centroid to centroid for each metal-linker bond
    var bg = [];
    R.bonds.forEach(function (b) { if (!b.inter) return; var A = R.atoms[b.a], B = R.atoms[b.b]; var ca = rel(R.blocks[A.block].centroid); var shift = la.sub(la.add(A.pos, b.vec), B.pos); bg.push([ca, la.add(rel(R.blocks[B.block].centroid), shift)]); });
    lineSet(bg, LINE_BOND, ops({ blocks: 0.5 }));
    // face families: one ghost plane each through the centre
    var F0 = R.families[0], size = la.len(la.add(la.add(Cm[0], Cm[1]), Cm[2])) * 0.8;
    [-1, 0, 1].forEach(function (m) { planeQuad(F0.normal, m * F0.d, size, LINE_PLANE, ops({ faces: m === 0 ? 0.7 : 0.4 })); });
    var tick = la.sc(la.unit(la.cross(F0.normal, Math.abs(F0.normal[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0])), size * 0.42);
    lineSet([[la.add(tick, la.sc(F0.normal, -F0.d)), la.add(tick, la.sc(F0.normal, 0))], [la.add(tick, la.sc(F0.normal, 0)), la.add(tick, la.sc(F0.normal, F0.d))]],
            FACE_ACC, ops({ faces: 0.95 }));
    STATES_BASE && (LABELS_BASE.faces = [{ at: la.add(tick, la.sc(F0.normal, F0.d / 2)), t: 'd = ' + F0.d.toFixed(2) + ' Å' }]);
    // the cut: the slab's two faces
    var nrm = R.cut.normal, sMid = R.cut.s0 + R.cut.thickness / 2 - la.dot(c0, nrm), cR = la.len(la.add(la.add(Cm[0], Cm[1]), Cm[2]));
    planeQuad(nrm, sMid - R.cut.thickness / 2, M.disc * 2, LINE_PLANE, ops({ cut: 0.45, water: 0, caps: 0.2 }));
    planeQuad(nrm, sMid + R.cut.thickness / 2, M.disc * 2, LINE_PLANE, ops({ cut: 0.45, water: 0, caps: 0.2 }));
    // broken bonds in view
    var br = R.cut.broken.filter(function (x) { var p = rel(x.keep.pos); return la.len(la.sub(p, la.sc(nrm, la.dot(p, nrm)))) < M.disc; })
      .map(function (x) { return [rel(x.keep.pos), rel(x.keep.other)]; });
    lineSet(br, WATER, ops({ cut: 0.9, water: 0.12 }));
    // the energy planes and the crystal
    if (W && W.rates) {
      var k0 = Rw / minG, idx = {};
      Object.keys(W.rates).forEach(function (lab) { idx[lab] = rankOf(lab); });
      var planes = [];
      (W.faces || []).forEach(function (f) { planes.push(f); });
      var seen = {};
      // one translucent plane per member, at its distance
      var fams = energiesNow();
      Object.keys(W.rates).forEach(function (lab, k) {
        var g = W.rates[lab];
        var mem = (W.faces || []).filter(function (f) { return f.tag === lab; });
        var normals = {};
        (W.faces || []).forEach(function (f) { if (f.tag === lab) normals[f.n.map(function (v) { return v.toFixed(3); }).join(',')] = f.n; });
        famNormals(lab).forEach(function (nn) { planeQuad(nn, g * k0, Rw * 0.62, faceColor(lab, rankOf(lab)), ops({ planes: 0.55 })); });
      });
      if (W.bounded) {
        var gm = new THREE.Group();
        W.faces.forEach(function (f, i) {
          var pts = f.pts.map(function (p) { return la.sc(p, k0); });
          var g2 = new THREE.BufferGeometry(), v = [];
          for (var t = 1; t + 1 < pts.length; t++) v.push.apply(v, pts[0].concat(pts[t], pts[t + 1]));
          g2.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3));
          var m2 = new THREE.MeshBasicMaterial({ color: faceColor(f.tag, idx[f.tag] || 0), transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false });
          var mesh = new THREE.Mesh(g2, m2); mesh.userData.ops = ops({ crystal: 0.07 }); LAYERS.push(mesh); world.add(mesh);
          var ed = [];
          for (t = 0; t < pts.length; t++) ed.push([pts[t], pts[(t + 1) % pts.length]]);
          lineSet(ed, faceColor(f.tag, rankOf(f.tag)), ops({ crystal: 0.85 }));
        });
      }
    }
    buildField();
  }
  function famNormals(lab) {
    var R = M, E = energiesNow();
    if (E.cubic) {
      var h = (lab.match(/-?\d/g) || []).map(Number), out = [], seen = {};
      [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]].forEach(function (p) {
        for (var s = 0; s < 8; s++) { var v = [h[p[0]] * (s & 1 ? -1 : 1), h[p[1]] * (s & 2 ? -1 : 1), h[p[2]] * (s & 4 ? -1 : 1)]; var k = v.join(','); if (!seen[k]) { seen[k] = 1; out.push(la.unit(v)); } }
      });
      return out;
    }
    var F = R.families.filter(function (f) { return f.label === lab; })[0];
    return F ? F.normals : [];
  }

  // the 200 shapes of the screen, one small crystal each, in a slowly turning field
  function buildField() {
    if (field) { world.remove(field); }
    field = new THREE.Group(); field.userData.ops = ops({ field: 1 }); field.userData.isField = true;
    var list = SHAPES.filter(function (s) { return s.faces && s.faces.length && CLASS[s.cls]; });
    var cols = 16, gap = 10.5;
    list.forEach(function (s, i) {
      var g = new THREE.Group();
      var col = CLASS[s.cls];
      var rmax = 0; s.faces.forEach(function (f) { f.p.forEach(function (p) { rmax = Math.max(rmax, la.len(p)); }); });
      var k = 4.2 / (rmax || 1);
      s.faces.forEach(function (f) {
        var pts = f.p.map(function (p) { return la.sc(p, k); });
        var v = []; for (var t = 1; t + 1 < pts.length; t++) v.push.apply(v, pts[0].concat(pts[t], pts[t + 1]));
        var g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3));
        var shade = 0.6 + 0.4 * Math.abs(la.dot(la.unit(f.n), la.unit([0.4, 0.8, 0.45])));
        var c = new THREE.Color(col).multiplyScalar(shade);
        g.add(new THREE.Mesh(g2, new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, side: THREE.DoubleSide })));
        var ed = new THREE.BufferGeometry(), arr = [];
        for (t = 0; t < pts.length; t++) arr.push.apply(arr, pts[t].concat(pts[(t + 1) % pts.length]));
        ed.setAttribute('position', new THREE.BufferAttribute(new Float32Array(arr), 3));
        g.add(new THREE.LineSegments(ed, new THREE.LineBasicMaterial({ color: BG, transparent: true, opacity: 0 })));
      });
      var r = Math.floor(i / cols), c = i % cols, rows = Math.ceil(list.length / cols);
      g.position.set((c - (cols - 1) / 2) * gap, ((rows - 1) / 2 - r) * gap, 0);
      g.rotation.set(0.5 + i * 0.37, i * 0.71, 0);
      g.userData.info = s;
      field.add(g);
    });
    world.add(field);
  }

  /* ------------------------------------------------------------------ text: captions, legend, formula */
  function fillText() {
    var R = M, P = DATA && DATA.presets[M.preset], E = energiesNow(), cut = R.cut;
    var counts = Object.keys(R.counts).sort(function (a, b) { return (isM(b) - isM(a)) || R.counts[b] - R.counts[a]; });
    function isM(el) { return R.atoms.some(function (a) { return a.el === el && a.metal; }) ? 1 : 0; }
    var focus = R.atoms[R.focus];
    var donorEl = (R.cut.broken.filter(function (x) { return !x.keep.metal; })[0] || {}).keep;
    var donorName = donorEl ? R.atoms[donorEl.atom].name : 'linker atom';
    var cellsPerMicron = Math.pow(1000 / (Math.cbrt(R.volume) / 10), 3);
    var a = R.cellPar || {};
    var perA = cut.perArea;
    var F = {
      name: R.name, metal: focus.el, metal_name: focus.name, n_atoms: R.atoms.length.toLocaleString('en'),
      n_tile: (R.atoms.length * M.layout.tiles.length).toLocaleString('en'), n_tiles: M.layout.tiles.length,
      cells_micron: fmtBig(cellsPerMicron), n_bonds: R.bonds.length.toLocaleString('en'),
      n_nb: R.shell.n, nb_el: R.shell.el.map(function (e) { return (C3D.NAMES[e] || e).toLowerCase(); }).join(' and '),
      nb_d: R.shell.dmax - R.shell.dmin < 0.02 ? R.shell.dmin.toFixed(2) : R.shell.dmin.toFixed(2) + '–' + R.shell.dmax.toFixed(2), donor_name: donorName,
      n_metal_blocks: R.nMetalBlocks, n_linker_blocks: R.nLinkerBlocks,
      fam0: R.families[0].label, fam0_d: R.families[0].d.toFixed(2), n_fam0: R.families[0].normals.length,
      cell_a: (Array.isArray(a) ? +a[0] : la.len(R.cell[0])).toFixed(3),
      thickness: cut.thickness.toFixed(1), per_nm2: (perA * 100).toFixed(2),
      formula: R.formula, sg: R.spaceGroup || '', listed: R.cifLines.length
    };
    root.querySelectorAll('[data-f]').forEach(function (el) { var k = el.getAttribute('data-f'); if (F[k] != null) el.textContent = F[k]; });
    // preset-only and estimate-only sentences
    var isZ = M.preset === 'ZIF-8', isP = !!P;
    root.querySelectorAll('[data-only]').forEach(function (el) {
      var w = el.getAttribute('data-only');
      el.hidden = !((w === 'zif8' && isZ) || (w === 'preset' && isP) || (w === 'upload' && !isP) || (w === 'notzif8' && !isZ));
    });
    // energies
    var eBox = root.querySelector('[data-f="energies"]');
    if (eBox) {
      var rates = (W && W.rates) || {};
      eBox.textContent = Object.keys(rates).sort(function (x, y) { return rates[x] - rates[y]; }).map(function (k) { return k + ' ' + (E.kind === 'computed' ? rates[k].toFixed(4) : rates[k].toFixed(2)); }).join(', ') + (E.kind === 'computed' ? ' J/m²' : ' broken bonds per nm²');
    }
    var sh = root.querySelector('[data-f="shape"]');
    if (sh) {
      var shares = W && W.share ? Object.keys(W.share).sort(function (x, y) { return W.share[y] - W.share[x]; }).map(function (k) { return k + ' ' + Math.round(W.share[k] * 100) + '%'; }).join(', ') : 'no closed shape';
      sh.textContent = shares;
    }
    var lab = root.querySelector('[data-f="lab"]'); if (lab) lab.textContent = P ? (P.lab_shape + (P.lab_face ? ', ' + P.lab_face + ' faces' : '') + ' (' + P.lab_evidence + ' evidence)') : '';
    var mdl = root.querySelector('[data-f="model"]'); if (mdl) mdl.textContent = E.kind === 'computed' ? current.model : 'the broken-bond estimate';
    // formula (ZIF-8 only: the terms of the pipeline's own slab)
    var Z = DATA && DATA.zif8;
    if (Z) {
      var put = function (k, v) { var el = root.querySelector('[data-z="' + k + '"]'); if (el) el.textContent = String(v).replace(/-/g, '−'); };
      put('E_slab', Z.E_slab.toFixed(2)); put('N', Z.N); put('e_bulk', Z.e_bulk.toFixed(4)); put('n_w', Z.n_w);
      put('E_w', Z.E_w.toFixed(3)); put('dmu', (Z.dmu_liq < 0 ? '- ' : '+ ') + Math.abs(Z.dmu_liq).toFixed(3)); put('A', Z.A.toFixed(1)); put('g', Z.gamma_check.toFixed(4));
    }
    // the field caption: counts by class
    var cnt = {}; SHAPES.forEach(function (s) { if (CLASS[s.cls]) cnt[s.cls] = (cnt[s.cls] || 0) + 1; });
    var fc = root.querySelector('[data-f="field_counts"]');
    if (fc) fc.innerHTML = Object.keys(CLASS).map(function (k) { return '<span class="c3d-sw" style="background:' + CLASS[k] + '"></span>' + k + ' ' + (cnt[k] || 0); }).join(' &nbsp; ');
    legend(lastStep, true);
    cifStrip();
  }
  function fmtBig(x) {
    if (x >= 1e9) return Math.round(x / 1e9) + ' billion'; if (x >= 1e6) return Math.round(x / 1e6) + ' million';
    return Math.round(x).toLocaleString('en');
  }

  var lastStep = -1, legendFor = -1;
  function legend(k, force) {
    if (!M || (!force && legendFor === k)) return;
    legendFor = k;
    var box = root.querySelector('.c3d-legend'); if (!box) return;
    var key = STEPS[k] || 'atom', R = M, rows = [];
    function row(col, name, extra) { rows.push('<li><span class="c3d-dot" style="background:' + col + '"></span>' + name + (extra != null ? '<b>' + extra + '</b>' : '') + '</li>'); }
    var els = Object.keys(R.counts).sort(function (a, b) { return R.counts[b] - R.counts[a]; });
    var metals = els.filter(function (e) { return R.atoms.some(function (a) { return a.el === e && a.metal; }); });
    var others = els.filter(function (e) { return metals.indexOf(e) < 0; });
    if (key === 'atom') row(METAL, R.atoms[R.focus].el + ', ' + R.atoms[R.focus].name + ' (metal)');
    else if (['hub', 'cell', 'tile', 'bonds', 'faces', 'cut'].indexOf(key) >= 0) {
      var mult = key === 'tile' ? M.layout.tiles.length : 1;
      metals.forEach(function (e) { row(METAL, e + ', ' + (C3D.NAMES[e] || e) + ' (metal)', key === 'hub' ? null : (R.counts[e] * mult).toLocaleString('en')); });
      others.forEach(function (e) { row(EL[e] || '#cbd5e1', e + ', ' + (C3D.NAMES[e] || e), key === 'hub' ? null : (R.counts[e] * mult).toLocaleString('en')); });
      if (key === 'bonds') row(LINE_BOND, 'bond', R.bonds.length);
      if (key === 'cut') row(WATER, 'broken bond');
    } else if (key === 'blocks') { row(BLOCK_M, 'metal hub', R.nMetalBlocks); row(BLOCK_L, 'linker', R.nLinkerBlocks); }
    else if (key === 'water' || key === 'caps' || key === 'energy') {
      metals.forEach(function (e) { row(METAL, e + ', ' + (C3D.NAMES[e] || e) + ' (metal)'); });
      others.forEach(function (e) { row(EL[e] || '#cbd5e1', e + ', ' + (C3D.NAMES[e] || e)); });
      row(WATER, 'water cap: OH⁻ on metals, H⁺ on linkers');
    } else if (key === 'planes' || key === 'crystal') {
      Object.keys((W && W.rates) || {}).sort(function (a, b) { return rankOf(a) - rankOf(b); }).forEach(function (lab) { row(faceColor(lab, rankOf(lab)), lab + ' face', (energiesNow().kind === 'computed' ? W.rates[lab].toFixed(4) + ' J/m²' : W.rates[lab].toFixed(2) + ' /nm²')); });
    } else if (key === 'field') Object.keys(CLASS).forEach(function (c) { row(CLASS[c], c); });
    box.innerHTML = '<p class="c3d-legend-h">On screen</p><ul>' + rows.join('') + '</ul>';
  }

  function cifStrip() {
    var box = root.querySelector('.c3d-cif'); if (!box || !M) return;
    var lines = M.cifLines.slice(0, 40);
    box.innerHTML = '<p class="c3d-cif-h">' + escapeHtml(M.name) + '.cif, atom lines' + (M.cifLines.length > 40 ? ' (first 40 of ' + M.cifLines.length + ')' : '') + '</p>' +
      lines.map(function (l, i) { return '<code data-i="' + i + '">' + escapeHtml(l.text.slice(0, 64)) + '</code>'; }).join('');
  }
  function escapeHtml(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* ------------------------------------------------------------------ the scroll and the frame */
  var pair = -1;
  function loadPair(k) {
    var a = STATES[Math.max(0, k)], b = STATES[Math.min(NS - 1, Math.max(0, k) + 1)];
    if (!a || !b) return;
    var N = M.N;
    A.aPosA.array.set(a.pos); A.aPosB.array.set(b.pos); A.aMid.array.set(b.mid); A.aColA.array.set(a.col); A.aColB.array.set(b.col);
    A.aSizeA.array.set(a.size); A.aSizeB.array.set(b.size); A.aUseMid.array.set(b.useMid);
    Object.keys(A).forEach(function (key) { A[key].needsUpdate = true; });
    geo.setDrawRange(0, N);
    pair = k;
  }
  var stageTop = 0, P = 0, target = 0;
  function progress() {
    var r = root.getBoundingClientRect(), H = window.innerHeight;
    var span = root.offsetHeight - H;
    return Math.max(0, Math.min(NS - 1, (-r.top) / Math.max(1, span) * (NS - 1)));
  }
  function ease(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
  var drag = { yaw: 0, pitch: 0, vy: 0, vp: 0, on: false, x: 0, y: 0 };
  var clock = 0;
  function frame(now) {
    requestAnimationFrame(frame);
    if (!M || !STATES.length) return;
    target = progress();
    P += (target - P) * (REDUCED ? 1 : 0.14);
    if (Math.abs(target - P) < 1e-4) P = target;
    var k = Math.min(NS - 2, Math.floor(P)), f = P - k;
    if (P >= NS - 1) { k = NS - 2; f = 1; }
    if (k !== pair) loadPair(k);
    var t = ease(Math.max(0, Math.min(1, (f - 0.1) / 0.8)));
    var fade = 1;
    if (REDUCED) { fade = 0.25 + 0.75 * Math.min(1, Math.abs(f - 0.5) * 2.4); t = f < 0.5 ? 0 : 1; }
    canvas.style.opacity = fade;
    mat.uniforms.uT.value = t;
    // camera
    var ca = CAMS[k], cb = CAMS[k + 1];
    var pos = lerp3(ca.pos, cb.pos, t), tg = lerp3(ca.target, cb.target, t), up = la.unit(lerp3(ca.up, cb.up, t));
    if (camera.aspect < 0.9) pos = la.add(tg, la.sc(la.sub(pos, tg), 0.9 / Math.max(camera.aspect, 0.4)));   // narrow screens see less width
    camera.position.set(pos[0], pos[1], pos[2]); camera.up.set(up[0], up[1], up[2]); camera.lookAt(tg[0], tg[1], tg[2]);
    // drag: rotate the world about the target; it eases back when released
    if (!drag.on) { drag.yaw *= 0.94; drag.pitch *= 0.94; }
    world.position.set(tg[0], tg[1], tg[2]);
    world.rotation.set(drag.pitch, drag.yaw, 0);
    world.updateMatrix();
    points.position.set(-tg[0], -tg[1], -tg[2]);
    LAYERS.forEach(function (o) { if (o.userData.child) return; o.position.copy(o.userData.p0 || (o.userData.p0 = o.position.clone())).sub(new THREE.Vector3(tg[0], tg[1], tg[2])); });
    // opacities
    LAYERS.forEach(function (o) { var a = o.userData.ops, v = a ? a[k] + (a[k + 1] - a[k]) * t : 0; o.material.opacity = v; o.visible = v > 0.002; });
    if (field) {
      var fo = field.userData.ops[k] + (field.userData.ops[k + 1] - field.userData.ops[k]) * t;
      field.visible = fo > 0.002; field.position.set(-tg[0], -tg[1], -tg[2]);
      if (field.visible) field.children.forEach(function (g, i) {
        if (!REDUCED) g.rotation.y += 0.0025;
        g.children.forEach(function (m) { m.material.opacity = m.type === 'LineSegments' ? fo * 0.6 : fo; });
      });
    }
    renderer.render(scene, camera);
    // captions, rail, legend, labels, CIF strip, formula
    var cur = Math.round(P);
    if (cur !== lastStep) { lastStep = cur; ui(cur); }
    caps.forEach(function (el, i) { var d = Math.abs(P - i); el.style.opacity = Math.max(0, 1 - Math.max(0, d - 0.22) * 3.2); el.style.visibility = d < 0.55 ? 'visible' : 'hidden'; });
    labelsDraw(k, t);
    if (hint) hint.style.opacity = Math.max(0, 1 - P * 2.5);
    cifDraw(k, t);
  }
  function lerp3(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }

  var caps = Array.prototype.slice.call(root.querySelectorAll('.c3d-cap')), hint = root.querySelector('.c3d-hint');
  var railBtns = Array.prototype.slice.call(root.querySelectorAll('.c3d-rail button'));
  var counter = root.querySelector('.c3d-count');
  function ui(k) {
    railBtns.forEach(function (b, i) { b.setAttribute('aria-current', i === k ? 'step' : 'false'); });
    if (counter) counter.textContent = (k + 1) + ' / ' + NS;
    caps.forEach(function (el, i) { el.setAttribute('aria-hidden', i === k ? 'false' : 'true'); });
    var live = root.querySelector('.c3d-live'); if (live) live.textContent = 'Step ' + (k + 1) + ' of ' + NS + ': ' + (caps[k].querySelector('h2') || {}).textContent;
    legend(k);
    root.classList.toggle('c3d-at-formula', STEPS[k] === 'energy');
    root.classList.toggle('c3d-at-cif', STEPS[k] === 'cell');
  }

  var labelBox = root.querySelector('.c3d-labels'), labelEls = [];
  var v3 = new THREE.Vector3();
  function labelsDraw(k, t) {
    var want = [];
    [[k, 1 - t], [k + 1, t]].forEach(function (pr) { (LABELS[pr[0]] || []).forEach(function (L) { var w = pr[1]; if (L.late) w = pr[0] === k + 1 ? Math.max(0, (t - 0.6) / 0.4) : (1 - t); if (w > 0.02) want.push({ L: L, w: w }); }); });
    while (labelEls.length < want.length) { var e = document.createElement('span'); e.className = 'c3d-label'; labelBox.appendChild(e); labelEls.push(e); }
    var W2 = canvas.clientWidth, H2 = canvas.clientHeight;
    labelEls.forEach(function (el, i) {
      var o = want[i];
      if (!o) { el.style.opacity = 0; return; }
      var p = o.L.at; v3.set(p[0], p[1], p[2]); points.localToWorld(v3); v3.project(camera);
      if (v3.z > 1) { el.style.opacity = 0; return; }
      el.textContent = o.L.t; el.className = 'c3d-label' + (o.L.cls ? ' c3d-label-' + o.L.cls : '');
      el.style.transform = 'translate(' + ((v3.x + 1) / 2 * W2).toFixed(1) + 'px,' + ((1 - v3.y) / 2 * H2).toFixed(1) + 'px)';
      el.style.opacity = o.w;
    });
  }
  var cifLit = -1;
  function cifDraw(k, t) {
    var box = root.querySelector('.c3d-cif'); if (!box || !M) return;
    var into = STEPS[k + 1] === 'cell' ? t : STEPS[k] === 'cell' ? 1 : 0;
    var codes = box.querySelectorAll('code'), nLit = Math.round(into * codes.length);
    if (nLit === cifLit) return; cifLit = nLit;
    codes.forEach(function (c, i) { c.classList.toggle('lit', i < nLit); });
  }

  /* ------------------------------------------------------------------ input: drag, keys, rail, hover */
  canvas.addEventListener('pointerdown', function (e) { drag.on = true; drag.x = e.clientX; drag.y = e.clientY; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', function (e) {
    if (drag.on) { drag.yaw += (e.clientX - drag.x) * 0.006; drag.pitch = Math.max(-1.2, Math.min(1.2, drag.pitch + (e.clientY - drag.y) * 0.004)); drag.x = e.clientX; drag.y = e.clientY; return; }
    hover(e);
  });
  canvas.addEventListener('pointerup', function () { drag.on = false; });
  canvas.addEventListener('pointerleave', function () { drag.on = false; tip.hidden = true; });
  function goTo(k) {
    var H = window.innerHeight, span = root.offsetHeight - H, top = root.getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: top + span * k / (NS - 1) + 1, behavior: REDUCED ? 'auto' : 'smooth' });
  }
  railBtns.forEach(function (b, i) { b.addEventListener('click', function () { goTo(i); }); });
  root.querySelectorAll('[data-go]').forEach(function (b) { b.addEventListener('click', function () { goTo(Math.max(0, Math.min(NS - 1, Math.round(P) + (+b.getAttribute('data-go'))))); }); });
  document.addEventListener('keydown', function (e) {
    if (e.target.closest && e.target.closest('input, select, textarea, [role="dialog"]')) return;
    var r = root.getBoundingClientRect(); if (r.bottom < 0 || r.top > window.innerHeight) return;
    if (e.key === 'ArrowDown' || e.key === 'PageDown') { e.preventDefault(); goTo(Math.min(NS - 1, Math.round(P) + 1)); }
    if (e.key === 'ArrowUp' || e.key === 'PageUp') { e.preventDefault(); goTo(Math.max(0, Math.round(P) - 1)); }
  });
  var tip = root.querySelector('.c3d-tip');
  function hover(e) {
    if (!M || !tip) return;
    var rect = canvas.getBoundingClientRect(), mx = e.clientX - rect.left, my = e.clientY - rect.top;
    var k = pair, t = mat.uniforms.uT.value, best = -1, bd = 14 * 14, N = M.N;
    if (STEPS[Math.round(P)] === 'field' && field && field.visible) { fieldHover(mx, my, rect); return; }
    var pa = A.aPosA.array, pb = A.aPosB.array, sa = A.aSizeA.array, sb = A.aSizeB.array;
    for (var i = 0; i < N; i += (N > 9000 ? 2 : 1)) {
      if (sa[i] + (sb[i] - sa[i]) * t < 0.3) continue;
      v3.set(pa[i * 3] + (pb[i * 3] - pa[i * 3]) * t, pa[i * 3 + 1] + (pb[i * 3 + 1] - pa[i * 3 + 1]) * t, pa[i * 3 + 2] + (pb[i * 3 + 2] - pa[i * 3 + 2]) * t);
      points.localToWorld(v3); v3.project(camera);
      var x = (v3.x + 1) / 2 * rect.width, y = (1 - v3.y) / 2 * rect.height, d = (x - mx) * (x - mx) + (y - my) * (y - my);
      if (d < bd && v3.z < 1) { bd = d; best = i; }
    }
    if (best < 0) { tip.hidden = true; return; }
    tip.hidden = false; tip.textContent = describe(best);
    tip.style.transform = 'translate(' + (mx + 14) + 'px,' + (my - 10) + 'px)';
  }
  function describe(i) {
    var L = M.layout, key = STEPS[Math.round(P)];
    if (key === 'planes' || key === 'crystal') return key === 'crystal' ? 'a point on the crystal surface' : 'material of the crystal';
    var j;
    if (i < L.oClose) j = i % L.n; else if (i < L.oCaps) j = L.close[i - L.oClose].j;
    else if (i < L.oWater) { var c = M.cut.caps[i - L.oCaps]; return c.el + ' · water cap (' + c.role + ')'; }
    else return ['O', 'H', 'H'][i - L.oWater] + ' · from one water molecule';
    var a = M.atoms[j];
    if (key === 'blocks') { var b = M.blocks[a.block]; return (b.type === 'metal' ? 'metal hub ' : 'linker ') + Object.keys(b.comp || {}).map(function (e) { return e + (b.comp[e] > 1 ? b.comp[e] : ''); }).join(''); }
    return a.el + ' · ' + a.name + (a.metal ? ' (metal)' : '') + ' · ' + M.degree[j] + ' bond' + (M.degree[j] === 1 ? '' : 's');
  }
  var ray = new THREE.Raycaster();
  function fieldHover(mx, my, rect) {
    ray.setFromCamera({ x: mx / rect.width * 2 - 1, y: -(my / rect.height) * 2 + 1 }, camera);
    var hit = ray.intersectObjects(field.children, true)[0];
    if (!hit) { tip.hidden = true; return; }
    var g = hit.object.parent, s = g.userData.info;
    tip.hidden = false; tip.textContent = s.id + ' · ' + s.metals + ' · ' + s.cls;
    tip.style.transform = 'translate(' + (mx + 14) + 'px,' + (my - 10) + 'px)';
  }

  /* ------------------------------------------------------------------ the explanation panel */
  var dlg = root.querySelector('.c3d-how'), dlgBody = dlg && dlg.querySelector('.c3d-how-body'), lastFocus = null;
  root.querySelectorAll('.c3d-how-btn').forEach(function (b) {
    b.addEventListener('click', function () {
      var tpl = root.querySelector('#how-' + b.getAttribute('data-how'));
      if (!tpl || !dlg) return;
      dlgBody.innerHTML = tpl.innerHTML;
      dlg.querySelector('.c3d-how-title').textContent = b.closest('.c3d-cap').querySelector('h2').textContent;
      dlg.hidden = false; lastFocus = b; dlg.querySelector('.c3d-how-close').focus();
      fillHow();
    });
  });
  function fillHow() { if (!M) return; dlgBody.querySelectorAll('[data-f]').forEach(function (el) { var src = root.querySelector('.c3d-caps [data-f="' + el.getAttribute('data-f') + '"]'); if (src) el.textContent = src.textContent; }); }
  function closeHow() { if (dlg) { dlg.hidden = true; if (lastFocus) lastFocus.focus(); } }
  if (dlg) {
    dlg.querySelector('.c3d-how-close').addEventListener('click', closeHow);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !dlg.hidden) closeHow(); });
  }

  /* ------------------------------------------------------------------ inputs: preset, file, model */
  var status = root.querySelector('.c3d-status');
  function say(msg, bad) { if (status) { status.textContent = msg; status.classList.toggle('bad', !!bad); } }
  function useText(text, preset, label) {
    var R = C3D.run(text, { name: label });
    if (R.error) { say(R.error, true); return false; }
    current.preset = preset;
    var P = DATA && DATA.presets[preset];
    if (!P) current.model = 'estimate';
    else if (current.model === 'estimate') current.model = 'CHGNet 0.3.0';
    build(R, preset);
    modelUi();
    say(preset && P ? label + ': surface energies from the team\'s Kaggle run (' + current.model + ').' :
        label + ': steps 1 to 10 computed from your file. The energies are an estimate from broken bonds, not CHGNet.');
    return true;
  }
  var sel = root.querySelector('#c3d-preset');
  function loadPreset(name) {
    var P = DATA.presets[name];
    if (P) useText(P.cif_text, name, name);
  }
  if (sel) sel.addEventListener('change', function () { loadPreset(sel.value); });
  var file = root.querySelector('#c3d-file');
  if (file) file.addEventListener('change', function () {
    var f = file.files && file.files[0]; if (!f) return;
    if (f.size > 5e6) { say('That file is larger than 5 MB; a CIF for one cell is usually far smaller.', true); return; }
    f.text().then(function (t) {
      var nm = f.name.replace(/\.[^.]+$/, '');
      if (useText(t, null, nm)) { if (sel) sel.value = ''; goTo(0); }
    });
  });
  var radios = Array.prototype.slice.call(root.querySelectorAll('input[name="c3d-model"]'));
  radios.forEach(function (r) { r.addEventListener('change', function () { if (r.checked) { current.model = r.value; shape(); modelUi(); } }); });
  function modelUi() {
    var P = DATA && DATA.presets[current.preset];
    radios.forEach(function (r) { r.disabled = !P && r.value !== 'estimate'; r.checked = r.value === current.model; r.parentElement.hidden = (!P && r.value !== 'estimate') || (P && r.value === 'estimate'); });
  }

  /* ------------------------------------------------------------------ size and start */
  function resize() {
    var w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    if (w > 1100) camera.setViewOffset(w, h, -Math.round(Math.min(130, w * 0.07)), 0, w, h);
    else if (w <= 700) camera.setViewOffset(w, h, 0, Math.round(h * 0.17), w, h);
    else camera.setViewOffset(w, h, -Math.round(w * 0.14), 0, w, h);
    camera.updateProjectionMatrix();
    mat.uniforms.uScale.value = h * renderer.getPixelRatio() / (2 * Math.tan(camera.fov * Math.PI / 360));
  }
  window.addEventListener('resize', resize);
  if (window.ResizeObserver) new ResizeObserver(resize).observe(canvas);
  resize();
  loadPreset('ZIF-8');
  new MutationObserver(function () { applyTheme(); if (M) { build(M, M.preset); legend(lastStep, true); } })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  requestAnimationFrame(frame);
  window.__c3d = { goTo: goTo, debug: function () { return { M: M, S: STATES, C: CAMS }; }, state: function () { return { P: P, k: pair, model: current.model, preset: current.preset, W: W && W.share, N: M && M.N }; } };
})();
