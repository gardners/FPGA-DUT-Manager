#!/usr/bin/env python3
"""Minimum cross-section of each power path, summed over the copper layers that carry it (host Python, numpy/scipy):

  flatpak run --command=python3 org.kicad.KiCad tools/pour_export.py > route/pc.json
  python3 tools/pour_cut.py route/pc.json [path-name-substring ...]

The net's copper on F.Cu and B.Cu (both 2 oz) is rasterised on a 0.1 mm grid; each copper cell can carry one unit
(0.1 mm of 2 oz width), vias join the two layers with a capacity of VIA_A amps each, converted to width at the
path's own target (w_target / I per amp), and the terminals (pads or circles) are sources/sinks. The maximum flow
from the source to the sink terminals equals the minimum cut: the smallest total copper width (in mm of 2 oz) that
any line separating the terminals has to cross, over all layers, with the vias limiting how much the second layer
can take over. Run once with F.Cu only and once with F.Cu + B.Cu.

Accuracy: cells count by their centres (about +-0.1 mm per cut edge); a 4-connected grid under-counts diagonal
cuts (by up to 1/sqrt(2)), so the result is on the safe side. The terminals themselves are never cut.

Targets: IPC-2221 external layers, I = 0.048 * dT^0.44 * A^0.725 (A in mil^2), 2 oz = 70 um (2.756 mil):
width for a 10 K and a 20 K rise at the path's fuse / current limit.
"""
import json
import sys

import numpy as np
from matplotlib.path import Path
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import breadth_first_order, maximum_flow

G = 0.1           # grid, mm
VIA_A = 1.0       # amps per stitching via (0.38-0.45 mm drill)
T_MIL = 70 / 25.4


def ipc_width(i, dt):
    a = (i / (0.048 * dt ** 0.44)) ** (1 / 0.725)
    return a / T_MIL * 0.0254


def pads(*keys):
    return [('pad', k) for k in keys]


def pt(x, y, r=1.0, layers=('F',)):
    return [('pt', x, y, r, layers)]


def cell(n):       # 12 V eFuse cell centre x for channel n
    return 100.1 - 13.5 * n + 6.4


VBUS_FEEDS = [(round(cell(n) - 0.25, 3), 111.2) for n in range(4)] + [(53.75, 111.2)]
PATHS = [
    # name, net, current (A), sources, sinks
    ('IN1: J50 -> F1', 'IN1_RAW', 25, pads('J50.1'), pads('F1.1')),
    ('IN2: J52 -> F2', 'IN2_RAW', 15, pads('J52.1', 'J52.2', 'J52.3'), pads('F2.1')),
    ('IN3: J53 -> F3', 'IN3_RAW', 10, pads('J53.1'), pads('F3.1')),
    ('V1: F1 -> FET drains', 'V1', 25, pads('F1.2'), pads('Q501.5', 'Q502.5')),
    ('V2: F2 -> FET drain', 'V2', 15, pads('F2.2'), pads('Q505.5')),
    ('V3: F3 -> FET drain', 'V3', 10, pads('F3.2'), pads('Q507.5')),
    ('VBUS trunk: FETs -> all eFuse feeds', 'VBUS', 25, pads('Q503.5', 'Q504.5', 'Q506.5', 'Q508.5'),
     sum((pt(x, y, 0.6) for x, y in VBUS_FEEDS), []) + pt(61.75, 97.6, 0.6) + pt(68.25, 97.6, 0.6)),
] + [('VBUS -> CH%d eFuse feed' % n, 'VBUS', 5, pads('Q503.5', 'Q504.5', 'Q506.5', 'Q508.5'), pt(*VBUS_FEEDS[n], 0.6))
     for n in range(4)] + [
    ('VBUS -> AON eFuse feed', 'VBUS', 5, pads('Q503.5', 'Q504.5', 'Q506.5', 'Q508.5'), pt(*VBUS_FEEDS[4], 0.6)),
    ('VBUS -> U65 IN (lane)', 'VBUS', 5, pads('Q503.5', 'Q504.5', 'Q506.5', 'Q508.5'), pt(68.25, 90.7, 0.4)),
    ('VBUS -> U66 IN (lane)', 'VBUS', 5, pads('Q503.5', 'Q504.5', 'Q506.5', 'Q508.5'), pt(61.75, 90.7, 0.4)),
    ('VIN5VA: U65 OUT -> buck A VIN', 'VIN5VA', 5, pt(68.75, 86.9, 0.6), pads('U71.8')),
    ('VIN5VB: U66 OUT -> buck B VIN', 'VIN5VB', 5, pt(62.25, 86.9, 0.6), pads('U72.8')),
    ('B5VA: L61 -> U61 IN', 'B5VA', 5, pads('L61.2'), pt(24.55, 114.6, 0.6)),
    ('B5VB: L62 -> U62 IN', 'B5VB', 5, pads('L62.2'), pt(9.85, 114.6, 0.6)),
    ('OUT5VA: U61 OUT -> J61', 'OUT5VA', 5, pt(25.05, 118.4, 0.6), pads('J61.1')),
    ('OUT5VB: U62 OUT -> J62', 'OUT5VB', 5, pt(10.35, 118.4, 0.6), pads('J62.1')),
] + [('CH%d: eFuse OUT -> J1%d' % (n, n), 'OUT%d' % n, 5, pt(round(cell(n) + 0.25, 3), 117.2, 0.6), pads('J1%d.1' % n))
     for n in range(4)] + [
    ('AON12: U9 OUT -> J20/J22/fans', 'AON12', 5, pt(54.25, 117.2, 0.6), pads('J20.1', 'J22.1')),
]


def raster(polys, x0, y0, nx, ny):
    xs = x0 + (np.arange(nx) + 0.5) * G
    ys = y0 + (np.arange(ny) + 0.5) * G
    m = np.zeros((ny, nx), bool)
    for p in polys:
        o = np.array(p['outline'])
        if len(o) < 3:
            continue
        ix = np.where((xs >= o[:, 0].min()) & (xs <= o[:, 0].max()))[0]
        iy = np.where((ys >= o[:, 1].min()) & (ys <= o[:, 1].max()))[0]
        if not len(ix) or not len(iy):
            continue
        X, Y = np.meshgrid(xs[ix], ys[iy])
        q = np.c_[X.ravel(), Y.ravel()]
        inside = Path(o).contains_points(q)
        for h in p['holes']:
            if len(h) >= 3:
                inside &= ~Path(np.array(h)).contains_points(q)
        sub = m[iy[0]:iy[-1] + 1, ix[0]:ix[-1] + 1]
        sub |= inside.reshape(len(iy), len(ix))
    return m


def term_mask(d, spec, layer, x0, y0, nx, ny):
    m = np.zeros((ny, nx), bool)
    for t in spec:
        if t[0] == 'pad':
            ks = [k for k in d['pads'] if k == t[1]]
            for k in ks:
                if layer in d['pads'][k]:
                    m |= raster(d['pads'][k][layer], x0, y0, nx, ny)
        else:
            _, x, y, r, layers = t
            if layer in layers:
                xs = x0 + (np.arange(nx) + 0.5) * G
                ys = y0 + (np.arange(ny) + 0.5) * G
                X, Y = np.meshgrid(xs, ys)
                m |= (X - x) ** 2 + (Y - y) ** 2 <= r * r
    return m


def cut(d, name, net, amps, src, snk, layers):
    allp = [p for ln in layers for p in d['nets'][net][ln]]
    pts = np.array([q for p in allp for q in p['outline']])
    x0, y0 = pts.min(0) - 0.5
    x1, y1 = pts.max(0) + 0.5
    nx, ny = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
    cu = {ln: raster(d['nets'][net][ln], x0, y0, nx, ny) for ln in layers}
    S = {ln: term_mask(d, src, ln, x0, y0, nx, ny) & cu[ln] for ln in layers}
    T = {ln: term_mask(d, snk, ln, x0, y0, nx, ny) & cu[ln] for ln in layers}
    w10 = ipc_width(amps, 10)
    via_um = int(round(w10 / amps * VIA_A * 1000))      # one via's current, as 2 oz width at this path's target
    n = nx * ny
    nl = len(layers)
    INF = 10 ** 9
    # edge capacities (um): Cauchy-Crofton weights for an 8-neighbour grid, so a cut's capacity is its Euclidean
    # length in any direction (to a few per cent)
    W = {(0, 1): G * 1000 * np.pi / 8, (1, 0): G * 1000 * np.pi / 8,
         (1, 1): G * 1000 * np.pi / (8 * 2 ** 0.5), (1, -1): G * 1000 * np.pi / (8 * 2 ** 0.5)}
    rows, cols, caps = [], [], []
    src_id, snk_id = nl * n, nl * n + 1
    for li, ln in enumerate(layers):
        base = li * n
        grid = cu[ln]
        for (dy, dx), wgt in W.items():
            ya, yb = (0, ny - dy) if dy >= 0 else (-dy, ny)
            xa, xb = (0, nx - dx) if dx >= 0 else (-dx, nx)
            a_ = grid[ya:yb, xa:xb] & grid[ya + dy:yb + dy, xa + dx:xb + dx]
            yy, xx = np.where(a_)
            yy, xx = yy + ya, xx + xa
            u = base + yy * nx + xx
            v = base + (yy + dy) * nx + (xx + dx)
            wq = int(round(wgt))
            rows += [u, v]; cols += [v, u]
            caps += [np.full(len(u), wq), np.full(len(u), wq)]
        s_ = np.where(S[ln].ravel())[0] + base
        t_ = np.where(T[ln].ravel())[0] + base
        rows.append(np.full(len(s_), src_id)); cols.append(s_); caps.append(np.full(len(s_), INF))
        rows.append(t_); cols.append(np.full(len(t_), snk_id)); caps.append(np.full(len(t_), INF))
    nvias = 0
    extra = [0]     # vias / barrels: a node pair each, after the grid nodes and source/sink

    def join(hx, hy, rad, cap):
        """a via or plated hole at (hx, hy): every copper cell within rad on each layer reaches it; its own
        capacity limits what it carries between the layers"""
        ix, iy = int((hx - x0) / G), int((hy - y0) / G)
        rr = int(rad / G) + 1
        cells = {}
        for li, ln in enumerate(layers):
            got = []
            for dy in range(-rr, rr + 1):
                for dx in range(-rr, rr + 1):
                    yy, xx = iy + dy, ix + dx
                    if 0 <= yy < ny and 0 <= xx < nx and cu[ln][yy, xx] and (dx * dx + dy * dy) * G * G <= rad * rad:
                        got.append(li * n + yy * nx + xx)
            if not got:
                return False
            cells[li] = got
        vin = nl * n + 2 + 2 * extra[0]
        extra[0] += 1
        rows.append([vin]); cols.append([vin + 1]); caps.append([cap])
        for li, got in cells.items():
            g = np.array(got)
            rows.append(g); cols.append(np.full(len(g), vin)); caps.append(np.full(len(g), INF))
            rows.append(np.full(len(g), vin + 1)); cols.append(g); caps.append(np.full(len(g), INF))
        return True
    if nl > 1:
        for vn, vx, vy, dr in d['vias']:
            if vn == net and join(vx, vy, 0.5, via_um):
                nvias += 1
        # plated holes of the net's pads join the layers too, each in proportion to its circumference
        for k, pd in d['pads'].items():
            for hx, hy, hd in (pd.get('holes', []) if pd.get('tht') else []):
                join(hx, hy, hd / 2 + 0.3, int(via_um * hd / 0.45))
    if not any(S[ln].any() for ln in layers) or not any(T[ln].any() for ln in layers):
        return None, None, nvias
    r = np.concatenate([np.asarray(x) for x in rows]).astype(np.int32)
    c = np.concatenate([np.asarray(x) for x in cols]).astype(np.int32)
    k = np.concatenate([np.asarray(x) for x in caps]).astype(np.int64)
    k = np.minimum(k, 2 ** 31 - 1).astype(np.int32)
    N = nl * n + 2 + 2 * extra[0]
    M = csr_matrix((k, (r, c)), shape=(N, N))
    M.sum_duplicates()
    res = maximum_flow(M, src_id, snk_id, method='dinic')
    f = res.flow_value
    if f >= INF:
        return float('inf'), None, nvias
    fl = res.flow.tocsr()
    resid = (M - fl)
    resid.data[resid.data < 0] = 0
    resid.eliminate_zeros()
    reach = breadth_first_order(resid, src_id, directed=True, return_predecessors=False)
    rs = np.zeros(N, bool)
    rs[reach] = True
    where = []
    Mc = M.tocoo()
    m = (Mc.row < nl * n) & (Mc.col < nl * n) & rs[Mc.row] & ~rs[Mc.col]
    for li, ln in enumerate(layers):
        cc = Mc.row[m & (Mc.row // n == li)] - li * n
        if len(cc):
            yy, xx = np.divmod(cc, nx)
            where.append('%s x %.1f-%.1f y %.1f-%.1f' % (ln, x0 + xx.min() * G, x0 + xx.max() * G,
                                                          y0 + yy.min() * G, y0 + yy.max() * G))
    return f / 1000.0, '; '.join(where), nvias


def main():
    d = json.load(open(sys.argv[1]))
    sel = sys.argv[2:]
    print('%-40s %5s %11s %9s %9s  %s' % ('path', 'A', 'need10/20K', 'F only', 'F+B', 'cut (F+B)'))
    for name, net, amps, src, snk in PATHS:
        if sel and not any(s in name for s in sel):
            continue
        wf, _, _ = cut(d, name, net, amps, src, snk, ['F'])
        wfb, where, nv = cut(d, name, net, amps, src, snk, ['F', 'B'])
        fmt = lambda w: '-' if w is None else ('inf' if w == float('inf') else '%.1f' % w)
        flag = '' if wfb is not None and wfb >= ipc_width(amps, 10) else (
            ' <20K' if wfb is None or wfb < ipc_width(amps, 20) else ' <10K')
        print('%-40s %5d %5.1f/%4.1f %9s %9s  %s%s' % (name, amps, ipc_width(amps, 10), ipc_width(amps, 20),
                                                       fmt(wf), fmt(wfb), where or '', flag))


if __name__ == '__main__':
    main()
