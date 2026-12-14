"""
compare_bond_energy.py - the first direct test of CHGNet against DFT on a piece of a MOF.

Question: does CHGNet (the model behind every surface energy of the project) price the Zn-linker bond of ZIF-8 the
way DFT does? That bond is the one broken when a ZIF-8 crystal is cut, so it is the bond that sets the surface energy.

The piece (zif8_pieces.py, fixed rule): one Zn of ZIF-8 with its 4 linkers, kept whole. Two linkers are capped with
H (neutral 2-methylimidazole, HmIm) and two are left as imidazolate (mIm-), so the piece Zn(mIm)2(HmIm)2 is
neutral. Neutral matters: CHGNet and MACE cannot be told a total charge, so a charged piece would not be a fair test.

The bond energy, the same way for every method:
    E_bond = E[Zn(mIm)2(HmIm)] + E[HmIm] - E[Zn(mIm)2(HmIm)2]
(one neutral linker taken away; geometries as cut from the crystal, not relaxed; a positive value means the bond
holds).

Methods:
  * DFT, PBE functional, def2-SVP and def2-TZVP basis sets, density fitting (PySCF). PBE is the functional of the
    data CHGNet and MACE-MP-0 were trained on (Materials Project), so this compares like with like; the two basis
    sets show how much the basis-set size moves the number.
  * CHGNet 0.3.0, the version the screen ran with.
  * MACE-MP-0 (medium), the second model of the project.
  Models get each molecule in a 30 A box, so copies do not touch.

Limits, stated: one bond of one MOF; gas-phase pieces; single points; no dispersion in any of the methods (the same
for all, so the comparison is fair).

Usage:  python compare_bond_energy.py [--skip-tzvp]
Writes: results/bond_energy_compare.json
"""
import json, os, sys, time, warnings
warnings.filterwarnings('ignore')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zif8_pieces as Z

HARTREE_EV = 27.211386245988
EV_KJMOL = 96.48533212
CIF = os.path.join(HERE, '..', 'morphology', 'steps1_8_check', 'input_cifs', 'ZIF-8.cif')
OUT = os.path.join(HERE, 'results', 'bond_energy_compare.json')


def pieces():
    crystal, nl = Z.load_crystal(CIF)
    zn, labels = Z.linker_labels(crystal, nl)
    whole, charge, desc = Z.build_piece(crystal, nl, labels, zn[0], shells=1, uncapped=2)
    assert charge == 0, desc
    rest, ligand = Z.remove_one_linker(whole, capped=True)
    return desc, {'Zn(mIm)2(HmIm)2': whole, 'Zn(mIm)2(HmIm)': rest, 'HmIm': ligand}


def dft_energy(atoms, basis):
    from pyscf import gto, dft
    mol = gto.M(atom=[(s, p) for s, p in zip(atoms.get_chemical_symbols(), atoms.positions)],
                basis=basis, charge=0, spin=0, verbose=0)
    mf = dft.RKS(mol, xc='PBE').density_fit()
    mf.grids.level = 3
    mf.conv_tol = 1e-8
    mf.max_cycle = 200
    mf.level_shift = 0.2
    t = time.time()
    e = mf.kernel()
    if not mf.converged:
        mf = mf.newton()
        e = mf.kernel()
    return dict(energy_eV=float(e) * HARTREE_EV, converged=bool(mf.converged), seconds=round(time.time() - t, 1),
                basis_functions=mol.nao)


def model_energy(atoms, calc):
    a = atoms.copy()
    a.set_cell([30, 30, 30])
    a.center()
    a.pbc = True
    a.calc = calc
    return dict(energy_eV=float(a.get_potential_energy()))


def bond(E):
    return (E['Zn(mIm)2(HmIm)']['energy_eV'] + E['HmIm']['energy_eV'] - E['Zn(mIm)2(HmIm)2']['energy_eV'])


def main(skip_tzvp=False):
    desc, P = pieces()
    res = dict(piece=desc, formulas={k: v.get_chemical_formula() for k, v in P.items()}, methods={})
    from chgnet.model import CHGNet
    from chgnet.model.dynamics import CHGNetCalculator
    from mace.calculators import mace_mp
    calcs = {'CHGNet 0.3.0': CHGNetCalculator(model=CHGNet.load(model_name='0.3.0'), use_device='cpu'),
             'MACE-MP-0 medium': mace_mp(model='medium', device='cpu', default_dtype='float64')}
    for name, calc in calcs.items():
        E = {k: model_energy(v, calc) for k, v in P.items()}
        res['methods'][name] = dict(energies=E, bond_eV=round(bond(E), 4), bond_kJ_mol=round(bond(E) * EV_KJMOL, 1))
        print(f'{name:18s} bond {bond(E) * EV_KJMOL:7.1f} kJ/mol', flush=True)
        json.dump(res, open(OUT, 'w'), indent=1)
    for basis in (['def2-svp'] if skip_tzvp else ['def2-svp', 'def2-tzvp']):
        E = {k: dft_energy(v, basis) for k, v in P.items()}
        name = f'DFT PBE/{basis}'
        res['methods'][name] = dict(energies=E, bond_eV=round(bond(E), 4), bond_kJ_mol=round(bond(E) * EV_KJMOL, 1),
                                    all_converged=all(x['converged'] for x in E.values()))
        print(f'{name:18s} bond {bond(E) * EV_KJMOL:7.1f} kJ/mol  ({sum(x["seconds"] for x in E.values()):.0f} s)', flush=True)
        json.dump(res, open(OUT, 'w'), indent=1)


if __name__ == '__main__':
    main('--skip-tzvp' in sys.argv)
