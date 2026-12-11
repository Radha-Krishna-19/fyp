"""Proposed rule for face_families(): if the kept families' plane normals all lie in one plane,
add the largest-spacing family outside that plane (so the faces can close the crystal)."""
import numpy as np

def _normals(conv, fams):
    R = conv.lattice.reciprocal_lattice_crystallographic
    return np.array([R.get_cartesian_coords(h) for f in fams for h in f["members"]])

def spans_3d(conv, fams):
    N = _normals(conv, fams)
    return len(N) > 0 and np.linalg.matrix_rank(N, tol=1e-6 * np.abs(N).max()) == 3

def close_families(conv, all_fams, n_keep):
    kept = all_fams[:n_keep]
    if spans_3d(conv, kept):
        return kept, None
    for f in all_fams[n_keep:]:
        if spans_3d(conv, kept + [f]):
            return kept + [f], f
    return kept, None
