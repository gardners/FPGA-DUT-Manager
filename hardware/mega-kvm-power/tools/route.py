#!/usr/bin/env python3
"""Autorouting of the power half-board (issue 0055): a Specctra round trip
through Freerouting, adapted from hardware/mega-kvm-shield/scripts/route.py.
`tools/route.sh` runs every step:

  NO_TRACKS=1 pcb_build.py half      board with polygons, no stored tracks
  route.py export half               board -> route/half.dsn
  freerouting                        route/half.dsn -> route/half.ses
  route.py import half               route/half.ses -> mega-kvm-power-half/tracks-half.json
  pcb_build.py half                  board with polygons + the stored tracks

The tracks file holds tracks and vias in KiCad board coordinates;
pcb_build.py adds them after placement and polygons, so the board stays fully
generated (tools/build_all.sh keeps the routing as long as the tracks file
exists). Delete it to get the unrouted board back; re-run tools/route.sh after
any placement or netlist change (pcb_build.py drops stored tracks whose net no
longer exists, but DRC is the real check).

High-current copper is NOT routed here: it is the polygons drawn by
tools/placement_half.py. They go to Freerouting as planes (conduction areas),
so pads inside their own net's polygon count as connected; other nets may
cross them (KiCad's fill keeps the clearance), except inside the "corridor"
keepouts (placement cfg 'keepouts'), where the current flows and no signal
may cut the copper. GND: the B.Cu pour is a plane (Freerouting drops a via
from each GND pad to it); the F.Cu GND fill is not exported (it is only
added copper, and would make Freerouting think F.Cu GND pads are connected
without a via).
"""
import json
import os
import re
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
RDIR = os.path.join(PROJ, 'route')
MM = pcbnew.FromMM
sys.path.insert(0, HERE)

BOARDS = {
    'half': dict(pcb=os.path.join(PROJ, 'mega-kvm-power-half', 'mega-kvm-power-half.kicad_pcb'),
                 tracks=os.path.join(PROJ, 'mega-kvm-power-half', 'tracks-half.json')),
}

# Router track widths (mm) by net; everything else 0.25 mm (signals).
# Power nets carried by polygons only need short stubs from a pad to their
# polygon or between small parts; the widths cover the stub's current.
WIDE = {
    'VBUS': 0.5, 'AON12': 0.5, 'VIN_OR': 0.3,     # +3V3 / ARD5V (< 50 mA) route as signals: they reach 0.5 mm-pitch pins
    'FANPWR0': 0.5, 'FANPWR1': 0.5, 'FANPWR2': 0.5, 'FANPWR3': 0.5,
    'OUT0': 0.3, 'OUT1': 0.3, 'OUT2': 0.3, 'OUT3': 0.3, 'OUT5VA': 0.3, 'OUT5VB': 0.3,
    'B5VA': 0.3, 'B5VB': 0.3,
}
SIG_W = 0.25
MIN_W = 0.2                 # Freerouting necks tracks at pads; never below this (JLC 2 oz: 0.16)
ROUTE_CLEARANCE_UM = 230    # router clearance: board rule 0.2 mm + margin (Freerouting's pad shapes are approximate)
FINE_FP = ('RPW0010A', 'RPA0010A', 'MSOP-10')   # 0.45-0.5 mm pitch: their nets route 0.2 mm wide, 0.21 mm apart
FINE_W_UM, FINE_CLR_UM = 200, 210
EDGE_INSET_UM = 500         # copper keeps >= 0.5 mm from the outline (board rule 0.3)
VIA = 'Via[0-1]_820:300_um'  # signal via: 0.82 / 0.30 mm (0.26 mm ring, JLC 2 oz PTH >= 0.254)
VIA_PWR = 'Via[0-1]_1000:450_um'


def mm(v):
    return round(pcbnew.ToMM(v), 4)


def board_items(b):
    tracks, vias = [], []
    for t in b.GetTracks():
        net = t.GetNetname().lstrip('/')
        if t.GetClass() == 'PCB_VIA':
            vias.append({'at': [mm(t.GetPosition().x), mm(t.GetPosition().y)],
                         'd': mm(t.GetWidth(pcbnew.F_Cu)), 'drill': mm(t.GetDrill()), 'net': net})
        else:
            tracks.append({'a': [mm(t.GetStart().x), mm(t.GetStart().y)],
                           'b': [mm(t.GetEnd().x), mm(t.GetEnd().y)],
                           'w': max(mm(t.GetWidth()), MIN_W),
                           'layer': b.GetLayerName(t.GetLayer()), 'net': net})
    return tracks, vias


def keepout_polys(b):
    """Rule areas drawn by pcb_build.py from the placement's 'keepouts' (corridors)."""
    out = []
    for z in b.Zones():
        if not z.GetIsRuleArea() or not z.GetDoNotAllowTracks():     # pour-only keepouts: tracks welcome
            continue
        ol = z.Outline().Outline(0)
        lays = [b.GetLayerName(l) for l in (pcbnew.F_Cu, pcbnew.B_Cu) if z.IsOnLayer(l)]
        out.append((lays, [(mm(ol.CPoint(i).x), mm(ol.CPoint(i).y)) for i in range(ol.PointCount())]))
    return out


KO_GRID = 0.5      # keepout raster (mm)
# smaller windows where a pour is narrow between parts: the B5V spines to the 5 V output eFuses, the fan block,
# the fused-input pours (a wide window there let tracks cut them)
WINDOW_BY_NET = {'B5VA': 1.2, 'B5VB': 1.2, 'AON12': 1.6, 'V1': 1.2, 'V2': 1.2, 'V3': 1.2,
                 'OUT5VA': 1.6, 'OUT5VB': 1.6, 'VIN5VA': 0.0, 'VIN5VB': 0.0, 'SW5VA': 1.0, 'SW5VB': 1.0}
# hard F.Cu keepouts (no windows), board-local mm: the B5V spines from the 5 V output caps down to the output
# eFuses' IN bars (U61 / U62), which the signals to the eFuses' left pins must not cross
HARD_F = [(23.3, 108.3, 25.9, 115.0), (23.3 - 14.7, 108.3, 25.9 - 14.7, 115.0)]
# Passages (board-local mm, F.Cu): places where signals must cross a pour on F.Cu because B.Cu is taken there
# too. The fan block's AON12 bottom edge sits over the VIN5VB strip (B.Cu, y 73.9-76.1): the EMC2302 PWM / tach
# lines (U14/U15, below) reach the fan cells (above) through this gap, which only trims the edge of the pour.
PASSAGES = [(36.0, 71.0, 55.5, 76.5)]
KO_INSET = float(os.environ.get('KO_INSET', 1.5))     # keepouts stop this far inside a pour's outline: wires may attach to the pour there
KO_WINDOW = float(os.environ.get('KO_WINDOW', 2.5))    # around every other-net pad inside a pour: room for its escape stub and via


def power_keepouts(b):
    """Keepout rectangles over the high-current pours, so routed signals never cut them: on F.Cu every non-GND
    pour except near pads of other routed nets (windows); on B.Cu the power strips (vias excluded too)."""
    pads = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            n = p.GetNetname().lstrip('/')
            if n and n != 'GND' and not n.startswith('unconnected'):
                bb = p.GetBoundingBox()
                pads.append((n, mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()),
                             p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu)))
    out = []
    for lay, lname in ((pcbnew.F_Cu, 'F.Cu'), (pcbnew.B_Cu, 'B.Cu')):
        chans = [(x0 + 100, y0 + 100, x1 + 100, y1 + 100) for x0, y0, x1, y1 in PASSAGES] if lay == pcbnew.F_Cu else []
        # pour-free channels (eFuse pins): open to the router
        for z in b.Zones():
            if z.GetIsRuleArea() and not z.GetDoNotAllowTracks() and z.IsOnLayer(lay):
                bb = z.Outline().BBox()
                chans.append((mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())))
        cells = set()
        for z in b.Zones():
            net = z.GetNetname().lstrip('/')
            if z.GetIsRuleArea() or net == 'GND' or not z.IsOnLayer(lay):
                continue
            ol = z.Outline()
            bb = ol.BBox()
            x0, y0, x1, y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
            # narrow copper (B.Cu strips, small islands): keep out right up to the outline
            inset = 0.0 if (lay == pcbnew.B_Cu or min(x1 - x0, y1 - y0) < 6.0
                            or net.startswith(('VIN5V', 'SW5V', 'IN1_', 'IN2_', 'IN3_'))) else KO_INSET
            kw = min(KO_WINDOW, WINDOW_BY_NET.get(net, KO_WINDOW))
            wins = [(a - kw, c - kw, d + kw, e + kw) for n, a, c, d, e, onf, onb in pads
                    if n != net and (onf if lay == pcbnew.F_Cu else onb)
                    and a < x1 + 2 and d > x0 - 2 and c < y1 + 2 and e > y0 - 2] + chans
            gx = round(x0 / KO_GRID)
            while gx * KO_GRID < x1:
                gy = round(y0 / KO_GRID)
                while gy * KO_GRID < y1:
                    cx, cy = (gx + 0.5) * KO_GRID, (gy + 0.5) * KO_GRID
                    pts = [(cx, cy)] + [(cx + inset * dx, cy + inset * dy)
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
                    if all(ol.Contains(pcbnew.VECTOR2I(MM(px), MM(py))) for px, py in pts) and \
                            not any(w[0] <= cx <= w[2] and w[1] <= cy <= w[3] for w in wins):
                        cells.add((gx, gy))
                    gy += 1
                gx += 1
        if lay == pcbnew.F_Cu:
            for xa, ya, xb, yb in HARD_F:
                for gx in range(int((xa + 100) / KO_GRID), int((xb + 100) / KO_GRID)):
                    for gy in range(int((ya + 100) / KO_GRID), int((yb + 100) / KO_GRID)):
                        cells.add((gx, gy))
        # rows of runs -> rectangles, merged down while the run repeats
        rows = {}
        for gx, gy in cells:
            rows.setdefault(gy, []).append(gx)
        runs = {}
        for gy, xs in rows.items():
            xs.sort()
            r, start = [], xs[0]
            for a, bq in zip(xs, xs[1:] + [None]):
                if bq != a + 1:
                    r.append((start, a + 1))
                    start = bq
            runs[gy] = r
        done = set()
        for gy in sorted(runs):
            for run in runs[gy]:
                if (gy, run) in done:
                    continue
                y2 = gy + 1
                while run in runs.get(y2, []):
                    done.add((y2, run))
                    y2 += 1
                xa, xb, ya, yb = run[0] * KO_GRID, run[1] * KO_GRID, gy * KO_GRID, y2 * KO_GRID
                out.append(([lname], [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]))
    return out


def export(which):
    cfg = BOARDS[which]
    os.makedirs(RDIR, exist_ok=True)
    b = pcbnew.LoadBoard(cfg['pcb'])
    base_tracks, base_vias = board_items(b)
    if not os.environ.get('INCREMENTAL'):
        # INCREMENTAL=1: the board carries a previous routing; it goes to the router as fixed wiring and the
        # router only adds what is missing (the generator-only base list from the first export is kept)
        json.dump({'tracks': base_tracks, 'vias': base_vias},
                  open(os.path.join(RDIR, which + '-base.json'), 'w'), indent=0)
    kos = keepout_polys(b) + power_keepouts(b)
    in2_keep = []        # buck SW pours, inductors and buck ICs (board mm), expanded 0.5 mm
    for fp in b.GetFootprints():
        if fp.GetReference() in ('L61', 'L62', 'U71', 'U72'):
            bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
            in2_keep.append((mm(bb.GetX()) - 0.5, mm(bb.GetY()) - 0.5, mm(bb.GetRight()) + 0.5, mm(bb.GetBottom()) + 0.5))
    for z in b.Zones():
        if z.GetNetname().lstrip('/').startswith('SW5V'):
            bb = z.Outline().BBox()
            in2_keep.append((mm(bb.GetX()) - 0.5, mm(bb.GetY()) - 0.5, mm(bb.GetRight()) + 0.5, mm(bb.GetBottom()) + 0.5))
    fine_nets = set()        # (the SWIG objects are unusable after ExportSpecctraDSN: collect this first)
    for fp in b.GetFootprints():
        if any(k in fp.GetFPID().GetLibItemName().wx_str() for k in FINE_FP):
            for p in fp.Pads():
                n = p.GetNetname().lstrip('/')
                if n and n != 'GND' and n not in WIDE and not n.startswith('unconnected'):
                    fine_nets.add('/' + n)
    gnd_items = [(mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)))
                 for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname().lstrip('/') == 'GND']
    gnd_tracks = [(b.GetLayerName(t.GetLayer()), mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x),
                   mm(t.GetEnd().y), mm(t.GetWidth()))
                  for t in b.GetTracks() if t.GetClass() != 'PCB_VIA' and t.GetNetname().lstrip('/') == 'GND']
    for z in list(b.Zones()):
        # GND is not routed (pours + tools/fanout.py vias); rule areas go in as keepouts below
        if z.GetIsRuleArea() or z.GetNetname().lstrip('/') == 'GND':
            b.Remove(z)
    dsn = os.path.join(RDIR, which + os.environ.get('ROUTE_TAG', '') + '.dsn')
    if not pcbnew.ExportSpecctraDSN(b, dsn):
        raise SystemExit('DSN export failed')
    txt = open(dsn).read()
    txt = txt.replace('(type route))', '(type protect))')      # generator tracks/vias stay
    # 4 layers: In1 is the solid GND plane, not for routing (Freerouting routes on "power" layers too, and a
    # keepout there would block every via), so its layer definition and every pad / keepout shape on it are
    # taken out; In2 is a signal layer (GND fill around the signals, lead 2026-12-09): F.Cu 0, In2 1, B.Cu 2
    txt = drop_sexprs(txt, r'\((?:layer In1\.Cu|plane \S+ \(\w+ In1\.Cu|(?:shape|keepout "[^"]*"|via_keepout "[^"]*") \(\w+ In1\.Cu)')
    inner = []
    txt = re.sub(r'(\(layer In2\.Cu\s*\(type \w+\)\s*\(property\s*\(index )\d+', r'\g<1>1', txt)
    txt = re.sub(r'(\(layer B\.Cu\s*\(type \w+\)\s*\(property\s*\(index )\d+', r'\g<1>2', txt)
    txt = re.sub(r'\(layer In2\.Cu\s*\(type \w+\)', '(layer In2.Cu\n      (type signal)', txt)
    has_in2 = '(layer In2.Cu' in txt
    txt = re.sub(r'\(clearance \d+\)', '(clearance %d)' % ROUTE_CLEARANCE_UM, txt)
    txt = re.sub(r'\(clearance \d+ \(type smd_smd\)\)', '(clearance %d (type smd_smd))' % ROUTE_CLEARANCE_UM, txt)
    txt = re.sub(r'(\(rule\s*\(width )\d+', r'\g<1>%d' % round(SIG_W * 1000), txt, count=1)
    # via padstacks: replace KiCad's list with ours
    pads = ''
    for name, d, dr in ((VIA, 820, 300), (VIA_PWR, 1000, 450)):
        if '(padstack "%s"' % name in txt:
            continue
        pads += ('    (padstack "%s"\n      (shape (circle F.Cu %d))\n%s      (shape (circle B.Cu %d))\n'
                 '      (attach off)\n    )\n' % (name, d, ('      (shape (circle In2.Cu %d))\n' % d) if has_in2 else '', d))
    txt = txt.replace('  (library\n', '  (library\n' + pads, 1)
    txt = re.sub(r'\(via "Via[^)]*\)', '(via "%s" "%s")' % (VIA, VIA_PWR), txt, count=1)
    # keepouts (corridors): wires and vias on the listed layers
    ko = ''
    layers = ['F.Cu', 'In2.Cu', 'B.Cu'] if has_in2 else ['F.Cu', 'B.Cu']
    for i, (xa, ya, xb, yb) in enumerate(in2_keep if has_in2 else []):   # In2: nothing under the bucks' SW / inductors
        ko += '    (keepout "in2sw%d" (rect In2.Cu %d %d %d %d))\n' % (i, round(xa * 1000), round(-yb * 1000),
                                                                       round(xb * 1000), round(-ya * 1000))
    for i, (lays, p) in enumerate(kos):
        pts = ' '.join('%d %d' % (round(x * 1000), round(-y * 1000)) for x, y in p + [p[0]])
        for ln in lays:
            ko += '    (keepout "corr%d" (polygon %s 0 %s))\n' % (i, ln, pts)
    # GND: out of the network; its generator vias and fan-out tracks become keepouts (the router keeps its
    # clearance to them, and its pads stay obstacles)
    txt = re.sub(r'\(net /GND\s*\(pins [^)]*\)\s*\)', '', txt)
    txt = re.sub(r'\s/GND(?=[\s)])', '', txt.replace('(class kicad_default', '(class kicad_default', 1))
    txt = re.sub(r'    \((?:via|wire)\s[^\n]*?\(net /GND\)[^\n]*\n', '', txt)
    txt = re.sub(r'    \(wire\s*\(path[^)]*\)\s*\(net /GND\)[^)]*\)\s*\)\n', '', txt)
    for i, (x, y, d) in enumerate(gnd_items):
        for ln in layers:
            ko += '    (keepout "gv%d" (circle %s %d %d %d))\n' % (i, ln, round(d * 1000), round(x * 1000), round(-y * 1000))
    for i, (ln, x1, y1, x2, y2, w) in enumerate(gnd_tracks):
        # a thin rectangle around the track (axis-aligned bounding box is enough for these short stubs)
        xa, xb, ya, yb = min(x1, x2) - w / 2, max(x1, x2) + w / 2, min(y1, y2) - w / 2, max(y1, y2) + w / 2
        if abs(x1 - x2) > 0.01 and abs(y1 - y2) > 0.01:      # diagonal: path keepout
            ko += '    (keepout "gt%d" (path %s %d %d %d %d %d))\n' % (i, ln, round(w * 1000), round(x1 * 1000),
                                                                   round(-y1 * 1000), round(x2 * 1000), round(-y2 * 1000))
        else:
            ko += '    (keepout "gt%d" (rect %s %d %d %d %d))\n' % (i, ln, round(xa * 1000), round(-yb * 1000),
                                                                   round(xb * 1000), round(-ya * 1000))
    for ln in sorted(set(inner)):     # and nothing routes on them: a keepout over the whole board
        ko += '    (keepout "inner_%s" (rect %s -1000000 -1000000 1000000 1000000))\n' % (ln[:3], ln)
    txt = txt.replace('    (via "', ko + '    (via "', 1)
    # classes: wide power stubs; fine-pitch signal nets
    cls = ''
    fine = sorted(n for n in fine_nets if re.search(r'\(net %s\s' % re.escape(n), txt))
    for dn in fine:
        txt = re.sub(r'(\(class kicad_default[^(]*?)\s%s(?=\s)' % re.escape(dn), r'\1', txt)
    if fine:
        cls += ('    (class fine %s\n      (circuit (use_via "%s"))\n      (rule (width %d) (clearance %d))\n    )\n'
                % (' '.join(fine), VIA, FINE_W_UM, FINE_CLR_UM))
    for n, w in WIDE.items():
        dn = '/' + n
        if not re.search(r'\(net %s\s' % re.escape(dn), txt):
            continue
        txt = re.sub(r'(\(class kicad_default[^(]*?)\s%s(?=\s)' % re.escape(dn), r'\1', txt)
        cls += ('    (class w_%s %s\n      (circuit (use_via "%s"))\n'
                '      (rule (width %d) (clearance %d))\n    )\n'
                % (re.sub(r'\W', '', n), dn, VIA_PWR if w >= 0.5 else VIA, round(w * 1000), ROUTE_CLEARANCE_UM))
    # default class (signals): our 0.82 / 0.30 via (KiCad exports the netclass via on its own line)
    txt = re.sub(r'\(use_via "Via\[0-1\]_\d+:\d+_um"\)', '(use_via "%s")' % VIA, txt)
    txt = txt.replace('    (class kicad_default', cls + '    (class kicad_default', 1)
    open(dsn, 'w').write(txt)
    shrink_boundary(dsn, EDGE_INSET_UM)
    print('%s: %s, %d keepouts' % (which, dsn, len(kos)))


def drop_sexprs(txt, start_rx):
    """Remove every complete s-expression whose opening matches start_rx (plus its leading whitespace)."""
    out, pos = [], 0
    for m in re.finditer(start_rx, txt):
        if m.start() < pos:
            continue
        depth, i = 0, m.start()
        while True:
            c = txt[i]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        a = m.start()
        while a > pos and txt[a - 1] in ' \t':
            a -= 1
        if a > pos and txt[a - 1] == '\n':
            a -= 1
        out.append(txt[pos:a])
        pos = i + 1
    out.append(txt[pos:])
    return ''.join(out)


def shrink_boundary(path, inset):
    """Freerouting keeps only its normal clearance from the outline: move the
    (rectangular) outline inwards."""
    txt = open(path).read()
    m = re.search(r'\(boundary\s*\(path pcb 0([^)]*)\)', txt)
    nums = [float(v) for v in m.group(1).split()]
    pts = list(zip(nums[0::2], nums[1::2]))
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1
    out = []

    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = (dx * dx + dy * dy) ** 0.5
        return (-dy / ln * sgn, dx / ln * sgn)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        n1, n2 = normal(p0, p1), normal(p1, p2)
        out.append((p1[0] + (n1[0] + n2[0]) * inset, p1[1] + (n1[1] + n2[1]) * inset))
    out.append(out[0])
    txt = txt[:m.start(1)] + '  ' + ' '.join('%g %g' % p for p in out) + txt[m.end(1):]
    open(path, 'w').write(txt)


def imp(which):
    cfg = BOARDS[which]
    b = pcbnew.LoadBoard(cfg['pcb'])
    for t in list(b.GetTracks()):
        b.Remove(t)
    ses = os.path.join(RDIR, which + os.environ.get('ROUTE_TAG', '') + '.ses')
    if not pcbnew.ImportSpecctraSES(b, ses):
        raise SystemExit('SES import failed')
    # SWIG objects are unusable after ImportSpecctraSES (KiCad 10): save and
    # read the tracks back in a fresh process
    pcbnew.SaveBoard(os.path.join(RDIR, which + '-ses.kicad_pcb'), b)
    subprocess.check_call([sys.executable, os.path.abspath(__file__), 'collect', which])


def collect(which):
    cfg = BOARDS[which]
    b = pcbnew.LoadBoard(os.path.join(RDIR, which + '-ses.kicad_pcb'))
    tracks, vias = board_items(b)
    base = json.load(open(os.path.join(RDIR, which + '-base.json')))
    by_net = {}
    for t in base['tracks']:
        by_net.setdefault((t['net'], t['layer']), []).append((t['a'], t['b']))

    def near(p, q):
        return abs(p[0] - q[0]) < 0.003 and abs(p[1] - q[1]) < 0.003

    def known(t):
        return any((near(t['a'], a) and near(t['b'], bb)) or (near(t['a'], bb) and near(t['b'], a))
                   for a, bb in by_net.get((t['net'], t['layer']), ()))
    tracks = [t for t in tracks if not known(t)]
    vias = [v for v in vias if not any(v['net'] == bv['net'] and near(v['at'], bv['at']) for bv in base['vias'])]
    for v in vias:     # the SES import takes the netclass via; set ours (JLC 2 oz ring >= 0.254 mm)
        v['d'], v['drill'] = (1.0, 0.45) if WIDE.get(v['net'], 0) >= 0.5 else (0.82, 0.3)
    for t in tracks:     # keep the router's widths (widening breaks its clearances); never below MIN_W
        t['w'] = max(t['w'], MIN_W)
    with open(cfg['tracks'], 'w') as f:
        json.dump({'note': 'generated by tools/route.py (tools/route.sh); board coordinates in mm',
                   'tracks': tracks, 'vias': vias}, f, indent=0)
    print('%s: %d tracks, %d vias -> %s' % (which, len(tracks), len(vias), cfg['tracks']))


def apply_tracks(board, nets, path):
    """Called by pcb_build.py: add stored tracks/vias to the board."""
    if os.environ.get('NO_TRACKS') or not os.path.exists(path):
        return 0
    data = json.load(open(path))
    n = 0
    for t in data.get('tracks', []):
        if t['net'] not in nets:
            continue
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(pcbnew.VECTOR2I(MM(t['a'][0]), MM(t['a'][1])))
        tr.SetEnd(pcbnew.VECTOR2I(MM(t['b'][0]), MM(t['b'][1])))
        tr.SetWidth(MM(t['w']))
        tr.SetLayer(board.GetLayerID(t['layer']))
        tr.SetNet(nets[t['net']])
        board.Add(tr)
        n += 1
    for v in data.get('vias', []):
        if v['net'] not in nets:
            continue
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(MM(v['at'][0]), MM(v['at'][1])))
        via.SetWidth(MM(v['d']))
        via.SetDrill(MM(v['drill']))
        via.SetNet(nets[v['net']])
        board.Add(via)
    return n


if __name__ == '__main__':
    {'export': export, 'import': imp, 'collect': collect}[sys.argv[1]](sys.argv[2])
