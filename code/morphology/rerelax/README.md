# Relaxing every slab again with uMOF-MH (December 2026)

## Why

On 18 December 2026 the team chose uMOF-MH as the main energy model. Until then it had only *priced* slabs whose atoms
CHGNet had placed (the second-model check, `../rescoring/`).

After a crystal is cut, the atoms at the cut move a little until they are settled: the relaxation. The surface energy
is measured after it. If one model settles the atoms and another prices them, positions that look settled to the first
can look strained to the second, and not by the same amount on every face. The shape comes from comparing faces, so it
can change. With uMOF-MH as the main model, it has to do both jobs.

Three reasons, for a panel:
1. **One model for positions and energies.** Otherwise the method mixes two models.
2. **Dispersion.** CHGNet leaves out the weak attraction between parts that are not bonded, so its relaxed positions
   lack it too; that missing attraction is why 21 MOFs had no shape (E44).
3. **Either outcome is a result.** Shapes that hold show the re-scored result was sound; shapes that change are fixed
   before anyone else finds them.

## What changes and what does not

Only the model. The starting point is each slab CHGNet relaxed; the bulk is relaxed again at fixed cell; the water
molecule is relaxed again; the surface-energy formula, water reference and Wulff and naming code are the screen's own
(`mofwulff.wulff_report`, carried in the input). Settings are the screen's: FIRE, fixed cell, fmax 0.05 eV/Å, at most
800 steps (water: BFGS, 0.02 eV/Å, 300 steps).

Limit, stated: terminations are the ones the CHGNet screen chose to relax (the two lowest per face family); uMOF-MH
does not re-screen all terminations. qmof-e8e4dc5, the 200th MOF, ran separately and its slabs are not in the input,
so it is not re-relaxed.

## Files

| File | What it is |
|---|---|
| `make_rerelax_notebook.py` | Writes the notebook and the plan. |
| `rerelax_umof_kaggle.ipynb` | The notebook the team runs on Kaggle (GPU T4 x2; inputs umof-for-fyp, g070-rescoring-input, g070-rescoring-extra). |
| `rerelax_plan.json` | All 222 MOFs, their priority and their part, balanced by the CHGNet relaxation time the screen logged. |
| `test_rerelax_cpu.py` | Control test before hand-over (CPU, the notebook's own cells). |
| `results/control_CHGNet_0.3.0.json` | CHGNet re-relaxing its own slabs gives back the stored shapes. |
| `results/control_MACE-MP-0.json` | The MACE code path that uMOF-MH uses, with real relaxations. |

## The plan

222 MOFs: 194 of the screen, 16 of the 15 November run (with the 7 laboratory MOFs) and the 12 missing-metal MOFs.
Order inside every part: the 4 benchmark MOFs (ZIF-8, HKUST-1, UiO-66, Mg-MOF-74), the other 3 laboratory MOFs, the 42
MOFs where the models disagree on the cheapest face, the rest of the screen, the extra MOFs. The CHGNet relaxations of
these MOFs took about 16.4 GPU hours per part; the timing test measures how much faster or slower uMOF-MH is.

1. **Timing test** (one person, `TIMING_TEST = True`): the 4 benchmarks, about an hour. It prints the GPU hours each
   part needs.
2. **All five parts at once** (`PART = 1` to `5`). Each run stops itself after 11 hours and saves; run again with the
   previous output added as input to continue.
