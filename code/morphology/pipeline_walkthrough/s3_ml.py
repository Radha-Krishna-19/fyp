"""s3_ml.py: part of the pipeline walkthrough for website/pipeline_code.html. Run from this folder."""
import sys, json, pickle, time, numpy as np, torch, warnings
warnings.filterwarnings("ignore")
from paths import OUT, ZIF8_CIF, OTHER_CIFS
from chgnet.model import CHGNet, StructOptimizer
from pymatgen.io.ase import AseAtomsAdaptor
info = pickle.load(open(str(OUT / "info.pkl"), "rb"))["info"]; s = info["conv"]
out = {}
m = CHGNet.load()
out["chgnet_params"] = sum(p.numel() for p in m.parameters())
# graph
g = m.graph_converter(s)
ag, bg = g.atom_graph, g.bond_graph
out["graph"] = dict(atom_cutoff=float(m.graph_converter.atom_graph_cutoff), bond_cutoff=float(m.graph_converter.bond_graph_cutoff),
                    n_atoms=len(s), n_atom_edges=int(ag.shape[0]), n_bond_edges=int(len(g.bond_graph)))
# neighbours of one Zn, one C, one H within 5 A and 3 A (directed edges from atom_graph)
sym = [x.symbol for x in s.species]
nb5 = np.bincount(ag[:, 0].numpy(), minlength=len(s))
per = {}
for el in ["Zn", "N", "C", "H"]:
    idx = [i for i, x in enumerate(sym) if x == el]
    per[el] = float(nb5[idx].mean())
out["graph"]["mean_neighbours_5A"] = per
dists = s.distance_matrix
i0 = sym.index("Zn")
out["graph"]["zn_neighbours"] = sorted([[sym[j], round(float(dists[i0, j]), 3)] for j in range(len(s)) if 0 < dists[i0, j] < 5.0], key=lambda x: x[1])
print(out["graph"])
# element embeddings (what CHGNet knows about an element: a learned vector indexed by Z)
emb = m.atom_embedding.embedding.weight.detach().numpy() if hasattr(m.atom_embedding, "embedding") else None
if emb is None:
    for n_, mod in m.named_modules():
        if isinstance(mod, torch.nn.Embedding): emb = mod.weight.detach().numpy(); print("emb from", n_); break
Zs = {"H": 1, "C": 6, "N": 7, "O": 8, "Zn": 30, "Cu": 29, "Zr": 40, "Mg": 12}
E = {k: emb[z - 1] for k, z in Zs.items()}
out["embedding_dim"] = int(emb.shape[1])
out["embedding_vectors"] = {k: np.round(v, 3).tolist() for k, v in E.items()}
cs = lambda a, b: float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
out["embedding_cos"] = {"labels": list(Zs), "M": [[round(cs(E[a], E[b]), 3) for b in Zs] for a in Zs]}
# prediction
t = time.time()
p = m.predict_structure(s, task="efs", return_site_energies=True)
out["chgnet_bulk"] = dict(e_per_atom=float(p["e"]), site_energy_by_el={el: float(np.mean([p["site_energies"][i] for i in range(len(s)) if sym[i] == el])) for el in ["Zn", "N", "C", "H"]},
                          sum_site=float(np.sum(p["site_energies"])), fmax=float(np.abs(p["f"]).max()), seconds=round(time.time() - t, 2),
                          forces=np.round(p["f"], 4).tolist(), site_energies=np.round(p["site_energies"], 4).tolist())
print({k: v for k, v in out["chgnet_bulk"].items() if k not in ("forces", "site_energies")})
# relaxation trajectory (FIRE, fixed cell, like the pipeline)
opt = StructOptimizer(model=m, optimizer_class="FIRE")
t = time.time()
r = opt.relax(s, fmax=0.05, steps=400, relax_cell=False, verbose=False)
tr = r["trajectory"]
fm = [float(np.abs(f).max()) for f in tr.forces]
out["relax"] = dict(energies=[float(e) / len(s) for e in tr.energies], fmax=fm, steps=len(tr.energies), seconds=round(time.time() - t, 1))
print("relax steps", len(tr.energies), "e/atom", out["relax"]["energies"][0], "->", out["relax"]["energies"][-1], "fmax", fm[0], fm[-1])
# MACE
from mace.calculators import mace_mp
atoms = AseAtomsAdaptor.get_atoms(s)
for name, model in [("MACE-MP-0 medium", "medium")]:
    calc = mace_mp(model=model, default_dtype="float64", device="cpu")
    atoms.calc = calc
    t = time.time(); e = atoms.get_potential_energy(); f = atoms.get_forces()
    out["mace_bulk"] = dict(model=name, e_per_atom=float(e / len(s)), fmax=float(np.abs(f).max()), seconds=round(time.time() - t, 2), forces=np.round(f, 4).tolist())
    mm = calc.models[0]
    out["mace_info"] = dict(r_max=float(mm.r_max), num_interactions=int(mm.num_interactions), correlation=str(getattr(mm.products[0].symmetric_contractions, "correlation", "?")) if hasattr(mm, "products") else "?",
                            params=int(sum(p.numel() for p in mm.parameters())))
    print(out["mace_bulk"]["e_per_atom"], out["mace_info"])
fc, fmace = np.array(out["chgnet_bulk"]["forces"]), np.array(out["mace_bulk"]["forces"])
out["force_corr"] = float(np.corrcoef(fc.ravel(), fmace.ravel())[0, 1])
print("force corr", out["force_corr"])
w = m.composition_model.fc.weight.detach().numpy()[0]     # CHGNet's fixed per-element reference energies (AtomRef)
out["atomref"] = {el: float(w[z - 1]) for el, z in [("H", 1), ("C", 6), ("N", 7), ("O", 8), ("Zn", 30)]}
json.dump(out, open(str(OUT / "d_ml.json"), "w"))
