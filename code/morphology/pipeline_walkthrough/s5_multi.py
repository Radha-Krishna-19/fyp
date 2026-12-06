"""s5_multi.py: part of the pipeline walkthrough for website/pipeline_code.html. Run from this folder."""
import sys, json, time, numpy as np, warnings
warnings.filterwarnings("ignore")
from paths import OUT, ZIF8_CIF, OTHER_CIFS
import mofwulff as mw
from pymatgen.core import Element
from collections import Counter
from chgnet.model import CHGNet, StructOptimizer
m = CHGNet.load(); opt = StructOptimizer(model=m, optimizer_class="FIRE")
VAL = {"Zn": 12, "Cu": 11, "Zr": 12, "C": 4, "N": 5, "H": 1, "O": 6}
out = {}
for name, cif in [("MOF-5", "MOF5.cif"), ("HKUST-1", "HKUST-1.cif"), ("UiO-66", "UiO-66.cif")]:
    info = mw.standardize(str(OTHER_CIFS / cif)); s = info["conv"]
    sym = [x.symbol for x in s.species]; cnt = Counter(sym)
    table = [dict(el=el, n=n, Z=Element(el).Z, e_all=Element(el).Z * n, val=VAL[el], e_val=VAL[el] * n,
                  config=" ".join(f"{a}{b}{c}" for a, b, c in Element(el).full_electronic_structure)) for el, n in sorted(cnt.items(), key=lambda x: -Element(x[0]).Z)]
    lig = mw.ligand_donors(s); bonds = []
    for i, nbs in enumerate(s.get_all_neighbors(mw.OUT_REACH)):
        for nb in nbs:
            j = nb.index
            if j <= i: continue
            k = mw.bond_kind(sym[i], sym[j], nb.nn_distance, i in lig, j in lig)
            if k: bonds.append([i, j, k, int(np.all(np.round(nb.image) == 0))])
    blocks, _ = mw.building_blocks(s)
    fams = mw.face_families(s, info["rotations"], max_index=1, n_keep=6, ops=info["ops"])
    t = time.time(); p = m.predict_structure(s, task="ef")
    r = opt.relax(s, fmax=0.05, steps=300, relax_cell=False, verbose=False); tr = r["trajectory"]
    rec = dict(space_group=info["space_group"], crystal_system=info["crystal_system"], abc=s.lattice.abc, matrix=s.lattice.matrix.tolist(),
               sym=sym, cart=np.round(s.cart_coords, 3).tolist(), element_table=table,
               bonds_in=[[b[0], b[1]] for b in bonds if b[3]], bond_counts=dict(Counter(b[2] for b in bonds)),
               blocks=dict(Counter(f"{b['kind']} {b['formula']}" for b in blocks)),
               block_of=[next((k for k, b in enumerate(blocks) if i in b["atoms"]), -1) for i in range(len(s))], block_kind=[b["kind"] for b in blocks],
               families=[dict(name=f["name"], n=len(f["members"]), d_hkl=float(f["d_hkl"]), order=int(f["order"]), d_eff=float(f["d_eff"])) for f in fams],
               chgnet=dict(e0=float(p["e"]), fmax0=float(np.abs(p["f"]).max()), e_relaxed=float(tr.energies[-1]) / len(s), steps=len(tr.energies), seconds=round(time.time() - t, 1)))
    out[name] = rec
    print(name, info["space_group"], len(s), cnt, rec["bond_counts"], rec["blocks"], [(f["name"], round(f["d_eff"], 2)) for f in rec["families"]], rec["chgnet"])
json.dump(out, open(str(OUT / "d_multi.json"), "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))
