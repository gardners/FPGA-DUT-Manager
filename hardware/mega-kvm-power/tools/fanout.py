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
    for t in board.GetTracks():     # existing (generator) tracks of other nets: sampled as small squares
        if t.GetClass() != 'PCB_VIA' and t.GetNetCode() != gnd.GetNetCode():
            a, b, hw = t.GetStart(), t.GetEnd(), T(t.GetWidth()) / 2
            n = max(1, int(T((b - a).EuclideanNorm()) / 0.1))
            for k in range(n + 1):
                x = T(a.x + (b.x - a.x) * k // n)
                y = T(a.y + (b.y - a.y) * k // n)
                pads.append(((x - hw, y - hw, x + hw, y + hw), False, False, None))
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


def gnd_fanout(board, gnd, frame, vd, vdr, fixed=None):
    fixed = fixed or {}
    ox, oy, w, h = frame
    pads, vias, zones = _obstacles(board, gnd)
    rv = vd / 2
    placed, miss = 0, []
    # pads inside a GND pour of their own (the bucks' PGND pours, with their via farms) need no fan-out
    gpours = [z.Outline() for z in board.Zones() if z.GetNetCode() == gnd.GetNetCode() and not z.GetIsRuleArea()
              and z.IsOnLayer(pcbnew.F_Cu) and z.GetAssignedPriority() > 0]
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        fx, fy = T(fp.GetPosition().x), T(fp.GetPosition().y)
        for p in fp.Pads():
            if p.GetNetCode() != gnd.GetNetCode() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if not p.IsOnLayer(pcbnew.F_Cu):
                continue
            if any(g.Contains(p.GetPosition()) for g in gpours):
                continue
            key = '%s.%s' % (fp.GetReference(), p.GetNumber())
            if key in fixed:      # hand-picked: a polyline from the pad centre (offsets in mm), the via at its end
                c = p.GetPosition()
                novia = fixed[key][-1] == 'novia'      # just a track to another GND pad
                pts = [c] + [pcbnew.VECTOR2I(c.x + MM(a), c.y + MM(b_)) for a, b_ in [q for q in fixed[key] if q != 'novia']]
                end = pts[-1]
                if not novia:
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(end)
                    v.SetWidth(MM(vd))
                    v.SetDrill(MM(vdr))
                    v.SetNet(gnd)
                    board.Add(v)
                for q0, q1 in zip(pts, pts[1:]):
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(q0)
                    t.SetEnd(q1)
                    t.SetWidth(MM(0.25))
                    t.SetLayer(pcbnew.F_Cu)
                    t.SetNet(gnd)
                    board.Add(t)
                if not novia:
                    vias.append((T(end.x), T(end.y), vd, True))
                placed += 1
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
    lays = (pcbnew.F_Cu, pcbnew.B_Cu) + ((pcbnew.In2_Cu,) if board.GetCopperLayerCount() >= 4 else ())
    for lay in lays:     # a stitching via must sit in GND copper on every routed layer it passes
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
    added = []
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
                added.append(v)
                n += 1
            x += pitch
        y += pitch
    return added


def power_stitch(board, net, frame, vd, vdr, pitch, region):
    """Vias joining a power net's F.Cu and B.Cu copper inside region (x0, y0, x1, y1, board frame): a via goes
    wherever it sits fully inside the net's fill on both outer layers, clear of other vias, holes and In2 tracks."""
    ox, oy, w, h = frame
    fills = {}
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        ps = pcbnew.SHAPE_POLY_SET()
        for z in board.Zones():
            if z.GetNetCode() == net.GetNetCode() and z.IsOnLayer(lay) and not z.GetIsRuleArea():
                ps.Append(z.GetFilledPolysList(lay))
        fills[lay] = ps
    vias = [(T(t.GetPosition().x), T(t.GetPosition().y)) for t in board.GetTracks() if t.GetClass() == 'PCB_VIA']
    in2 = [t for t in board.GetTracks() if t.GetClass() != 'PCB_VIA' and t.GetLayer() == pcbnew.In2_Cu
           and t.GetNetCode() != net.GetNetCode()]
    holes = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.HasHole():
                holes.append(_rect(p.GetBoundingBox()))
    rv = vd / 2 + 0.32           # the whole via plus the pour's clearance ring inside the fill
    added = []
    x0, y0, x1, y1 = region
    y = oy + y0
    while y <= oy + y1:
        x = ox + x0
        while x <= ox + x1:
            pts = [(x, y)] + [(x + rv * math.cos(a * math.pi / 4), y + rv * math.sin(a * math.pi / 4)) for a in range(8)]
            ok = all(fills[l].Contains(pcbnew.VECTOR2I(MM(px), MM(py))) for l in fills for px, py in pts) \
                and all(math.hypot(x - a, y - b) > max(pitch * 0.9, vd + 0.25) for a, b in vias) \
                and all(_dist_rect(x, y, r) > vd / 2 + 0.35 for r in holes)
            c = pcbnew.VECTOR2I(MM(x), MM(y))
            if ok:
                for t in in2:
                    if t.GetEffectiveShape(pcbnew.In2_Cu).Collide(c, MM(vd / 2 + 0.25 + T(t.GetWidth()) / 2)):
                        ok = False
                        break
            if ok:
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(c)
                v.SetWidth(MM(vd))
                v.SetDrill(MM(vdr))
                v.SetNet(net)
                board.Add(v)
                vias.append((x, y))
                added.append(v)
            x += pitch
        y += pitch
    return added


def _fragments(board, gnd, lay):
    """GND fill pieces on one layer: (SHAPE_POLY_SET of the outline, area)."""
    out = []
    for z in board.Zones():
        if z.GetNetCode() != gnd.GetNetCode() or z.GetIsRuleArea() or not z.IsOnLayer(lay):
            continue
        f = z.GetFilledPolysList(lay)
        for i in range(f.OutlineCount()):
            ps = pcbnew.SHAPE_POLY_SET()
            ps.AddOutline(f.Outline(i))
            out.append((ps, ps.Area()))
    return out


def prune(board, gnd, stitched):
    """Remove stitching vias that only join GND fill pieces holding nothing else of GND (no pad, track or
    other via) on either layer: such pairs would stay as islands that DRC reports as unconnected."""
    sid = {id(v) for v in stitched}
    anchors = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() == gnd.GetNetCode():
                for l in anchors:
                    if p.IsOnLayer(l):
                        anchors[l].append(p.GetPosition())
    keep_pos = {(v.GetPosition().x, v.GetPosition().y) for v in stitched}
    for t in board.GetTracks():
        if t.GetNetCode() != gnd.GetNetCode():
            continue
        if t.GetClass() == 'PCB_VIA':
            if (t.GetPosition().x, t.GetPosition().y) not in keep_pos:
                for l in anchors:
                    anchors[l].append(t.GetPosition())
        else:
            anchors[t.GetLayer()].extend([t.GetStart(), t.GetEnd()]) if t.GetLayer() in anchors else None
    frags = {l: _fragments(board, gnd, l) for l in anchors}

    def piece(l, pt):
        best = None
        for ps, a in frags[l]:
            if ps.Contains(pt) and (best is None or a < best[1]):
                best = (ps, a)
        return best

    removed = 0
    for v in stitched:
        ok = False
        for l in anchors:
            pc = piece(l, v.GetPosition())
            if pc and any(pc[0].Contains(a) for a in anchors[l]):
                ok = True
                break
        if not ok:
            board.Remove(v)
            removed += 1
    return removed


def heal(board, gnd, frame, vd, vdr, step=0.5):
    """Join GND fill pieces that are cut off from the main GND (the component holding the biggest B.Cu
    piece) by a via where one fits inside both that piece and a main piece on the other layer. Returns the
    number of vias added (call again after a refill until it returns 0)."""
    layers = (pcbnew.F_Cu, pcbnew.B_Cu)
    frags = {l: _fragments(board, gnd, l) for l in layers}
    parent = {(l, i): (l, i) for l in layers for i in range(len(frags[l]))}

    def find(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    def union(a, b):
        if a and b:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

    def piece(l, pt):
        best = None
        for i, (ps, a) in enumerate(frags[l]):
            if ps.Contains(pt) and (best is None or a < frags[l][best][1]):
                best = i
        return None if best is None else (l, best)

    # explicit item nodes: a via joins its F and B pieces, a pad the pieces of its layers, a track the pieces
    # of its own layer at both ends and whatever via / pad sits on its ends
    at = {}          # rounded position -> item nodes there (vias, pads) for track ends

    def key(q):
        return (round(q.x / 10000), round(q.y / 10000))      # 10 um
    k = 0
    for t in board.GetTracks():
        if t.GetNetCode() == gnd.GetNetCode() and t.GetClass() == 'PCB_VIA':
            node = ('via', k)
            k += 1
            parent[node] = node
            for l in layers:
                union(node, piece(l, t.GetPosition()))
            at.setdefault(key(t.GetPosition()), []).append(node)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() == gnd.GetNetCode():
                node = ('pad', k)
                k += 1
                parent[node] = node
                for l in layers:
                    if p.IsOnLayer(l):
                        union(node, piece(l, p.GetPosition()))
                at.setdefault(key(p.GetPosition()), []).append(node)
    for t in board.GetTracks():
        if t.GetNetCode() == gnd.GetNetCode() and t.GetClass() != 'PCB_VIA':
            node = ('trk', k)
            k += 1
            parent[node] = node
            for q in (t.GetStart(), t.GetEnd()):
                union(node, piece(t.GetLayer(), q))
                for other in at.get(key(q), []):
                    union(node, other)
    if not frags[pcbnew.B_Cu]:
        return 0
    mainb = max(range(len(frags[pcbnew.B_Cu])), key=lambda i: frags[pcbnew.B_Cu][i][1])
    main = find((pcbnew.B_Cu, mainb))
    added = 0
    rv = vd / 2 + 0.05
    for l in layers:
        other = layers[1] if l == layers[0] else layers[0]
        for i, (ps, a) in enumerate(frags[l]):
            if find((l, i)) == find((pcbnew.B_Cu, mainb)):
                continue
            bb = ps.BBox()
            x0, y0, x1, y1 = T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom())
            done = False
            y = y0 + rv
            while y < y1 - rv and not done:
                x = x0 + rv
                while x < x1 - rv and not done:
                    pts = [pcbnew.VECTOR2I(MM(x), MM(y))] + [
                        pcbnew.VECTOR2I(MM(x + rv * math.cos(k * math.pi / 4)), MM(y + rv * math.sin(k * math.pi / 4)))
                        for k in range(8)]
                    if all(ps.Contains(q) for q in pts):
                        for j, (po, ao) in enumerate(frags[other]):
                            if find((other, j)) == find((pcbnew.B_Cu, mainb)) and all(po.Contains(q) for q in pts):
                                v = pcbnew.PCB_VIA(board)
                                v.SetPosition(pts[0])
                                v.SetWidth(MM(vd))
                                v.SetDrill(MM(vdr))
                                v.SetNet(gnd)
                                board.Add(v)
                                union((l, i), (other, j))
                                added += 1
                                done = True
                                break
                    x += step
                y += step
    return added
