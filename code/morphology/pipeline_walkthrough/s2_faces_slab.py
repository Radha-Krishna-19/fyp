"""s2_faces_slab.py: part of the pipeline walkthrough for website/pipeline_code.html. Run from this folder.
Face families of ZIF-8 (|h|,|k|,|l| <= 1), their spacing d, the systematic-absence order n and d_eff = d/n."""
import json, pickle
from paths import OUT
import mofwulff as mw
info = pickle.load(open(OUT / "info.pkl", "rb"))["info"]
fams = mw.face_families(info["conv"], info["rotations"], max_index=1, n_keep=6, ops=info["ops"])
rows = [dict(rep=list(map(int, f["rep"])), name=f["name"], d_hkl=float(f["d_hkl"]), order=int(f["order"]), d_eff=float(f["d_eff"]),
             n=len(f["members"]), members=[list(map(int, m)) for m in f["members"]]) for f in fams]
print([(r["name"], round(r["d_hkl"], 3), r["order"], round(r["d_eff"], 3)) for r in rows])
json.dump(dict(families=rows), open(OUT / "d_faces.json", "w"))
