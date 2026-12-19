# Inputs of the Kaggle notebooks

The notebooks `code/morphology/rerelax/rerelax_umof_kaggle.ipynb` and `code/dft_pieces/umof_bond_test_kaggle.ipynb`
download these files from this folder on GitHub when they are not already present as Kaggle inputs, so a run needs
only Internet switched on, no Kaggle dataset.

| File | What it is | Source |
|---|---|---|
| `uMOF-MH.model` | The uMOF-MH machine-learned energy model (MACE architecture, trained on r2SCAN-D4 DFT of MOFs), the team's main energy model since 18 December 2026. | uMOF release, figshare 10.6084/m9.figshare.33311829, licence CC BY 4.0 (file `umof_models/uMOF-MH.model`, unchanged). |
| `g070_rescoring_input_195.zip` | For the 195 finished MOFs of the screen: relaxed slabs, relaxed bulk, slab table, face families, and the pipeline module `mofwulff.py`. | `code/morphology/rescoring/build_rescoring_input.py` |
| `g070_rescoring_input_extra.zip` | The same for the 16 MOFs of the 15 November run (including the 7 laboratory MOFs) and the 12 missing-metal MOFs. | `code/morphology/rescoring/build_rescoring_input_extra.py` |

The uMOF-MH model is redistributed here under CC BY 4.0, with credit to the uMOF authors (figshare record above).
