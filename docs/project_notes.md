# Project notes: verified findings, decisions and conventions

This file is the technical record of the project: what was verified, with which script, which
numbers may be quoted, which defects were found and fixed, and the conventions the code and the
website follow. The website ([`website/`](../website/)) and the folder READMEs summarise it; this
file keeps the details.

23CSE498 Final Year Project, Phase II. Amrita Vishwa Vidyapeetham, Coimbatore.
Guide: Dr. T. Ramraj. Owner: P. M. Radha Krishna (and four teammates).

**The question.** Can a descriptor computed from a MOF's connectivity alone, in
seconds and without molecular simulation, carry enough structural information
to decide which frameworks merit hours of simulation? The intended pipeline is
CIF → bond perception → metal-oxo decomposition → labelled quotient graph →
supercell → multifractal spectrum → Δα.

---

## Proof: coarse-grain-first and atomic-first give the IDENTICAL graph (2026-09-16)

Verified empirically, not just argued: `code/spectrum_pipeline/_prove_ordering_equivalence.py`
builds the same n×n×n supercell two ways for five real cases, using this
project's own bond-perception and decomposition code in both routes (so any
difference found is about order, not about two implementations disagreeing).

Route A: decompose the unit cell into blocks, then replicate the small block
graph using the stored lattice translations (`code_12`'s `quotient_graph_from_cif`
+ `replicate`). Route B: replicate every atom n×n×n first (scaling the cell),
run bond perception and metal-oxo decomposition on the whole enlarged
periodic cell, then coarse-grain that.

| Structure | n | Nodes/edges | Degree sequence | `nx.is_isomorphic` | Route B / Route A time |
|---|---|---|---|---|---|
| HKUST-1 | 2 | 112/192 | match | **True** | 134.7× |
| MOF-5 | 2 | 256/384 | match | **True** | 57.6× |
| ZIF-8 | 2 | 288/384 | match | **True** | 56.7× |
| UiO-66 | 2 | 56/96 | match | **True** | 47.7× |
| UiO-66 | 3 | 189/324 | match | **True** | 675.0× |

All five: identical graph, confirmed by full isomorphism check, not just
matching summary statistics. This holds because the metal-oxo decomposition
is a purely local, translation-invariant rule (cut bonds touching a metal,
take connected components) applied to a periodic bond graph found the same
way (27-image search) on whichever cell it is handed — such a rule commutes
with taking the periodic extension, so decomposing then replicating and
replicating then decomposing are the same operation. The two routes differ
only in cost, by 48×–675× in this test, growing with n (Route B pays for
atoms it immediately discards; Route A never builds them). **Do not revisit
this as an open question** — it is closed, with a reproducible script.

## Which graph each published number was computed on (settled 2026-09-15)

The site and the dataset README describe the spectrum as computed on the
coarse-grained building-block graph. **The two published bands were not
computed that way.** Both notebooks (`notebooks/spectrum/mof_band_analysis.ipynb`,
`notebooks/spectrum/real_mof_band.ipynb`) call `inmfa(s["G"])`, where `G` is the
**atomic** supercell bond graph. Coarse-graining ran only to supply the
`n_nodes` and `n_linkers` counts. The saved outputs confirm this:

| Evidence in `results.json` / `real_results.json` | hMOF (77) | CoRE MOF (61) |
|---|---|---|
| `N`, the number of vertices analysed (= atoms) | 3024–6592 | 1160–7000 |
| building blocks (`n_nodes + n_linkers`) | 97–432 | 1–1297 |
| `diameter` of the analysed graph | 35–64 | 34–104 |
| `n_influential` = ⌈0.10·N⌉ atoms | 77/77 | 61/61 |
| `n_influential` larger than the block count | 77/77 | 47/61 |
| largest radius / diameter | 0.33–0.35 | 0.33–0.35 |

Four different estimators exist in the project and must not be conflated:

| Run | Graph | Influential set | Radii fitted |
|---|---|---|---|
| hMOF-77 and CoRE-61 bands (CSV files, Results page) | atomic supercell, ASE distance cutoffs, 48 Å rule capped at 7000 atoms | top 10 % of atoms by degree, then closeness | 1 … round(0.34·D) |
| Independent Narrow/Medium/Wide run (`~/Downloads/mof_cg_spectrum.ipynb`) | coarse graph cut from the atomic supercell | top 20 % by degree, then closeness | 1 … min(round(0.5·D), D−1) |
| `code_10`, `code_12`, browser engine (`mof_multifractal.js`) | coarse-grained labelled quotient graph, replicated n×n×n | top 30 % by degree | 1 … D |
| Paper-faithful box-growing (`code_11`, `analysePaper` in JS) | coarse-grained quotient supercell | top 10 % | deterministic box-growing |

Consequences:

- The Results page, `data/spectrum_descriptors/README.md` and the site's methods text documented
  a coarse-grained method while the published numbers came from atomic graphs.
  The CSV columns `graph_diameter` and `n_influential` describe the atomic graph,
  not the block graph.
- The withdrawal notice added in commit `11bf886` said both bands were computed
  "at diameter 8–12". That was wrong: diameter 8–12 describes the independent
  coarse-grained run above, not the CSV bands, which sit at atomic diameters 34–104.
- An atomic MOF graph is expected to contain two length scales: the molecular
  scale inside a linker or cluster, and the framework scale above one linker
  length. Fitting one power law across that crossover is not a valid scaling
  measurement. Whether the crossover is visible, and where, is measured in
  `code/spectrum_pipeline/code_13_scaling_regimes.py`; quote only the numbers that script
  reports (see the Methods section on the Spectrum page).

## Finite-size behaviour of Δα (re-run and verified 2026-09-15)

The sweep was re-run from scratch (`code/spectrum_pipeline/_run_size_scaling.py`, output in
`data/spectrum_descriptors/size_scaling/convergence_sweep.json`) on all four demonstration
nets, on the coarse-grained quotient graph. Fitted slopes of Δα against
ln(diameter), full q range [−10, 10]:

| Structure | Net | Slope | Intercept | R² | Diameter range | Δα range |
|---|---|---|---|---|---|---|
| HKUST-1 | tbo | 0.782 | −0.274 | 0.999 | 8–32 | 1.344–2.430 |
| MOF-5 | pcu | 0.732 | −0.156 | 1.000 | 12–48 | 1.664–2.681 |
| ZIF-8 | sod | 0.886 | −0.761 | 1.000 | 12–48 | 1.442–2.665 |
| UiO-66 | fcu | 0.692 | +0.794 | 0.998 | 8–16 | 2.229–2.707 |

All four fit a straight line in ln(diameter) almost exactly (R² ≥ 0.998); the
slope is not the same constant on every net (0.69–0.89), so "Δα ≈
0.78·ln(D) − 0.28" describes HKUST-1 only, not a universal law. Drift between
the two largest supercells tested, by q cap (all exceed the 5% tolerance at
every cap, on every net):

| |q| cap | HKUST-1 | MOF-5 | ZIF-8 | UiO-66 |
|---|---|---|---|---|---|
| 10 | 0.101 | 0.083 | 0.094 | 0.057 |
| 8 | 0.102 | 0.083 | 0.095 | 0.057 |
| 5 | 0.107 | 0.087 | 0.099 | 0.058 |
| 4 | 0.112 | 0.091 | 0.102 | 0.058 |
| 3 | 0.121 | 0.099 | 0.109 | 0.061 |
| 2 | 0.140 | 0.115 | 0.129 | 0.064 |

The figure is `data/spectrum_descriptors/size_scaling/convergence_figure.png`, also on the
Results page and in `docs/textbook/figures/fig13_convergence.png`. **Quote only
these numbers**, not the earlier "≈0.78·ln(D) − 0.28, within 0.01" claim from
commit `11bf886`, which was neither universal across nets nor checked against
a residual.

**Mechanism.** Δα is taken over q ∈ [−10, 10]. At |q| = 10 the partition
function Σ p_i^q is dominated by a single box. The smallest possible box is one
vertex, p = 1/N, so α at the negative-q end inherits a ln(N) term and moves with
system size. At extreme q this is the extreme-value statistics of one box, not a
scaling measurement.

**Consequence.** Neither published band is a structural finding. Both are
withdrawn on the Results page and in `data/spectrum_descriptors/README.md`, and the withdrawn
numbers stay visible with their reasons, as for the two earlier withdrawals.
Do not recompute either band "at a converged cap": none was found.

---

## Does the Δα(D) slope vary between frameworks? (2026-09-15, capped, a proposal)

`code/spectrum_pipeline/code_15_dataset_sweeps.py`: 20 structures per dataset (size-spread
sample, not random or full), supercell capped at 5000 nodes, 3-point sweep
(n=2,3,4), one seed. hMOF (n=19 usable): slope mean 0.594, sd 0.134, range
0.407–0.818. CoRE MOF (n=15 usable): slope mean 0.871, sd 0.333, range
0.224–1.474. The slope varies ~2.5× more across CoRE MOF than across hMOF —
consistent with the slope carrying real structural signal (hMOF is dominated
by one repeated topology; see the sub-bands entry below), but also
consistent with sampling noise from this small, single-seed, single-pass
sweep. **Not established either way** — figure and numbers in
`data/spectrum_descriptors/size_scaling/slope_sweep_figure.png`, raw data in
`slope_sweep_hmof.json` / `slope_sweep_core.json`. Treat as a proposal for
what a size-independent descriptor might look like, not as a finding.

## Sub-bands (Narrow/Medium/Wide) are size strata, not chemistry

`code/spectrum_pipeline/code_14_size_strata.py`, run on the 34 hMOF CIFs available locally
plus the full 76-row `teammate_cg_run.csv`. Of 14 distinct coarse-grained
graph signatures across the 76 structures, **13 are entirely one class** —
class is a deterministic function of graph size wherever the graph actually
differs between structures. The 14th signature (256 nodes, 384 edges,
diameter 12 — the 4×4×4 pcu tiling already flagged above) accounts for
**48 of the 76 structures (63%)** and spans **all three classes** (36
Medium, 6 Wide, 6 Narrow; Δα 1.171–1.235 within that one identical graph).
Independently rebuilding the correct coarse-grained graph for a 34-structure
subset and computing real network statistics (degree mean/CV, assortativity,
clustering, component count, degree entropy) confirms 28 of 34 give
identical values on every statistic, because they are the same graph.
Figure: `data/spectrum_descriptors/size_scaling/size_strata_figure.png`.

## A topologically diverse comparison set (capped, 2026-09-15)

`code/spectrum_pipeline/code_16_topological_diversity.py`: classifies structures by
coordination signature (node degree, linker degree) — a heuristic that only
resolves the four simple, single-node-type nets already discussed on this
site (pcu 6+2, tbo 4+3, sod 4+2, fcu 12+2), not general net assignment,
because that needs Systre (Java, not installed here). Built a 6-structure
set: the four demonstration structures (tbo, pcu, sod, fcu — ground truth)
plus 2 more pcu-signature hMOF structures (the only net this heuristic could
match in the locally available 34-hMOF/20-CoRE-MOF pool, capped at 2
duplicates so the set does not silently pad itself). **rht was not found by
any method available in this environment — a genuine gap, reported as one.**
Of the 20 CoRE MOF structures classified, 34 pcu + 1 fcu matched a simple
signature and 8 had a multi-connectivity signature this heuristic cannot
resolve at all (real chemical diversity the heuristic cannot see, not
necessarily rht). This does not contradict the earlier finding that the
hMOF-77 sample is topologically degenerate; it extends it — the additional
34 hMOF CIFs fetched for other tasks are *also* all pcu-
signature or unclassifiable, so the degeneracy is not an artefact of which
48 structures happened to land in the original CSV.

## The full, correct band on both complete datasets (2026-09-15, parameters matched 2026-09-16)

All 77 hMOF and all 61 CoRE MOF CIFs were fetched (previously only 34 and 20
were available locally) and run through `code/spectrum_pipeline/code_17_full_correct_band.py`,
which uses the correct graph: coarse-grained quotient graph of the unit cell,
replicated to 48 Å per axis, no atoms built at any point. 72/77 hMOF and
55/61 CoRE MOF produced a usable spectrum (the rest fell below the
diameter-8 scaling gate at this sizing rule). Results:
`data/spectrum_descriptors/size_scaling/full_band_hmof_cg.json`, `full_band_core_cg.json`.

**Spectrum-fitting parameters:** the top 20% of vertices by degree count as
"influential", and radii are fitted only out to half the diameter, via
`code_12.spectrum(..., window_frac=0.50)`. The narrower window keeps every
fitted radius inside the range where box-covering still has several boxes
to average against, rather than running the fit out to where the graph is
covered by only one or two giant boxes. Checked directly on all four
demonstration nets (`_test_window_frac.py`): this keeps Δα's growth with
supercell size gentler at every step tested (slope vs ln(diameter) 0.63–0.79,
against 0.73–0.91 at the full diameter), though the quantity still grows
with size under either window rather than settling to a constant. The
graph-ordering question (does coarse-grain-first vs atomic-first change the
graph) is separate and was already settled — see the empirical proof entry
above; it is unaffected by this parameter choice.

**Class still tracks graph size, even on the correct graph, on the full
datasets.** r(Δα, coarse-grained node count) =
+0.69 on hMOF and +0.72 on CoRE MOF, independently. `code_18_subband_explain.py`
sorts each dataset into Narrow/Medium/Wide terciles and reports chemistry,
graph features, degree stats, edges, clustering, assortativity, heterogeneity
and component count per class (`subband_explain_hmof.json`,
`subband_explain_core.json`):

- hMOF Narrow and Medium (63 of 72) are the same metal (Zn), same net (pcu),
  same block count (4), same node count (~255), same assortativity to 3
  decimals — indistinguishable by anything except Δα itself. The 9-structure
  Wide class differs on graph size, pore geometry (LCD 3.8 vs 9.5 Å) and
  component count (1.67 vs 1.00, see below) — all confounded with size.
- CoRE MOF's three classes differ on chemistry (void fraction, LCD), graph
  size, assortativity and heterogeneity — a real, non-degenerate spread this
  time — but every one of those differences moves in lock-step with graph
  size, so none is shown here to be an independent driver.
- **New finding: several classes on both datasets average >1 connected
  component** on the replicated quotient graph, which should always be one
  piece if the decomposition found only periodic-framework blocks. This
  means the metal-oxo decomposition is retaining disconnected guest/solvent
  fragments as small "linker" blocks on a meaningful fraction of real CoRE
  MOF structures (and a few hMOF ones). Not previously documented; worth its
  own follow-up, not further investigated here.
- MOFX-DB supplied no MOFid for any CoRE MOF record in this fetch, so metal
  and RCSR net are unknown for that dataset here — reported as unavailable,
  not guessed.

This supersedes the earlier 34-structure/20-structure capped analyses (D, E,
F in the task list) as the authoritative version; those are kept on the
Results page as a second, smaller, independently-consistent check, not
replaced.

## Morphology direction: the panel's second question (2026-10-09)

After Panel Review 1 the panel asked: given an established MOF's unit cell, generate at
least a few crystal morphologies, mathematically and computationally. Phase 1 is done.

- Python: `code/morphology/` (`tests.py`: 14 checks, all pass; `run_phase1.py` writes
  `results/phase1_results.json` and the figures). Needs numpy, scipy, matplotlib, ase, spglib.
- Browser: `website/mof_morphology.js` (engine, no DOM) and `morphology_page.js`, page
  `morphology.html` from `_build/fragments/morphology.before.html`.
  `tests/test_morphology.js` checks the JS engine against the Python JSON number by number.
- Symmetry found by spglib: MOF-5 Fm-3m a=25.866; HKUST-1 Fm-3m a=26.297 (file is the
  primitive cell); UiO-66 F-43m a=20.518 (ordered mu3-OH; literature Fm-3m); ZIF-8 I-43m
  a=16.991 only WITHOUT hydrogens (with H the file is P1).
- Results: BFDH gives a truncated octahedron for all three F-centred MOFs and a rhombic
  dodecahedron for ZIF-8. Varying R111/R100 gives cube (>= sqrt3), cuboctahedron (2/sqrt3),
  octahedron (<= 1/sqrt3). Attachment numbers: pcu 1/2/3 on (100)/(110)/(111) gives a
  cube; fcu 4/5/3 gives an octahedron (matches Chen et al., Matter 2020).
- kappa^2 is zero for every cubic-symmetric shape; use sphericity and Q3/Q4/Q6.
- The tetrahedral shape for UiO-66 depends on the F-43m ordering in our file and is
  forbidden in Fm-3m. Report it as "allowed by the ordered structure", never as a prediction.
- Open: sod (ZIF-8) is not resolved by single-node counting; tbo needs a two-node count.

## Defects already found and fixed (do not reintroduce)

1. **τ(q) fitted with a free intercept** instead of through the origin. This
   flattened every spectrum's apex (0/77 valid before, 77/77 after). τ must be
   `Σxy/Σx²`.
2. **Spectrum computed on the induced subgraph of influential nodes.** Metal
   clusters bond to each other only through linkers, so that subgraph has no
   edges. Cover the full graph and read the measure only at influential nodes.
3. **Averaging order.** Build Z per trial, take logarithms, then average ln Z.
   Averaging p_i(r) first biases the spectrum narrow by more than a factor of 10.
4. **Periodicity discarded.** Use the labelled quotient graph, whose edges carry
   the lattice translation t. Without it UiO-66's 12-connected Zr₆ cluster is
   reported with the wrong connectivity or the cell degenerates to a star.
5. **Classes narrower than the error bar.** An independent run cut Δα at its
   25th and 75th percentiles (Narrow ≤ 1.1901 < Medium ≤ 1.2218 < Wide). The
   Medium class is 0.032 wide against per-structure error bars of 0.013–0.098.
   Its isomorphism check (on unit-cell atom graphs) listed hMOF-94 and hMOF-96
   as the same graph; they landed in different classes. Never classify when the
   class width is below the error bar; `assign_classes()` refuses.
6. **`nx.diameter()` and all-pairs shortest paths** are O(N²) in pure Python and
   stall above about 3000 vertices. Use `fast_diameter()` (double sweep) and the
   BFS box covering in `code_12`, or a compiled distance matrix where N is small
   enough to store one.

7. **Self-referencing CSS tokens** (fixed 2026-10-09). `assets/base.css` had aliases such as
   `--node:var(--node)` and `--text:var(--text)`. A custom property defined in terms of itself
   is a cycle, which CSS treats as invalid, so those tokens resolved to nothing: red drawn
   black and the active `.mode-btn` invisible on every page. Never alias a token to itself.

## Known traps

- **MOFX-DB provenance.** `database=` is advisory on that endpoint and loses to
  the `gases[]` filter. It has returned hMOF records for a CoRE MOF 2019 request
  (one such request received 150/150 hMOF). Filter each record on its own
  `database` field, or work from CIFs on disk.
- **The hMOF sample is topologically degenerate.** In one independent run, 48 of
  76 structures share 256 coarse nodes, 384 edges and diameter 12: a 4×4×4 pcu
  net of 64 six-connected Zn₄O nodes and 192 two-connected linkers. They differ
  only in linker chemistry, which coarse-graining removes by design. A band over
  these structures is narrow for a trivial reason. Sub-band work needs deliberate
  spread across nets (pcu, tbo, sod, fcu, rht), not random sampling.
- **Coarse-grain before replicating.** Building an atomic supercell and then
  coarse-graining caps the graph at MAX_ATOMS and hence at diameter about 12.
  The quotient graph replicates combinatorially with no atoms.
- **`metal_oxo_deep_dive` is not a path inside the repository.** It is the local
  folder containing `.git`; the repository root holds `website/`, `code/spectrum_pipeline/`
  and so on directly.

## Conventions

- **The website is built, not hand-edited.** Edit
  `website/_build/fragments/*.html` or `_build/content_source.html`, then run
  `python website/_build/build_site.py`. Never edit `website/index.html` and
  the other built pages directly.
- **Tests:** `cd website/tests && node test_*.js`. They load the real pages in
  jsdom and assert on computed output, because this site's typical failure is a
  silently blank panel rather than an error.
- **CI** (`.github/workflows/pages.yml`) runs the suites and a Python smoke test on every
  push and pull request, checks that the committed pages equal a fresh build, and on `main`
  deploys `website/` to GitHub Pages (repository setting: Pages source = GitHub Actions).
- **Two independent implementations** (Python in `code/spectrum_pipeline/`, JavaScript in
  `website/`) were written from the same specification. Where they disagree,
  one of them is wrong. Keep both.

## House style

State each claim with its evidence and its limits. Withdrawn claims are
documented on the site, not deleted. Do not describe a motivation as a result.
If a number is not converged, say so. Write in plain, formal English: avoid
rhetorical inversions, sentence fragments used for effect, aphorisms and heavy
use of dashes.

## Outstanding work

The open items, with owners, are listed on the website Team page (Completion section) and in the
root README under "Future work".

## Cell deformation (Phase 1b) and surface energy (Phase 4)
- `code/morphology/mofmorph/deform.py` changes the lattice (a, b, c, angles) with atoms at fixed fractional coordinates; `faces.enumerate_faces(..., absence_ops=)` keeps the ORIGINAL space-group operations for the absence test (Prop. 14) while families come from the surviving isometric subgroup (Prop. 15). Box law and exact box criterion: Prop. 16. BFDH uses the 40 largest-d_eff families (10 can leave a strongly anisotropic shape unbounded).
- `website/mof_deform.js` is the browser version (orthogonal cells only) and must agree with `results/deform_results.json`; `tests/test_morph_pages.js` compares all 52 stretched cases. Page `deform.html` is built from `_build/fragments/deform.before.html`, written by `_build/build_deform_fragment.py`.
- `mofmorph/forcefield.py` (UFF Lennard-Jones plus a flat bond energy, unrelaxed, no electrostatics) gives the Phase 4 cleavage energies; page `surface_energy.html` is written by `_build/build_phase4_fragment.py`. Regenerate both fragments, then `build_site.py`, after rerunning `run_deform.py` / `run_phase4.py`.
- `assets/study.css` (loaded last; replaced `academic.css` on 2026-11-11) gives the course-notes look: a contents rail grouped into parts, Source Serif 4 and Atkinson Hyperlegible bundled in `assets/fonts/` (OFL), a highlighter marking the current page and section. The site defaults to light.

## Experiment, CHGNet and the review of 2026-10-14
- Page `experiment.html` is written by `_build/build_experiment_fragment.py` from `code/morphology/results/{chgnet_cleavage_results,slab_pieces,slab_options,bond_sensitivity,core_results}.json`, the CHGNet zips in `code/morphology/data/chgnet_runs/`, and `data/experimental_morphology/{dataset/experimental_morphology.csv,compare/comparison.csv}`. Order to regenerate: `slab_check.py`, `run_chgnet_cleavage.py`, `slab_options_check.py` (needs pymatgen), `run_bond_sensitivity.py`, `run_core.py`, `figs_experiment.py`, `compare/compare_with_project.py`, the fragment builder, `build_site.py`. `tests/test_morph_pages.js` checks the page against the JSON; `code/morphology/tests_review.py` checks the new Python.
- `data/experimental_morphology/` (Rohith) is the experimental dataset: build with `dataset/build_dataset.py`. Sources with `access: unverified` go to `experimental_morphology_unverified.csv`, never into the benchmark. Paper PDFs are not in the repository.
- CHGNet notebook (Keerthi): each slab gives only gamma_top + gamma_bottom, so individual gammas were underdetermined for every facet. `chgnet_post.py` uses the cleavage energy min p/2, an UPPER bound on the lowest termination energy; for F-43m UiO-66 the + and - {111}/{311} halves cannot be separated. Do not present it as a fitted surface energy.
- Most CHGNet slabs cut through linkers (loose H, O, CH, C2H2; CO2 released on relaxation). Dropping them changes no shape. Slabs are 15-30 A, not thickness-converged. Symmetric-as-cut slabs exist but are high-energy terminations (1.4-9x the bound), so symmetric slabs do not fix the problem.
- The Phase 4 MOF-5 cube depends on the flat 70 kcal/mol bond cost: at 0.5x / 0.25x metal-ligand cost it becomes a truncated cube / truncated octahedron. HKUST-1 and UiO-66 shapes do not change. Quote the MOF-5 cube only with this caveat. The decisive check is `code/morphology/DFT_CHECK_PLAN.md`.
- Fixed: `hybrid.uff_gammas` dropped all H atoms when `structure.load` found the symmetry only without H (ZIF-8 {111} came out 0.312 instead of 0.619 J/m2). `hybrid.atoms_for_energy` now rebuilds the full cell. Never compute energies on `Crystal.numbers` directly when `used_hydrogen` is False.
- The BFDH x Wulff hybrid has one free weight w; with four MOFs, a best w is fitted to the test set. Show it at a fixed w, never rank it.
- `study.css` (formerly `academic.css`) has `.with-toc > *{min-width:0}` and `html{overflow-x:clip}`: wide tables and hidden glossary pop-ups had made every page scroll sideways.

## Bridge to the spectrum work, Hybrid page and Mistakes page (2026-10-16)
- New pages: `hybrid.html` (BFDH x Wulff blend, from `results/hybrid_results.json` via `_build/build_hybrid_fragment.py`), `bridge.html` (purpose of changing shape; first half of the project; spectrum-vs-shape test, via `_build/build_bridge_fragment.py`), `lessons.html` (17 mistakes, plain + technical, via `_build/build_lessons_fragment.py`). `tests/test_bridge_pages.js` checks every table number against the JSON files.
- `code/spectrum_pipeline/code_19_spectrum_vs_shape.py` (outputs `data/spectrum_descriptors/size_scaling/spectrum_vs_shape_{MOF5,ZIF8}.json`, figure by `make_spectrum_vs_shape_figure.py`): the quotient graph tiled WITHOUT wrap-around in a box. MOF-5 at 64 cells (2048 blocks): cube 1.722, slab 8x4x2 1.626, plate 8x8x1 1.591, rod 16x2x2 1.410 (seed sd <= 0.009); plates/rods lie 0.2-0.7 BELOW the cube size trend at their own diameter, so shape matters beyond diameter. One structure, boxes only, one parameter set. ZIF-8 is NOT used: its block graph is disconnected (34-238 components), cause not investigated. HKUST-1 and UiO-66 files are primitive cells and were not cut.
- Regenerate order: `code_19` (both structures), `make_spectrum_vs_shape_figure.py`, the three `build_*_fragment.py` scripts, `build_site.py`.
- Team page: dataset is 134 records / 35 papers / 12 MOFs (it said 104/28/14).

## Spectrum <-> shape relation, run by P. M. Radha Krishna (2026-10-16)
- Folder `code/spectrum_shape_relation/` (README there): `particle_graph_tools.py`, `run_01..03_*.py`, `make_figures_*.py`, `check_*.py` (15 checks), `make_notebook_*.py` -> `Spectrum_Shape_Relation.ipynb`, `make_colab_bundle_*.py`; the CoRE MOF CIFs are read from `data/structures/core_mof_2019/`. Results in `results/` came from P. M. Radha Krishna's Colab run (16 Oct 2026, RECOMPUTE=True, 15/15 checks); `results/RUN_REPORT_spectrum_shape_relation.md` is its printed output.
- Findings: (1) MOF-5 at 64 cells: cube 1.722 > slab 1.626 > plate 1.591 > rod 1.410, below the cube trend at own diameter; identical to code_19. (2) Compact predicted shapes (BFDH, blend, UFF Wulff, CHGNet, cube, octahedron, rhombic dodecahedron) at ~2000/~4000 blocks are within -0.044..+0.050 of the cube trend in ln N, the size of the trend's own scatter (0.043): NOT separated. Equal-D comparison is misleading (pcu graph distance ~ L1, octahedron has small D). (3) 55 CoRE MOFs: raw rho(width, BFDH aspect) +0.50, with ln(node count) held fixed +0.001 (p 0.99): periodic delta-alpha carries no shape information beyond size.
- Pages: `bridge.html` ("Why Shape": purpose, first half, what the halves share) and `relation.html` ("Spectrum <-> Shape", from `_build/build_relation_fragment.py`, reads only `spectrum_shape_relation/results/*.json`). Every result block has a `<p class="provenance">` "Produced by" line naming the notebook. `tests/test_bridge_pages.js` checks the page against the JSON.
- `journey.html` ("How We Got Here", from `_build/build_journey_fragment.py`): the project in 12 stages (papers read, work done, code/notebooks, outputs, mistakes linked to `lessons.html` anchors, corrections, "why this and not something else"), open work and built-but-unused items. `tests/test_bridge_pages.js` checks its structure and that every mistake link resolves. References [9] note updated: the 61 CoRE CIFs were obtained.
- `learn_energy.html` ("Learn 2", fragment `_build/fragments/learn_energy.before.html`, figures by `_build/make_learn_energy_figures.py`): just-enough teaching of surface/cleavage energy, terminations and slabs, relaxation, force field vs CHGNet vs DFT, equilibrium vs growth shapes, the blend and overfitting, Spearman/permutation/bootstrap/partial correlation (example from the 2026-10-16 relation run), torus vs finite particle and taxicab distance, hydrogen and symmetry, software tools. 12 new glossary terms in a new 'Energies' group (added to the order list in `assets/glossary.js`). `tests/test_bridge_pages.js` checks every new term is taught on the page.

## Dimension profile of crystal particles (Test 4, 2026-10-25)
- `code/spectrum_shape_relation/run_04_dimension_profile_of_crystal_particles.py` -> `results/04_dimension_profile_MOF5.json`, figure `04_dimension_profile_MOF5.png`; step 4 of the notebook; checks 16-21 of `check_spectrum_shape_relation.py` (21 in all). Run directly, not through a notebook run; about one minute.
- Method: cluster growing (Song, Havlin and Makse 2005). M(r) = mean blocks within graph distance r of 64 random centres, 5 seeds; d(r) by central differences of ln M vs ln r; read-outs d at the half-mass radius and r_half/D (D = largest distance found, a lower bound on the diameter; r_half integer, so r_half/D moves in steps of 1/D).
- Calibration is essential: a finite graph never reaches 1, 2, 3. Path (4001), square grid 121^2, cubic grid 41^3 give peaks 0.99, 1.83, 2.64 and d(r_half) 0.83, 1.40, 1.78. The first draft blamed linkers for d < 3; wrong, the cubic grid has none.
- Findings: MOF-5 boxes of ~1000 cells, d(r_half): cube 1.80 (3D ref 1.78), slab 1.55, plate 1.41 (2D ref 1.40), rod 0.94 (1D ref 0.83). r_half/D at ~4000 / ~8000 blocks: cube and UFF Wulff 0.37/0.36, rhombic dodecahedron 0.44/0.44, blend 0.42/0.46, BFDH 0.51/0.51, CHGNet 0.54/0.52, octahedron 0.56/0.53; UFF < blend < BFDH by >= 3.6 seed sd at both sizes.
- Claim limits: identifies a shape from a particle graph; predicts nothing about which shape grows. One MOF; centroid-inside rule; at most 2.5% of blocks detached at corners (largest piece used).

## Morphology map and the steps 1–8 check (2026-11-10, added to the repository 2026-11-12)

- Code: `code/morphology/morphology_map/` and `code/morphology/steps1_8_check/` (READMEs inside). Page: `website/morphology_map.html`, written by `website/_build/build_map_fragment.py` from the result files.
- The cubic map: the Wulff shape of a crystal bounded by {100}, {110}, {111} depends only on x = γ110/γ100 and y = γ111/γ100. Cube y ≥ √3 and x ≥ √2; cuboctahedron the line y = 2/√3; octahedron y ≤ 1/√3 and x ≥ √(3/2)·y; rhombic dodecahedron x ≤ 1/√2 and y ≥ √(3/2)·x.
- Quotable: all 6 lab series that change shape on the map move monotonically (joint chance 2.7e-4 if random; `series_results.json`). Leave-one-paper-out dominant face, 82 records, 25 papers: structure only (M2) 57 % overall, 86 % additive-free, 36 % with additive; additive as a label (M3) 15 % with additive (`condition_model_results.json`). r½/D monotone along both map axes, MOF-5, 3 seeds (`dimension_along_map.json`).
- Steps 1–8 pipeline: ZIF-8 matches the lab in static and relaxed modes; HKUST-1 stops at a truncated octahedron; UiO-66 and Mg-MOF-74 do not match. Relaxation lowers γ by 60 % to almost 100 %, so face order is fragile until a DFT check. K3 and K11 fixed; K1, K2, K4–K10 open (`morphology_map.html#map-steps`). The HKUST-1 {111} relaxed value is in `results_full_fixed/one_face_HKUST-1_111.log`.
- `modulator_caps.py` is a first, unrelaxed attempt; its UiO-66 numbers are not physical. Do not quote them as results.
- `model_points.py` now also writes the exact shape and area fractions of each point (previously added by hand); rerunning it reproduces `model_points.json` exactly.

## Reproducibility audit (2026-11-12)

- Every Python file was rerun from the file-system root. Results that regenerate exactly: all morphology `results/*.json`, `scaling_regimes.json`, `convergence_sweep.json` widths and slopes, `full_band_*_cg.json` widths (r = +0.690, +0.716 unchanged), `size_strata.json`, `slope_sweep_*.json`, `topological_diversity.json` (now with repository-relative paths), `subband_explain_*.json`, the spectrum–shape `run_01`–`run_04` results, the morphology map results, and the steps 1–8 quick run.
- The capped analyses (`code_14`, `code_15`, `code_16`) ran on the 34 hMOF and 20 CoRE MOF CIFs on disk on 15 September. With all 138 CIFs now in the repository they picked a different sample (CoRE slope mean 0.812 instead of 0.871). They now read `size_scaling/capped_pool_hmof.txt` and `capped_pool_core.txt` by default and reproduce their committed results exactly; `--all` uses every CIF.
- `code_16` looked for the four demonstration CIFs in the current folder and silently left them out when run from elsewhere; fixed.
- `code_18` read MOFX-DB metadata from an untracked `.cache/`; a trimmed copy is now in `data/spectrum_descriptors/mofxdb_metadata/`.
- Not deterministic: `r2_linearity_mean` (the free-intercept fit-quality diagnostic of `code_12.spectrum`) changes between runs, by up to 0.3 for single records, while the widths are identical to 1e-4. No quoted number or conclusion uses it. Do not quote it without fixing the cause first.
- `modulator_caps.py` (CHGNet, static) reproduces to within 0.003 eV per site.


## Any-lattice BFDH (12 November 2026)

- The CIF to Shape page now has an "Any Lattice" section (`website/mof_general_shape.js`, Python
  reference `code/morphology/run_general_shape.py`, check `website/tests/test_general_shape.js`).
  Symmetry is found from the atoms at 0.05 Å in both (spglib in Python; a direct search over the
  rotations allowed by the cell in the browser).
- On their files, Mg-MOF-74, MIL-53(Cr) lt, MIL-47 and MIL-88A (open) give rods along the chain or
  channel axis; MIL-88A (dry), ZIF-7 and MOF-5 give compact crystals. RASPA2 survey (93 readable MOF
  files): 27 rods, 65 compact, 1 plate; 16 files are stored without exact symmetry and are flagged.
- Fixed on the way: the cubic steps read only the atoms listed in a CIF, so a file that lists the
  asymmetric unit with symmetry operations (for example RASPA2 `Cu-BTC.cif`) was reported as "not
  cubic". The page now expands the atoms by the listed operations first.
- Known limitation: `mofmorph.faces.plain()` sorts the indices of a family label, which is right for
  cubic families but merges different families in a non-cubic cell (for example (100) and (001)).
  `run_general_shape.py` therefore labels families by their own indices.

## Ten MOFs, steering, gas access, the Shape advisor and the audit (13 November 2026)

- Benchmark (`code/morphology/run_benchmark_mofs.py`): ten MOFs, eight with structure files (MOF-5,
  HKUST-1, UiO-66, ZIF-8, Mg-MOF-74, IRMOF-3, IRMOF-8 from RASPA2, ZIF-67 built from ZIF-8 by Zn → Co),
  two scored with stand-ins and reported separately. Structure files and caveats in
  `data/structures/benchmark/README.md`. IRMOF-8's file keeps only P2₁/c (ordered naphthalenes); IRMOF-3 is
  P1 with the F-centring only.
- **Quote MOFs, not records.** The structure-only model makes one prediction per MOF. Additive-free: 32
  records = 5 MOFs, 13 papers, right for 4 of 5 (UiO-66 wrong); paper bootstrap 73–97 %. The MOFs added
  after the model was fixed (the clean test) have only one additive-free face record (IRMOF-3, right);
  with additives they are right in 1 of 7. Mg-MOF-74: BFDH rod, 9 of 10 laboratory crystals elongated.
  `evidence_units` and `additive_free_judgement_calls` in `benchmark_mofs.json`.
- The "UFF" surface energy is 93–98 % bond count (every cut bond 70 kcal/mol); stated on the Surface
  energy page since 13 November.
- Steering (`run_shape_steering.py`): percentages are relative to bond-count energies, not binding
  energies; additive classes with fewer than 3 records are examples, not effects.
- Gas access (`run_shape_adsorption.py`): open fraction at the minimum-energy termination, probes 1.65 /
  1.82 Å, L = V/A. Geometric indicators only; whether an open point connects to the pore network is not
  tested (Zeo++ not installable here).
- Audit: `docs/audit/2026-11-13_phase_A_multidisciplinary_audit.md`. Part I is closed by team decision
  and not reworked; one finding about it is recorded there for preparation only.

## Negative surface energies in the team notebook of 14 November (15 November 2026)

Everything is in `code/morphology/steps1_8_check/nb_2026-11-14/` (README there); the explanation is on the page *ML energies and water*.

- **Six negative relaxed γ.** Mg-MOF-74 {2̅10} (−0.0135 J/m²), MIL-47 {100} (−0.021), Cd3BTB2 {010} (−0.008), and ZnBDC {010}, {001} and {011} (−0.030, −0.024, −0.035).
- **Reproduction.** All 118 slabs of the 16 relaxed MOFs were rebuilt with the notebook's own module (atom counts identical; static γ within 0.0005 J/m²), and five negative slabs were relaxed again with the same results (the Cd3BTB2 rerun gives −0.009).
- **Cause 1: the water reference.** μ_H₂O was set to a free molecule at 0 K. With γ(Δμ) = γ₀K − nΔμ/2A and Δμ from NIST-JANAF and CODATA (vapour 298 K −0.481 eV; liquid 298 K −0.5695 eV; 400 K −0.686 eV), none of the 109 relaxed slabs is negative at any realistic condition. The main face changes with Δμ for several MOFs, so the water condition must always be stated.
- **Cause 2: K3 and K11 were missing** from this notebook version (they were restored). With them, the ZnBDC {001} static γ falls from 2.297 to 0.663, while the relaxed γ stays close to zero at Δμ = 0 (−0.028). The water reference is therefore the cause of the negative relaxed values, not the missing fixes.
- **Cause 3: K12.** Two protons were put on a bridging O in 26 of 118 slabs. During relaxation the split caps recombine into H₂O bound to the metal, and occasionally a free molecule.
- **Also fixed:**
  - K1: exact shape names; 14 of 14 test ratios correct.
  - K2: metals sharing a linker O form one unit. The Mg–O rod is found, but the static Mg-MOF-74 shape is still a block.
  - K4: the UiO-66 reference shape (cube without additives).
  - GNN labels: moved to a stated Δμ; labels ≤ 0 are dropped.
- **Corrected notebook for the GPU session:** `MOF_Wulff_steps1_8_plus_GNN_corrected.ipynb`.
- **Not done here.** The relaxed rerun of all slabs and the GNN cross-validation with corrected labels need a GPU or many CPU hours. No DFT check has been made.
- **All relaxations finished (15 November, afternoon).** With every fix applied and water still at Δμ = 0, the relaxed γ is still negative for ZnBDC {001} (−0.028) and {011} (−0.042), MIL-47 {100} (−0.024) and Mg-MOF-74 {2̅10} (−0.012). Cd3BTB2 {010} becomes positive (+0.126): for Cd3BTB2 the capping error, not only the water reference, made γ negative. Every bare (uncapped) slab relaxes to a positive γ (0.15–0.46 J/m²). All of them are positive at liquid-water Δμ. Results: `nb_2026-11-14/results/relax_cases.json`.
- **Corrected notebook on a Colab GPU (15 November, run by a team member).** It relaxed 97 slabs of 16 MOFs (87 converged) at liquid-water Δμ. The three slabs still negative at Δμ = 0 (MIL-47 {100}, ZnBDC {001} and {011}) are identical to our CPU values, and none is negative at liquid water. Shapes: ZIF-8 rhombic dodecahedron; HKUST-1 mainly {111}; Mg-MOF-74 a hexagonal rod along c ({2̅10} 75 %, {101} 25 %), matching the laboratory habit for the first time, because the Mg–O rod is kept whole; UiO-66 truncated octahedron (still the miss). GNN cross-validation with corrected labels: MAE 0.159 J/m², against 0.085 for the broken-bond line and 0.074 for rescaled static CHGNet. Files: `nb_2026-11-14/colab_run_2026-11-15/`.
- **K5–K10 fixed in the corrected notebook (15 November, after the GPU run).**
  - K5: UiO-66 input with the Zr₆O₄(OH)₄ node (`website/UiO-66.cif`, embedded in the notebook; F-43m).
  - K6: an open Wulff shape is named open, not a rod.
  - K7: faces are ranked by d/n with exact systematic absences from the space-group operations. The kept faces of the four benchmark MOFs are unchanged.
  - K8: the MACE rank correlation is also computed over all slabs.
  - K9: DFT slab inputs are turned so the normal lies along z, with the surface dipole correction and a stated ferromagnetic multiplicity (Cu²⁺: one unpaired electron per Cu).
  - K10: a cell checks ZIF-8 {110} at 15, 22 and 30 Å.
  - Tested end to end in quick mode (UiO-66, no errors). The numbers need one more GPU run.
- **Final GPU run with all fixes (v2, 15 November, completed on a team laptop).** 98 slabs relaxed (85 converged); six are negative at Δμ = 0 and none at liquid water. Shapes are unchanged from v1: ZIF-8 {110}; HKUST-1 {111} 66 %; Mg-MOF-74 a rod ({2̅10} 77 %); UiO-66 {111} 81 %, still the miss even with the hydroxylated input. Thickness check: ZIF-8 {110} at 24 and 36 Å gives γ = 0.0565 and 0.0527 J/m² at liquid water. MACE re-scoring: rank correlation 0.94–1.00 over all slabs. GNN MAE 0.131 J/m², against 0.088 (broken-bond line) and 0.084 (rescaled static). Files: `colab_run_2026-11-15/` (v1 kept in `colab_run_2026-11-15_v1/`). The report and slides use these numbers.

## 16 November 2026: team notebook v4 (morphology spectrum)

- Final team code: `code/morphology/steps1_8_check/nb_2026-11-15_v4_isha/MOF_Wulff_steps1-8_plus_GNN_v4.ipynb` (kept exactly as received). It is the 14 Nov notebook plus `morphspec.py` (cells 14–14c) and `wulff(bounded=)`; it does not contain the 15 Nov corrections. The owner will decide with the team whether to merge (`docs/v4_vs_corrected.md`; proposal notebook in `merge_proposal/`).
- `morphspec.run_self_tests()`: 20/20 with v4 modules; 22/22 with corrected modules + four CIFs.
- Spectrum on corrected energies at liquid water: ZIF-8, Mg-MOF-74 distance 0; HKUST-1 octahedron 37.2 %; UiO-66 octahedron 19.7 %, cube 80.4 % (UiO-66 additive-free records: cube ×2, needle ×1).
- New review deck in the college format: `docs/presentation/review_2026-11-16/` (`presentation.tex`/`.pdf`, `G070_Phase2_Review.pptx` from `make_pptx.js`, `presentation_notes.md`).

## Energy-model decisions (record, December 2026)
Dates from the repository history (`git log -S`) and from the team's meetings with the guide, Dr. T. Ramraj.
- 25 Oct 2026 (commit 061910c): CHGNet enters the pipeline as the energy model: a published universal potential
  (Deng et al. 2023) that runs on a free GPU, where slab DFT needs an HPC cluster the team does not have.
- 12 Nov 2026 (commit 26e8344): MACE-MP-0 added as a check on the four benchmarks (face order, forces).
- 25 Nov 2026, meeting with the guide: continue with CHGNet and MACE; DFT needs an HPC lab; the accuracy limits are accepted.
- Dec 2026, meeting with the guide: DFT is too big to run widely; use AI tools, tune them for the most accurate results
  possible, and show how far DFT was minimised.
- 7 Dec 2026 (commit 3d216e9): uMOF (preprint arXiv 2608.28100, August 2026) first appears in the project.
- 15 Dec 2026: second-model check (uMOF-MH, MACE-MP-0 against CHGNet; all against uMOF's DFT on our MOFs), run by the
  team on Kaggle: `code/morphology/rescoring/`, results in `data/second_model_check/`.
- 16 Dec 2026: laboratory MOFs and the 12 missing-metal MOFs re-scored; uMOF-MH matches the laboratory exactly as often as
  CHGNet (3 of 3 well-documented MOFs, 2 of 4 weaker cases) and is far closer to DFT. Proposed to the guide: make uMOF-MH
  the main energy model and re-relax with it.
- 18 Dec 2026: the team chose uMOF-MH as the main energy model. Next: relax the slabs with it (timing test on the four
  benchmarks, then all 200), then report the headline numbers again.
- Why CHGNet first, although uMOF has DFT on our MOFs: the shapes need surface (slab) energies, and no slab DFT is
  possible without a cluster; uMOF holds DFT for bulk crystals only, so it gives a model (uMOF-MH) and a test of the
  models, not face energies. It was also found late (7 Dec, after the screen). We ran no DFT for the model test: the
  DFT is the uMOF authors'. The fair figure is on the 118 copies uMOF-MH did not train on: force error 0.040 against
  0.302 eV/A for CHGNet (about 7.7 times closer), bulk only.
