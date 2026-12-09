"""Grid maze router for the few connections Freerouting leaves open (run with KiCad's Python on the built board):

  flatpak run --command=python3 org.kicad.KiCad tools/hand_route.py JOBFILE

JOBFILE (JSON): a list of jobs {"net": N, "from": SPEC, "to": SPEC, "layers": ["F.Cu", "In2.Cu", "B.Cu"]}; a SPEC
is "pad:REF.NUM", "piece:LAYER:X,Y" (the net's fill piece on LAYER that contains board-local X,Y) or
"pt:LAYER:X,Y" (a 0.3 mm disc). Obstacles are all copper of other nets on each layer (pours included, so a
route never cuts a pour), grown by clearance + half the track width; GND fills on F.Cu / In2.Cu / B.Cu are not
obstacles (they re-flow around the new copper) but GND pads, tracks and vias are; In2.Cu keeps out of the
bucks' SW / inductor area. A* on a 0.1 mm grid, 8-way moves, vias (0.82 / 0.30) where a via fits on all three
layers. The routes are appended to mega-kvm-power-half/manual-tracks.json (board coordinates, 0.25 mm), which
pcb_build.py applies after tracks-half.json.
"""
import heapq
import json
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'mega-kvm-power-half', 'mega-kvm-power-half.kicad_pcb')
OUT = os.path.join(HERE, '..', 'mega-kvm-power-half', 'manual-tracks.json')
MM = pcbnew.FromMM
T = pcbnew.ToMM
G = 0.1                     # grid (mm)
CLR = 0.2 + 0.03            # board rule + margin for the grid
TW = 0.25
VD, VDR = 0.82, 0.3
VIA_COST = 25
OX, OY = 100.0, 100.0
IN2_KEEP_REFS = ('L61', 'L62', 'U71', 'U72')

b = pcbnew.LoadBoard(PCB)
LAYERS = {'F.Cu': pcbnew.F_Cu, 'In2.Cu': pcbnew.In2_Cu, 'B.Cu': pcbnew.B_Cu}


def obstacles(net, lay, grow, escape=None, skip=(), only=None):
    """only: just these nets' zone fills (the 'soft' pours a job may cross at a cost); skip: leave them out"""
    ps = pcbnew.SHAPE_POLY_SET()
    for fp in (b.GetFootprints() if only is None else []):
        for p in fp.Pads():
            if p.GetNetname().lstrip('/') != net and p.IsOnLayer(lay):
                p.TransformShapeToPolygon(ps, lay, MM(grow), MM(0.01), pcbnew.ERROR_OUTSIDE)
            if p.HasHole() and p.GetNetname().lstrip('/') != net:    # holes on every layer
                p.TransformHoleToPolygon(ps, MM(grow + 0.05), MM(0.01), pcbnew.ERROR_OUTSIDE)
    for t in (b.GetTracks() if only is None else []):
        if t.GetNetname().lstrip('/') == net:
            continue
        if t.GetClass() == 'PCB_VIA' or t.GetLayer() == lay:
            t.TransformShapeToPolygon(ps, lay, MM(grow), MM(0.01), pcbnew.ERROR_OUTSIDE)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(lay):
            continue
        n = z.GetNetname().lstrip('/')
        if n == net or n == 'GND' or n in skip or (only is not None and n not in only):
            continue
        f = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lay))
        f.Inflate(MM(grow), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.01))
        if escape is not None:      # a pour may re-flow around a short stub / via next to the end pads
            f.BooleanSubtract(escape)
        ps.BooleanAdd(f)
    if lay == pcbnew.In2_Cu and only is None:
        for fp in b.GetFootprints():
            if fp.GetReference() in IN2_KEEP_REFS:
                bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
                r = pcbnew.SHAPE_POLY_SET()
                r.NewOutline()
                e = MM(0.5 + grow)
                for x, y in ((bb.GetX() - e, bb.GetY() - e), (bb.GetRight() + e, bb.GetY() - e),
                             (bb.GetRight() + e, bb.GetBottom() + e), (bb.GetX() - e, bb.GetBottom() + e)):
                    r.Append(x, y)
                ps.BooleanAdd(r)
    return ps


def spec_poly(net, spec):
    kind, rest = spec.split(':', 1)
    ps = pcbnew.SHAPE_POLY_SET()
    if kind == 'pad':
        ref, num = rest.split('.')
        fp = b.FindFootprintByReference(ref)
        lays = []
        for p in fp.Pads():
            if p.GetNumber() == num:
                for ln, l in LAYERS.items():
                    if p.IsOnLayer(l):
                        q = pcbnew.SHAPE_POLY_SET()
                        p.TransformShapeToPolygon(q, l, 0, MM(0.01), pcbnew.ERROR_INSIDE)
                        lays.append((ln, q))
        return lays
    if kind == 'net':      # any copper of the net (tracks, vias, pads) except the pad named in rest ("REF.NUM")
        out = []
        for ln, l in LAYERS.items():
            q = pcbnew.SHAPE_POLY_SET()
            for t in b.GetTracks():
                if t.GetNetname().lstrip('/') == net and (t.GetClass() == 'PCB_VIA' or t.GetLayer() == l):
                    t.TransformShapeToPolygon(q, l, 0, MM(0.01), pcbnew.ERROR_INSIDE)
            for fp in b.GetFootprints():
                for p in fp.Pads():
                    if p.GetNetname().lstrip('/') == net and p.IsOnLayer(l) and \
                            '%s.%s' % (fp.GetReference(), p.GetNumber()) != rest:
                        p.TransformShapeToPolygon(q, l, 0, MM(0.01), pcbnew.ERROR_INSIDE)
            if q.OutlineCount():
                out.append((ln, q))
        return out
    ln, xy = rest.split(':')
    x, y = [float(v) for v in xy.split(',')]
    pt = pcbnew.VECTOR2I(MM(x + OX), MM(y + OY))
    if kind == 'pt':
        ps.NewOutline()
        for k in range(12):
            ps.Append(MM(x + OX + 0.15 * math.cos(k * math.pi / 6)), MM(y + OY + 0.15 * math.sin(k * math.pi / 6)))
        return [(ln, ps)]
    if kind == 'piece':
        for z in b.Zones():
            if z.GetNetname().lstrip('/') == net and z.IsOnLayer(LAYERS[ln]) and not z.GetIsRuleArea():
                f = z.GetFilledPolysList(LAYERS[ln])
                for i in range(f.OutlineCount()):
                    q = pcbnew.SHAPE_POLY_SET()
                    q.AddOutline(f.Outline(i))
                    if q.Contains(pt):
                        q.Deflate(MM(TW / 2 + 0.02), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.01))
                        return [(ln, q)]
        raise SystemExit('no %s piece of %s at %s' % (ln, net, xy))
    raise SystemExit('bad spec ' + spec)


def route(job):
    global G, CLR, TW
    G = job.get('grid', 0.1)
    TW = job.get('width', 0.25)
    CLR = job.get('clearance', 0.23)
    net = job['net']
    lays = job.get('layers', ['F.Cu', 'In2.Cu', 'B.Cu'])
    src, dst = spec_poly(net, job['from']), spec_poly(net, job['to'])
    allp = [q for _, q in src + dst]
    x0 = min(T(q.BBox().GetX()) for q in allp) - job.get('margin', 8)
    y0 = min(T(q.BBox().GetY()) for q in allp) - job.get('margin', 8)
    x1 = max(T(q.BBox().GetRight()) for q in allp) + job.get('margin', 8)
    y1 = max(T(q.BBox().GetBottom()) for q in allp) + job.get('margin', 8)
    if 'window' in job:
        x0, y0, x1, y1 = [v + o for v, o in zip(job['window'], (OX, OY, OX, OY))]
    x0, y0 = max(x0, OX + 0.6), max(y0, OY + 0.6)
    # put the grid on the centre of the 'from' pad (fine-pitch pins only have room on their centre line)
    if job['from'].startswith('pad:'):
        cb = src[0][1].BBox().Centre()
        x0 -= (x0 - T(cb.x)) % G
        y0 -= (y0 - T(cb.y)) % G
    x1, y1 = min(x1, OX + 115 - 0.6), min(y1, OY + 138.5 - 0.6)
    nx, ny = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
    win = pcbnew.SHAPE_POLY_SET()
    win.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        win.Append(MM(x), MM(y))

    def grid(ps):
        ps = pcbnew.SHAPE_POLY_SET(ps)
        ps.BooleanIntersection(win)
        cells = bytearray(nx * ny)
        if ps.OutlineCount() == 0:
            return cells
        for j in range(ny):
            yy = MM(y0 + j * G)
            for i in range(nx):
                if ps.Contains(pcbnew.VECTOR2I(MM(x0 + i * G), yy)):
                    cells[j * nx + i] = 1
        return cells
    esc = None
    if job.get('escape'):
        esc = pcbnew.SHAPE_POLY_SET()
        for _, q in {'from': src, 'to': dst}.get(job.get('escape_on'), src + dst):
            e = pcbnew.SHAPE_POLY_SET(q)
            e.Inflate(MM(job['escape']), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.01))
            esc.BooleanAdd(e)
    blocked, viab = {}, None
    soft = set(job.get('soft', ()))     # pours this job may cut through, at soft_cost per step
    SC = job.get('soft_cost', 20)
    softg = {}
    for ln in lays:
        blocked[ln] = grid(obstacles(net, LAYERS[ln], CLR + TW / 2, esc, skip=soft))
        softg[ln] = grid(obstacles(net, LAYERS[ln], CLR + TW / 2, esc, only=soft)) if soft else bytearray(nx * ny)
        for i in range(nx):       # the window's own border is not inside the clipped obstacles: keep off it
            blocked[ln][i] = blocked[ln][(ny - 1) * nx + i] = 1
        for j in range(ny):
            blocked[ln][j * nx] = blocked[ln][j * nx + nx - 1] = 1
    vb = bytearray(nx * ny)
    for ln in ('F.Cu', 'In2.Cu', 'B.Cu'):
        g = grid(obstacles(net, LAYERS[ln], CLR + VD / 2, esc, skip=soft))
        for k in range(nx * ny):
            vb[k] |= g[k]
    goal = {ln: bytearray(nx * ny) for ln in lays}
    start = []
    for ln, q in dst:
        if ln in goal:
            goal[ln] = bytes(a | b_ for a, b_ in zip(goal[ln], grid(q)))
    for ln, q in src:
        if ln in lays:
            g = grid(q)
            start += [(ln, k) for k in range(nx * ny) if g[k]]
    if not start:
        raise SystemExit('no start cells for %s' % job)
    gx = [k % nx for ln in goal for k in range(nx * ny) if goal[ln][k]]
    gy = [k // nx for ln in goal for k in range(nx * ny) if goal[ln][k]]
    if not gx:
        raise SystemExit('no goal cells for %s' % job)
    cx, cy = sum(gx) / len(gx), sum(gy) / len(gy)

    def h(k):
        return 0.0
    li = {ln: n for n, ln in enumerate(lays)}
    dist = {}
    prev = {}
    pq = []
    for ln, k in start:
        dist[(ln, k)] = 0
        heapq.heappush(pq, (0, ln, k))
    end = None
    moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    while pq:
        d, ln, k = heapq.heappop(pq)
        if d > dist.get((ln, k), 1e18):
            continue
        if goal[ln][k]:
            end = (ln, k)
            break
        i, j = k % nx, k // nx
        for di, dj, c in moves:
            ii, jj = i + di, j + dj
            if 0 <= ii < nx and 0 <= jj < ny:
                kk = jj * nx + ii
                if blocked[ln][kk] and not goal[ln][kk]:
                    continue
                nd = d + c + (SC * c if softg[ln][kk] else 0)
                if nd < dist.get((ln, kk), 1e18):
                    dist[(ln, kk)] = nd
                    prev[(ln, kk)] = (ln, k)
                    heapq.heappush(pq, (nd, ln, kk))
        if not vb[k]:
            for l2 in lays:
                if l2 != ln and not blocked[l2][k]:
                    nd = d + VIA_COST + (SC * 3 if any(softg[x][k] for x in lays) else 0)
                    if nd < dist.get((l2, k), 1e18):
                        dist[(l2, k)] = nd
                        prev[(l2, k)] = (ln, k)
                        heapq.heappush(pq, (nd, l2, k))
    if not end:
        print('  explored %d states from %d start cells; goal cells %d; window %.1f-%.1f x %.1f-%.1f'
              % (len(dist), len(start), len(gx), x0 - OX, x1 - OX, y0 - OY, y1 - OY))
        return None
    path = [end]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    path.reverse()
    tracks, vias = [], []

    def xy(k):
        return [round(x0 + (k % nx) * G, 4), round(y0 + (k // nx) * G, 4)]
    seg_start = path[0]
    for a, c in zip(path, path[1:]):
        if a[0] != c[0]:
            vias.append({'at': xy(a[1]), 'd': VD, 'drill': VDR, 'net': net})
    # straight-line merging per layer
    runs = []
    cur = [path[0]]
    for p in path[1:]:
        if p[0] != cur[-1][0]:
            runs.append(cur)
            cur = [p]
        else:
            cur.append(p)
    runs.append(cur)
    for run in runs:
        pts = [xy(k) for _, k in run]
        simp = [pts[0]]
        for m in range(1, len(pts) - 1):
            d1 = (pts[m][0] - simp[-1][0], pts[m][1] - simp[-1][1])
            d2 = (pts[m + 1][0] - pts[m][0], pts[m + 1][1] - pts[m][1])
            if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 1e-9:
                simp.append(pts[m])
        simp.append(pts[-1])
        for a, c in zip(simp, simp[1:]):
            if a != c:
                tracks.append({'a': a, 'b': c, 'w': TW, 'layer': run[0][0], 'net': net})
    return tracks, vias


if __name__ == '__main__':
    jobs = json.load(open(sys.argv[1]))
    data = json.load(open(OUT)) if os.path.exists(OUT) else {'note': 'hand-placed tracks (tools/hand_route.py and '
                                                                      'edits); board coordinates in mm',
                                                             'tracks': [], 'vias': []}
    for job in jobs:
        r = route(job)
        if not r:
            print('NO ROUTE', job)
            continue
        tr, vi = r
        data['tracks'] += tr
        data['vias'] += vi
        ni = b.FindNet('/' + job['net'])
        for t in tr:      # later jobs see this copper
            o = pcbnew.PCB_TRACK(b)
            o.SetStart(pcbnew.VECTOR2I(MM(t['a'][0]), MM(t['a'][1])))
            o.SetEnd(pcbnew.VECTOR2I(MM(t['b'][0]), MM(t['b'][1])))
            o.SetWidth(MM(t['w']))
            o.SetLayer(b.GetLayerID(t['layer']))
            o.SetNet(ni)
            b.Add(o)
        for v in vi:
            o = pcbnew.PCB_VIA(b)
            o.SetPosition(pcbnew.VECTOR2I(MM(v['at'][0]), MM(v['at'][1])))
            o.SetWidth(MM(v['d']))
            o.SetDrill(MM(v['drill']))
            o.SetNet(ni)
            b.Add(o)
        print('routed %s %s -> %s: %d segments, %d vias' % (job['net'], job['from'], job['to'], len(tr), len(vi)))
    json.dump(data, open(OUT, 'w'), indent=0)
