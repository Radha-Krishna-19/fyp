"""Combine the checks into (1) the re-run list and (2) one category for each of the 37 'undefined' MOFs.
Inputs: results/*.json written by analyse_open, analyse_undef, analyse_guests, unbonded_compare, all_compare.
unbonded_compare must be run with the corrected mofwulff.py; its 'free_new' column says which metals stay unbonded."""
import os, json, collections
from pymatgen.core import Composition
from common import ROWS
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
J = lambda n: json.load(open(os.path.join(RES, n)))
G, O, C, UC, U = J('guest_analysis.json'), J('open_analysis.json'), J('blocks_changed.json'), J('unbonded_compare.json'), J('undefined_analysis.json')
planar = {o['id'] for o in O if o.get('added')} | {'qmof-190ac36'}     # 190ac36: original P1 face set (see README)
blocks = {c['id'] for c in C}
BIG = {'K', 'Rb', 'Cs', 'Sr', 'Ba'}
large_ion = {i for i, v in UC.items() if set(v['metals'].split('+')) & BIG} | {'qmof-8928501'}   # 8928501: Sr-O 2.56-2.84 A
cp_metal = set(UC) - large_ion          # the unbonded metal binds C or P (Pt, Pd, Ni, Au, Fe, ...)
failed = {r['id'] for r in ROWS if r['status'] == 'failed'}
stripped_cp, stripped_on = set(), set()
for i, v in G.items():
    for f in v['nonsolvent']:
        els = {str(e) for e in Composition(f).elements}
        (stripped_on if (els & {'O', 'N'}) and f != 'CN' else stripped_cp).add(i)
rerun = planar | blocks | cp_metal | stripped_cp | failed | large_ion | stripped_on
later = set()          # since the long-contact rule (December 2026) every affected MOF can be re-run
def cat(x):
    i = x['id']
    if i in planar: return 'faces in one plane'
    if i in large_ion | stripped_on: return 'large-ion contacts not counted, or ligands/counter-ions removed'
    if i in rerun: return 'bonds to C, P or halides not counted'
    f = list(x['faces'].values())
    if all(v['status'].startswith('intact') and abs(v['gamma_liq']) < 0.02 for v in f): return 'cut breaks no bond (gamma about 0)'
    if any(v['positive_in'] for v in f): return 'positive in drier air'
    return 'negative after relaxation'
cats = {x['id']: cat(x) for x in U}
json.dump(dict(rerun=sorted(rerun), later=sorted(later), categories=cats), open(os.path.join(RES, 'categories.json'), 'w'), indent=1)
print('re-run:', len(rerun))
for k, v in sorted(collections.Counter(cats.values()).items(), key=lambda kv: -kv[1]): print(f'{v:3d}  {k}')
