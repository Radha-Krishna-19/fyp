"""Kohn-Sham density functional theory for one atom, written from scratch (numpy + scipy only).

What it shows, in the order DFT does it:
  1. The element symbol gives the atomic number Z. Z is both the nuclear charge and, for a neutral atom,
     the number of electrons N. This is where "counting electrons" happens.
  2. The electrons are described by one density rho(r), not by tracking each electron.
  3. Kohn-Sham: find orbitals of ONE electron moving in an effective potential
        v_eff(r) = -Z/r  (nucleus)  +  v_H[rho](r) (repulsion of the electron cloud)  +  v_xc[rho](r) (quantum part)
     fill the lowest orbitals with N electrons, rebuild rho from them, and repeat until rho stops changing
     (self-consistent field, SCF).
  4. Total energy E[rho] = kinetic + nucleus-electron + Hartree + exchange-correlation.

Simplifications: spherical atom, no spin polarisation, local density approximation (Slater exchange +
VWN correlation), non-relativistic, all electrons. These match the NIST "LDA" atomic reference data, so the
result can be checked against published numbers. Atomic units: energy in hartree (1 Ha = 27.2114 eV), length in bohr.
"""
import numpy as np
from scipy.linalg import solve_banded

# electron configurations (n, l, occupation) for the atoms in ZIF-8 and a few checks
CONFIG = {
    "H":  [(1, 0, 1)],
    "He": [(1, 0, 2)],
    "C":  [(1, 0, 2), (2, 0, 2), (2, 1, 2)],
    "N":  [(1, 0, 2), (2, 0, 2), (2, 1, 3)],
    "O":  [(1, 0, 2), (2, 0, 2), (2, 1, 4)],
    "Zn": [(1, 0, 2), (2, 0, 2), (2, 1, 6), (3, 0, 2), (3, 1, 6), (3, 2, 10), (4, 0, 2)],
}
Z_OF = {"H": 1, "He": 2, "C": 6, "N": 7, "O": 8, "Zn": 30}
L_NAME = "spdf"


def grid(Z, n=4000, rmin=1e-6, rmax=50.0):
    """Logarithmic radial grid r_i = rmin * exp(i h): dense near the nucleus, where orbitals change fast."""
    x = np.linspace(np.log(rmin / Z), np.log(rmax), n)
    return np.exp(x), x[1] - x[0]


def solve_radial(r, h, v, l, n_states):
    """Lowest eigenstates of  -1/2 u'' + [v(r) + l(l+1)/(2 r^2)] u = e u   (u = r R(r)).

    With x = ln r and u = sqrt(r) f(x) the equation becomes  -1/2 f'' + [r^2 v_l + 1/8] f = e r^2 f.
    Finite differences turn it into A f = e B f, A tridiagonal and B = diag(r^2).
      - Each energy is bracketed by counting how many eigenvalues lie below a trial energy
        (Sturm count: the number of negative pivots of A - e B), then bisection.
      - The orbital is then refined by inverse iteration: solve (A - e B) f_new = B f_old.
    Returns energies and normalised u(r)."""
    a = 1 / h**2 + r**2 * (v + l * (l + 1) / (2 * r**2)) + 1 / 8      # diagonal of A
    b = -0.5 / h**2                                                     # off-diagonal of A (constant)
    B = r**2

    def count_below(e):                                                 # Sylvester inertia of A - e B
        d, n = a[0] - e * B[0], 0
        n += d < 0
        for ai, Bi in zip(a[1:], B[1:]):
            d = ai - e * Bi - b * b / d
            n += d < 0
        return n

    lo0 = float(np.min(v + l * (l + 1) / (2 * r**2))) - 1.0
    eps, us = [], []
    for k in range(n_states):
        lo, hi = lo0, 0.0
        for _ in range(48):                                             # bisection on the k-th eigenvalue
            mid = 0.5 * (lo + hi)
            if count_below(mid) > k: hi = mid
            else: lo = mid
        e = 0.5 * (lo + hi)
        f = np.ones_like(r)
        for _ in range(4):                                              # inverse iteration + Rayleigh quotient
            ab = np.vstack([np.r_[0, np.full(len(r) - 1, b)], a - e * B - 1e-12, np.r_[np.full(len(r) - 1, b), 0]])
            f = solve_banded((1, 1), ab, B * f)
            f /= np.sqrt(np.sum(B * f * f))
            Af = a * f + b * (np.r_[f[1:], 0] + np.r_[0, f[:-1]])
            e = float(f @ Af / np.sum(B * f * f))
        u = np.sqrt(r) * f
        u /= np.sqrt(np.sum(u**2 * r) * h)                              # normalise: integral u^2 dr = 1 (dr = r h)
        eps.append(e); us.append(u)
    return np.array(eps), np.array(us).T


def lda_xc(rho):
    """Local density approximation. Returns energy per electron eps_xc and potential v_xc.

    Exchange (Slater/Dirac):  eps_x = -(3/4)(3/pi)^(1/3) rho^(1/3),  v_x = -(3 rho/pi)^(1/3)
    Correlation: Vosko-Wilk-Nusair (VWN5) fit to Ceperley-Alder quantum Monte Carlo data."""
    rho = np.maximum(rho, 1e-30)
    ex = -0.75 * (3 / np.pi) ** (1 / 3) * rho ** (1 / 3)
    vx = -((3 * rho / np.pi) ** (1 / 3))
    rs = (3 / (4 * np.pi * rho)) ** (1 / 3)

    def ec_of(rs):
        A, x0, b, c = 0.0310907, -0.10498, 3.72744, 12.9352
        x = np.sqrt(rs); X = x * x + b * x + c; X0 = x0 * x0 + b * x0 + c; Q = np.sqrt(4 * c - b * b)
        at = np.arctan(Q / (2 * x + b))
        return A * (np.log(x * x / X) + 2 * b / Q * at - b * x0 / X0 * (np.log((x - x0) ** 2 / X) + 2 * (b + 2 * x0) / Q * at))

    ec = ec_of(rs)
    dr = 1e-6 * rs
    vc = ec - rs / 3 * (ec_of(rs + dr) - ec_of(rs - dr)) / (2 * dr)  # v_c = eps_c - (rs/3) d eps_c / d rs
    return ex + ec, vx + vc


def hartree(r, h, rho):
    """Electrostatic potential of the electron cloud (spherical Poisson equation, by Gauss's law):
       v_H(r) = (1/r) * charge inside r  +  sum over shells outside r of (charge of shell)/r'"""
    q = 4 * np.pi * rho * r**2 * r * h                          # charge in each shell (dr = r h)
    inside = np.cumsum(q)
    outside = np.cumsum((q / r)[::-1])[::-1]
    return inside / r + outside - q / r


def run(el, mix=0.3, tol=1e-9, max_iter=300, log=None):
    Z = Z_OF[el]; cfg = CONFIG[el]
    N = sum(o for _, _, o in cfg)                                # number of electrons = Z for a neutral atom
    r, h = grid(Z)
    dV = 4 * np.pi * r**2 * r * h                                # volume of each spherical shell
    v_nuc = -Z / r
    rho = Z**3 / np.pi * np.exp(-2 * Z * r) * N / Z             # starting guess: hydrogen-like cloud holding N electrons
    v_eff = v_nuc + hartree(r, h, rho) + lda_xc(rho)[1]
    hist, E_old = [], 0.0
    for it in range(1, max_iter + 1):
        # 1) orbitals in the current potential, one l at a time
        rho_new = np.zeros_like(r); eig = {}; e_sum = 0.0
        for l in sorted({l for _, l, _ in cfg}):
            shells = [(n, o) for n, ll, o in cfg if ll == l]
            eps, u = solve_radial(r, h, v_eff, l, len(shells))
            for k, (n, occ) in enumerate(sorted(shells)):
                eig[f"{n}{L_NAME[l]}"] = float(eps[k])
                e_sum += occ * eps[k]
                rho_new += occ * u[:, k] ** 2 / (4 * np.pi * r**2)  # 2) electrons fill the orbitals -> new density
        # 3) total energy from the new density
        vH = hartree(r, h, rho_new); exc, vxc = lda_xc(rho_new)
        v_out = v_nuc + vH + vxc
        E_H = 0.5 * np.sum(rho_new * vH * dV)
        E_xc = np.sum(rho_new * exc * dV)
        E_ne = np.sum(rho_new * v_nuc * dV)
        E_kin = e_sum - np.sum(rho_new * v_eff * dV)            # kinetic energy from the orbital energies
        E = E_kin + E_ne + E_H + E_xc
        hist.append(dict(it=it, E=float(E), dE=float(abs(E - E_old))))
        if log: log(f"iter {it:3d}  E = {E:.8f} Ha   change {abs(E - E_old):.1e}")
        if abs(E - E_old) < tol and it > 3:
            break
        E_old = E
        v_eff = (1 - mix) * v_eff + mix * v_out                 # 4) mix old and new potential, repeat
    return dict(el=el, Z=Z, N=N, electrons_counted=float(np.sum(rho_new * dV)), E=float(E),
                parts=dict(kinetic=float(E_kin), nucleus_electron=float(E_ne), hartree=float(E_H), xc=float(E_xc)),
                eigen=eig, history=hist, r=r, rho=rho_new)


if __name__ == "__main__":
    for el in ["H", "He", "C", "N", "Zn"]:
        res = run(el)
        print(el, "N =", res["N"], "integral rho =", round(res["electrons_counted"], 6), "E =", round(res["E"], 6), "Ha",
              "iterations", len(res["history"]), {k: round(v, 4) for k, v in res["eigen"].items()})
