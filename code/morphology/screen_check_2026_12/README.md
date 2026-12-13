# Check of the QMOF-200 screen (December 2026)

This folder holds a check of every finished MOF in the QMOF-200 screen. It looks for the cause of the 18 "open" shapes and the 37 "undefined" shapes, and tests corrections to `mofwulff.py` on the four benchmark MOFs. All numbers below come from the team's result zips and from `data/qmof_screen/QMOF200_results_all.csv`. The scripts in this folder reproduce them.

## 1. The 18 open shapes: two causes

**Cause A, 14 MOFs: the kept faces all point in one plane.** The screen keeps the 4 face families with the widest layer spacing. In 14 low-symmetry MOFs (12 P-1, 2 P1), all 4 have h = 0, for example {001}, {010}, {011} and {01̅1}. Their plane normals lie in one plane, so no face can close the crystal in the third direction, whatever the surface energies are. The geometry-only shape (BFDH) is open for all 14 as well. The same fault hit 5 more MOFs that were labelled "undefined", 19 MOFs in total. Every one of the 139 MOFs with a named shape has faces that point in all three directions.

*Correction:* if the kept families lie in one plane, the largest-spacing family outside that plane is added. With this rule, the BFDH shape of all 18 MOFs that could be re-checked is closed. (The 19th, qmof-190ac36, was standardized as P1 in the screen but comes out as P2_1 from its relaxed structure; its original P1 face set needs {100} added, d = 6.77 Å.) Face lists that already point in all three directions are not changed, so 176 of the 194 finished MOFs keep exactly the same faces.

*Test with energies:* qmof-df87a37 (P-1, 35 atoms) was re-run on a CPU with the corrected module and shorter settings (300 relaxation steps, 2 relaxed terminations per face; `test_one_mof.py`). The added face {100} got an energy (0.339 J/m² in liquid water), and the shape is now closed: a lath with {010} 45 %, {01̅1} 43 % and {100} 11 % of the surface (`results/test_qmof-df87a37_closed.png`). The full settings of the Kaggle re-run may change the percentages.

**Cause B, 4 MOFs: the closing faces cut an infinite inorganic chain.** In qmof-691b73e (R-3), qmof-fe2bc2d (Pnma), qmof-5c218b6 (I-4) and qmof-e33a82c (C2/c), the faces that would close the crystal were kept. Every termination of them was rejected, because the cut breaks an organic or metal–metal bond. Every one of those slabs is flagged `cuts_infinite_unit`: the cut crosses an infinite metal–oxygen chain. Such a crystal grows along the chain as a rod, and its end faces have no surface energy that this method can compute.

*Correction:* `wulff_report` now labels such a crystal "rod: the {hkl} end faces cannot be cut without breaking the framework" instead of "open". All four get this label when rebuilt from their stored results (`rod_label_test.py`, `results/rod_label_test.txt`). Two of them, qmof-691b73e and qmof-fe2bc2d, also have phosphonate or sulfonate linkers that the old rules merged into the node (section 2), so their re-run may make those faces cuttable.

## 2. The bond rules miss some bonds

The cleaning step removes "guests": groups not bonded to any metal. It uses one set of bond rules (`DONORS`, `M_X`, `ORGANIC`), and those rules miss three kinds of bond:

| Missing bond | Example | Effect |
|---|---|---|
| Metal–C, metal–P, metal–Se/Te/Br/I | Cyanide in Hofmann frameworks, C6F5 and C6Cl5 on Au, phosphines | The ligand is removed as a "guest", or the metal is left with no bonds |
| P–C, C–I, C–Se, C–Te | PMe3 falls apart into P + 3 CH3 | Both pieces are removed |
| Metal–O/N of large ions beyond 2.55 Å | Ba with 12 O at 2.65–2.83 Å, none counted; K–O 2.64–3.16 Å | Ba, K, Rb, Cs and Sr count as bonded to nothing, and their ligands or counter-ions can be removed |

In 57 of the 194 finished MOFs, groups that are not solvent were removed. In 16 of them, more than half the atoms went: for example 84 → 4 (qmof-b454284) and 146 → 6 (qmof-c93d7b2). The energies of those MOFs describe an incomplete structure.

*Correction (in `mofwulff.py` on this branch):*

1. C, P, Se, Te, Br and I are donors, with a cutoff of the two covalent radii + 0.40 Å (Cordero et al. 2008), at most 2.60 Å for C. C counts only when it belongs to a linker or a carbonyl and is not bonded to two or more O, so the carboxylate C close to a metal in a chelating carboxylate is not a bond. P–C, P–N, C–I, C–Se, C–Te, Si–C and Si–O bonds are added. The O atoms of phosphonates and sulfonates belong to the linker.
2. Only known solvent molecules are removed as guests (water, DMF, THF, methanol, ethanol, acetone, acetonitrile, DMA, dioxane, DMSO, pyridine, DCM, chloroform, benzene, toluene, propanol, ether, acetic acid, cyclohexane, ammonia, hexane, NMP, ethylene glycol, DEF, formamide). Anything else that is not bonded to a metal stays: a counter-ion keeps the crystal neutral.
3. A long contact of a metal to O, N, S, F or Cl (beyond 2.55 Å, within the two covalent radii + 0.40 Å) counts only when deciding what belongs to the structure. It is never cut-and-capped as a bond, so building blocks, slabs and healing are as before.

With these rules, every metal in all 32 finished MOFs that had an unbonded metal is now connected to the structure.

*Why long contacts are not capped:* a first version capped them as bonds. Every cut then broke many long ionic contacts, and capping each with water gave surface energies of 8–15 J/m² on qmof-1c7a916 (Ba+Co), which is not physical. So the contacts keep ligands and counter-ions in place, and the cut leaves the ion bare, as the old rules already did for these ions.

**Benchmarks:** with all corrections, ZIF-8, HKUST-1, Mg-MOF-74 and UiO-66 give exactly the same building blocks, face families, slabs, broken bonds and healing as before (`bench_compare.py`, `bench_heal.py`).

## 3. The 37 undefined shapes, one reason each

| Reason | MOFs | What happens next |
|---|---|---|
| Large-ion contacts not counted, or ligands/counter-ions removed | 20 | Re-run with the corrected rules |
| Bonds to C, P or halides not counted | 7 | Re-run with the corrected rules |
| Faces in one plane (cause A above) | 5 | Re-run with the corrected rules |
| The cut breaks no bond, surface energy about 0 | 3 | The parts on either side are held only by weak forces. CHGNet was trained on PBE data, which has no dispersion term, so separating them costs almost nothing, and small errors push the value below 0. Needs a dispersion-corrected energy |
| Negative only after relaxation | 1 | qmof-13ec2a4 (Ti): positive before relaxation (+0.036 J/m²), −0.019 J/m² after. Water binds strongly to the cut; it may be unstable in water. Check the literature |
| Positive in drier air | 1 | qmof-08e91e8 (Ag+Cd): defined when the air holds less water than the liquid |

**Is bulk strain part of the cause?** The screen relaxed each bulk with its cell fixed at the QMOF (DFT) cell. Relaxing the cell too lowers the CHGNet bulk energy by 0.75–1.34 meV per atom for qmof-1c7a916, qmof-a00d7e9 and qmof-13ec2a4, and raises their surface energies by 0.008–0.017 J/m² (`cell_relax_test.py`). That turns qmof-a00d7e9 positive, but not the other two. Strain is a small part of the cause, not the whole of it. The screen keeps the fixed cell, so that slab and bulk come from the same geometry.

## 4. Re-run

`notebooks/v6_fix/` holds four Kaggle notebooks (both T4 GPUs), one per team member. Together they re-run the 95 MOFs that any of the problems above touches: the 19 face-set MOFs, the MOFs with missing bond types, those whose guests or long contacts change, those whose building blocks change, and the 5 that failed. That is about 19 GPU-hours, judged from the original run times, or about 2 to 3 hours per notebook on two GPUs. The other 104 MOFs keep their results.

## 5. Laboratory comparison

`results/lab_comparison_sheet.csv` lists all 199 MOFs: CSD refcode, predicted shape, geometry-only (BFDH) shape, and empty columns for the laboratory shape, whether the crystals were grown without additives, the source and whether each prediction matches (`lab_sheet.py`). The team fills it in from the free CCDC Access Structures service and the original papers. The goal is at least 30 MOFs grown without additives, with our match rate compared against the geometry-only rate.

## Files

| File | What it does |
|---|---|
| `common.py` | Loads the screen table, the per-MOF `meta.json` and all slab tables from the result zips (`FYP_RESULT_ZIPS`) |
| `analyse_open.py` | Face families old and new for every finished MOF, BFDH shape before and after |
| `faces_compare.py` | Same check with the corrected module directly |
| `analyse_guests.py` | Groups removed as guests, solvent or not |
| `analyse_bonds.py`, `unbonded_compare.py` | Metals with no bond, before and after the correction |
| `all_compare.py` | MOFs whose building blocks change |
| `analyse_undef.py` | Surface energy of every face of the 37 undefined MOFs at three water conditions |
| `categorize.py` | The re-run list and one reason per undefined MOF (`results/categories.json`) |
| `rod_label_test.py` | The rod label on the 4 MOFs whose closing faces cut an infinite chain |
| `cell_relax_test.py` | Bulk relaxed with a free cell, and the effect on surface energies |
| `test_one_mof.py` | One MOF end to end with the corrected module, on a CPU |
| `lab_sheet.py` | The laboratory comparison sheet |
| `bench_compare.py`, `bench_heal.py` | The four benchmarks, old against new module |
| `mofwulff_v6_original.py` | The module exactly as the screen ran it, for the comparisons |

## 6. Re-run, part 1 of 4 (13 December 2026)

`rerun_compare.py` compares re-run results with the first run: `python rerun_compare.py ../../../data/qmof_screen/rerun` writes `results/rerun_compare.json`. Part 1 (28 MOFs, Kaggle, two T4 GPUs) is in `data/qmof_screen/rerun/`.

| Part 1, 28 MOFs | First run | Re-run |
|---|---|---|
| Named shape | 10 | 21 |
| Open | 5 | 0 |
| Undefined | 11 | 5 |
| Failed | 2 | 2 |

Of the 10 MOFs that had a named shape, 4 keep it, 5 get a different shape and 1 (qmof-74f41a5) becomes undefined. Still failing: qmof-db61142 (Cu+Nd, out of GPU memory) and qmof-51d44f0 (Cd+Tb, no slab could be cut). Parts 2 to 4 are running.
