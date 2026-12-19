# Handout: team G070 project, from 19 December 2026

**To whoever continues this work.** Rohith (team G070) hands this file over with no other instructions. This file is
the full brief: read it to the end before you do anything. Then reply to Rohith with:
1. a short summary of what you understood;
2. the first three things you will do;
3. any input in section 6 that you do not have yet.

Then start with section 5, task 0: the team runs that nobody has done yet.

If anything here is wrong (a number, a path, a step), say so with evidence and correct it. Don't follow this file
blindly.

---

## 1. The project in five sentences

- **Course and team:** 23CSE498 Project Phase II, team **G070** (Radha Krishna, Isha, Keerthi, Kshitij, Rohith), guide
  **Dr. T. Ramraj**, Amrita Vishwa Vidyapeetham, Coimbatore.
- **The question:** can a computer predict the shape a metal–organic framework (MOF) crystal grows into, starting from
  its CIF file?
- **The method:** find the building blocks; list the crystal faces the symmetry allows; cut each face as a slab and seal
  the cut with water; price each face's surface energy with a machine-learned energy model; build the shape with the
  Wulff construction (cheap faces become large).
- **The scale:** 200 MOFs from the QMOF database were screened. 171 got a named shape. The other 29 are: 21 undefined,
  5 failed runs and 3 with another result.
- **The energy model:** the team chose **uMOF-MH** on 18 December 2026, replacing CHGNet. On the bulk copies uMOF-MH
  never trained on, it is about 7.7 times closer to DFT (force error 0.040 against 0.302 eV/Å). That comparison used
  DFT published by the uMOF authors; the team ran none.

## 2. Where everything is

- **GitHub:** `https://github.com/Radha-Krishna-19/fyp`. Branch **`main`**.
  - Never delete `main` or `extended-morphology-work`.
- **Live website:** `https://radha-krishna-19.github.io/fyp/`. It is rebuilt by `.github/workflows/pages.yml` on every
  push to `main`.
- **Read first, in this order:**
  1. `PROJECT_MAP.md`;
  2. `docs/project_notes.md`, the decision record; the newest entries are at the end of the energy-model section;
  3. `website/future_plan.html`, the status page: what is done, what is checked and what is not;
  4. `website/evidence.html`, which holds evidence entries E1 to E48. Every claim on the site cites one.
- **Code you will touch:**
  - `code/morphology/rerelax/`: the uMOF-MH re-relax notebook, its plan and its control tests (see its README);
  - `code/morphology/rescoring/`: the earlier second-model check (uMOF-MH energies on CHGNet atom positions);
  - `code/dft_pieces/`: the ZIF-8 broken-bond test (`umof_bond_test_kaggle.ipynb`);
  - `data/experimental_morphology/lab_search_2026-12/`: the 5 blind laboratory-shape search sheets.
  - `data/kaggle_inputs/`: the uMOF-MH model and the relaxed-slab packs the Kaggle notebooks download (see its README).
- **Paper:**
  - current version: `docs/paper/G070_paper_5_final_screen.pdf`;
  - LaTeX source: `docs/paper/sources/G070_paper_5_latex_for_Overleaf.zip`;
  - notes: `docs/paper/README.md`.
- **Poster:** the last version, `docs/poster/G070_Poster_A3_v5.pdf` (November 2026, before the 200-MOF screen). There is
  no source file for it; rebuild it.

**Setup.** Clone into a folder on Rohith's computer:

```
git clone https://github.com/Radha-Krishna-19/fyp.git
cd fyp
git checkout -b rohith-work
```

You also need:
- Python 3.11. GitHub's build uses 3.11, so generator code must stay 3.11-compatible: no nested same-quote f-strings
  and no backslashes inside f-string expressions. Install with `pip install -r requirements.txt`.
- Node 22.
- The test packages: `cd website/tests && npm install`.

## 3. Rules (from Radha Krishna, the repository owner). Follow every one, exactly.

These are Radha Krishna's standing rules for this project. They apply to you even though you work for Rohith: the
work comes back to Radha Krishna and is rejected if it breaks one.

**A. How to talk to Rohith (and to anyone on the team)**
1. **Every time Rohith writes:** first answer his questions, then say what you are going to do, and only then do it.
   This is the most important rule.
2. **Before any significant or non-obvious change** (code, files, a page's design, a number on the site, the paper),
   say what you will change and wait for his "ok". Simple, obvious fixes (a clear bug, a small layout slip he pointed
   out) are done straight away and reported.
3. **Before anything irreversible** (deleting files or branches, overwriting results, starting a long run), ask first.
4. **Be direct and decisive.** Give one concrete recommendation with its honest trade-offs, not a list of hedged
   options.
5. **Don't agree for the sake of it.** If something asked for is wrong, unsupported or a bad idea, say so plainly,
   with the reason and the evidence.
6. **Explain simply.** Use pictures, step-by-step dry runs, real-world analogies and "what happens next?" questions,
   and build up difficulty gradually. No long theory. When something is confusing, make it simpler, not longer.
7. **Keep numbers few and clear.** Never throw several counts at someone without saying what each one is; see "The
   numbers" in section 4.
8. **Commands** go in plain code blocks that can be copied, never inside cards or widgets.
9. **Finished work only.** Everything delivered must be polished, complete and checked, not a rough draft.
10. **Never assume. Verify.** Check a fact in the repository or the result files before stating it. If you could not
    check it, say so.

**B. The science**

11. No assumptions. Every number on the site, in the paper and on the poster traces back to a script or notebook in
    the repository and its result file, and says which one produced it. A claim with no evidence is removed, not
    softened.
12. Every step, notebook, method and choice states its **purpose** and **why it was chosen over the alternatives**, as
    a review panel would ask.
13. Never invent a value, result, reference or validation. If something was not checked, say it was not checked. The
    team ran no DFT for the model comparison: that DFT was published by the uMOF authors. Say so wherever it comes up.
14. Every calculation exists as real code in the repository, with detailed file names and detailed comments. Nothing
    is computed only in a scratch space.
15. Every fix comes with proof: a test or a saved check result in the repository.
16. **Don't waste compute.** Anything that needs a GPU goes to the team as a Kaggle notebook. Rules for notebooks:
    - GPU T4 x2;
    - the notebook refuses to run without a GPU;
    - it saves every result to files and a zip (the team cannot send screenshots);
    - runs are short: the team cannot afford runs of many days, so ask before proposing anything longer than a few
      hours.
17. Name results honestly:
    - say "lowest-energy face" or "largest face", whichever it is (they are not the same);
    - say "bulk crystals" when that is all that was checked;
    - quote the fair figure (copies a model was not trained on), not the flattering one.

**C. The website** (`https://radha-krishna-19.github.io/fyp/`)

18. **Never edit built pages** (`website/*.html`) by hand.
    - Edit `website/_build/fragments/*.before.html`, the `website/_build/build_*.py` generators or the JS/CSS
      sources.
    - Generated fragments (explain, journey, lessons and others) are rebuilt by running their own builder first.
    - Then run `python website/_build/build_site.py`.
    - GitHub builds with **Python 3.11**: no nested same-quote f-strings, and no backslashes inside f-string
      expressions.
19. **The site is for learning: easy to follow, and fully technical.** A newcomer must follow every sentence, picture,
    chart and the point of each section without searching the web, and a specialist on the review panel must find
    nothing missing or hand-waved. Write each section in layers, in this order:
    1. **The point** in one plain sentence ("Cheap faces grow large").
    2. **An everyday picture**: an analogy, a diagram or an interactive figure that shows it.
    3. **The full technical detail**: the equation with every symbol defined, the settings (model, fmax, steps,
       water reference), the numbers with units, and the assumptions.
    4. **The evidence**: a link to the evidence entry and a "Source:" line naming the script or notebook and its
       result file.
    5. **The limits**: what this does not show, the alternatives that were considered and why they were not chosen,
       and what result would change the conclusion.

    Further rules for the writing:
    - Every term is defined where it first appears or in the glossary (`website/_build/fragments/glossary.before.html`).
    - Every chart has labelled axes with units.
    - Every image is registered in `website/_build/figure_sources.py`; the tests fail otherwise.
    - Say each thing once and link to it elsewhere; no repetition between pages.
    - No hype words, no placeholders, no "coming soon": a page shows finished, real results or says plainly what is
      not done yet.
20. **Team credit.**
    - Team member names appear only on the Overview page.
    - Work and future plans are always credited to "the team", never to one person.
21. **The visual standard is high on every page.** Never plain or bland. Use rich colour and accents, purposeful
    motion and transitions, and a design drawn from the content. No decorative filler, no generic stock look. When
    changing a page, build on its existing design; never replace it with something plainer.
22. **Every claim is backed, and the backing is kept.**
    - Every claim on the site links to its evidence entry (`website/evidence.html`, E1–E48 and any you add).
    - A new result gets a new entry in `website/_build/evidence_data.py` saying:
      - what was run;
      - the producing script or notebook;
      - the input;
      - the result file;
      - the date;
      - how it was checked.
    - The result files themselves are committed to the repository (they are the backup), never only described.
    - Numbers on pages are **computed by the page builders from the result files**, never typed in by hand, so they
      cannot drift. Add a test that each new headline number equals its result file (see
      `website/tests/test_new_pages.js` and `test_evidence.js` for the pattern).
    - The same standard holds for the paper and the poster: every number traces to a result file in the repository.
23. **Before handing back,** run:
    - `cd website/tests && node run_all_tests.js`: all suites must pass (19 at the time of writing);
    - an accessibility check (axe-core, WCAG 2.1 AA) on every changed page, in light and dark themes, at desktop and
      phone widths;
    - a look at each changed page at both widths.

**D. The repository** (`https://github.com/Radha-Krishna-19/fyp`)

24. **Credit only the team.** Files, comments, commit messages, the site and the paper name no tool as an author or
    helper, and carry no `Co-Authored-By` lines. Commits are authored by the person doing the work:
    `git config user.name "Rohith Abhinav Sai Komal Gullolla"`.
25. **Never push.** Rohith cannot push to GitHub, and only Radha Krishna pushes. Work stays on the local
    `rohith-work` branch and comes back as patches (section 7).
26. **Never delete** the branches `main` or `extended-morphology-work`.
27. **Don't restructure** folders or move existing files unless Radha Krishna asks.

## 4. Where things stand on 19 December 2026

| Item | State |
|---|---|
| uMOF-MH chosen as main model | Done, recorded in `docs/project_notes.md` and the status page. |
| uMOF-MH energies on CHGNet atom positions (all 195 + extras) | Done: `code/morphology/rescoring/`, evidence E43–E45. |
| Re-relax with uMOF-MH, **7 laboratory MOFs only** | **Being run by Radha Krishna** on Kaggle (19 December; a first attempt ran without a GPU and was stopped). The full 222-MOF run was **dropped**: too much compute for the team. |
| Broken-bond test, uMOF-MH against r2SCAN-D4 DFT | Notebook ready, **not run yet**. |
| Laboratory-shape search (blind sheets, 5 × 40 MOFs) | Sheets ready, **not filled yet**. |
| DFT on the 42 MOFs where the models disagree | **Dropped** from this phase (days of compute); written up as future work. |
| Poster v6, paper v6 | Not started (waiting on the results above). |

**The numbers, simply.** There are three groups of MOFs; every count comes from them.
- **The screen: 200 MOFs** from the QMOF database. 171 have a named shape; 29 don't (21 undefined, 5 failed, 3 other).
- **The famous MOFs: 16**, run on 15 November, not part of the 200. **7 of them are the "laboratory MOFs"** (ZIF-8,
  HKUST-1, UiO-66, Mg-MOF-74, IRMOF-1, MIL-88B, MIL-47), the only ones with real crystal shapes to compare against.
- **The extra-metal MOFs: 12**, added so every metal in the database is covered.
- So 222 in the re-relax plan = 194 of the screen (6 had no slabs) + 16 + 12. Use these words, not bare numbers.

**Already known from the re-relax:** a CPU run cancelled at Kaggle's 12-hour limit (it had no GPU) finished HKUST-1.
With uMOF-MH also placing the atoms, it is still "mixed, mostly {111}", the same as before. That result was not saved
to a file, so the 7-MOF run must repeat it.

## 5. Tasks, in order

### Task 0: get the three team jobs done (first, because everything else waits on them)

None of these has been done yet. Job A is being run by Radha Krishna (below); for jobs B and C, you prepare each person,
give them the exact steps, answer their questions and collect the outputs. You don't run them yourself. Tell Rohith
who should run job B; job C is for all five. Keep a small table of who has what and what has come back, and show it
to Rohith whenever he asks where things stand.

**Before job A or B can run: Kaggle setup.** Rohith has not set up Kaggle for this project yet. Walk him (and anyone
else who runs a job) through it step by step, one step per message, and wait for him to confirm each step before
the next.

*Step 1: the account.*
1. Sign in at kaggle.com, or create a free account.
2. Verify the phone number: profile picture → Settings → Phone verification. Without it, Kaggle allows neither GPU
   nor Internet in notebooks.
3. Check the GPU hours left this week: Settings → "GPU quota" (about 30 hours a week; job A needs at most 3).

*Step 2: nothing to upload.* The notebooks' inputs are in the repository (`data/kaggle_inputs/`: the uMOF-MH model
and the two packs of relaxed slabs). With Internet on, each notebook downloads what it needs from GitHub by itself.
No Kaggle dataset has to be created or shared. (Kaggle datasets with the same files still work if someone has them.)

*Step 3: check before the long run.* After setting GPU T4 x2 and Internet On, run only the
first cell (the play button beside it). It must print:
- "GPUs: 2" (or 1);
- a path ending in `uMOF-MH.model` (the download takes about a minute the first time);
- two or more `index.json` paths;
- about 220 "MOFs available" (the last run printed 223).

If any line is missing, check that Internet is on and the GPU is set. Only then Save Version → Save & Run All (Commit).

**Job A: re-relax the 7 laboratory MOFs: Radha Krishna is running it himself** (started 19 December 2026). Don't
hand it out and don't run it. Only:
1. ask Rohith to get the output, **`g070_rerelax_lab7.zip`**, from Radha Krishna when it is ready;
2. when it arrives, go to task 1.

**Job B: the broken-bond test** (30–60 minutes)
1. Import `code/dft_pieces/umof_bond_test_kaggle.ipynb` the same way.
2. No input to add. Accelerator GPU T4 (optional; the DFT part runs on the CPU), Internet On.
3. Save & Run All (Commit) → Output → download **`umof_bond_test.json`** → give it to Rohith.

**Job C: the laboratory-shape search** (reading only, about 5 minutes per MOF)
1. Each person takes their own sheet in `data/experimental_morphology/lab_search_2026-12/`
   (`part1_Radha_Krishna.csv` … `part5_Rohith.csv`) and follows that folder's `README.md`.
2. Explain the two rules in your own words to each person:
   - **don't look up our predictions while searching** (the sheets are blind on purpose);
   - **never guess a shape**: write "no access" or "not shown in the paper" instead.
3. Goal: at least 30 MOFs with a reported shape across the team. Collect the five filled CSVs.

When an output comes back, move straight to the matching task: A → task 1, B → task 2, C → task 3.

### Task 1: check the 7-MOF re-relax and report it

**Input:** `g070_rerelax_lab7.zip` from Rohith. It holds one folder per MOF, each with `result.json`, the relaxed
slabs as CIF files and a Wulff output, plus `summary.json`.

**Why:** the current shapes use uMOF-MH energies on atom positions placed by CHGNet. The panel can ask whether the
shapes change when uMOF-MH also places the atoms. These 7 are the MOFs with real laboratory shapes, so they answer
that question where it matters.

**Do:**
1. Write `code/morphology/rerelax/compare_lab7.py`. For each of the 7 MOFs, compare:
   - the re-relaxed class and cheapest face;
   - against the uMOF-MH rescoring of the same MOF (`data/second_model_check/g070_rescoring_results_extra_2026-12-16.zip`);
   - against CHGNet;
   - against the laboratory shape (evidence E42 and E47).
2. Also report:
   - the largest change in any surface energy;
   - how many relaxations did not converge (any MOF with an unconverged slab is flagged, not silently used);
   - the minutes per MOF.
3. Save the comparison to `code/morphology/rerelax/results/lab7_comparison.json` and a plain-language
   `lab7_comparison.md`.
4. Add it as a new evidence entry (`website/_build/evidence_data.py`), and update:
   - the status page (`fragments/future_plan.before.html`): the "What has been checked" table;
   - item 2 of "The six items".

**How to read the result:** if the shapes and cheapest faces of the 7 hold, the current uMOF-MH results stand and no
further runs are needed; say so on the site. If several change, report it honestly and tell Rohith. Don't start
another run without the team agreeing.

### Task 2: the broken-bond test

**Input:** `umof_bond_test.json` from the team's Kaggle run of `code/dft_pieces/umof_bond_test_kaggle.ipynb`.

**Why:** a crystal face is the crystal cut open, so its energy is mostly the cost of broken bonds. uMOF-MH was only
checked against DFT on whole crystals, where no bond breaks. On this ZIF-8 Zn–linker bond, CHGNet and MACE gave about
half the DFT value (E41).

**Do:**
1. Copy the result to `code/dft_pieces/results/`.
2. Add an evidence entry.
3. Update the second row of the "What has been checked" table on the status page.
4. The verdict is in the file: within 15%, about half, or off by more than 15%. Report it as it is.
5. The comparison is r2SCAN-D4, the level uMOF-MH was trained on. The PBE value of E41 is not a like-for-like
   reference for uMOF-MH; say so.

### Task 3: score the laboratory-shape search

**Input:** the 5 filled sheets `data/experimental_morphology/lab_search_2026-12/part*.csv`.

**Why:** the predictions have been compared with real crystals for only 7 MOFs, too few to show anything.

**Do:**
1. Write `code/morphology/screen_check_2026_12/score_lab_search.py`.
2. Map each shape word in `shape_words.txt` to the pipeline's shape classes. Write the mapping table down in the
   script; agree any unclear word with Rohith.
3. Compare with the uMOF-MH shapes.
4. Report in separate groups:
   - additive-free crystals with an image (the main number);
   - text-only descriptions;
   - crystals grown with an additive.
5. Show the count of each group and the matches, with a confidence interval when there are at least 10.

**Rule:** the search was blind, so never change a sheet entry after seeing a prediction.

### Task 4: bring the website up to date

When the uMOF-MH results become the main results, update every page that states a headline number. Find them in the
generators, not by hand:

```
grep -rn "171\|CHGNet" website/_build
```

Every changed number keeps its evidence link. Run the tests and accessibility checks (rule 23).

### Task 5: poster v6 (A3, for a general audience)

- **Start from v5** (`docs/poster/G070_Poster_A3_v5.pdf`): keep its structure, colour (Amrita maroon) and plain
  language. It was well received.
- **Update it** with:
  - the 200-MOF screen;
  - uMOF-MH as the main model;
  - the "checked / not checked" honesty box;
  - the laboratory results of tasks 1 and 3.
- **Build** it from a source file kept in the repository (`docs/poster/`), for example HTML printed to PDF at A3, so
  the next version can be edited.
- Names and roll numbers as on v5.

### Task 6: paper v6

- **Start from** the v5 LaTeX source. The guide asked for:
  - more results;
  - a supplementary section on the multifractal spectrum (already in v5);
  - an explanation of why each failed or wrong result went wrong (v5 has a cause table);
  - how much DFT the machine-learned energy models replace (the guide's "minimise DFT" request);
  - temperature considered: the guide noted the same method at different temperatures can give different crystals.
- **Add:**
  - uMOF-MH as the main model, with the reason;
  - tasks 1 to 3;
  - the full list of what was and was not checked;
  - future work: DFT on the disputed MOFs, the full re-relax, additives.

**The originality check.** The college checks the paper's originality. Be straight with Rohith about it:
- no method guarantees a score, and don't try to game the check;
- what works: you supply the content (results, tables, figure captions, the structure and the facts of each section),
  and **the team writes the final sentences in their own words**, section by section;
- you then check facts and numbers, not style;
- the team checks the college's and the journal's policy on declaring the tools used in writing.

## 6. Inputs Rohith will give you (ask for any that are missing)

- `g070_rerelax_lab7.zip`, from Radha Krishna's Kaggle run of `code/morphology/rerelax/rerelax_umof_kaggle.ipynb` with
  `LAB_CHECK = True`.
- `umof_bond_test.json`, from the Kaggle run of `code/dft_pieces/umof_bond_test_kaggle.ipynb`.
- The five filled sheets of `data/experimental_morphology/lab_search_2026-12/`.

## 7. Handing the work back (required)

Rohith cannot push. Radha Krishna checks the work and applies it to GitHub. When a task, or a set of tasks, is
finished:

1. **Commit** on `rohith-work`: small commits, each with a clear message saying what changed and why.
2. **Make the patches and the zip:**

   ```
   git format-patch main..rohith-work -o handback_patches
   ```

   Zip `handback_patches/` with the handback note below, as `G070_handback_<date>.zip`.
3. **Write the handback note,** `HANDBACK_<date>.md`, in the zip. For every commit:
   - what changed (files, pages, numbers before and after);
   - why;
   - the evidence (result file or test);
   - how it was checked (tests, accessibility, screenshots);
   - anything not done, any open question, and every number that changed on the website, paper or poster.
4. **Tell Rohith the full path** where the zip was saved (for example `C:\Users\...\fyp\G070_handback_2026-12-21.zip`)
   so he can send it to Radha Krishna.

Radha Krishna applies the patches with:

```
git am --keep-cr <patch files>
```

after checking them against these rules. Anything that breaks a rule is sent back.
