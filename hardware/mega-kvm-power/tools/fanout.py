"""GND vias for the power half-board (run inside pcb_build.py, KiCad's Python).

gnd_fanout(): before routing, every F.Cu SMD pad on GND gets its own via to the
B.Cu GND plane (with a short track), placed outward from the part where it
keeps clear of every other-net pad, the narrow B.Cu power strips and the other
vias. GND is not routed by Freerouting (tools/route.py takes it out of the
DSN), so these vias, the F.Cu GND fill and the B.Cu plane are GND's whole
connection; DRC's unconnected check proves it.

stitch(): after routing and the first fill, GND vias on a grid wherever a via
fits entirely inside both the F.Cu and the B.Cu GND fill (ties the two pours
together; denser where asked, e.g. under the buck PGND and the eFuse rows).
"""
import math

import pcbnew

MM = pcbnew.FromMM
T = pcbnew.ToMM
CLR = 0.3            # via / fan-out track to other-net copper (board rule 0.2)
EDGE = 1.0


def _rect(bb):
    return (T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom()))


def _dist_rect(x, y, r):
    dx = max(r[0] - x, 0, x - r[2])
    dy = max(r[1] - y, 0, y - r[3])
    return math.hypot(dx, dy)


def _obstacles(board, gnd):
    """(rect, is_gnd, layers) for pads, and existing vias (x, y, d, net)."""
    pads = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            r = _rect(p.GetBoundingBox())
            th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            pads.append((r, p.GetNetCode() == gnd.GetNetCode() and p.GetNetCode() > 0, th, p))
    vias = []
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            vias.append((T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetWidth(pcbnew.F_Cu)),
                         t.GetNetCode() == gnd.GetNetCode()))
    zones = []
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetCode() == gnd.GetNetCode():
            continue
        name = z.GetNetname().lstrip('/')
        # B.Cu power strips, and the F.Cu copper that must stay whole (inputs, SW nodes)
        if z.IsOnLayer(pcbnew.B_Cu) or name.startswith(('IN1', 'IN2', 'IN3', 'SW5V')):
            zones.append(_rect(z.Outline().BBox()))
    return pads, vias, zones


def gnd_fanout(board, gnd, frame, vd, vdr):
    ox, oy, w, h = frame
    pads, vias, zones = _obstacles(board, gnd)
    rv = vd / 2
    placed, miss = 0, []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        fx, fy = T(fp.GetPosition().x), T(fp.GetPosition().y)
        for p in fp.Pads():
            if p.GetNetCode() != gnd.GetNetCode() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if not p.IsOnLayer(pcbnew.F_Cu):
                continue
            cx, cy = T(p.GetPosition().x), T(p.GetPosition().y)
            own = _rect(p.GetBoundingBox())
            # a GND via already within reach of this pad (PGND via farms): nothing to add
            if any(g and _dist_rect(vx, vy, own) < rv + 0.6 for vx, vy, d, g in vias):
                continue
            hw, hh = (own[2] - own[0]) / 2, (own[3] - own[1]) / 2
            tw = max(0.25, min(0.4, 2 * hw, 2 * hh))
            ox_, oy_ = cx - fx, cy - fy
            n = math.hypot(ox_, oy_) or 1.0
            dirs = []
            for k in range(16):
                a = k * math.pi / 8
                dx, dy = math.cos(a), math.sin(a)
                dirs.append((-(dx * ox_ + dy * oy_) / n, k, dx, dy))
            dirs.sort()
            best = None
            for step in range(0, 14):
                for _, k, dx, dy in dirs:
                    ext = abs(dx) * hw + abs(dy) * hh
                    d = ext + CLR + rv + 0.1 + 0.2 * step
                    vx, vy = cx + dx * d, cy + dy * d
                    if not (ox + EDGE + rv < vx < ox + w - EDGE - rv and oy + EDGE + rv < vy < oy + h - EDGE - rv):
                        continue
                    ok = True
                    for r, g, th, q in pads:
                        if q is p:
                            continue
                        lim = rv + (0.15 if g and not th else CLR)
                        if th:
                            lim = rv + 0.4
                        if _dist_rect(vx, vy, r) < lim:
                            ok = False
                            break
                        if not g:   # the fan-out track (pad centre -> via) keeps clear of other nets
                            for s in range(0, 21):
                                tx = cx + dx * d * s / 20
                                ty = cy + dy * d * s / 20
                                if _dist_rect(tx, ty, r) < tw / 2 + 0.2 - 1e-3:
                                    ok = False
                                    break
                            if not ok:
                                break
                    if not ok:
                        continue
                    if any(math.hypot(vx - x2, vy - y2) < (rv + d2 / 2 + (0.25 if g2 else CLR)) for x2, y2, d2, g2 in vias):
                        continue
                    if any(_dist_rect(vx, vy, z) < rv + 0.35 for z in zones):
                        continue
                    best = (vx, vy)
                    break
                if best:
                    break
            if not best:
                miss.append('%s.%s' % (fp.GetReference(), p.GetNumber()))
                continue
            vx, vy = best
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(MM(vx), MM(vy)))
            v.SetWidth(MM(vd))
            v.SetDrill(MM(vdr))
            v.SetNet(gnd)
            board.Add(v)
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(p.GetPosition())
            t.SetEnd(pcbnew.VECTOR2I(MM(vx), MM(vy)))
            t.SetWidth(MM(tw))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(gnd)
            board.Add(t)
            vias.append((vx, vy, vd, True))
            placed += 1
    return placed, miss


def stitch(board, gnd, frame, vd, vdr, pitch):
    ox, oy, w, h = frame
    fills = {}
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        ps = pcbnew.SHAPE_POLY_SET()
        for z in board.Zones():
            if z.GetNetCode() == gnd.GetNetCode() and z.IsOnLayer(lay) and not z.GetIsRuleArea():
                ps.Append(z.GetFilledPolysList(lay))
        fills[lay] = ps
    vias = [(T(t.GetPosition().x), T(t.GetPosition().y)) for t in board.GetTracks() if t.GetClass() == 'PCB_VIA']
    holes = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.HasHole():
                holes.append(_rect(p.GetBoundingBox()))
    rv = vd / 2 + 0.05
    n = 0
    y = oy + 2.0
    while y < oy + h - 1.5:
        x = ox + 2.0
        while x < ox + w - 1.5:
            pts = [(x, y)] + [(x + rv * math.cos(a * math.pi / 4), y + rv * math.sin(a * math.pi / 4)) for a in range(8)]
            if all(fills[l].Contains(pcbnew.VECTOR2I(MM(px), MM(py))) for l in fills for px, py in pts) \
                    and all(math.hypot(x - a, y - b) > pitch * 0.6 for a, b in vias) \
                    and all(_dist_rect(x, y, r) > vd / 2 + 0.3 for r in holes):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                v.SetWidth(MM(vd))
                v.SetDrill(MM(vdr))
                v.SetNet(gnd)
                board.Add(v)
                vias.append((x, y))
                n += 1
            x += pitch
        y += pitch
    return n
