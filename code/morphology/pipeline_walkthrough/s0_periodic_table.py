"""s0_periodic_table.py: show, on ZIF-8's own CIF, exactly where each program looks up the periodic table
and how the electron count N comes out of it. Every step prints the library's source line it relies on."""
import gzip, inspect, json, linecache, sys, io, warnings
warnings.filterwarnings("ignore")
from collections import Counter
from pathlib import Path
import pymatgen.core.periodic_table as pt
from pymatgen.core import Element, Structure
from pyscf import gto
from pyscf.data import elements as pe
import pyscf.gto.mole as mole
import chgnet.graph.converter as conv
import chgnet.model.model as cmodel
from paths import ZIF8_CIF

def show(mod, lineno, n=1):
    for k in range(n):
        print(f"      {Path(mod.__file__).name}:{lineno + k}:  {linecache.getline(mod.__file__, lineno + k).rstrip()}")

def find(mod, text):
    for i, l in enumerate(Path(mod.__file__).read_text().splitlines(), 1):
        if text in l: return i

_buf = io.StringIO(); _out = sys.stdout
class _Tee:
    def write(self, t): _out.write(t); _buf.write(t)
    def flush(self): _out.flush()
sys.stdout = _Tee()

print("STEP 1  The CIF names each atom by its element symbol")
lines = ZIF8_CIF.read_text().splitlines()
k = next(i for i, l in enumerate(lines) if l.strip().startswith("_atom_site_fract_z"))
rows = [l for l in lines[k + 1:] if l.strip() and not l.strip().startswith(("_", "loop_"))][:4]
for r in rows: print("      " + r)

print("\nSTEP 2  pymatgen opens its periodic table file and reads the element")
show(pt, find(pt, "periodic_table.json.gz"))
table = json.load(gzip.open(Path(pt.__file__).parent / "periodic_table.json.gz"))
for el in ["Zn", "N", "C", "H"]:
    e = table[el]
    print(f"      {el}: Atomic no = {e['Atomic no']}, Atomic mass = {e['Atomic mass']}, Electronic structure = {e['Electronic structure']}")
print(f"      Element('Zn').Z = {Element('Zn').Z}   (the property is defined at periodic_table.py:{find(pt, 'def Z(self)')})")

print("\nSTEP 3  Count atoms in the cell, add up Z: the number of electrons")
s = Structure.from_file(str(ZIF8_CIF))
cnt = Counter(x.symbol for x in s.species)
N = 0
for el, n in sorted(cnt.items(), key=lambda x: -Element(x[0]).Z):
    print(f"      {el}: {n:3d} atoms x Z = {Element(el).Z:2d}  ->  {n * Element(el).Z:4d} electrons"); N += n * Element(el).Z
print(f"      N = {N} electrons in one ZIF-8 unit cell ({len(s)} atoms)")

print("\nSTEP 4  PySCF (a DFT program) has its own periodic table and computes N the same way")
show(pe, find(pe, "ELEMENTS = ["), 1)
show(pe, find(pe, "NUC = {x: i for i,x in enumerate(ELEMENTS)}"))
print(f"      pyscf NUC['Zn'] = {pe.NUC['Zn']}, NUC['N'] = {pe.NUC['N']}, NUC['C'] = {pe.NUC['C']}, NUC['H'] = {pe.NUC['H']}")
t = find(mole, "def tot_electrons")
show(mole, t, 1); show(mole, find(mole, "nelectron = mol.atom_charges().sum()"))
m = gto.M(atom="N 0 0 0; N 0 0 1.1", basis="sto-3g")
print(f"      example: N2 molecule -> mol.nelectron = {m.nelectron} (7 + 7)")

print("\nSTEP 5  CHGNet takes Z from the same pymatgen table, and uses it only as a row number")
show(conv, find(conv, "[site.specie.Z for site in structure]") - 1, 2)
show(cmodel, find(cmodel, "g.atomic_numbers - 1") - 1, 2)
print("      It never adds up electrons: Z selects one row of a learned 94 x 64 table.")

print("\nSTEP 6  CP2K (DFT for the full slab) reads the element and picks a pseudopotential")
print("      In our CP2K input:  &KIND Zn / POTENTIAL GTH-PBE  ->  file GTH_POTENTIALS, entry 'Zn GTH-PBE-q12'")
print("      q12 means 12 valence electrons for Zn (q4 for C, q5 for N, q1 for H), so the cell has")
v = {"Zn": 12, "N": 5, "C": 4, "H": 1}
print("      " + " + ".join(f"{cnt[e]}x{v[e]}" for e in ["Zn", "N", "C", "H"]) + f" = {sum(cnt[e] * v[e] for e in v)} valence electrons")

sys.stdout = _out
from paths import OUT
(OUT / "s0_output.txt").write_text(_buf.getvalue())
