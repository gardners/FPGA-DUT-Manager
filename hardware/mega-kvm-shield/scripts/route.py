#!/usr/bin/env python3
"""Autorouting helper for the shield and the keyboard sub-board: a
Specctra round trip through Freerouting (same approach as
hardware/mega-kvm-front/tools/route.py). Normally run as `make route` in
hardware/mega-kvm-shield, which does all the steps:

  NO_TRACKS=1 gen_pcb.py / gen_kbd_pcb.py   boards without stored tracks
  route.py export shield|kbd                board -> route/<b>.dsn
  freerouting                               route/<b>.dsn -> route/<b>.ses
  route.py import shield|kbd                route/<b>.ses -> tracks file
  gen_pcb.py / gen_kbd_pcb.py               boards with the tracks

The tracks files (`tracks-shield.json`, `kbd-sub/tracks-kbd.json`) hold
tracks and vias in KiCad board coordinates; the generators add them after
placement, so the boards stay fully generated. Delete a tracks file to get
that board unrouted again.

Shield routing scope (issue 0045, owner 2026-12-06: "route the bits that are
safe to route"): parts whose footprints may still change are left out of the
route (their pins are taken out of the DSN nets, so Freerouting neither
routes to them nor connects their nets): the HDMI receptacles and their
clusters (terminations, ESD, PCA9306, HPD FETs), the expanders and their
straps/pull-ups (EXP) and the 5 V buck (BUCK). Nets that keep at least two
pins on other parts are routed (for example I2C header <-> P12 SDA/SCL); the
rest stay unrouted. The reserved areas drawn on User.1 by gen_pcb.py (TMDS
corridors, HDMI/expander area) become keepouts for every signal layer, and
In1/In2 are planes only.
"""
import json
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
RDIR = os.path.join(PROJ, 'route')
MM = pcbnew.FromMM

BOARDS = {
    'shield': dict(pcb=os.path.join(PROJ, 'mega-kvm-shield.kicad_pcb'),
                   netlist=os.path.join(PROJ, 'out', 'netlist.json'),
                   tracks=os.path.join(PROJ, 'tracks-shield.json'),
                   keep_zones=True),
    'kbd': dict(pcb=os.path.join(PROJ, 'kbd-sub', 'mega-kvm-kbdsub.kicad_pcb'),
                netlist=os.path.join(PROJ, 'kbd-sub', 'out', 'netlist.json'),
                tracks=os.path.join(PROJ, 'kbd-sub', 'tracks-kbd.json'),
                keep_zones=False),
}

# Clusters (design.py) whose footprints/placement may still change: not routed.
EXCLUDED_CLUSTERS = set()       # round 2 (2026-12-07): everything is routed
# Per-net widths (mm) for the router; everything else uses the board default (0.2).
WIDE = {'+12V': 1.0, 'GND': 0.4, '+3V3': 0.4, 'PK_3V3': 0.5}
# Freerouting necks tracks down at pads; widen back on import.
MIN_W = 0.2
EDGE_INSET_UM = 400                 # copper keeps >= 0.4 mm from the outline
ROUTE_CLEARANCE_UM = 200            # router clearance (board rule 0.127; margin for widening necked tracks)


def excluded_refs(netlist):
    nl = json.load(open(netlist))
    return {r for r, p in nl.items() if p['cluster'] in EXCLUDED_CLUSTERS}


def key(t):
    # rounded to 1 um: Freerouting hands protected wires back at its own resolution
    a, b = [tuple(round(v, 3) for v in p) for p in (t['a'], t['b'])]
    return (t['net'], t['layer'], tuple(sorted([a, b])))


FINE = re.compile(r'^(SHD_|PWR_CTL|EXPA_|EXP_RESET|I2C_)')   # the 'finepitch' router class


def min_w(net):
    """Width a necked-down router track is widened back to on import: the
    fine-pitch class keeps Freerouting's 0.15 mm necks (widening them breaks
    its 0.13 mm clearance at the QFN pins)."""
    return 0.15 if FINE.match(net) else MIN_W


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
                           'w': max(mm(t.GetWidth()), min_w(net)),
                           'layer': b.GetLayerName(t.GetLayer()), 'net': net})
    return tracks, vias


def reserved_polys(b):
    """Closed outlines drawn on User.1 (rectangles or polygons), board mm."""
    polys = []
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.User_1 or d.GetClass() != 'PCB_SHAPE':
            continue
        if d.GetShape() == pcbnew.SHAPE_T_RECT:
            s, e = d.GetStart(), d.GetEnd()
            polys.append([(mm(s.x), mm(s.y)), (mm(e.x), mm(s.y)), (mm(e.x), mm(e.y)), (mm(s.x), mm(e.y))])
        elif d.GetShape() == pcbnew.SHAPE_T_POLY:
            ol = d.GetPolyShape().Outline(0)
            polys.append([(mm(ol.CPoint(i).x), mm(ol.CPoint(i).y)) for i in range(ol.PointCount())])
    return polys


def export(which):
    cfg = BOARDS[which]
    os.makedirs(RDIR, exist_ok=True)
    b = pcbnew.LoadBoard(cfg['pcb'])
    base_tracks, base_vias = board_items(b)
    json.dump({'tracks': base_tracks, 'vias': base_vias},
              open(os.path.join(RDIR, which + '-base.json'), 'w'), indent=0)
    if not cfg['keep_zones']:
        # 2-layer board: route GND as a net, the pour is refilled by the generator
        for z in list(b.Zones()):
            if not z.GetIsRuleArea():
                b.Remove(z)
    polys = reserved_polys(b)
    layers = [b.GetLayerName(l) for l in (pcbnew.F_Cu, pcbnew.B_Cu)]
    dsn = os.path.join(RDIR, which + '.dsn')
    if not pcbnew.ExportSpecctraDSN(b, dsn):
        raise SystemExit('DSN export failed')
    txt = open(dsn).read()
    # generator tracks (12 V) stay where they are
    txt = txt.replace('(type route))', '(type protect))')
    # inner layers are planes (In1 GND, In2 +3V3): no signal routing there
    txt = re.sub(r'\(layer (In\d\.Cu)\s*\(type signal\)', r'(layer \1\n      (type power)', txt)
    txt = txt.replace('(clearance 127)', '(clearance %d)' % ROUTE_CLEARANCE_UM)
    # reserved areas -> keepouts (wires and vias) on the outer layers
    ko = ''
    for i, p in enumerate(polys):
        pts = ' '.join('%d %d' % (round(x * 1000), round(-y * 1000)) for x, y in p + [p[0]])
        for ln in layers:
            ko += '    (keepout "reserved%d" (polygon %s 0 %s))\n' % (i, ln, pts)
        ko += '    (via_keepout "reserved%d_v" (polygon %s 0 %s))\n' % (i, layers[0], pts)
    txt = txt.replace('    (via "Via', ko + '    (via "Via', 1)
    # take out the pins of parts that are not routed yet
    excl = excluded_refs(cfg['netlist']) if which == 'shield' else set()
    unrouted = []

    def fix_net(m):
        name, pins = m.group(1), m.group(2).split()
        keep = [p for p in pins if p.rsplit('-', 1)[0].strip('"') not in excl]
        if len(keep) < 2:
            unrouted.append(name)
            return ''
        return '(net %s\n      (pins %s)\n    )' % (name, ' '.join(keep))
    txt = re.sub(r'\(net (\S+)\s*\(pins ([^)]*)\)\s*\)', fix_net, txt)
    # wider classes for power nets that are routed
    cls = ''
    for n, w in WIDE.items():
        if re.search(r'\(net %s\s' % re.escape(n), txt):
            txt = re.sub(r'(\(class kicad_default[^(]*?)\s%s(?=\s)' % re.escape(n), r'\1', txt)
            cls += ('    (class w_%s %s\n      (circuit (use_via "Via[0-3]_600:300_um"))\n'
                    '      (rule (width %d) (clearance %d))\n    )\n'
                    % (re.sub(r'\W', '', n), n, round(w * 1000), ROUTE_CLEARANCE_UM))
    # TMDS pairs (generated, protected): their own class so the 0.15 mm in-pair
    # gap is not a clearance violation for the router (it counted ~400 of them)
    tm = sorted(set(re.findall(r'\(net (HDMI\d_(?:D\d|CLK)_[PN])\s', txt)))
    if tm:
        for n in tm:
            txt = re.sub(r'(\(class kicad_default[^(]*?)\s%s(?=\s)' % re.escape(n), r'\1', txt)
        cls += ('    (class tmds %s\n      (circuit (use_via "Via[0-3]_600:300_um"))\n'
                '      (rule (width 200) (clearance 140))\n    )\n' % ' '.join(tm))
    # expander A's nets end on 0.5 mm-pitch QFN pins: a router clearance of
    # 0.2 mm cannot reach them side by side, so they get 0.13 mm (board rule 0.127)
    fine = sorted(set(re.findall(r'\(net ((?:SHD_|PWR_CTL|EXPA_|EXP_RESET|I2C_)\w*)\s', txt)))
    if fine:
        for n in fine:
            txt = re.sub(r'(\(class kicad_default[^(]*?)\s%s(?=\s)' % re.escape(n), r'\1', txt)
        cls += ('    (class finepitch %s\n      (circuit (use_via "Via[0-3]_600:300_um"))\n'
                '      (rule (width 200) (clearance 130))\n    )\n' % ' '.join(fine))
    txt = txt.replace('    (class kicad_default', cls + '    (class kicad_default', 1)
    open(dsn, 'w').write(txt)
    shrink_boundary(dsn, EDGE_INSET_UM)
    json.dump(sorted(unrouted), open(os.path.join(RDIR, which + '-unrouted.json'), 'w'), indent=0)
    print('%s: %s, %d reserved areas, %d nets left out' % (which, dsn, len(polys), len(unrouted)))


def shrink_boundary(path, inset):
    """Freerouting keeps only its normal clearance from the outline: move
    every outline vertex inwards (rectilinear outline, any number of corners)."""
    txt = open(path).read()
    m = re.search(r'\(boundary\s*\(path pcb 0([^)]*)\)', txt)
    nums = [float(v) for v in m.group(1).split()]
    pts = list(zip(nums[0::2], nums[1::2]))
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1          # interior is to the left for CCW
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        # inward normals of the two edges at p1 (axis-aligned edges)
        def normal(a, b):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = (dx * dx + dy * dy) ** 0.5
            return (-dy / ln * sgn, dx / ln * sgn)
        n1, n2 = normal(p0, p1), normal(p1, p2)
        out.append((p1[0] + (n1[0] + n2[0]) * inset, p1[1] + (n1[1] + n2[1]) * inset))
    out.append(out[0])
    path_txt = ' '.join('%g %g' % p for p in out)
    txt = txt[:m.start(1)] + '  ' + path_txt + txt[m.end(1):]
    open(path, 'w').write(txt)


def imp(which):
    cfg = BOARDS[which]
    b = pcbnew.LoadBoard(cfg['pcb'])
    for t in list(b.GetTracks()):
        b.Remove(t)
    ses = os.path.join(RDIR, which + '.ses')
    if not pcbnew.ImportSpecctraSES(b, ses):
        raise SystemExit('SES import failed')
    # The SWIG objects are unusable after ImportSpecctraSES in this process
    # (KiCad 10): save, and read the tracks back in a fresh process.
    tmp = os.path.join(RDIR, which + '-ses.kicad_pcb')
    pcbnew.SaveBoard(tmp, b)
    import subprocess
    subprocess.check_call([sys.executable, os.path.abspath(__file__), 'collect', which])


def collect(which):
    cfg = BOARDS[which]
    b = pcbnew.LoadBoard(os.path.join(RDIR, which + '-ses.kicad_pcb'))
    tracks, vias = board_items(b)
    base = json.load(open(os.path.join(RDIR, which + '-base.json')))
    # drop what the generator draws itself (protected wires come back from
    # Freerouting at its own 1 um resolution: compare with a tolerance)
    by_net = {}
    for t in base['tracks']:
        by_net.setdefault((t['net'], t['layer']), []).append((t['a'], t['b']))

    def near(p, q):
        return abs(p[0] - q[0]) < 0.003 and abs(p[1] - q[1]) < 0.003

    def known(t):
        return any((near(t['a'], a) and near(t['b'], b)) or (near(t['a'], b) and near(t['b'], a))
                   for a, b in by_net.get((t['net'], t['layer']), ()))
    tracks = [t for t in tracks if not known(t)]
    vias = [v for v in vias if not any(v['net'] == b['net'] and abs(v['at'][0] - b['at'][0]) < 0.003
                                       and abs(v['at'][1] - b['at'][1]) < 0.003 for b in base['vias'])]
    for t in tracks:                      # keep the requested power widths
        t['w'] = max(t['w'], WIDE.get(t['net'], 0.0) if t['net'] != '+12V' else 0.0)
    with open(cfg['tracks'], 'w') as f:
        json.dump({'note': 'generated by scripts/route.py (make route); board coordinates in mm',
                   'tracks': tracks, 'vias': vias}, f, indent=0)
    print('%s: %d tracks, %d vias -> %s' % (which, len(tracks), len(vias), cfg['tracks']))


def apply_tracks(board, netfn, path):
    """Called by the generators: add stored tracks/vias to the board."""
    if os.environ.get('NO_TRACKS') or not os.path.exists(path):
        return 0
    data = json.load(open(path))
    for t in data.get('tracks', []):
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(pcbnew.VECTOR2I(MM(t['a'][0]), MM(t['a'][1])))
        tr.SetEnd(pcbnew.VECTOR2I(MM(t['b'][0]), MM(t['b'][1])))
        tr.SetWidth(MM(t['w']))
        tr.SetLayer(board.GetLayerID(t['layer']))
        tr.SetNet(netfn(t['net']))
        board.Add(tr)
    for v in data.get('vias', []):
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(MM(v['at'][0]), MM(v['at'][1])))
        via.SetWidth(MM(v['d']))
        via.SetDrill(MM(v['drill']))
        via.SetNet(netfn(v['net']))
        board.Add(via)
    return len(data.get('tracks', []))


if __name__ == '__main__':
    {'export': export, 'import': imp, 'collect': collect}[sys.argv[1]](sys.argv[2])
