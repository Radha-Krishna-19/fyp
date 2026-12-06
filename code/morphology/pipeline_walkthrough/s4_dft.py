"""s4_dft.py: part of the pipeline walkthrough for website/pipeline_code.html. Run from this folder."""
import sys, json, pickle, time, numpy as np, warnings
warnings.filterwarnings("ignore")
from paths import OUT, ZIF8_CIF, OTHER_CIFS
import dft_atom as D
import mofwulff as mw
from pyscf import gto, dft, lib
out = {"toy": {}}
for el in ["H", "He", "C", "N", "Zn"]:
    t = time.time(); res = D.run(el); dt = time.time() - t
    r, rho = res["r"], res["rho"]
    sel = np.unique(np.geomspace(1, len(r) - 1, 260).astype(int))
    out["toy"][el] = dict(N=res["N"], counted=res["electrons_counted"], E=res["E"], parts=res["parts"], eigen=res["eigen"],
                          history=res["history"], seconds=round(dt, 2),
                          r=np.round(r[sel], 6).tolist(), radial=np.round(4 * np.pi * r[sel]**2 * rho[sel], 6).tolist())
    print(el, res["E"])
# independent check of Zn and He with PySCF (same functional, large uncontracted basis)
chk = {}
for el, spin, basis in [("He", 0, "unc-cc-pv5z"), ("Zn", 0, "unc-def2-qzvp")]:
    mol = gto.M(atom=f"{el} 0 0 0", basis=basis, spin=spin, verbose=0)
    mf = dft.RKS(mol); mf.xc = "slater,vwn5"; mf.conv_tol = 1e-10; e = mf.kernel()
    chk[el] = dict(E=float(e), basis=basis, nbas=mol.nao)
    print("pyscf", el, e, mol.nao)
out["pyscf_atom_check"] = chk
# linker cut from ZIF-8 (deprotonated 2-methylimidazolate, charge -1)
info = pickle.load(open(str(OUT / "info.pkl"), "rb"))["info"]
blocks, _ = mw.building_blocks(info["conv"])
lk = next(b for b in blocks if b["kind"] == "linker")
syms, xyz = [str(x) for x in lk["species"]], np.array(lk["cart"])
xyz = xyz - xyz.mean(0)
mol = gto.M(atom=[[s_, tuple(p)] for s_, p in zip(syms, xyz)], basis="def2-svp", charge=-1, verbose=0)
out["linker"] = dict(sym=syms, xyz=np.round(xyz, 4).tolist(), nelectron=int(mol.nelectron), charges=mol.atom_charges().tolist(),
                     nbasis=int(mol.nao), formula=lk["formula"])
mf = dft.RKS(mol); mf.xc = "pbe"; mf.conv_tol = 1e-9
hist = []
def cb(env): hist.append(float(env["e_tot"]))
mf.callback = cb
t = time.time(); E = mf.kernel(); out["linker"]["seconds"] = round(time.time() - t, 1)
nocc = mol.nelectron // 2
out["linker"].update(E_Ha=float(E), E_eV=float(E * 27.211386), scf=hist, mo_energy_eV=np.round(mf.mo_energy * 27.211386, 3).tolist(),
                     n_occupied=nocc, homo_eV=float(mf.mo_energy[nocc - 1] * 27.211386), lumo_eV=float(mf.mo_energy[nocc] * 27.211386),
                     mulliken=np.round(mf.mulliken_pop(verbose=0)[1], 3).tolist())
print("linker", out["linker"]["nelectron"], E, len(hist), out["linker"]["homo_eV"], out["linker"]["lumo_eV"])
# density and HOMO on the ring plane
ring = [i for i, s_ in enumerate(syms) if s_ in ("C", "N")]
P = xyz[ring]; c0 = P.mean(0); u, s_, vt = np.linalg.svd(P - c0); e1, e2 = vt[0], vt[1]
n = 90; ext = 4.2
g = np.linspace(-ext, ext, n)
pts = np.array([c0 + a * e1 + b * e2 for b in g for a in g])
ao = dft.numint.eval_ao(mol, pts / 0.529177)
dm = mf.make_rdm1()
rho = dft.numint.eval_rho(mol, ao, dm)
homo = ao @ mf.mo_coeff[:, nocc - 1]
proj = np.array([[(p - c0) @ e1, (p - c0) @ e2] for p in xyz])
out["linker"]["plane"] = dict(n=n, ext=ext, log10rho=np.round(np.log10(np.maximum(rho, 1e-6)), 3).tolist(), homo=np.round(homo, 4).tolist(), atoms2d=np.round(proj, 3).tolist())
out["linker"]["electrons_on_grid_check"] = None
json.dump(out, open(str(OUT / "d_dft.json"), "w"))
