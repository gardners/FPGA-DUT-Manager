"""TMDS differential pairs of the three header HDMI inputs, generated
deterministically (issue 0045, routing round 2). Pure geometry in Mimas
coordinates (mm, y towards P12); gen_pcb.py turns the result into tracks,
vias and part placements, and the Freerouting export protects them.

Electrical: 100 ohm differential, W = 0.20 mm, S = 0.15 mm on the outer
layers of JLC04161H-7628 (7628 prepreg 0.2104 mm, er 4.4, 1 oz outer; see
scripts/zdiff.py: 99.5 ohm with solder mask). Every pair segment runs over a
solid GND plane: F.Cu over In1 (GND everywhere), B.Cu over the In2 GND island
(gen_pcb.py) that replaces +3V3 under the B.Cu sections.

Topology. HDMI3 (P12 rows 12/13/18/19) leaves its header towards -y in
the same order as the receptacle pins, so it runs on F.Cu only: vertical,
one left turn, horizontal into the receptacle. HDMI1/HDMI2 share P13 rows
10-25 interleaved and in the reverse order of the receptacle pins, which no
single layer can route. Every P13 pair is an "L": a vertical from the header
up to its own height, then a horizontal into its receptacle. A horizontal
crosses exactly the verticals east of it whose pair turns higher, so the
verticals that are crossed run on B.Cu (straight out of the through-hole
header pin, no via) and change to F.Cu once, with a via pair and two GND
stitching vias, just before their corner. Two pairs (HDMI1 D0 and CLK, rows
10/11) are crossed by nothing and stay on F.Cu. Six via transitions in all,
which is the minimum for this pin order (8 pairs minus the longest
order-preserving subsequence, 2).

At the receptacle each port passes two TPD4E05U06 flow-through ESD parts
(the pair runs over pins 1/2 -> 10/9 and 4/5 -> 7/6, 0.5 mm pitch) and fans
out to the HDMI pads (P, GND, N at 0.5 mm). The 50 ohm terminations to
+3V3 sit at the header pins (the receiver end: the FPGA is a few cm further
on the Mimas), with stubs of 2-3 mm. In-pair skew from the header escape
(the outer pin is 2.54 mm further away) and the corner is matched with
accordion bumps on the shorter line right after the escape.
"""
import math

W, S = 0.20, 0.15
D = (W + S) / 2                  # centreline -> trace centre
VIA_D, VIA_DRILL = 0.6, 0.3
STUB_W = 0.2
ROW1_X = 10.465
P12_A_Y, P13_A_Y = 86.106, 1.346
PITCH = 2.54

# HDMI receptacle pads (rear-edge slots, gen_pcb.py): x of the pad centres
PAD_X = 111.495
ESD_X = {'hi': 107.6, 'lo': 105.0}   # TPD4E05U06 centres (staggered: courtyards are 3.09 long)
CONV_END = 102.5
P12_XMIN = 26.5                     # P12 pair centrelines stay east of this (front cut-out step at x 23)                    # spread buses are at receptacle pitch from here
SPREAD = 3.0                        # pitch of the long horizontals of HDMI1/2 (room for the via pairs)
LANES = ('CLK', 'D0', 'D1', 'D2')   # bottom -> top at the receptacle (pin 1 = D2+ is the highest)


def rowx(r):
    return ROW1_X + (r - 1) * PITCH


def L(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def offset(pts, d):
    """Offset a polyline by d to the LEFT of the direction of travel
    (mitred corners; segments are axis-parallel or 45 degrees)."""
    def nrm(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        return (-dy / n, dx / n), (dx / n, dy / n)
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            (nx, ny), _ = nrm(pts[0], pts[1])
            out.append((p[0] + nx * d, p[1] + ny * d))
        elif i == len(pts) - 1:
            (nx, ny), _ = nrm(pts[-2], pts[-1])
            out.append((p[0] + nx * d, p[1] + ny * d))
        else:
            (n1x, n1y), _ = nrm(pts[i - 1], p)
            (n2x, n2y), _ = nrm(p, pts[i + 1])
            bx, by = n1x + n2x, n1y + n2y
            k = d / (1 + n1x * n2x + n1y * n2y)
            out.append((p[0] + bx * k, p[1] + by * k))
    return out


def bumps(x0, y0, sgn, length, n=None):
    """Accordion of n rectangular bumps (45-degree chamfers) towards +x along a
    vertical line at x0 starting at y0, travelling in direction sgn (+1/-1).
    Returns (points, axial length used) adding `length` to the path."""
    if length <= 0.01:
        return [(x0, y0)], 0.0
    ch, wb, gap = 0.15, 0.5, 0.5
    if n is None:
        n = max(1, math.ceil(length / 1.1))

    def build(a):
        pts, y = [(x0, y0)], y0
        for _ in range(n):
            pts += [(x0 + a - ch, y), (x0 + a, y + sgn * ch), (x0 + a, y + sgn * (wb - ch)),
                    (x0 + a - ch, y + sgn * wb), (x0, y + sgn * wb)]
            y += sgn * (wb + gap)
            pts.append((x0, y))
        return pts
    lo, hi = 0.2, 3.0
    for _ in range(60):
        a = (lo + hi) / 2
        pts = build(a)
        extra = L(pts) - abs(pts[-1][1] - y0)
        if extra < length:
            lo = a
        else:
            hi = a
    pts = build((lo + hi) / 2)
    return pts, abs(pts[-1][1] - y0)


class Pair:
    def __init__(self, port, lane, hdr, row):
        self.port, self.lane, self.hdr, self.row = port, lane, hdr, row
        self.net_p = 'HDMI%d_%s_P' % (port, lane)
        self.net_n = 'HDMI%d_%s_N' % (port, lane)
        self.segs = []          # (layer, net, [pts])
        self.vias = []          # (net, x, y)


def receptacle_y(port_pad_y):
    """port_pad_y: pin number -> pad centre y. Centre y of each lane pair."""
    return {'D2': (port_pad_y['1'] + port_pad_y['3']) / 2, 'D1': (port_pad_y['4'] + port_pad_y['6']) / 2,
            'D0': (port_pad_y['7'] + port_pad_y['9']) / 2, 'CLK': (port_pad_y['10'] + port_pad_y['12']) / 2}


def end_piece(tr, xe):
    """P and N from the end of the horizontal (heading +x at centre y tr)
    through the ESD part at xe to the receptacle pads."""
    xw = xe - 0.385 - 0.6
    out = {}
    for sgn, k in ((1, 'P'), (-1, 'N')):
        out[k] = [(xw, tr + sgn * D), (xw + 0.075, tr + sgn * 0.25), (xe - 0.385, tr + sgn * 0.25),
                  (xe + 0.385, tr + sgn * 0.25), (109.6, tr + sgn * 0.25), (109.85, tr + sgn * 0.5),
                  (PAD_X, tr + sgn * 0.5)]
    return xw, out


def build(hdmi_pads, plan):
    """hdmi_pads: {port: {pin: (x, y)}} (receptacle pads, Mimas mm).
    plan: {(hdr, row, 'A'|'B'): net} from design.HEADER_PLAN.
    Returns dict(tracks=[(layer, net, w, a, b)], vias=[(net, x, y)],
                 esd={port: {'hi': (x, y), 'lo': (x, y)}},
                 term={net: (x, y, dir)}, pairs=[report], keep=[rects])."""
    tracks, vias, rep = [], [], []
    keep = []                    # rectangles (x0, y0, x1, y1) the pairs occupy, for the placer
    island = []                  # In2 GND island rectangles under the B.Cu sections
    term = {}                    # signal net -> (pad x, pad y, +1 = 3V3 pad towards +y / -1)

    def poly(layer, net, pts, w=W):
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) > 1e-6 or abs(a[1] - b[1]) > 1e-6:
                tracks.append((layer, net, w, (round(a[0], 4), round(a[1], 4)), (round(b[0], 4), round(b[1], 4))))
                keep.append((min(a[0], b[0]) - 0.6, min(a[1], b[1]) - 0.6, max(a[0], b[0]) + 0.6, max(a[1], b[1]) + 0.6))

    def via(net, x, y):
        vias.append((net, round(x, 4), round(y, 4)))
        keep.append((x - 0.6, y - 0.6, x + 0.6, y + 0.6))

    # pairs on the headers
    pairs = []
    for (hdr, row, col), net in plan.items():
        if net and net.startswith('HDMI') and net.endswith('_P') and col == 'A':
            port = int(net[4])
            lane = net.split('_')[1]
            pairs.append(Pair(port, lane, hdr, row))
    tr = {p: receptacle_y({k: v[1] for k, v in hdmi_pads[p].items()}) for p in hdmi_pads}
    esd = {}
    for port in hdmi_pads:
        y = tr[port]
        esd[port] = {'hi': (ESD_X['hi'], (y['D2'] + y['D1']) / 2), 'lo': (ESD_X['lo'], (y['D0'] + y['CLK']) / 2)}

    # long-run heights: HDMI3 at receptacle pitch, HDMI1/2 spread so the via pairs fit
    p13 = sorted([p for p in pairs if p.hdr == 'P13'], key=lambda p: p.row)
    # P13 horizontals run at the receptacle pitch unless some cross (pin plan
    # v1 did: then B.Cu verticals with via pairs need the 3 mm spread)
    for p in p13:
        p.xc = rowx(p.row) - PITCH / 4
    spread = any(q.xc < p.xc and tr[q.port][q.lane] < tr[p.port][p.lane] for p in p13 for q in p13)

    def run_y(p):
        k = LANES.index(p.lane)
        if p.hdr == 'P12' or not spread:
            return tr[p.port][p.lane]
        return tr[p.port]['CLK'] + k * SPREAD

    # P12 ports whose verticals would pass the front cut-out (x < 23 at
    # y 59-78) jog east together right after the escape
    shift = {}
    for p in pairs:
        if p.hdr == 'P12':
            xc = rowx(p.row) - PITCH / 4
            shift[p.port] = max(shift.get(p.port, 0.0), P12_XMIN - xc)
    # which P13 verticals are crossed by a horizontal from the west -> B.Cu
    for p in p13:
        p.ty = run_y(p)
        p.xc = rowx(p.row) - PITCH / 4
    for p in p13:
        p.on_b = any(q.xc < p.xc and q.ty < p.ty for q in p13)
        # the via pair sits half way between the highest horizontal below the corner and the corner
        below = [q.ty for q in p13 if q.xc < p.xc and q.ty < p.ty]
        p.yv = (max(below) + p.ty) / 2 if below else p.ty - SPREAD / 2

    for p in pairs:
        xr = rowx(p.row)
        xc = xr - PITCH / 4
        ty, trc = run_y(p), tr[p.port][p.lane]
        hl = 'hi' if p.lane in ('D2', 'D1') else 'lo'
        xe = esd[p.port][hl][0]
        xw, endp = end_piece(trc, xe)
        if p.hdr == 'P13':
            ay, by = P13_A_Y, P13_A_Y + PITCH
            # escape: P (A, outer pin) through the B-row gap west of its pin, N (B) straight up
            esc_p = [(xr, ay), (xr - 1.27, ay + 1.27), (xr - 1.27, 4.9), (xr - 0.81, 5.36)]
            esc_n = [(xr, by), (xr, 4.9), (xr - 0.46, 5.36)]
            y0 = 5.36
            body = [(xc, y0), (xc, ty - 1.0), (xc + 1.0, ty)]
            dlt = ty - trc
            if dlt > 1e-6:
                body += [(CONV_END - dlt, ty), (CONV_END, trc)]
            body += [(xw, trc)]
            lay1 = 'B.Cu' if p.on_b else 'F.Cu'
            if p.on_b:
                part1 = [(xc, y0), (xc, p.yv - 0.325)]
                part2 = [(xc, p.yv + 0.325)] + body[1:]
            else:
                part1 = body
                part2 = None
            P1, N1 = offset(part1, D), offset(part1, -D)
            P = {'F.Cu': [], 'B.Cu': []}
            Pp = esc_p + P1[1:]
            Nn = esc_n + N1[1:]
            if p.on_b:
                P2, N2 = offset(part2, D), offset(part2, -D)
                vp, vn = (xc - 0.5, p.yv), (xc + 0.5, p.yv)
                Pp_b = Pp + [vp]
                Nn_b = Nn + [vn]
                Pp_f = [vp] + P2
                Nn_f = [vn] + N2
            else:
                Pp_b = Nn_b = None
                Pp_f, Nn_f = Pp, Nn
            Pp_f = Pp_f + endp['P'][1:] if abs(Pp_f[-1][0] - endp['P'][0][0]) < 1e-6 else Pp_f + endp['P']
            Nn_f = Nn_f + endp['N'][1:] if abs(Nn_f[-1][0] - endp['N'][0][0]) < 1e-6 else Nn_f + endp['N']
            # skew: P (outer pin, outer of nothing) is longer; bumps on N after the escape
            lp = L(Pp_b or []) + L(Pp_f)
            ln = L(Nn_b or []) + L(Nn_f)
            skew = lp - ln
            nseq = Nn_b if p.on_b else Nn_f
            # nseq[2] = (xr - 0.46, 5.36): bumps start 0.3 further up the vertical
            x0 = xr - 0.46
            bp, used = bumps(x0, 5.66, +1, skew)
            assert abs(nseq[3][0] - x0) < 1e-6 and nseq[3][1] > 5.66 + used + 0.3, (p.net_n, nseq[3], used)
            new = nseq[:3] + bp + nseq[3:]
            if p.on_b:
                Nn_b = new
            else:
                Nn_f = new
            if p.on_b:
                poly('B.Cu', p.net_p, Pp_b)
                poly('B.Cu', p.net_n, Nn_b)
                via(p.net_p, *vp)
                via(p.net_n, *vn)
                via('GND', xc - 1.4, p.yv)
                via('GND', xc + 1.4, p.yv)
                island.append((xr - 2.4, -0.2, xr + 1.3, 6.0))
            poly('F.Cu', p.net_p, Pp_f)
            poly('F.Cu', p.net_n, Nn_f)
            lp = L(Pp_b or []) + L(Pp_f)
            ln = L(Nn_b or []) + L(Nn_f)
            # terminations: south of the header (resistor signal pads at y -1.49)
            ry = -1.49
            poly('F.Cu', p.net_p, [(xr, ay), (xr, ry)], STUB_W)
            term[p.net_p] = (xr, ry, -1)
            if p.on_b:
                poly('F.Cu', p.net_n, [(xr, by), (xr - 1.27, ay + 1.27), (xr - 1.27, ry)], STUB_W)
            else:
                poly('B.Cu', p.net_n, [(xr, by), (xr - 1.27, ay + 1.27), (xr - 1.27, -0.55)], STUB_W)
                via(p.net_n, xr - 1.27, -0.55)
                poly('F.Cu', p.net_n, [(xr - 1.27, -0.55), (xr - 1.27, ry)], STUB_W)
            term[p.net_n] = (xr - 1.27, ry, -1)
            rep.append(dict(pair='HDMI%d %s' % (p.port, p.lane), hdr='P13 row %d' % p.row,
                            layers='B->F (1 via pair)' if p.on_b else 'F', len_p=round(lp, 2),
                            len_n=round(ln, 2), skew=round(lp - ln, 3)))
        else:
            ay, by = P12_A_Y, P12_A_Y + PITCH
            # escape towards -y: N (B, outer pin) through the A-row gap west of its pin
            esc_p = [(xr, ay), (xr, 85.5), (xr - 0.46, 85.04)]
            esc_n = [(xr, by), (xr - 1.27, by - 1.27), (xr - 1.27, 85.5), (xr - 0.81, 85.04)]
            y0 = 85.04
            dx = shift.get(p.port, 0.0)
            if dx > 0:
                body = [(xc, y0), (xc, y0 - 0.4), (xc + dx, y0 - 0.4 - dx), (xc + dx, ty + 1.0),
                        (xc + dx + 1.0, ty), (xw, trc)]
            else:
                body = [(xc, y0), (xc, ty + 1.0), (xc + 1.0, ty), (xw, trc)]
            Pp = esc_p + offset(body, D)[1:] + endp['P'][1:]
            Nn = esc_n + offset(body, -D)[1:] + endp['N'][1:]
            skew = L(Nn) - L(Pp)
            # bumps on P (the shorter line) at the start of its first long vertical
            x0 = xc + dx + D
            k = [i for i in range(2, len(Pp) - 1) if abs(Pp[i][0] - x0) < 1e-6 and abs(Pp[i + 1][0] - x0) < 1e-6][0]
            ys = Pp[k][1] - 0.3
            bp, used = bumps(x0, ys, -1, skew)
            assert Pp[k + 1][1] < ys - used - 0.3, (p.net_p, Pp[k + 1], used)
            Pp = Pp[:k + 1] + bp + Pp[k + 1:]
            poly('F.Cu', p.net_p, Pp)
            poly('F.Cu', p.net_n, Nn)
            ry = 90.99
            poly('F.Cu', p.net_n, [(xr, by), (xr, ry)], STUB_W)
            term[p.net_n] = (xr, ry, +1)
            poly('B.Cu', p.net_p, [(xr, ay), (xr - 1.27, ay + 1.27), (xr - 1.27, 89.95)], STUB_W)
            via(p.net_p, xr - 1.27, 89.95)
            poly('F.Cu', p.net_p, [(xr - 1.27, 89.95), (xr - 1.27, ry)], STUB_W)
            term[p.net_p] = (xr - 1.27, ry, +1)
            rep.append(dict(pair='HDMI%d %s' % (p.port, p.lane), hdr='P12 row %d' % p.row, layers='F',
                            len_p=round(L(Pp), 2), len_n=round(L(Nn), 2), skew=round(L(Pp) - L(Nn), 3)))

    # ESD ground (pins 3 <-> 8 under the part, pin 3 -> via between the pairs)
    # and the receptacle GND pins (2, 5, 8, 11) -> vias behind the pads
    for port, e in esd.items():
        for (x, y) in e.values():
            poly('F.Cu', 'GND', [(x + 0.385, y), (x - 0.385, y), (x - 1.4, y)], STUB_W)
            via('GND', x - 1.4, y)
        for pin in ('2', '5', '8', '11', '17'):
            x, y = hdmi_pads[port][pin]
            poly('F.Cu', 'GND', [(x, y), (113.25, y)], 0.25)
            via('GND', 113.25, y)
    # In2 GND island: everything the B.Cu verticals and their via pairs cover
    bp = [p for p in p13 if p.on_b]
    if bp:
        island.append((min(p.xc for p in bp) - 2.2, 5.5, max(p.xc for p in bp) + 2.4, max(p.yv for p in bp) + 1.8))
    return dict(tracks=tracks, vias=vias, esd=esd, term=term, report=rep, keep=keep, island=island)


if __name__ == '__main__':
    import json
    import os
    import design
    here = os.path.dirname(os.path.abspath(__file__))
    plan = {(h, r, c): n for h, d in design.HEADER_PLAN.items() for (r, c), n in d.items()}
    pads = {}
    for port, y0 in ((1, 27.5), (2, 49.1), (3, 70.7)):     # receptacle centre y (gen_pcb slots)
        pads[port] = {str(k): (PAD_X, y0 + 4.75 - 0.5 * (k - 1)) for k in range(1, 20)}
    res = build(pads, plan)
    for r in sorted(res['report'], key=lambda r: r['pair']):
        print(r)
    print(len(res['tracks']), 'tracks', len(res['vias']), 'vias')
