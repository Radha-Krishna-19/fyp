"""s2b_slab_heal.py: part of the pipeline walkthrough for website/pipeline_code.html. Run from this folder."""
import sys, json, pickle, numpy as np
from paths import OUT, ZIF8_CIF, OTHER_CIFS
import mofwulff as mw
info = pickle.load(open(str(OUT / "info.pkl"), "rb"))["info"]; conv, prim = info["conv"], info["prim"]
out = json.load(open(str(OUT / "d_faces.json")))
sls = mw.block_slabs(conv, prim, (1, 1, 0))
best = None
for t, sl in enumerate(sls):
    miss, tot = mw.broken_bonds(sl)
    hs, nw, status = mw.heal(sl, miss)
    print(t, tot, nw, status, None if hs is None else len(hs))
    if hs is not None and nw == 4 and best is None: best = (t, sl, miss, tot, hs, nw)
t, sl, miss, tot, hs, nw = best
st = sl["slab"]
broken = [i for i, m in enumerate(miss) if sum(m.values())]
out["slab"] = dict(termination=t, n_atoms=len(st), area=sl["area_A2"], thickness=sl["thickness_A"], n_water=nw, broken_tot=tot,
                   lattice=st.lattice.matrix.tolist(), sym=[x.symbol for x in st.species], cart=np.round(st.cart_coords, 3).tolist(),
                   broken_atoms=broken,
                   healed_sym=[x.symbol for x in hs.species], healed_cart=np.round(hs.cart_coords, 3).tolist())
print("chosen", t, len(st), len(hs), broken[:10])
json.dump(out, open(str(OUT / "d_faces.json"), "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))
pickle.dump(dict(slab=st, healed=hs), open(str(OUT / "slab.pkl"), "wb"))
out2 = mw.cp2k_input(hs, "ZIF8_110_slab", slab=True)
open(str(OUT / "cp2k_slab.inp"), "w").write(out2 if isinstance(out2, str) else str(out2)); print(str(out2)[:1500])
