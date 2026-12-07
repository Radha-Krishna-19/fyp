"""build_page_data.py: collect the outputs of s1-s5, the code excerpts and the team's surface-energy numbers
into website/pipeline_code_data.js, which website/pipeline_code.html reads."""
import inspect, json, re
from pathlib import Path
from paths import OUT, HERE, REPO
import mofwulff as mw
import chgnet, mace

L = lambda f: json.load(open(OUT / f))
S, F, M, DD, M2 = L("d_structure.json"), L("d_faces.json"), L("d_ml.json"), L("d_dft.json"), L("d_multi.json")

# code shown on the page: our pipeline, our DFT program, and the relevant lines of CHGNet and MACE as installed
src = inspect.getsource
C = dict(bond_kind=src(mw.bond_kind), building_blocks=src(mw.building_blocks), absence_order=src(mw.absence_order),
         face_families=src(mw.face_families), block_slabs=src(mw.block_slabs), heal=src(mw.heal), gamma=src(mw.gamma_J_m2),
         wulff=src(mw.wulff), cp2k_input=src(mw.cp2k_input), dft_atom=(HERE / "dft_atom.py").read_text())
C["rules"] = Path(mw.__file__).read_text().split("bonding rules")[1].split("def standardize")[0].split("\n", 1)[1].strip()
cdir = Path(chgnet.__file__).parent / "model"
C["chgnet_embed"] = "class AtomEmbedding" + (cdir / "encoders.py").read_text().split("class AtomEmbedding")[1].split("class BondEncoder")[0].rstrip()
mtxt = (cdir / "model.py").read_text().splitlines()
start = next(i for i, l in enumerate(mtxt) if "atoms_per_graph = torch.bincount(g.atom_owners)" in l) - 3
end = next(i for i, l in enumerate(mtxt) if 'prediction["e"] = energy' in l) + 1
C["chgnet_forward"] = "\n".join(mtxt[start:end])
mp = (Path(mace.__file__).parent / "modules" / "models.py").read_text()
body = mp[mp.index("def forward", mp.index("class ScaleShiftMACE")):]
lines = body.splitlines()
a = next(i for i, l in enumerate(lines) if "# Atomic energies" in l)
b = next(i for i, l in enumerate(lines) if "self.spherical_harmonics(vectors)" in l) + 4
c = next(i for i, l in enumerate(lines) if "for i, (interaction, product) in enumerate(" in l)
d = next(i for i, l in enumerate(lines) if "forces, virials, stress" in l) + 12
C["mace_forward"] = "\n".join(lines[a:b] + ["        # ... (lines not shown: optional pair / embedding terms)", ""] + lines[c:d])
cp = (OUT / "cp2k_slab.inp").read_text().splitlines()
ci = next(i for i, l in enumerate(cp) if "&COORD" in l)
C["s0"] = (HERE / "s0_periodic_table.py").read_text()
C["s0_out"] = (OUT / "s0_output.txt").read_text()
C["cp2k_slab"] = "\n".join(cp[:ci + 6] + ["      ... (558 more atom lines: Zn, N, C, H and the 4 capping waters) ..."] + cp[ci + 565:])

# the team's numbers for the {110} slab (CHGNet on GPU, v6 screen of ZIF-8) and the water reference
T = dict(E_slab=-3524.94482421875, N=552, e_bulk=-6.2795401310575185, n_w=4, E_w=-14.810494422912598, A=408.28,
         dmu_liq=-0.569452950939535, g_liq={"100": 0.0829145, "110": 0.056496850690702455, "111": 0.07094034},
         g_free={"100": 0.0197, "110": 0.0118, "111": 0.0162}, open_frac={"100": 0.031, "110": 0.299, "111": 0.186})
data = dict(S=S, F=F, M=M, D=DD, C=C, T=T, M2=M2)
out = REPO / "website" / "pipeline_code_data.js"
out.write_text("/* written by code/morphology/pipeline_walkthrough/build_page_data.py; do not edit by hand */\n"
               "window.PIPELINE_CODE_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(out, out.stat().st_size // 1024, "KB")
