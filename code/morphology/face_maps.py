"""Maps of where a CO2-sized probe can enter each ZIF-8 face, for the website.

Uses the same sampling as run_shape_adsorption.py (face_access): points on the (hkl) plane over one 2D surface
cell, at the termination stored in results/shape_adsorption.json; a point is open when a sphere of radius 1.65 A
(CO2) fits there. This script only keeps the open/closed map that face_access computes and discards, so the
picture shows exactly the open fraction reported there (the build checks they agree).

Run:  python3 code/morphology/face_maps.py      writes code/morphology/results/face_maps_zif8.json
"""
import os, sys, json
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'morphology_map'))
import run_shape_adsorption as RSA

SA = json.load(open(os.path.join(HERE, 'results', 'shape_adsorption.json')))
B = json.load(open(RSA.BENCH))


def face_map(atoms, hkl, t, rp):
    L = np.array(atoms.cell[:]); fr = atoms.get_scaled_positions() % 1.0; R = RSA.radii(atoms.get_chemical_symbols())
    shifts = np.array([[i, j, k] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)])
    tree = cKDTree(((fr[None] + shifts[:, None]).reshape(-1, 3)) @ L); allR = np.tile(R, len(shifts))
    h = np.array(hkl, float)
    u, v = RSA.surface_cell(hkl, L)
    target = RSA.primitive_area(hkl, L)
    for cand in RSA.plane_cell(hkl):
        if abs(np.linalg.norm(np.cross(u @ L, cand @ L)) - target) < 1e-3 * target:
            v = cand
            break
    U, Vv = u @ L, v @ L
    nu, nv = max(8, int(np.linalg.norm(U) / RSA.STEP)), max(8, int(np.linalg.norm(Vv) / RSA.STEP))
    a = np.arange(nu)[:, None] / nu; b = np.arange(nv)[None, :] / nv
    f0 = t * h / (h @ h)
    F = f0[None, None, :] + a[:, :, None] * u[None, None, :] + b[:, :, None] * v[None, None, :]
    X = (F.reshape(-1, 3) % 1.0) @ L
    dist, idx = tree.query(X, k=24)
    clear = (dist - allR[idx]).min(axis=1).reshape(nu, nv)
    op = clear > rp
    lu, lv = float(np.linalg.norm(U)), float(np.linalg.norm(Vv))
    ang = float(np.degrees(np.arccos(np.clip(U @ Vv / (lu * lv), -1, 1))))
    return dict(nu=nu, nv=nv, lu=round(lu, 3), lv=round(lv, 3), angle=round(ang, 2),
                open=''.join('1' if x else '0' for x in op.ravel()), open_fraction=round(float(op.mean()), 4))


def main():
    import run_phase4 as P4
    p = B['predictions']['ZIF-8']
    atoms, _ = P4.conventional_atoms(os.path.join(RSA.REPO, p['file'])); atoms.wrap()
    out = {}
    for key, rec in SA['mofs']['ZIF-8']['faces'].items():
        m = face_map(atoms, tuple(rec['hkl']), rec['termination_t'], RSA.PROBES['CO2'])
        assert abs(m['open_fraction'] - rec['CO2']['open_fraction']) < 1e-3, (key, m['open_fraction'], rec['CO2']['open_fraction'])
        out[key] = m
        print(key, m['nu'], m['nv'], m['open_fraction'])
    json.dump(dict(script='code/morphology/face_maps.py', probe='CO2', probe_radius_A=RSA.PROBES['CO2'], faces=out),
              open(os.path.join(HERE, 'results', 'face_maps_zif8.json'), 'w'))


if __name__ == '__main__':
    main()
