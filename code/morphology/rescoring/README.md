# Second-model check of the QMOF-200 screen

Every surface energy of the screen comes from CHGNet 0.3.0. This folder tests whether the shapes depend on that one model.

| File | What it is |
|---|---|
| `build_rescoring_input.py` | Packs, for the 195 finished MOFs (194 of the first run and re-run, plus qmof-e8e4dc5), the relaxed slabs, relaxed bulk, slab table and face families from the run each final result comes from (`data/qmof_screen/QMOF200_results_final.csv`). Output: `g070_rescoring_input.zip` (3,012 relaxed slabs), uploaded to Kaggle as the dataset `g070-rescoring-input`. |
| `make_rescoring_notebook.py` | Writes `rescoring_kaggle.ipynb`. |
| `rescoring_kaggle.ipynb` | The notebook the team runs on Kaggle (GPU T4 x2, Internet on, inputs `umof-for-fyp` and `g070-rescoring-input`). |

What the notebook does:

- **Part A**: CHGNet 0.3.0, CHGNet + D3, MACE-MP-0 and uMOF-MH against uMOF's r2SCAN-D4 DFT on the shaken copies of our MOFs in uMOF. Compares forces, and energy differences between copies of the same MOF.
- **Part B**: re-scores the same CHGNet-relaxed slabs with uMOF-MH and MACE-MP-0 (single points), using the screen's formula and water reference, then rebuilds each shape with `mofwulff.wulff_report`. CHGNet itself is re-scored as a control. Output: `flagged_for_DFT_check.csv`, the MOFs where the models disagree.

Test before hand-over (CPU, Part B, CHGNet only): qmof-1b4e871 and qmof-3dfbcbd rebuild to the same shapes as the final table, with surface energies within 0.00006 J/m² of the stored values. Part A was not tested here, because the uMOF data (1.1 GB) is only on Kaggle.

Rebuild the input:
```
python code/morphology/rescoring/build_rescoring_input.py OUT_DIR --rerun P1 P2 P3 P4 --first <first-run result folders>
```
