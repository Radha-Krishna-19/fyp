/* crystal3d_core.js - the pipeline steps the 3D page shows, run in the browser on any CIF.
 *
 * Steps 1-9 use the site's own code: mof_decompose.js reads the CIF (applying its symmetry operations),
 * finds the bonds and splits the structure into building blocks; mof_cif_shape.js finds the space group and
 * the face families. This file adds what the page needs on top: the focus metal and one whole linker for the
 * opening close-up, the cut of a slab of whole building blocks along the widest-spaced face family, the water
 * caps on the broken metal-linker bonds (the rule of mofwulff.heal: O at 2.0 A and its H 0.97 A further on the
 * metal; H at 0.98 A on the linker atom), and the Wulff shape from surface energies.
 *
 * Surface energies cannot be computed in a browser (CHGNet is a neural network run in Python). For the four
 * preset MOFs the page uses the energies of the team's Kaggle run (crystal3d_data.js). For any other CIF it uses
 * an estimate that is labelled as one everywhere: the number of metal-linker bonds a face family cuts per unit
 * area, averaged over the cell, at the cheapest position of the cut.
 *
 * Works in the browser (window.C3D) and in Node (module.exports) for website/tests/test_crystal3d.js.
 */
(function (root) {
  'use strict';
  var MD = root.MOFDecompose || (typeof require !== 'undefined' ? require('./mof_decompose.js') : null);
  var CS = root.CIFSHAPE || (typeof require !== 'undefined' ? require('./mof_cif_shape.js') : null);
  var GS = root.GENSHAPE || (typeof require !== 'undefined' ? require('./mof_general_shape.js') : null);

  var NAMES = { H: 'hydrogen', He: 'helium', Li: 'lithium', Be: 'beryllium', B: 'boron', C: 'carbon', N: 'nitrogen',
    O: 'oxygen', F: 'fluorine', Na: 'sodium', Mg: 'magnesium', Al: 'aluminium', Si: 'silicon', P: 'phosphorus',
    S: 'sulfur', Cl: 'chlorine', K: 'potassium', Ca: 'calcium', Sc: 'scandium', Ti: 'titanium', V: 'vanadium',
    Cr: 'chromium', Mn: 'manganese', Fe: 'iron', Co: 'cobalt', Ni: 'nickel', Cu: 'copper', Zn: 'zinc', Ga: 'gallium',
    Ge: 'germanium', As: 'arsenic', Se: 'selenium', Br: 'bromine', Rb: 'rubidium', Sr: 'strontium', Y: 'yttrium',
    Zr: 'zirconium', Nb: 'niobium', Mo: 'molybdenum', Ru: 'ruthenium', Rh: 'rhodium', Pd: 'palladium', Ag: 'silver',
    Cd: 'cadmium', In: 'indium', Sn: 'tin', Sb: 'antimony', I: 'iodine', Cs: 'caesium', Ba: 'barium',
    La: 'lanthanum', Ce: 'cerium', Pr: 'praseodymium', Nd: 'neodymium', Sm: 'samarium', Eu: 'europium',
    Gd: 'gadolinium', Tb: 'terbium', Dy: 'dysprosium', Ho: 'holmium', Er: 'erbium', Tm: 'thulium', Yb: 'ytterbium',
    Lu: 'lutetium', Hf: 'hafnium', W: 'tungsten', Re: 'rhenium', Ir: 'iridium', Pt: 'platinum', Au: 'gold',
    Hg: 'mercury', Pb: 'lead', Bi: 'bismuth', U: 'uranium', Np: 'neptunium', Pu: 'plutonium', Tc: 'technetium' };
  var MAX_CELL_ATOMS = 3000;          // above this the page shows a sample and says so

  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function add(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
  function sc(a, s) { return [a[0] * s, a[1] * s, a[2] * s]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function len(a) { return Math.sqrt(dot(a, a)); }
  function unit(a) { var l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
  function recip(M) {             // rows of M are lattice vectors; returns reciprocal vectors (no 2 pi) as rows
    var a = M[0], b = M[1], c = M[2], V = dot(a, cross(b, c));
    return [sc(cross(b, c), 1 / V), sc(cross(c, a), 1 / V), sc(cross(a, b), 1 / V)];
  }
  function baseLabel(l) { return String(l).replace(/[+-]$/, ''); }

  /* ------------------------------------------------------------------ the pipeline */
  function run(text, opts) {
    opts = opts || {};
    var R = { warnings: [] };
    if (!text || !/_cell_length_a/.test(text)) return { error: 'This file has no cell size (_cell_length_a), so it is not a crystal file the page can read.' };
    var p;
    try { p = MD.parseCIF(text); } catch (e) { return { error: 'The file could not be read as a CIF: ' + e.message }; }
    if (!p.atoms || !p.atoms.length) return { error: 'No atom positions were found in this file (_atom_site loop).' };
    if (p.atoms.length > MAX_CELL_ATOMS) return { error: 'This cell has ' + p.atoms.length + ' atoms; the page handles up to ' + MAX_CELL_ATOMS + '. Try the primitive cell of the same structure.' };
    var S = MD.buildStructure(p.atoms, p.cellMatrix);
    var metals = S.atoms.filter(function (a) { return MD.METALS.has ? MD.METALS.has(a.el) : MD.METALS.indexOf(a.el) >= 0; });
    if (!metals.length) return { error: 'No metal atoms were found, so this is not a metal-organic framework.' };
    // face families: the cubic method (mof_cif_shape.js) when the crystal is cubic, otherwise the any-lattice
    // method (mof_general_shape.js), the same two the "From a CIF to a shape" page uses
    var shape = null, general = null;
    try { shape = CS.run(text, { atoms: p.atoms.map(function (a) { return { el: a.el, f: [a.fx, a.fy, a.fz] }; }) }); } catch (e) { shape = null; }
    if (!shape || !shape.families || !shape.families.length) {
      shape = null;
      try { general = GS && GS.run(text); } catch (e) { general = null; }
      if (!general || !general.families || !general.families.length) return { error: 'The face families of this cell could not be found.' };
    }

    var M = p.cellMatrix, n = S.atoms.length;
    R.name = opts.name || (text.match(/^data_(\S+)/m) || [, 'your CIF'])[1];
    R.cell = M; R.cellPar = p.cellPar; R.volume = Math.abs(dot(M[0], cross(M[1], M[2])));
    R.center = sc(add(add(M[0], M[1]), M[2]), 0.5);
    R.atoms = S.atoms.map(function (a) { return { el: a.el, pos: a.pos, block: a.block, name: NAMES[a.el] || a.el, metal: isMetal(a.el) }; });
    R.bonds = S.bonds.map(function (b) { return { a: b.a, b: b.b, vec: b.vec, cross: b.cross, inter: b.interblock }; });
    R.blocks = S.blocks.map(function (b) { return { type: b.type, atoms: b.atoms, centroid: b.centroid, comp: b.composition }; });
    R.nMetalBlocks = S.n_metal_blocks; R.nLinkerBlocks = S.n_linker_blocks; R.formula = S.formula;
    R.counts = {}; R.atoms.forEach(function (a) { R.counts[a.el] = (R.counts[a.el] || 0) + 1; });
    R.degree = new Array(n).fill(0);
    R.bonds.forEach(function (b) { R.degree[b.a]++; R.degree[b.b]++; });
    R.spaceGroup = shape ? shape.sg && shape.sg.plain : '';
    R.lattice = shape ? 'cubic' : general.lattice; R.listedAtoms = (text.match(/^\s*[A-Z][a-z]?\d*\w*\s+[A-Z][a-z]?\s+-?\d/mg) || []).length;
    R.cifLines = cifAtomLines(text, p);

    // ---- focus metal (the most connected metal near the middle) and one whole linker it holds
    var best = -1, bestScore = -1e9;
    R.atoms.forEach(function (a, i) {
      if (!a.metal) return;
      var s = R.degree[i] * 10 - len(sub(a.pos, R.center)) * 0.05;
      if (s > bestScore) { bestScore = s; best = i; }
    });
    R.focus = best;
    var nb = [];
    R.bonds.forEach(function (b) {
      if (b.a === best) nb.push({ j: b.b, pos: add(R.atoms[best].pos, b.vec), d: len(b.vec) });
      else if (b.b === best) nb.push({ j: b.a, pos: sub(R.atoms[best].pos, b.vec), d: len(b.vec) });
    });
    R.neighbours = nb;
    // the first coordination shell: the non-metal neighbours within 0.5 A of the nearest one (this leaves out
    // the next metal of a paddle-wheel, and second-shell atoms such as a carboxylate C that the bond finder joins)
    var nm = nb.filter(function (x) { return !isMetal(R.atoms[x.j].el); }), dmin = Math.min.apply(null, nm.map(function (x) { return x.d; }));
    var shell = nm.filter(function (x) { return x.d <= dmin + 0.5; });
    R.shell = { n: shell.length, dmin: dmin, dmax: Math.max.apply(null, shell.map(function (x) { return x.d; })),
                el: shell.map(function (x) { return R.atoms[x.j].el; }).filter(function (e, i, A) { return A.indexOf(e) === i; }) };
    R.linker = unwrapLinker(R);

    // ---- face families, normals in the frame of the atoms
    // every family carries its planes as unit normals in the frame of the atoms, whatever the lattice
    var Rc = recip(shape && shape.C && shape.C.Ac ? shape.C.Ac : M);
    function cart(h) { return unit(add(add(sc(Rc[0], h[0]), sc(Rc[1], h[1])), sc(Rc[2], h[2]))); }
    var fams = shape ? shape.families.map(function (F) { return { label: F.label, hkl: F.hkl, d: F.dEff, hkls: F.members, present: F.present !== false }; })
                     : general.families.map(function (F) { return { label: F.label, hkl: F.key, d: F.dEff, hkls: F.members.map(function (m) { return m.hkl; }), present: true }; });
    R.families = fams.slice(0, 6).map(function (F) {
      var normals = F.hkls.map(cart);
      return { label: F.label, base: baseLabel(F.label), hkl: F.hkl, d: F.d, normal: cart(F.hkl), normals: normals,
               raw: { label: F.label, members: normals }, present: F.present };
    });
    R.bfdhShape = shape ? shape.shape : general.habit;

    // ---- the cut along the widest-spaced family, at its cheapest position; caps on the broken bonds
    R.cut = cutSlab(R, R.families[0]);
    // ---- the estimate used when no computed energies exist: broken bonds per nm^2, per family
    R.estimate = {};
    R.families.forEach(function (F) { R.estimate[F.label] = crossingsPerArea(R, F).perNm2; });
    return R;
  }

  function isMetal(el) { return MD.METALS.has ? MD.METALS.has(el) : MD.METALS.indexOf(el) >= 0; }

  function cifAtomLines(text, p) {
    // the atom lines of the file, each with the cell atom it places (the first atom at that position)
    var lines = text.split(/\r?\n/), out = [];
    lines.forEach(function (l) {
      var t = l.trim().split(/\s+/);
      if (t.length < 4) return;
      var nums = t.map(function (x) { return parseFloat(String(x).replace(/\(.*\)/, '')); });
      var k = -1;
      for (var i = 0; i + 2 < t.length; i++) if (isFinite(nums[i]) && isFinite(nums[i + 1]) && isFinite(nums[i + 2]) && /^-?\d*\.\d+/.test(t[i])) { k = i; break; }
      if (k < 1 || !/^[A-Z][a-z]?/.test(t[0])) return;
      out.push({ text: l.replace(/\s+$/, ''), f: [nums[k], nums[k + 1], nums[k + 2]] });
    });
    out.forEach(function (o) {
      var best = -1, bd = 1e9;
      p.atoms.forEach(function (a, i) {
        var d = [a.fx - o.f[0], a.fy - o.f[1], a.fz - o.f[2]].map(function (x) { return x - Math.round(x); });
        var dd = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
        if (dd < bd) { bd = dd; best = i; }
      });
      o.atom = bd < 1e-4 ? best : -1;
    });
    return out;
  }

  function unwrapLinker(R) {
    // the focus metal's own building block (one metal atom, a paddlewheel, a Zr6 cluster...) unwrapped around
    // it, then one linker bonded to that block, unwrapped next to it, and the other metals that linker holds,
    // so the close-up shows one linker gripping two metal hubs
    var adj = {};
    R.bonds.forEach(function (b) {
      (adj[b.a] = adj[b.a] || []).push({ j: b.b, v: b.vec, inter: b.inter });
      (adj[b.b] = adj[b.b] || []).push({ j: b.a, v: sc(b.vec, -1), inter: b.inter });
    });
    function unwrap(start, startPos, blk) {
      var pos = {}, q = [start]; pos[start] = startPos;
      while (q.length) {
        var i = q.shift();
        (adj[i] || []).forEach(function (e) { if (R.atoms[e.j].block === blk && !pos[e.j]) { pos[e.j] = add(pos[i], e.v); q.push(e.j); } });
      }
      return pos;
    }
    var f = R.focus, nodeBlk = R.atoms[f].block, node = unwrap(f, R.atoms[f].pos, nodeBlk);
    var link = null;
    Object.keys(node).some(function (k) {
      return (adj[k] || []).some(function (e) {
        if (!e.inter || R.blocks[R.atoms[e.j].block].type === 'metal') return false;
        link = { from: +k, j: e.j, pos: add(node[k], e.v) }; return true;
      });
    });
    var out = { node: Object.keys(node).map(function (k) { return { j: +k, pos: node[k] }; }), atoms: [], node2: [] };
    if (!link) return out;
    var blk = R.atoms[link.j].block, pos = unwrap(link.j, link.pos, blk);
    out.block = blk; out.bondFrom = link.from; out.bondTo = link.j;
    out.atoms = Object.keys(pos).map(function (k) { return { j: +k, pos: pos[k] }; });
    // the second hub: the metal block at the linker's other end (it may be another copy of the same block,
    // so it is told apart by position, not by atom number)
    var second = null;
    Object.keys(pos).some(function (k) {
      return (adj[k] || []).some(function (e) {
        if (!e.inter || R.blocks[R.atoms[e.j].block].type !== 'metal') return false;
        var p2 = add(pos[k], e.v);
        if (node[e.j] && len(sub(node[e.j], p2)) < 0.5) return false;
        second = { j: e.j, pos: p2, from: +k }; return true;
      });
    });
    if (second) {
      var n2 = unwrap(second.j, second.pos, R.atoms[second.j].block);
      out.node2 = Object.keys(n2).map(function (k) { return { j: +k, pos: n2[k] }; });
      out.bond2 = [second.from, second.j];
    } else out.node2 = [];
    return out;
  }

  // the metal-linker bonds a plane of family F crosses, per cell, at the cheapest position of the plane.
  // A bond crosses when the two building blocks it joins lie on opposite sides of the plane (blocks are
  // never split, as in the pipeline). Positions are scanned over one layer spacing.
  function crossingsPerArea(R, F) {
    var nrm = F.normal, d = F.d, blocks = R.blocks;
    var bs = R.bonds.filter(function (b) { return b.inter; }).map(function (b) {
      var A = R.atoms[b.a], B = R.atoms[b.b];
      var ca = blocks[A.block].centroid, cb = blocks[B.block].centroid;
      // the block of b.b as seen from b.a across the bond: shift its centroid by the same lattice translation
      var shift = sub(add(A.pos, b.vec), B.pos);
      var sa = dot(ca, nrm), sb = dot(add(cb, shift), nrm);
      return [Math.min(sa, sb), Math.max(sa, sb)];
    });
    var best = { n: 1e9, s: 0 }, N = 96;
    for (var k = 0; k < N; k++) {
      var s = d * k / N, c = 0;
      bs.forEach(function (iv) {      // planes at s + m d, any integer m
        var lo = iv[0], hi = iv[1];
        var m0 = Math.ceil((lo - s) / d - 1e-9), m1 = Math.floor((hi - s) / d + 1e-9);
        if (hi - lo > 1e-6) c += Math.max(0, m1 - m0 + 1) - (Math.abs((lo - s) / d - Math.round((lo - s) / d)) < 1e-9 ? 1 : 0);
      });
      if (c < best.n - 1e-9) best = { n: c, s: s };
    }
    // c counts crossings per cell for the planes spaced d apart through the cell; area per plane per cell = V / d
    var perA2 = best.n * d / R.volume;
    return { perCell: best.n, offset: best.s, perA2: perA2, perNm2: perA2 * 100 };
  }

  function cutSlab(R, F) {
    var nrm = F.normal, d = F.d, M = R.cell;
    var cr = crossingsPerArea(R, F);
    var T = 2 * d;                                     // two layers, as in the pipeline's slabs (ZIF-8: 23.85 A)
    // the 3x3x3 block of cells around the middle cell, by building block
    var copies = [];
    for (var i = -1; i <= 1; i++) for (var j = -1; j <= 1; j++) for (var k = -1; k <= 1; k++)
      copies.push(add(add(sc(M[0], i), sc(M[1], j)), sc(M[2], k)));
    var c0 = dot(R.center, nrm);
    // put the slab's lower face on the cheapest plane position closest below the centre minus half the thickness
    var s0 = cr.offset + d * Math.round((c0 - T / 2 - cr.offset) / d);
    var keepBlock = function (cen) { var s = dot(cen, nrm); return s >= s0 && s < s0 + T; };
    var kept = {};                                      // key copy*nBlocks+block -> true
    copies.forEach(function (t, ci) {
      R.blocks.forEach(function (b, bi) { if (keepBlock(add(b.centroid, t))) kept[ci * R.blocks.length + bi] = true; });
    });
    // broken bonds inside the 3x3x3 window: a kept block bonded to a removed block across a face (not a side)
    var broken = [], copyIndex = {};
    copies.forEach(function (t, ci) { copyIndex[t.map(function (x) { return x.toFixed(3); }).join(',')] = ci; });
    copies.forEach(function (t, ci) {
      R.bonds.forEach(function (b) {
        if (!b.inter) return;
        var A = R.atoms[b.a], B = R.atoms[b.b];
        var pa = add(A.pos, t), pb = add(pa, b.vec);
        var tb = sub(pb, B.pos);                       // the lattice translation of b's copy
        var cj = copyIndex[tb.map(function (x) { return x.toFixed(3); }).join(',')];
        var ka = kept[ci * R.blocks.length + A.block];
        var kb = cj === undefined ? keepBlock(add(R.blocks[B.block].centroid, tb)) : kept[cj * R.blocks.length + B.block];
        if (ka === kb) return;
        var inA = ka ? { atom: b.a, pos: pa, other: pb, metal: A.metal } : { atom: b.b, pos: pb, other: pa, metal: B.metal };
        broken.push({ keep: inA, copy: ka ? ci : cj, bond: b });
      });
    });
    // caps (mofwulff.heal): metal side +OH (O at 2.0 A along the broken bond, its H 0.97 A further); donor side +H at 0.98 A
    var caps = [];
    broken.forEach(function (x) {
      var u = unit(sub(x.keep.other, x.keep.pos));
      if (x.keep.metal) {
        var O = add(x.keep.pos, sc(u, 2.0));
        caps.push({ el: 'O', pos: O, on: x.keep.atom, role: 'OH on the metal' });
        caps.push({ el: 'H', pos: add(O, sc(u, 0.97)), on: x.keep.atom, role: 'H of the OH' });
      } else {
        caps.push({ el: 'H', pos: add(x.keep.pos, sc(u, 0.98)), on: x.keep.atom, role: 'H on the linker' });
      }
    });
    var nMetalSide = broken.filter(function (x) { return x.keep.metal; }).length;
    return { family: F.label, normal: nrm, d: d, thickness: T, s0: s0, copies: copies, kept: kept, broken: broken, caps: caps,
             perCellCrossings: cr.perCell, perArea: cr.perA2, balanced: nMetalSide * 2 === broken.length };
  }

  /* ------------------------------------------------------------------ the Wulff shape */
  // energies: { label -> gamma }. Families without an energy are left out. Returns the faces (CIFSHAPE.build),
  // the families used and each family's share of the surface.
  function wulff(R, energies, opts) {
    var fams = [], rates = {};
    if (opts && opts.cubic) {
      // computed energies of a cubic preset: each family is every signed permutation of its hkl (the + and -
      // halves of a non-centrosymmetric family get the one computed energy, as in the pipeline)
      Object.keys(energies).forEach(function (lab) {
        var h = (lab.match(/-?\d/g) || []).map(Number); if (h.length !== 3 || !(energies[lab] > 0)) return;
        fams.push({ label: lab, members: cubicMembers(h) }); rates[lab] = energies[lab];
      });
    } else {
      R.families.forEach(function (F) {
        var g = energies[F.label]; if (g == null || !(g > 0)) return;
        fams.push(F.raw); rates[F.raw.label] = g;
      });
    }
    if (fams.length < 1) return null;
    var S = CS.build(fams, rates, {});
    if (!S.bounded) return { bounded: false, fams: fams.map(function (f) { return f.label; }) };
    var tot = 0, share = {};
    S.faces.forEach(function (f) { tot += f.area; });
    S.faces.forEach(function (f) { share[f.tag] = (share[f.tag] || 0) + f.area / tot; });
    return { bounded: true, faces: S.faces, share: share, rates: rates, name: S.name || '' };
  }

  function cubicMembers(h) {
    var perms = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]], seen = {}, out = [];
    perms.forEach(function (p) {
      for (var s = 0; s < 8; s++) {
        var v = [h[p[0]] * (s & 1 ? -1 : 1), h[p[1]] * (s & 2 ? -1 : 1), h[p[2]] * (s & 4 ? -1 : 1)];
        var k = v.join(','); if (!seen[k]) { seen[k] = 1; out.push(v); }
      }
    });
    return out;
  }

  var API = { run: run, wulff: wulff, crossingsPerArea: crossingsPerArea, NAMES: NAMES, MAX_CELL_ATOMS: MAX_CELL_ATOMS,
              la: { sub: sub, add: add, sc: sc, dot: dot, cross: cross, len: len, unit: unit } };
  root.C3D = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
