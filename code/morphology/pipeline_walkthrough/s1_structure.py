"""s1_structure.py: part of the pipeline walkthrough for website/pipeline_code.html. Run from this folder."""
import sys, json, re, numpy as np
from paths import OUT, ZIF8_CIF, OTHER_CIFS
import mofwulff as mw
from pymatgen.core import Element
from collections import Counter
CIF = str(ZIF8_CIF)
out = {}
raw = open(CIF).read()
out["cif_text"] = raw
info = mw.standardize(CIF)
s, conv, prim = info["structure"], info["conv"], info["prim"]
print("SG", info["space_group"], info["crystal_system"], "conv", len(conv), "prim", len(prim), info["notes"][:3])
L = conv.lattice
out["lattice"] = dict(abc=L.abc, angles=L.angles, matrix=L.matrix.tolist(), volume=L.volume)
out["space_group"], out["crystal_system"] = info["space_group"], info["crystal_system"]
# atoms
sym = [sp.symbol for sp in conv.species]
out["atoms"] = dict(sym=sym, frac=np.round(conv.frac_coords, 5).tolist(), cart=np.round(conv.cart_coords, 4).tolist())
cnt = Counter(sym); table = []
VAL = {"Zn": 12, "C": 4, "N": 5, "H": 1, "O": 6}          # GTH pseudopotential valence (CP2K q-number)
for el, n in sorted(cnt.items(), key=lambda x: -Element(x[0]).Z):
    E = Element(el)
    table.append(dict(el=el, n=n, Z=E.Z, mass=float(E.atomic_mass), e_all=E.Z * n, val=VAL[el], e_val=VAL[el] * n,
                      config=E.full_electronic_structure.__repr__()[:0] or " ".join(f"{a}{b}{c}" for a, b, c in E.full_electronic_structure)))
out["element_table"] = table
print(table)
# bonds (all pairs within OUT_REACH, classified by our rules, minimum image)
lig = mw.ligand_donors(conv)
bonds = []
for i, nbs in enumerate(conv.get_all_neighbors(mw.OUT_REACH)):
    for nb in nbs:
        j = nb.index
        if j <= i: continue
        k = mw.bond_kind(sym[i], sym[j], nb.nn_distance, i in lig, j in lig)
        if k: bonds.append([i, j, round(float(nb.nn_distance), 3), k, [int(x) for x in np.round(nb.image)]])
out["bonds"] = bonds
print("bonds", len(bonds), Counter(b[3] for b in bonds))
# example distance calc: first Zn-N bond, raw vs minimum image
b0 = next(b for b in bonds if b[3] not in ("organic",) and "Zn" in (sym[b[0]], sym[b[1]]))
out["example_bond"] = b0
blocks, _ = mw.building_blocks(conv)
out["blocks"] = [dict(kind=b["kind"], formula=b["formula"], atoms=[int(x) for x in b.get("atoms", b.get("idx", []))]) for b in blocks]
print("blocks", Counter((b["kind"], b["formula"]) for b in blocks), list(blocks[0].keys()))
json.dump(out, open(str(OUT / "d_structure.json"), "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))
import pickle; pickle.dump(dict(info=info), open(str(OUT / "info.pkl"), "wb"))
