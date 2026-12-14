"""Why some MOFs of the re-run have no shape: the cause of every 'undefined' and 'failed' result, read from the
run itself, not guessed.

Two kinds of result have no shape:

1. undefined - the run's own summary says "gamma <= 0 for {hkl} at water dmu = -0.570 eV". A surface energy at or
   below zero means that, at this water reference (liquid water), water binding to the cut face gives back more
   energy than cutting the crystal costs. The Wulff construction needs every surface energy above zero (each face
   sits at a distance equal to its surface energy), so no shape can be drawn.
   For each such MOF this script also finds, from the stored slab records, how much drier the surroundings must be
   (how much lower the water chemical potential dmu) before every face family has a positive surface energy, and
   which shape the same records then give. Surface energy depends on dmu linearly through the water adsorbed per
   area (mofwulff.gamma_at_mu), so this needs no new calculation.

   The run's message blames water, but the stored slab records show how many water molecules sit on each face
   (n_water) and which bonds the cut breaks (broken_bonds). Both are written out here, so the message can be
   checked rather than repeated.
   Because those faces break no bonds, the script also tests, independently of the pipeline's own bond rules,
   whether each crystal is connected in all three directions: pymatgen CrystalNN bonds on the relaxed bulk
   (structures/<id>/bulk_r800_f0.05.cif), then the Larsen dimensionality (3 = framework connected in 3D,
   2 = layers, 1 = chains, 0 = separate molecules or clusters). The same test runs on every MOF that did get a
   named shape, as a control, so the result is not read from the undefined ones alone.

2. failed - the run log line "[1/1] <id>: FAILED <error>" is the cause, copied as it is.

Usage:  python wrong_results.py <unzipped re-run folder> [<more folders> ...]
Writes: results/wrong_results.json
"""
import glob, json, os, sys, warnings
import numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pipeline_walkthrough'))
import mofwulff as mw
from pymatgen.core import Lattice, Structure
from pymatgen.analysis.local_env import CrystalNN
from pymatgen.analysis.graphs import StructureGraph
from pymatgen.analysis.dimensionality import get_dimensionality_larsen
from screen_shapes import load_rerun, recs_from, with_members

DMU_RUN = -0.5695            # liquid water, the reference the screen uses
DMU_SCAN = np.round(np.arange(DMU_RUN, -3.0001, -0.01), 4)   # 0.01 eV steps down to -3 eV


class Conv:
    def __init__(self, m):
        self.lattice = Lattice(m['conv_lattice'])


def undefined_detail(m, rows):
    fams = with_members(m)
    names = {f['key']: f.get('name', f['key']) for f in fams}
    recs = recs_from(rows)
    best = mw.choose_gamma(recs, 'water', need_relaxed=True, dmu=DMU_RUN)
    neg = {}
    for k, v in best.items():
        if v['gamma'] > 0:
            continue
        r = next(r for r in rows if r['family'] == k and str(r['termination']) == str(v['termination'])
                 and r.get('cap') == 'water')
        neg[names.get(k, k)] = dict(gamma_J_m2=round(v['gamma'], 4),
                                    gamma_static_J_m2=round(float(r['gamma_static_J_m2']), 4),
                                    n_water=int(r['n_water']), broken_bonds=json.loads(r['broken_bonds'] or '{}'))
    out = dict(families_at_or_below_zero=neg, families_with_gamma=len(best),
               water_on_those_faces=sum(v['n_water'] for v in neg.values()),
               bonds_broken_on_those_faces=sum(sum(v['broken_bonds'].values()) for v in neg.values()))
    for d in DMU_SCAN:
        b = mw.choose_gamma(recs, 'water', need_relaxed=True, dmu=float(d))
        if b and all(v['gamma'] > 0 for v in b.values()):
            gam = {k: v['gamma'] for k, v in b.items()}
            conv = Conv(m)
            try:
                w = mw.wulff(conv, fams, gam, [np.array(r) for r in m['_rotations']])
                habit = mw.name_habit(w, fams, m.get('crystal_system', ''), conv)
            except Exception as e:     # recorded, not hidden
                habit = f'no shape ({type(e).__name__})'
            out.update(dmu_all_positive_eV=float(d), shift_from_liquid_water_eV=round(float(d) - DMU_RUN, 2),
                       shape_there=habit)
            break
    else:
        out.update(dmu_all_positive_eV=None, note='some face stays at or below zero down to dmu = -3 eV')
    return out


def dimensionality(folders, i):
    """Larsen dimensionality of the relaxed bulk, with CrystalNN bonds (independent of mofwulff's bond rules)."""
    for d in folders:
        f = glob.glob(os.path.join(d, '**', 'structures', i, 'bulk_r800_f0.05.cif'), recursive=True)
        if f:
            sg = StructureGraph.from_local_env_strategy(Structure.from_file(f[0]), CrystalNN())
            return int(get_dimensionality_larsen(sg))
    return None


def failed_lines(folders):
    out = {}
    for d in folders:
        for f in glob.glob(os.path.join(d, '**', 'run_log*.txt'), recursive=True):
            for line in open(f, encoding='utf-8'):
                if line.startswith('[1/1] ') and ': FAILED ' in line:
                    out[line.split()[1].rstrip(':')] = line.split('FAILED ', 1)[1].strip()
    return out


def main(folders):
    meta, slabs, summ = load_rerun(folders)
    failed = failed_lines(folders)
    rows = []
    for i in sorted(summ):
        s = summ[i]
        h = s.get('habit', '')
        if i in failed or not h:
            err = failed.get(i, 'no result row')
            kind = ('GPU out of memory' if 'OutOfMemoryError' in err else
                    'no slab could be cut and healed' if 'no slab could be cut' in err else 'other error')
            rows.append(dict(id=i, metals=s.get('metals', ''), result='failed', cause=kind, log=err[:160]))
        elif h.startswith('undefined'):
            d = undefined_detail(dict(meta[i], id=i), slabs[i])
            rows.append(dict(id=i, metals=s.get('metals', ''), crystal_system=s.get('crystal_system', ''),
                             result='undefined', cause='surface energy <= 0 at liquid water', summary=h,
                             dimensionality=dimensionality(folders, i), **d))
    for i, err in failed.items():      # failed MOFs with no summary row at all
        if not any(r['id'] == i for r in rows):
            rows.append(dict(id=i, metals='', result='failed',
                             cause='GPU out of memory' if 'OutOfMemoryError' in err else 'other error', log=err[:160]))
    for r in rows:
        extra = (f"defined below dmu {r['dmu_all_positive_eV']} eV ({r['shift_from_liquid_water_eV']:+.2f}): {r['shape_there'][:40]}"
                 if r.get('dmu_all_positive_eV') is not None else r.get('note', r.get('log', '')[:70]))
        print(f"{r['id']:14s} {r['result']:9s} {r['cause']:36s} dim={r.get('dimensionality', '-')} "
              f"water={r.get('water_on_those_faces', '-')} bonds={r.get('bonds_broken_on_those_faces', '-')} {extra}")
    # control: the same connectivity test on every MOF with a named shape
    named = {i: summ[i]['habit'].split(':')[0] for i in summ
             if summ[i].get('habit', '').split(':')[0] in ('lath', 'needle/rod', 'plate', 'block/prism')}
    control = {i: dict(shape=named[i], dimensionality=dimensionality(folders, i)) for i in sorted(named)}
    count = lambda xs: {str(k): sum(1 for x in xs if x == k) for k in (0, 1, 2, 3)}
    out = dict(n=len(rows), dmu_liquid_water_eV=DMU_RUN, rows=rows,
               dimensionality_undefined=count([r['dimensionality'] for r in rows if r['result'] == 'undefined']),
               dimensionality_named=count([c['dimensionality'] for c in control.values()]),
               named_control=control)
    print('connectivity (0 molecules, 1 chains, 2 layers, 3 framework): undefined',
          out['dimensionality_undefined'], '| named shapes', out['dimensionality_named'])
    json.dump(out, open(os.path.join(HERE, 'results', 'wrong_results.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1:])
