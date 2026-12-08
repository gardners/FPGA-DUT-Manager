#!/usr/bin/env python3
"""Quasi-static 2D field solver for an edge-coupled (differential)
microstrip pair: outer layer over the first inner plane, with solder mask.

  python3 scripts/zdiff.py [w_mm] [s_mm]      # one geometry
  python3 scripts/zdiff.py                    # table for the shield's stackup

Odd mode only (that is what a differential pair sees): the symmetry plane
between the traces is held at 0 V, so half the cross-section is solved
(finite differences on a uniform grid, sparse direct solve). C with the
dielectrics and C0 in air give Z_odd = 1 / (c sqrt(C C0)), Z_diff = 2 Z_odd.

Stackup = JLCPCB JLC04161H-7628 (4 layers, 1.6 mm), outer layer L1 over L2:
  L1 copper 1 oz (finished ~0.040 mm with plating; JLC's calculator 1.6 mil)
  7628 prepreg 0.2104 mm, er 4.4
  L2 copper 0.5 oz (the reference plane)
  solder mask er 3.8: 0.6 mil on the copper, 1.2 mil between traces
  trace etch: top width = bottom width - 0.7 mil (trapezoid, modelled)
These are the values JLC publishes for that stackup and its impedance
calculator (help article "User Guide to the JLCPCB Impedance Calculator").
"""
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

H = 0.2104            # prepreg L1-L2 (mm)
ER = 4.4
T = 0.0406            # outer copper, 1.6 mil
SM_ON, SM_BETWEEN, ER_SM = 0.0152, 0.0305, 3.8
ETCH = 0.0178         # top width = w - 0.7 mil
D = 0.0025            # grid step (mm)
C_LIGHT = 299792458.0
EPS0 = 8.854187817e-12


def solve(w, s, dielectric=True):
    nx = int(round((s / 2 + w + 1.6) / D))          # half width: gap/2 + trace + 1.6 mm air/dielectric
    ny = int(round((H + 1.6) / D))                  # ground at j = 0, open top 1.6 mm above the plane
    eps = np.ones((ny, nx))
    jh = int(round(H / D))
    jt = jh + int(round(T / D))
    x = (np.arange(nx) + 0.5) * D                   # cell centres, x = 0 on the symmetry plane
    y = (np.arange(ny) + 0.5) * D
    X, Y = np.meshgrid(x, y)
    x0, x1 = s / 2, s / 2 + w
    if dielectric:
        eps[Y < H] = ER
        # trapezoid trace: narrower at the top
        frac = np.clip((Y - H) / T, 0, 1)
        inset = frac * ETCH / 2
        intrace = (Y >= H) & (Y < H + T) & (X >= x0 + inset) & (X <= x1 - inset)
        # solder mask: 1.2 mil on the laminate, 0.6 mil over the copper (conformal)
        sm = (Y >= H) & (Y < H + SM_BETWEEN) & ~intrace
        near = (X >= x0 - SM_ON) & (X <= x1 + SM_ON) & (Y >= H) & (Y < H + T + SM_ON)
        eps[(sm | near) & ~intrace] = ER_SM
    frac = np.clip((Y - H) / T, 0, 1)
    inset = frac * ETCH / 2
    cond = (Y >= H) & (Y < H + T) & (X >= x0 + inset) & (X <= x1 - inset)
    # unknowns: every cell; fixed: conductor cells (1 V), ground row below j = 0 (0 V),
    # symmetry plane left of i = 0 (0 V); Neumann at the far right and top.
    N = nx * ny
    idx = np.arange(N).reshape(ny, nx)
    rows, cols, vals = [], [], []
    b = np.zeros(N)
    diag = np.zeros(N)
    fixed = cond.ravel()

    def face(e1, e2):
        return 2 * e1 * e2 / (e1 + e2)
    # horizontal faces
    for (dj, di) in ((0, 1), (1, 0)):
        a = idx[:ny - dj, :nx - di].ravel()
        c = idx[dj:, di:].ravel()
        g = face(eps[:ny - dj, :nx - di], eps[dj:, di:]).ravel()
        for p, q in ((a, c), (c, a)):
            rows.append(p)
            cols.append(q)
            vals.append(-g)
            np.add.at(diag, p, g)
    # Dirichlet 0 at the ground (below row 0) and the symmetry plane (left of column 0)
    np.add.at(diag, idx[0, :], 2 * eps[0, :])
    np.add.at(diag, idx[:, 0], 2 * eps[:, 0])
    rows = np.concatenate(rows)
    cols = np.concatenate(cols)
    vals = np.concatenate(vals)
    # conductor cells: V = 1
    keep = ~fixed[rows]
    Vfix = fixed[cols] & keep
    np.add.at(b, rows[Vfix], -vals[Vfix] * 1.0)
    keep &= ~fixed[cols]
    A = sp.csr_matrix((np.concatenate([vals[keep], diag]), (np.concatenate([rows[keep], np.arange(N)]),
                       np.concatenate([cols[keep], np.arange(N)]))), shape=(N, N))
    free_ = ~fixed
    Af = A[free_][:, free_]
    V = np.ones(N)
    V[free_] = spl.spsolve(Af.tocsc(), b[free_])
    V = V.reshape(ny, nx)
    # energy: C = sum eps * dV^2 (V = 1 on the trace, square cells, 2D)
    W = 0.0
    W += (face(eps[:, :-1], eps[:, 1:]) * (V[:, 1:] - V[:, :-1]) ** 2).sum()
    W += (face(eps[:-1, :], eps[1:, :]) * (V[1:, :] - V[:-1, :]) ** 2).sum()
    W += (2 * eps[0, :] * V[0, :] ** 2).sum() + (2 * eps[:, 0] * V[:, 0] ** 2).sum()
    return W * EPS0                     # F/m, one trace in odd mode


def zdiff(w, s):
    c = solve(w, s, True)
    c0 = solve(w, s, False)
    zodd = 1 / (C_LIGHT * np.sqrt(c * c0))
    return 2 * zodd, c / c0


if __name__ == '__main__':
    if len(sys.argv) == 3:
        z, ee = zdiff(float(sys.argv[1]), float(sys.argv[2]))
        print('w %.3f s %.3f: Zdiff %.1f ohm (eeff %.2f)' % (float(sys.argv[1]), float(sys.argv[2]), z, ee))
    else:
        for w in (0.15, 0.18, 0.20, 0.22, 0.25):
            print('w %.2f: ' % w + '  '.join('s %.3f -> %5.1f' % (s, zdiff(w, s)[0])
                                              for s in (0.127, 0.15, 0.18, 0.2, 0.25)))
