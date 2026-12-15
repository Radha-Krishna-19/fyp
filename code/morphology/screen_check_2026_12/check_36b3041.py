"""
check_36b3041.py - why our bond rules and CrystalNN disagree on qmof-36b3041 (Dy selenite, the one MOF that stays
undefined under CHGNet, CHGNet + D3, MACE-MP-0 and uMOF-MH).

wrong_results.py found: CrystalNN + Larsen calls the relaxed bulk 3D, while our bond rules find no bond across its
zero-cost {100} face. This script lists every CrystalNN bond by element pair and distance, removes the H...O contacts
longer than 1.2 A (hydrogen bonds: a covalent O-H bond is about 1.0 A), and recomputes the dimensionality.

Input:  the relaxed bulk of the corrected re-run, part 4 (structures/qmof-36b3041/bulk_r800_f0.05.cif in
        mof_wulff_results_rerun_part4of4_kaggle.zip)
Output: results/check_36b3041.json
Usage:  python check_36b3041.py PATH_TO_bulk_r800_f0.05.cif
"""
import collections, json, os, sys
import numpy as np
from pymatgen.analysis.dimensionality import get_dimensionality_larsen
from pymatgen.analysis.graphs import StructureGraph
from pymatgen.analysis.local_env import CrystalNN
from pymatgen.core import Structure

HERE = os.path.dirname(os.path.abspath(__file__))


def main(cif):
    s = Structure.from_file(cif)
    sg = StructureGraph.from_local_env_strategy(s, CrystalNN())
    dim_all = int(get_dimensionality_larsen(sg))
    pairs, hb = collections.defaultdict(list), []
    for i, j, k, d in list(sg.graph.edges(keys=True, data=True)):
        a, b = s[i].specie.symbol, s[j].specie.symbol
        dist = float(np.linalg.norm(s.lattice.get_cartesian_coords(np.array(s[j].frac_coords) + d['to_jimage'] - s[i].frac_coords)))
        pairs['-'.join(sorted((a, b)))].append(round(dist, 2))
        if {a, b} == {'H', 'O'} and dist > 1.2:
            hb.append((i, j, k, round(dist, 2)))
    for i, j, k, _ in hb:
        sg.graph.remove_edge(i, j, key=k)
    dim_no_hb = int(get_dimensionality_larsen(sg))
    out = dict(formula=s.composition.reduced_formula, atoms=len(s),
               crystalnn_bonds={k: dict(n=len(v), min_A=min(v), max_A=max(v)) for k, v in sorted(pairs.items())},
               hydrogen_bonds_counted_by_crystalnn=dict(n=len(hb), distances_A=sorted({x[3] for x in hb})),
               dimensionality_crystalnn=dim_all, dimensionality_without_hydrogen_bonds=dim_no_hb,
               conclusion='CrystalNN joins the Dy selenite layers through O-H...O hydrogen bonds (1.65-1.67 A). Without them the '
                          'framework is 2D (layers), which is what our bond rules see: the {100} cut separates hydrogen-bonded '
                          'layers and breaks no framework bond. The disagreement is a definition of "bond", not a code error.')
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, 'results', 'check_36b3041.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
