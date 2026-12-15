# Re-run of the QMOF-200 screen with the corrected module (December 2026)

| File | What it holds |
|---|---|
| `tierA_summary_rerun_part1of4.csv` | One row per MOF of part 1 (28 MOFs), merged from `gpu0/scale/tierA_summary*.csv` and `gpu1/scale/tierA_summary*.csv` of `mof_wulff_results_rerun_part1of4_kaggle.zip` (Kaggle, 13 December 2026) |
| `run_log_results_rerun_part1of4.txt` | The one-line result of every MOF of part 1, copied from the two run logs of the same zip |
| `tierA_summary_rerun_part2of4.csv` | One row per MOF of part 2 (20 MOFs; qmof-d390079 failed, so its shape is empty), merged the same way from `mof_wulff_results_rerun_part2of4_kaggle.zip` (Kaggle, 14 December 2026) |
| `run_log_results_rerun_part2of4.txt` | The one-line result of every MOF of part 2 (20 MOFs), copied from the two run logs of the same zip |
| `tierA_summary_rerun_part3of4.csv` | One row per MOF of part 3 (21 MOFs; qmof-285f830 failed), merged the same way from `mof_wulff_results_rerun_part3of4_kaggle.zip` (Kaggle, December 2026) |
| `run_log_results_rerun_part3of4.txt` | The one-line result of every MOF of part 3 (21 MOFs), copied from the two run logs of the same zip |
| `tierA_summary_rerun_part4of4.csv` | One row per MOF of part 4 (26 MOFs; qmof-05dadc1 failed), merged the same way from `mof_wulff_results_rerun_part4of4_kaggle.zip` (Kaggle, December 2026) |
| `run_log_results_rerun_part4of4.txt` | The one-line result of every MOF of part 4 (26 MOFs), copied from the two run logs of the same zip |

The notebooks that produce these files are in `notebooks/v6_fix/`. The comparison with the first run is `code/morphology/screen_check_2026_12/rerun_compare.py`. All four parts are finished: 95 of 95 MOFs.

## The 200th MOF

qmof-e8e4dc5 did not finish in the first run. It was run alone with `notebooks/v6_fix/MOF_v6_rerun_qmof-e8e4dc5_Kaggle.ipynb` on Kaggle on 15 December 2026 (corrected module, 800-step limit): `tierA_summary_e8e4dc5.csv`, `tierA_slabs_e8e4dc5.csv`, `run_log_e8e4dc5.txt`. Result: lath, 1,459 s. Its {100} family has no settled relaxation, so the shape uses the other 3 families.
