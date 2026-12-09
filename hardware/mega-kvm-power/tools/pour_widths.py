"""Narrowest point of each high-current copper path on the routed half-board (KiCad's Python):

  flatpak run --command=python3 org.kicad.KiCad tools/pour_widths.py

For a path (net, layer, terminal A, terminals B...), the copper of that net on that layer (pour fill, pads and
tracks) is shrunk by w/2 for growing w; the narrowest width is the largest w for which A and every B are still
joined. A terminal counts as reached when the shrunk copper comes within w/2 + 0.8 mm of it, so the pads at the
ends (a fuse pin, an eFuse bar, a terminal pin) do not set the result: it is the width of the pour between them.
"""
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 and __name__ == '__main__' else
                     os.path.join(HERE, '..', 'mega-kvm-power-half', 'mega-kvm-power-half.kicad_pcb'))
MM = pcbnew.FromMM
OX, OY = 100.0, 100.0
L = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}


def pad(ref, num):
    fp = b.FindFootprintByReference(ref)
    ps = [p for p in fp.Pads() if p.GetNumber() == num]
    best = max(ps, key=lambda p: p.GetBoundingBox().GetArea())
    c = best.GetPosition()
    return (pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY)


def copper(net, lay):
    ps = pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if z.GetNetname().lstrip('/') == net and z.IsOnLayer(lay) and not z.GetIsRuleArea():
            f = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lay))
            f.Unfracture()     # fills are stored fractured (holes joined by zero-width slits)
            ps.BooleanAdd(f)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname().lstrip('/') == net and p.IsOnLayer(lay):
                q = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(q, lay, 0, MM(0.01), pcbnew.ERROR_INSIDE)
                ps.BooleanAdd(q)
    for t in b.GetTracks():
        if t.GetNetname().lstrip('/') == net and (t.GetClass() == 'PCB_VIA' or t.GetLayer() == lay):
            q = pcbnew.SHAPE_POLY_SET()
            t.TransformShapeToPolygon(q, lay, 0, MM(0.01), pcbnew.ERROR_INSIDE)
            ps.BooleanAdd(q)
    ps.Simplify()
    return ps


def joined(cu, w, pts):
    s = pcbnew.SHAPE_POLY_SET(cu)
    s.Deflate(MM(w / 2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.02))
    reach = MM(w / 2 + 0.8)
    pieces = []
    for x, y in pts:
        v = pcbnew.VECTOR2I(MM(x + OX), MM(y + OY))
        hit = None
        for i in range(s.OutlineCount()):
            o = pcbnew.SHAPE_POLY_SET()
            o.AddOutline(s.Outline(i))
            if o.Contains(v) or o.Collide(v, reach):
                hit = i
                break
        if hit is None:
            return False
        pieces.append(hit)
    return len(set(pieces)) == 1


def narrowest(net, layer, a, bs):
    if layer == 'F+B':     # both outer layers in parallel (joined by stitching vias): their union, an estimate
        cu = copper(net, L['F'])
        cu.BooleanAdd(copper(net, L['B']))
    else:
        cu = copper(net, L[layer])
    res = []
    for bpt in bs:
        lo, hi = 0.0, 30.0
        if not joined(cu, 0.05, [a, bpt]):
            res.append(0.0)
            continue
        for _ in range(12):
            mid = (lo + hi) / 2
            if joined(cu, mid, [a, bpt]):
                lo = mid
            else:
                hi = mid
        res.append(lo)
    return res


def cell_x(n):
    return 100.1 - 13.5 * n + 6.4


PATHS = [
    ('IN1_RAW (25 A)', 'IN1_RAW', 'F', pad('J50', '1'), [pad('F1', '1')]),
    ('IN1_RAW B.Cu copy', 'IN1_RAW', 'B', pad('J50', '1'), [pad('F1', '1')]),
    ('IN2_RAW (15 A)', 'IN2_RAW', 'F', pad('J52', '2'), [pad('F2', '1')]),
    ('IN3_RAW (10 A, B.Cu)', 'IN3_RAW', 'B', pad('J53', '1'), [pad('F3', '1')]),
    ('V1 (25 A)', 'V1', 'F', pad('F1', '2'), [pad('Q501', '5'), pad('Q502', '5')]),
    ('V2 (15 A)', 'V2', 'F', pad('F2', '2'), [pad('Q505', '5')]),
    ('V3 (10 A)', 'V3', 'F', pad('F3', '2'), [pad('Q507', '5')]),
    ('VBUS (25 A): FETs -> eFuse IN feeds', 'VBUS', 'F', pad('Q503', '5'),
     [(cell_x(n) - 0.25, 111.2) for n in range(4)] + [(54.0 - 0.25, 111.2)]),
    ('VIN5VA column (F)', 'VIN5VA', 'F', (28.7, 84.75), [pad('U71', '8'), pad('C604', '1')]),
    ('VIN5VB column (F)', 'VIN5VB', 'F', (14.2, 75.0), [pad('U72', '8'), pad('C644', '1')]),
    ('VIN5VA strip (B.Cu)', 'VIN5VA', 'B', (28.7, 84.75), [(68.5, 84.75)]),
    ('VIN5VB strip (B.Cu)', 'VIN5VB', 'B', (14.2, 75.0), [(57.9, 75.0)]),
    ('B5VA: inductor -> U61 IN feed', 'B5VA', 'F', pad('L61', '2'), [(24.55, 114.6)]),
    ('B5VB: inductor -> U62 IN feed', 'B5VB', 'F', pad('L62', '2'), [(24.55 - 14.7, 114.6)]),
    ('B5VA with the B.Cu bridge', 'B5VA', 'F+B', pad('L61', '2'), [(24.55, 114.6)]),
    ('B5VB with the B.Cu bridge', 'B5VB', 'F+B', pad('L62', '2'), [(24.55 - 14.7, 114.6)]),
    ('OUT5VA: U61 OUT -> J61', 'OUT5VA', 'F', (25.05, 118.4), [pad('J61', '1')]),
    ('OUT5VB: U62 OUT -> J62', 'OUT5VB', 'F', (25.05 - 14.7, 118.4), [pad('J62', '1')]),
] + [('OUT%d (CH%d): eFuse OUT -> J1%d' % (n, n, n), 'OUT%d' % n, 'F', (cell_x(n) + 0.25, 117.2), [pad('J1%d' % n, '1')])
     for n in range(4)] + [
    ('AON12: U9 OUT -> J20 / J22 / fan block', 'AON12', 'F', (54.25, 117.2), [pad('J20', '1'), pad('J22', '1'), pad('U30', '4')]),
]

if __name__ == '__main__':
    for name, net, layer, a, bs in PATHS:
        ws = narrowest(net, layer, a, bs)
        print('%-42s %-5s  narrowest %s mm' % (name, layer, ' / '.join('%.1f' % w for w in ws)))
