"""
make_rescoring_notebook_extra.py - writes rescoring_kaggle_extra.ipynb: rescoring_kaggle.ipynb pointed at the second
input (build_rescoring_input_extra.py: 12 missing-metal MOFs + 16 relaxed MOFs of the 15 November run, including the
7 laboratory MOFs), with its own output name. Run make_rescoring_notebook.py first.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
nb = json.load(open(os.path.join(HERE, 'rescoring_kaggle.ipynb'), encoding='utf-8'))
INTRO = """# Second-model check, extra MOFs (team G070)

Same notebook and method as the second-model check of the QMOF-200 screen, on 28 more MOFs:
- the **12 missing-metal MOFs** (Be, Ir, Np, Pu, Tc), so they get the same check as the other 194;
- the **16 relaxed MOFs of the 15 November run**, which include all **7 MOFs with a known laboratory crystal shape**
  (ZIF-8, HKUST-1, Mg-MOF-74, UiO-66, MOF-5 = IRMOF-1, MIL-88B, MIL-47). This decides which energy model matches
  real crystals: CHGNet matches 5 of 7.

**Steps**
1. Upload `g070_rescoring_input_extra.zip` as a **new** private dataset named **g070-rescoring-extra**.
2. Add Input: **umof-for-fyp** and **g070-rescoring-extra**. Settings: GPU T4 x2, Internet On.
3. Save Version → Save & Run All (Commit). About 30 minutes.
4. Output → download **`g070_rescoring_results_extra.zip`** and send it to Radha Krishna.
"""
nb['cells'][0]['source'] = INTRO.splitlines(True)
c = ''.join(nb['cells'][1]['source'])
old = "IDX = (find('/kaggle/input/**/rescoring_input/index.json') or find('**/rescoring_input/index.json') or [None])[0]"
assert old in c
c = c.replace(old, "IDX = ([f for f in find('/kaggle/input/**/rescoring_input/index.json') if 'extra' in f] or [None])[0]")
c = c.replace("g070-rescoring-input, then run again", "g070-rescoring-extra, then run again")
c = c.replace("'/kaggle/working/g070_rescoring_results'", "'/kaggle/working/g070_rescoring_results_extra'").replace("else 'g070_rescoring_results'", "else 'g070_rescoring_results_extra'")
c = c.replace("/kaggle/input/**/g070_rescoring_results/partB/*.json", "/kaggle/input/**/g070_rescoring_results_extra/partB/*.json")
nb['cells'][1]['source'] = c.splitlines(True)
json.dump(nb, open(os.path.join(HERE, 'rescoring_kaggle_extra.ipynb'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('wrote rescoring_kaggle_extra.ipynb')
