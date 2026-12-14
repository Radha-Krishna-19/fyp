"""
zif8_pieces.py - cut small, chemically sensible pieces out of the ZIF-8 crystal for DFT.

Purpose
-------
DFT on the whole ZIF-8 crystal or a surface slab (hundreds of atoms, periodic) needs a
computing cluster. The team's plan is to run DFT only on small pieces cut from the crystal
and use them to check the CHGNet / MACE energies. This file builds those pieces by a fixed
rule, so the same code picks the same piece every time and nothing is chosen by hand.

The rule
--------
1. Read the ZIF-8 crystal (code/morphology/steps1_8_check/input_cifs/ZIF-8.cif, the same
   file the morphology pipeline uses).
2. Find bonds from covalent radii (ASE natural_cutoffs x 1.1). In ZIF-8 every Zn is bonded
   to 4 N atoms, each from one 2-methylimidazolate linker (C4H5N2, 11 atoms).
3. Shell 1 piece: one Zn and its 4 whole linkers. Each linker's other N, which in the crystal
   is bonded to the next Zn, is capped with an H atom placed 1.01 A along the old N-Zn bond.
   Capping with H is the usual way to close a cut-out piece. Result: Zn(HmIm)4, charge +2.
4. Shell 2 piece: shell 1 plus the 4 neighbouring Zn and their other 3 linkers each (capped).
   This is a bigger piece, used to see how the DFT time grows with size.
5. Whole linkers are never split: a half-ring is not a real molecule.

Charges: Zn is +2. A linker bridging two Zn inside the piece is imidazolate (-1). A capped
linker carries the extra H, so it is neutral 2-methylimidazole (HmIm). All pieces are closed
shell (Zn2+ is d10), so spin = 0.
"""
import collections
import numpy as np
from ase import Atoms
from ase.io import read
from ase.neighborlist import natural_cutoffs, NeighborList
from scipy.sparse.csgraph import connected_components

N_H_BOND = 1.01  # Angstrom, length of the capping N-H bond


def load_crystal(cif_path):
    """Read the crystal and build its bond list (with periodic image offsets)."""
    crystal = read(cif_path)
    nl = NeighborList(natural_cutoffs(crystal, mult=1.1), self_interaction=False,
                      bothways=True, skin=0.0)
    nl.update(crystal)
    return crystal, nl


def linker_labels(crystal, nl):
    """Label every non-Zn atom with the linker it belongs to (Zn-N bonds removed)."""
    m = nl.get_connectivity_matrix(sparse=True).tolil()
    zn = [i for i, s in enumerate(crystal.get_chemical_symbols()) if s == 'Zn']
    for i in zn:
        for j in list(m.rows[i]):
            m[i, j] = 0
            m[j, i] = 0
    _, labels = connected_components(m.tocsr(), directed=False)
    return zn, labels


def _pos(crystal, i, image):
    """Cartesian position of atom i in periodic image `image` (3 integers)."""
    return crystal.positions[i] + np.asarray(image) @ crystal.cell


def _whole_linker(crystal, nl, labels, start, image):
    """Collect one linker as {atom index: image}, walking bonds so it stays in one piece."""
    lab = labels[start]
    found = {start: tuple(image)}
    todo = [start]
    while todo:
        i = todo.pop()
        for j, off in zip(*nl.get_neighbors(i)):
            if crystal[j].symbol == 'Zn' or labels[j] != lab or j in found:
                continue
            found[j] = tuple(np.asarray(found[i]) + off)
            todo.append(j)
    return found


def build_piece(crystal, nl, labels, centre_zn, shells=1, uncapped=0):
    """
    Build a capped piece around `centre_zn`.
    shells=1: the Zn and its 4 linkers. shells=2: also the 4 next Zn and their linkers.
    uncapped: how many of the outer linkers to leave without their capping H, as imidazolate (-1). With
    shells=1 and uncapped=2 the piece Zn(mIm)2(HmIm)2 is neutral, which is needed to compare with models such
    as CHGNet and MACE that cannot be told a total charge.
    Returns (ase.Atoms, charge, description).
    """
    zns = {(centre_zn, (0, 0, 0))}   # Zn atoms inside the piece, with their image
    linkers = {}                      # (linker label, image of its first atom) -> atoms
    frontier = [(centre_zn, (0, 0, 0))]
    for shell in range(shells):
        new_zn = []
        for z, zimg in frontier:
            for n, off in zip(*nl.get_neighbors(z)):
                if crystal[n].symbol != 'N':
                    continue
                nimg = tuple(np.asarray(zimg) + off)
                atoms = _whole_linker(crystal, nl, labels, n, nimg)
                key = (labels[n], tuple(sorted((i, im) for i, im in atoms.items()))[0])
                if key in linkers:
                    continue
                linkers[key] = atoms
                if shell < shells - 1:
                    # the other N of this linker leads to the next Zn
                    for i, im in atoms.items():
                        if crystal[i].symbol != 'N':
                            continue
                        for z2, off2 in zip(*nl.get_neighbors(i)):
                            if crystal[z2].symbol == 'Zn':
                                zi = (z2, tuple(np.asarray(im) + off2))
                                if zi not in zns:
                                    zns.add(zi)
                                    new_zn.append(zi)
        frontier = new_zn

    zn_pos = [_pos(crystal, z, im) for z, im in zns]
    symbols, positions = [], []
    for z, im in zns:
        symbols.append('Zn')
        positions.append(_pos(crystal, z, im))
    n_caps = 0
    n_bridging = 0
    left_open = 0
    for atoms in linkers.values():
        caps_here = 0
        skip_caps = left_open < uncapped and any(
            crystal[z].symbol == 'Zn' and not any(np.linalg.norm(_pos(crystal, z, np.asarray(im) + off) - q) < 1e-3 for q in zn_pos)
            for i, im in atoms.items() if crystal[i].symbol == 'N' for z, off in zip(*nl.get_neighbors(i)))
        if skip_caps:
            left_open += 1
        for i, im in atoms.items():
            symbols.append(crystal[i].symbol)
            p = _pos(crystal, i, im)
            positions.append(p)
            if crystal[i].symbol != 'N':
                continue
            # every Zn this N is bonded to in the crystal: inside the piece -> keep the
            # bond; outside -> put a capping H where that bond pointed
            for z, off in zip(*nl.get_neighbors(i)):
                if crystal[z].symbol != 'Zn':
                    continue
                zp = _pos(crystal, z, np.asarray(im) + off)
                if not any(np.linalg.norm(zp - q) < 1e-3 for q in zn_pos):
                    if skip_caps:
                        continue
                    symbols.append('H')
                    positions.append(p + N_H_BOND * (zp - p) / np.linalg.norm(zp - p))
                    caps_here += 1
        n_caps += caps_here
        if caps_here == 0 and not skip_caps:
            n_bridging += 1
    # charge: Zn2+ each; a bridging or uncapped linker is imidazolate (-1); a capped linker is neutral
    charge = 2 * len(zns) - n_bridging - left_open
    piece = Atoms(symbols, positions)
    piece.center()
    desc = (f'{len(zns)} Zn, {len(linkers)} linkers ({n_bridging} bridging, {left_open} left as imidazolate, '
            f'{len(linkers) - n_bridging - left_open} capped with H), {len(piece)} atoms, charge {charge:+d}')
    return piece, charge, desc


def remove_one_linker(piece, centre_index=0, capped=False):
    """
    Shell 1 piece Zn(HmIm)4 -> Zn(HmIm)3 + HmIm: take away the linker nearest to atom 0
    (the centre Zn) by bonds. Returns (complex_without_linker, free_linker).
    Used to get the Zn-linker dissociation energy:
      E_bond = E[Zn(HmIm)3] + E[HmIm] - E[Zn(HmIm)4]
    """
    nl = NeighborList(natural_cutoffs(piece, mult=1.1), self_interaction=False,
                      bothways=True, skin=0.0)
    nl.update(piece)
    m = nl.get_connectivity_matrix(sparse=True).tolil()
    for j in list(m.rows[centre_index]):
        m[centre_index, j] = 0
        m[j, centre_index] = 0
    _, lab = connected_components(m.tocsr(), directed=False)
    others = [j for j in range(len(piece)) if j != centre_index]
    if capped:   # take a neutral 2-methylimidazole (12 atoms), so both parts stay neutral
        sizes = collections.Counter(lab[j] for j in others)
        first_linker = next(lab[j] for j in others if sizes[lab[j]] == 12)
    else:
        first_linker = lab[others[0]]
    keep = [j for j in range(len(piece)) if lab[j] != first_linker]
    take = [j for j in range(len(piece)) if lab[j] == first_linker]
    return piece[keep], piece[take]


if __name__ == '__main__':
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cif = os.path.join(here, '..', 'morphology', 'steps1_8_check', 'input_cifs', 'ZIF-8.cif')
    crystal, nl = load_crystal(cif)
    zn, labels = linker_labels(crystal, nl)
    for shells in (1, 2):
        piece, charge, desc = build_piece(crystal, nl, labels, zn[0], shells)
        print(f'shell {shells}: {desc}, formula {piece.get_chemical_formula()}')
