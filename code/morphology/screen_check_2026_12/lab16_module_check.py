"""Do the corrected rules (December 2026) change anything for the 16 laboratory MOFs of the 15 November run?

The 15 November run (mof_wulff_results_final_20261115_0756.zip) has relaxed slabs and a shape for 16 well-known
laboratory MOFs. It ran with the module before the December corrections. For the 4 benchmarks the corrected module
was proven to give identical structures, building blocks, faces and slabs (bench_compare.py, evidence E33).
This script does the same old-against-new comparison for all 16, so their shapes can be used only if nothing changes.

Input: the original input CIFs of 12 of the 16 are not in the repository, so both module versions are run on the
same file, the stored relaxed bulk crystal (structures/<MOF>/bulk_r800_f0.05.cif). The question is whether the two
versions treat the same structure the same way, so the same input for both is what matters.

Usage:  python lab16_module_check.py <unzipped mof_wulff_results_final_20261115_0756 folder>
Writes: results/lab16_module_check.json
"""
import json, os, sys, warnings
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bench_compare import summary, old, new

LAB16 = ['Cd3BTB2', 'CoBDP', 'HKUST-1', 'IRMOF-1', 'IRMOF-15', 'MIL-140A-DFT', 'MIL-47', 'MIL-88A-open', 'MIL-88B-open',
         'MOF-1-Dybtsev-dmol', 'MOF-70', 'Mg-MOF-74', 'Ni-DOBDC', 'UiO-66', 'ZIF-8', 'ZnBDC']


def main(root):
    res = {}
    for m in LAB16:
        cif = os.path.join(root, 'structures', m, 'bulk_r800_f0.05.cif')
        try:
            a, b = summary(old, cif), summary(new, cif)
            same = json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
            res[m] = dict(identical=same, old=a, new=b)
        except Exception as e:
            res[m] = dict(identical=None, error=f'{type(e).__name__}: {str(e)[:200]}')
        r = res[m]
        print(f"{m:20s} {'IDENTICAL' if r['identical'] else ('DIFFERENT' if r['identical'] is False else r['error'])}", flush=True)
    json.dump(res, open(os.path.join(HERE, 'results', 'lab16_module_check.json'), 'w'), indent=1, default=str)


if __name__ == '__main__':
    main(sys.argv[1])
