# Pipeline walkthrough (website page: Inside the Pipeline)

Scripts that compute every number marked "run here" on `website/pipeline_code.html`, for ZIF-8 in full
and for MOF-5, HKUST-1 and UiO-66. They run on a laptop CPU in about four minutes.

| Script | What it does |
|---|---|
| `s0_periodic_table.py` | Where pymatgen, PySCF, CHGNet and CP2K look up the periodic table, and how N follows from Z |
| `s1_structure.py` | Reads the ZIF-8 CIF, element table and electron counts (all-electron and valence), bonds, building blocks |
| `s2_faces_slab.py` | Face families, plane spacings and systematic-absence orders |
| `s2b_slab_heal.py` | The {110} slab, its broken Zn-N bonds, water capping, and the CP2K input for it |
| `s3_ml.py` | CHGNet graph, element embeddings, site energies and FIRE relaxation; MACE-MP-0 check |
| `s4_dft.py` | `dft_atom.py` (Kohn-Sham LDA, written from scratch) on H, He, C, N, Zn; PySCF checks; PBE on the ZIF-8 linker |
| `s5_multi.py` | The same structural steps and a CHGNet relaxation for MOF-5, HKUST-1, UiO-66 |
| `build_page_data.py` | Collects the results and code excerpts into `website/pipeline_code_data.js` |

`mofwulff.py` here is the module of the v6 screen notebooks (the one that ran the 200 QMOF structures).
Outputs go to `out/` (not tracked). After `build_page_data.py`, rebuild the site with
`python website/_build/build_site.py`.

Requirements: `pip install chgnet mace-torch pyscf pymatgen spglib networkx`.
