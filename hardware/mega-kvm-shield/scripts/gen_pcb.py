#!/usr/bin/env python3
"""Generate the shield PCB (outline, holes, cut-out, connector placement,
part clusters, power planes, 12 V tracks) from out/netlist.json.

Run inside the KiCad flatpak (needs pcbnew):
  flatpak run --command=python3 org.kicad.KiCad gen_pcb.py

Coordinates: "Mimas coordinates" (mx, my) in mm follow the Numato V3
drawing: origin at the Mimas board's bottom-left corner (RJ45 edge, P13
edge), x towards the HDMI edge, y towards P12. KiCad x = X0 + mx,
KiCad y = Y0 - my.
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
NAME = 'mega-kvm-shield'
STDLIB = '/app/extensions/Library/footprints/'
X0, Y0 = 30.0, 200.0
MM = pcbnew.FromMM

# ---------------------------------------------------------------- geometry
MIMAS_W, MIMAS_H = 120.0, 90.0
HOLE_KEEPOUT = 3.8                    # screw head radius + clearance along the edge
REAR = MIMAS_W                        # rear edge = Mimas HDMI edge

# Mimas pin grid, holes and front cut-out (RJ45, USB-B, S12, P2, DC jack):
# geometry.py, checked against the vendor STEP
from geometry import SLOTS, Y_TOP, Y_BOT, KBD_DY, KBD_B2B  # noqa: E402
from geometry import ROW1_X, P12_A_Y, P13_A_Y, MIMAS_HOLES, NOTCHES, MIMAS_TALL  # noqa: E402


def K(mx, my):
    return pcbnew.VECTOR2I(MM(X0 + mx), MM(Y0 - my))


def tomimas(v):
    return pcbnew.ToMM(v.x) - X0, Y0 - pcbnew.ToMM(v.y)


# ---------------------------------------------------------------- helpers
board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
ds = board.GetDesignSettings()
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def load_fp(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(PROJ, 'lib', 'shield.pretty') if lib == 'shield' else STDLIB + lib + '.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        sys.exit('footprint not found: ' + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def crt(fp):
    fp.BuildCourtyardCaches()
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = fp.GetCourtyard(layer)
        if c.OutlineCount():
            b = c.BBox()
            return [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                    pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())]
    b = fp.GetBoundingBox(False)
    return [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
            pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())]


def pad_centroid(fp):
    ps = [p.GetPosition() for p in fp.Pads()]
    return (sum(pcbnew.ToMM(p.x) for p in ps) / len(ps), sum(pcbnew.ToMM(p.y) for p in ps) / len(ps))


def orient_facing(fp, direction, bottom=False):
    """Rotate (and flip) so the side away from the pads faces 'direction'
    (KiCad frame: '+x', '-x', '+y', '-y')."""
    if bottom:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    best = None
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        c = crt(fp)
        cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        px, py = pad_centroid(fp)
        v = {'+x': cx - px, '-x': px - cx, '+y': cy - py, '-y': py - cy}[direction]
        if best is None or v > best[0]:
            best = (v, rot)
    fp.SetOrientationDegrees(best[1])


def move_crt(fp, **kw):
    """Translate so courtyard edges land on given KiCad coordinates
    (keys: left, right, top, bottom, cx, cy in mm)."""
    c = crt(fp)
    dx = dy = 0.0
    if 'left' in kw:
        dx = kw['left'] - c[0]
    if 'right' in kw:
        dx = kw['right'] - c[2]
    if 'cx' in kw:
        dx = kw['cx'] - (c[0] + c[2]) / 2
    if 'top' in kw:
        dy = kw['top'] - c[1]
    if 'bottom' in kw:
        dy = kw['bottom'] - c[3]
    if 'cy' in kw:
        dy = kw['cy'] - (c[1] + c[3]) / 2
    fp.Move(pcbnew.VECTOR2I(MM(dx), MM(dy)))


def add_text(txt, mx, my, size=1.5, rot=0, layer=pcbnew.F_SilkS, bold=True):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetPosition(K(mx, my))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot)
    if layer in (pcbnew.B_SilkS,):
        t.SetMirrored(True)
    board.Add(t)
    return t


def seg(layer, pts, width=0.1, closed=False):
    pts = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(K(*a))
        s.SetEnd(K(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(width))
        board.Add(s)


def rect_m(layer, x0, y0, x1, y1, width=0.1):
    seg(layer, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], width, closed=True)


# ---------------------------------------------------------------- parts
nl = json.load(open(os.path.join(PROJ, 'out', 'netlist.json')))
fps = {}
by_cluster = {}
for ref, p in sorted(nl.items()):
    fp = load_fp(p['fp'])
    fp.SetReference(ref)
    fp.SetValue(p['value'])
    if p['dnp']:
        fp.SetDNP(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
    for pad in fp.Pads():
        n = p['pads'].get(pad.GetNumber())
        if n:
            pad.SetNet(net(n))
    if p['lcsc']:
        f = pcbnew.PCB_FIELD(fp, 0, 'LCSC')  # id ignored by recent KiCad
        f.SetText(p['lcsc'])
        f.SetVisible(False)
        f.SetLayer(pcbnew.F_Fab)
        try:
            fp.AddField(f)
        except Exception:
            pass
    if ref[0] in 'RCQUDF':
        fp.Reference().SetLayer(pcbnew.F_Fab)
    board.Add(fp)
    fps[ref] = fp
    by_cluster.setdefault(p['cluster'], []).append(ref)


def only(cluster):
    refs = by_cluster.get(cluster, [])
    assert len(refs) == 1, (cluster, refs)
    return fps[refs[0]]


# Mimas header sockets (pads at the Mimas pins)
for cl, ay in (('P12', P12_A_Y), ('P13', P13_A_Y)):
    fp = only(cl)
    fp.SetPosition(K(ROW1_X, ay))
    fp.SetOrientationDegrees(0)

# rear edge connectors (shield top side)
placed_slots = {}
for cl, (y0, y1) in SLOTS.items():
    if cl not in by_cluster:
        continue
    kind = cl.rstrip('0123456789J')
    fp = only(cl)
    orient_facing(fp, '+x')
    over = 1.54 if kind == 'HDMI' else 0.0
    move_crt(fp, right=X0 + REAR + over, cy=Y0 - (y0 + y1) / 2)
    placed_slots[cl] = (y0, y1)

# board-to-board sockets for the keyboard sub-boards (shield bottom side):
# pad n must sit exactly above pad n of the sub-board's 2x6 header
def kbd_header_pads(dy):
    h = load_fp('Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical')
    h.SetOrientationDegrees(0)
    h.SetPosition(K(0, 0))
    c = crt(h)
    h.Move(pcbnew.VECTOR2I(MM(X0 + KBD_B2B[0] - (c[0] + c[2]) / 2),
                           MM(Y0 - (KBD_B2B[1] + dy) - (c[1] + c[3]) / 2)))
    return {p.GetNumber(): p.GetPosition() for p in h.Pads()}


def match_pads(fp, target, bottom):
    if bottom:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
        d = target['1'] - pads['1']
        fp.Move(d)
        pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
        if all(abs(pads[k].x - target[k].x) < 1000 and abs(pads[k].y - target[k].y) < 1000
               for k in ('2', '3', '12')):
            return
    sys.exit('cannot match pads of ' + fp.GetReference())


for side, dy in (('P12', 0.0), ('P13', KBD_DY)):
    match_pads(only('B2B' + side), kbd_header_pads(dy), True)

# Front and side connectors
fp = only('PKJ')                       # physical keyboard: front edge, P12 overhang
orient_facing(fp, '-x')
move_crt(fp, left=X0 + 0.0, cy=Y0 - (MIMAS_H + 13.0))
fp = only('I2CJ')                      # I2C (+5 V) to the front panel
orient_facing(fp, '-x')
move_crt(fp, left=X0 - 6.0, cy=Y0 - (MIMAS_H + 32.5))
fp = only('LINKU')                     # neighbour UART, 3-pin Dupont
fp.SetOrientationDegrees(90)
move_crt(fp, cx=X0 + 40.0, cy=Y0 - (Y_BOT + 4.0))
pwrj = [r for r in by_cluster['PWR'] if r.startswith('J')][0]
fp = fps[pwrj]                         # 12 V in (Mini-Fit Jr), front of the P13 overhang,
fp.SetOrientationDegrees(0)            # next to P13 rows 1-2 (round 2: out of the termination row)
fp.SetPosition(K(20.0, -4.2))
fp = only('RELAYJ')                    # power control header, along the front of the P13 overhang
fp.SetOrientationDegrees(90)
move_crt(fp, left=X0 + 2.0, cy=Y0 - (-33.0))

# holes: Mimas holes + overhang supports (front and rear-ish corners)
holes = sorted([r for r in nl if r.startswith('H')], key=lambda r: int(r[1:]))
support = [(5.0, Y_TOP - 5.0), (70.0, Y_TOP - 5.0), (5.0, Y_BOT + 5.0), (70.0, Y_BOT + 5.0)]
for ref, (mx, my) in zip(holes, MIMAS_HOLES + support):
    fps[ref].SetPosition(K(mx, my))

# ---------------------------------------------------------------- TMDS pairs
# Generated geometry (scripts/tmds.py): the pairs themselves, the ESD parts
# they run through and the 50 ohm terminations at the header pins. The
# tracks are added below (before the plane fan-out) and protected in the
# Freerouting export like the 12 V tracks.
import tmds  # noqa: E402
from design import HEADER_PLAN  # noqa: E402
hdmi_pads = {}
for n in (1, 2, 3):
    if 'HDMI%dJ' % n in by_cluster:
        hdmi_pads[n] = {p.GetNumber(): tomimas(p.GetPosition()) for p in only('HDMI%dJ' % n).Pads()
                        if p.GetNumber() != 'SH'}
TM = tmds.build(hdmi_pads, {(h, r, c): v for h, d in HEADER_PLAN.items() for (r, c), v in d.items()})
placed = set()


def place_pad(fp, num, mx, my, other_dir):
    """Rotate/move a two-pad part so pad `num` sits at (mx, my) and the other
    pad lies towards other_dir ('+y', '-y', '+x', '-x', Mimas frame)."""
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        pads = {p.GetNumber(): tomimas(p.GetPosition()) for p in fp.Pads()}
        a = pads[num]
        b = [v for k, v in pads.items() if k != num][0]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ok = {'+y': dy > 0.3, '-y': dy < -0.3, '+x': dx > 0.3, '-x': dx < -0.3}[other_dir]
        if ok:
            fp.Move(pcbnew.VECTOR2I(MM(mx - a[0]), MM(a[1] - my)))
            return
    sys.exit('place_pad: no orientation for ' + fp.GetReference())


for port, e in TM['esd'].items():
    for hl, (x, y) in e.items():
        net1 = 'HDMI%d_%s_P' % (port, 'D2' if hl == 'hi' else 'D0')
        ref = [r for r in by_cluster['HDMI%d' % port]
               if nl[r]['value'] == 'TPD4E05U06' and nl[r]['pads'].get('1') == net1][0]
        fps[ref].SetOrientationDegrees(0)          # pin 1 top-left (Mimas frame)
        fps[ref].SetPosition(K(x, y))
        placed.add(ref)
for sig, (x, y, dr) in TM['term'].items():
    ref = [r for r, p in nl.items() if p['value'] == '49.9' and sig in p['pads'].values()][0]
    num = [k for k, v in nl[ref]['pads'].items() if v == sig][0]
    place_pad(fps[ref], num, x, y, '+y' if dr > 0 else '-y')
    placed.add(ref)

# 5 V buck (AP63205), laid out by hand after the datasheet guidance: the
# 100 nF and 10 uF input capacitors right under VIN/GND (smallest hot loop),
# SW straight into the inductor (smallest switching node), the bootstrap
# capacitor beside BST/SW, the output capacitors past the inductor, FB taken
# from the output on B.Cu (shielded from SW by the In1 GND plane). In the
# P12 overhang next to the I2C header that uses the 5 V.
BUCK_AT = (27.0, 127.0)
_bk = {nl[r]['value'] + ('' if nl[r]['value'] not in ('100n', '22u') else
                         ('_bst' if 'BUCK_BST' in nl[r]['pads'].values() else '')): r
       for r in by_cluster.get('BUCK', [])}
_c22 = sorted(r for r in by_cluster.get('BUCK', []) if nl[r]['value'] == '22u')
if by_cluster.get('BUCK'):
    ux, uy = BUCK_AT
    fps[_bk['AP63205WU']].SetOrientationDegrees(0)
    fps[_bk['AP63205WU']].SetPosition(K(ux, uy))
    place_pad(fps[_bk['100n']], '1', ux - 0.51, uy - 2.4, '+x')          # VIN/GND 100 nF
    place_pad(fps[_bk['10u']], '1', ux - 1.475, uy - 4.7, '+x')          # VIN/GND 10 uF
    place_pad(fps[_bk['4.7u']], '1', ux + 3.55, uy, '+x')                # L1: SW pad
    place_pad(fps[_bk['100n_bst']], '1', ux + 0.69, uy + 2.9, '+x')      # BST cap
    place_pad(fps[_c22[0]], '1', ux + 7.65, uy - 4.2, '+x')              # output 22 uF
    place_pad(fps[_c22[1]], '1', ux + 7.65, uy - 6.6, '+x')
    placed.update(by_cluster['BUCK'])

# 12 V input: TVS and the two 10 uF beside J1, +12V pads facing it (hand
# tracks below), so the 1 mm 12 V runs are not left to the autorouter
_pwr = {}
for r in sorted(by_cluster['PWR']):
    _pwr.setdefault(nl[r]['value'], []).append(r)
place_pad(fps[_pwr['10u'][0]], '1', 25.5, -5.2, '+x')
place_pad(fps[_pwr['10u'][1]], '1', 25.5, -8.4, '+x')
place_pad(fps[_pwr['SMBJ15A'][0]], '1', 25.5, -12.2, '+x')
placed.update(r for r in by_cluster['PWR'] if r != pwrj)
HAND_12V = [  # (layer, width, Mimas points)
    ('F', 1.0, [(20.0, -4.2), (21.5, -5.2), (25.5, -5.2)]),
    ('F', 1.0, [(25.5, -5.2), (24.6, -6.1), (24.6, -11.3), (25.5, -12.2)]),
    ('F', 0.6, [(24.6, -8.4), (25.5, -8.4)]),
    # P12 rows 1-2 -> buck input capacitor (C18 pad 1): on B.Cu between J13's
    # pins and the HDMI2 termination stubs (pin plan v2), then up through two vias
    ('B', 1.0, [(13.005, 88.646), (15.6, 91.241), (15.6, 121.0)]),
    ('F', 1.0, [(15.6, 120.0), (15.6, 121.0), (16.9, 122.3), (25.525, 122.3)]),
]
HAND_12V_VIAS = [(15.6, 120.0), (15.6, 121.0)]

# ---------------------------------------------------------------- clusters
occupied = []


def box_of(fp):
    c = crt(fp)
    return c


for f in fps.values():
    if f.GetReference()[0] in 'JPH' or f.GetReference() in placed:
        c = crt(f)
        e = 0.6 if f.GetReference()[0] == 'J' else 0.0     # header silk (pin-1 marks) stands off the courtyard
        occupied.append([c[0] - e, c[1] - e, c[2] + e, c[3] + e])
for (x0, y0, x1, y1) in TM['keep']:          # TMDS tracks and vias (Mimas rects -> KiCad)
    occupied.append([X0 + x0, Y0 - y1, X0 + x1, Y0 - y0])
for (_, w, pts) in HAND_12V:
    for a, b in zip(pts, pts[1:]):
        x0, x1 = min(a[0], b[0]) - w, max(a[0], b[0]) + w
        y0, y1 = min(a[1], b[1]) - w, max(a[1], b[1]) + w
        occupied.append([X0 + x0, Y0 - y1, X0 + x1, Y0 - y0])


def free(c):
    for o in occupied:
        if c[0] < o[2] and c[2] > o[0] and c[1] < o[3] and c[3] > o[1]:
            return False
    # inside board and out of the notch
    mx0, my1 = c[0] - X0, Y0 - c[1]
    mx1, my0 = c[2] - X0, Y0 - c[3]
    if mx0 < 0.5 or mx1 > REAR - 0.5 or my1 > Y_TOP - 0.5 or my0 < Y_BOT + 0.5:
        return False
    for (_, ny0, nx1, ny1) in NOTCHES:
        if mx0 < nx1 + 0.5 and my1 > ny0 - 0.5 and my0 < ny1 + 0.5:
            return False
    for hx, hy in MIMAS_HOLES + support:
        if mx0 < hx + 3.5 and mx1 > hx - 3.5 and my0 < hy + 3.5 and my1 > hy - 3.5:
            return False
    return True


def pack(cluster, region, step=0.5, M=0.4, halo=None):
    """Place a cluster's parts in region (mx0, my0, mx1, my1), scanning
    from the rear edge inwards, rows along y."""
    refs = sorted(by_cluster.get(cluster, []),
                  key=lambda r: -(crt(fps[r])[2] - crt(fps[r])[0]) * (crt(fps[r])[3] - crt(fps[r])[1]))
    mx0, my0, mx1, my1 = region
    for r in refs:
        if r in placed:
            continue
        f = fps[r]
        f.SetOrientationDegrees(0)
        c = crt(f)
        w, h = c[2] - c[0] + 2 * M, c[3] - c[1] + 2 * M
        done = False
        x = mx1 - w
        while x >= mx0 and not done:
            y = my1
            while y - h >= my0:
                cand = [X0 + x, Y0 - y, X0 + x + w, Y0 - y + h]
                if free(cand):
                    move_crt(f, left=cand[0] + M, top=cand[1] + M)
                    c2 = crt(f)
                    e = (halo or {}).get(nl[r]['value'], 0.0)   # routing room around fine-pitch parts
                    occupied.append([c2[0] - e, c2[1] - e, c2[2] + e, c2[3] + e])
                    done = True
                    break
                y -= step
            x -= step
        if not done:
            print('WARNING: no room for', r, 'in', cluster, region)
            move_crt(f, left=X0 + mx0, top=Y0 - my0 + 2)


def slot_region(cl, depth=32.0):
    y0, y1 = placed_slots[cl + 'J']
    return (REAR - depth, y0, REAR, y1)


for n in range(4):
    for kind in ('JTAG', 'KBD'):
        cl = '%s%d' % (kind, n)
        if cl + 'J' in placed_slots:
            pack(cl, slot_region(cl, 36))
# HDMI low-speed parts (DDC shifter, HPD, 5 V sense) between the TMDS buses,
# each beside its receptacle's DDC/HPD pins (round 2: the buses decide the room)
HDMI_REGIONS = {'HDMI1': (80.0, 6.0, 109.6, 26.3), 'HDMI2': (76.0, 37.4, 109.6, 47.7),
                'HDMI3': (76.0, 58.9, 109.6, 69.6)}
for cl, reg in HDMI_REGIONS.items():
    pack(cl, reg, M=0.6, halo={'PCA9306DCUR': 1.0})
# Expanders (round 2, owner 2026-12-07): out of the HDMI3 corridor. B (HPD,
# 5 V sense, DUT sense) inside the Mimas area between the HDMI2 and HDMI3
# buses; A (straps, power control) in the P13 overhang beside J11.
pack('EXPB', (31.0, 59.0, 75.0, 69.6), M=0.7, halo={'TCA6416APWR': 1.5})
pack('EXPA', (44.0, -40.0, 84.0, -9.0), M=0.8, halo={'TCA6424ARGJR': 4.0})
pack('PK', (16.0, MIMAS_H + 1, 45.0, Y_TOP - 1))
pack('LINK', (30.0, Y_BOT + 1, 60.0, Y_BOT + 20))
pack('MISC', (22.0, 20.0, 70.0, 40.0))

# ---------------------------------------------------------------- outline
(_, N0Y0, N0X1, N0Y1), (_, N1Y0, N1X1, N1Y1) = NOTCHES
assert N0Y0 < N1Y0 < N1Y1 == N0Y1 and N1X1 > N0X1    # main cut-out + RJ45 step at its P12 end
outline = [(0, Y_TOP), (REAR, Y_TOP), (REAR, Y_BOT), (0, Y_BOT), (0, N0Y0),
           (N0X1, N0Y0), (N0X1, N1Y0), (N1X1, N1Y0), (N1X1, N1Y1), (0, N1Y1)]
seg(pcbnew.Edge_Cuts, outline, 0.1, closed=True)

# Mimas outline and its edge connectors on User.Drawings (reference only)
U = pcbnew.Dwgs_User
rect_m(U, 0, 0, MIMAS_W, MIMAS_H, 0.15)
# (vendor STEP vertex bounding boxes, 2026-11-27; the HDMIs are flush with x = 120 there)
tall = [MIMAS_TALL[k][:4] + ('Mimas ' + k if k == 'RJ45' else k,) for k in ('RJ45', 'USB-B', 'S12', 'DC jack')]
for (x0, y0, x1, y1, t) in tall + [(4.83, 24.81, 12.45, 28.06, 'P2'),
                            (110.8, 63.2, 120.0, 79.4, 'Mimas HDMI IN (DUT0)'),
                            (110.8, 41.8, 120.0, 58.0, 'Mimas HDMI OUT'),
                            (107.3, 25.94, 119.94, 37.34, 'mDP OUT'), (107.3, 9.61, 119.94, 21.01, 'mDP IN'),
                            (74, 15, 97, 44.1, 'Mimas SW1 + LD0-7'), (35.86, 64.24, 65.86, 78.25, '7-seg')]:
    rect_m(U, x0, y0, x1, y1, 0.1)
    add_text(t, (x0 + x1) / 2, (y0 + y1) / 2, 1.0, 0, U, False)
add_text('Mimas A7 V3 outline (User.Drawings)', 60, 45, 1.5, 0, U, False)
from geometry import KBD_X0, KBD_X1, KBD_Y0, KBD_Y1  # noqa: E402
for dy in (0.0, KBD_DY):
    rect_m(U, KBD_X0, KBD_Y0 + dy, KBD_X1, KBD_Y1 + dy, 0.15)
    add_text('keyboard sub-board (Mimas level)', (KBD_X0 + KBD_X1) / 2, KBD_Y0 + dy + 3, 1.0, 0, U, False)

# ---------------------------------------------------------------- silkscreen
# Labels go where silk.Placer finds room (clear of pads, courtyards, the
# edge and each other), so the silk DRC checks stay quiet. Owner round 2:
# DUT0-3 on the JTAG/UART ports (with a pin legend), HDMI1-3 on the
# receptacles, J-numbers, 12 V polarity, board name and revision.
import silk  # noqa: E402


def _inside(x0, y0, x1, y1):
    mx0, mx1 = x0 - X0, x1 - X0
    my0, my1 = Y0 - y1, Y0 - y0
    if mx0 < 0.6 or mx1 > REAR - 0.6 or my0 < Y_BOT + 0.6 or my1 > Y_TOP - 0.6:
        return False
    return not any(mx0 < nx1 + 0.6 and my1 > ny0 - 0.6 and my0 < ny1 + 0.6 for (_, ny0, nx1, ny1) in NOTCHES)


for f in fps.values():                 # references: J/P on silk only where they help
    r = f.GetReference()
    if r[0] == 'H' or r in [only(c).GetReference() for c in placed_slots]:
        f.Reference().SetVisible(False)
# the sockets' "34-39 NC" note: re-placed by the label placer below
for cl in ('P12', 'P13'):
    for g in list(only(cl).GraphicalItems()):
        if g.GetClass() == 'PCB_TEXT' and 'NC' in g.GetText():
            only(cl).Remove(g)
SP = silk.Placer(board, K, _inside)
JB1_LEGEND = ('1/2 GND  3 DUT-TX  4 TCK  6 VIO', '7 DUT-RX  8 TDO  10 TDI  12 TMS')
for cl, (y0, y1) in sorted(placed_slots.items()):
    kind = cl.rstrip('0123456789J')
    n = cl[len(kind):-1]
    ref = only(cl).GetReference()
    yc = (y0 + y1) / 2
    if kind == 'JTAG':
        c = crt(only(cl))
        xr = c[0] - X0                    # front face of the header body (Mimas x)
        t = SP.place('%s DUT%s JTAG/UART' % (ref, n), silk.grid(xr - 4.5, xr - 16.0, yc, yc - 3 if yc < 0 else yc + 3, 0.25),
                     1.3, 90, bold=True)
        x = pcbnew.ToMM(t.GetPosition().x) - X0 if t else xr - 8
        for k, line in enumerate(JB1_LEGEND):
            SP.place(line, silk.grid(x - 1.7 - 1.2 * k, x - 12.0, yc, yc - 3 if yc < 0 else yc + 3, 0.25), 0.8, 90)
    else:
        SP.place('%s HDMI%s (DUT%s)' % (ref, n, n), silk.grid(108.6, 84.0, yc, yc, 0.25), 1.3, 90, bold=True)
SP.place('J13 KEYBOARD (master, JTAG)', silk.grid(17.6, 22.0, 103.0, 106.0, 0.25), 1.0, 90, bold=True)
only('I2CJ').Reference().SetVisible(False)
SP.place('J12 I2C: GND 5V 3V3 SDA SCL INT', silk.grid(8.0, 10.0, 125.0, 130.0, 0.25), 0.8, 90)
SP.place('J14  NEIGHBOUR UART: GND TX RX', silk.grid(40.0, 40.0, Y_BOT + 6.0, Y_BOT + 14.0, 0.25), 1.0, 0)
_j1 = fps[pwrj]
_p1, _p2 = [tomimas(p.GetPosition()) for p in sorted(_j1.Pads(), key=lambda p: p.GetNumber())]
SP.place('+12V', silk.grid(_p1[0] - 5.5, _p1[0] - 8.0, _p1[1], _p1[1] - 1.0, 0.25), 1.2, 0, bold=True)
SP.place('GND', silk.grid(_p2[0] - 5.5, _p2[0] - 8.0, _p2[1], _p2[1] - 1.0, 0.25), 1.2, 0, bold=True)
SP.place('J1 12V IN', silk.grid(_p1[0], _p1[0] + 4, _p2[1] - 6.0, _p2[1] - 9.0, 0.25), 1.0, 0)
# Through-hole / hand-fitted parts (owner 2026-12-09): reference, what it is
# and pin 1 on the top silk, so it is unambiguous what goes where
for side, dy in (('P12', 0.0), ('P13', KBD_DY)):
    j = only('B2B' + side)
    j.Reference().SetVisible(False)
    SP.place('%s 2x6 11mm SOCKET (underside) to KBD SUB-BOARD' % j.GetReference(),
             silk.grid(KBD_B2B[0] - 5.0, KBD_B2B[0] - 9.0, KBD_B2B[1] + dy, KBD_B2B[1] + dy, 0.25), 1.0, 90)


def pin1(fp, num='1', txt='1'):
    p = [q for q in fp.Pads() if q.GetNumber() == num][0]
    x, y = tomimas(p.GetPosition())
    cands = [(x + dx, y + dy) for (dx, dy) in ((-1.9, 0), (0, 1.9), (0, -1.9), (1.9, 0), (-1.9, 1.9), (-1.9, -1.9),
                                                (1.9, 1.9), (1.9, -1.9), (-2.6, 0), (0, 2.6), (0, -2.6))]
    SP.place(txt, cands, 1.0, 0, bold=True)


for side in ('P12', 'P13'):
    pin1(only('B2B' + side))
_j11 = only('RELAYJ')
_j11.Reference().SetVisible(False)
_c11 = crt(_j11)
SP.place('J11 POWER CTRL  DNF (not fitted)', silk.grid((_c11[0] + _c11[2]) / 2 - X0, (_c11[0] + _c11[2]) / 2 - X0,
                                                     Y0 - _c11[1] + 1.4, Y0 - _c11[1] + 4.0, 0.25), 1.0, 0, bold=True)
SP.place('MEGA-KVM SHIELD rev A', silk.grid(80.0, 70.0, 80.5, 78.5, 0.25), 1.6, 0, bold=True)
SP.place('2026-12  issue 0045', silk.grid(80.0, 70.0, 77.8, 76.0, 0.25), 1.0, 0)
SP.place('Mimas RJ45 / USB / S12 / P2 / DC jack cut-out', silk.grid(9.0, 9.0, 45.0, 45.0), 1.0, 90, required=False)
for cl in ('P12', 'P13'):
    only(cl).Reference().SetVisible(False)
SP.place('%s P12  2x40 SOCKET (underside)' % only('P12').GetReference(),
         silk.grid(24.0, 30.0, 80.0, 81.5, 0.25), 1.2, 0, bold=True)
SP.place('%s P13  2x40 SOCKET (underside)' % only('P13').GetReference(),
         silk.grid(ROW1_X + 22, ROW1_X + 28, P13_A_Y + 7.0, P13_A_Y + 9.5, 0.25), 1.2, 0, bold=True)
_xnc = ROW1_X + 35.5 * 2.54
SP.place('34-39 NC', silk.grid(_xnc, _xnc, P12_A_Y - 2.6, P12_A_Y - 5.0, 0.25), 1.0, 0)
SP.place('34-39 NC', silk.grid(_xnc, _xnc - 4, P13_A_Y + 2.54 + 2.4, P13_A_Y + 2.54 + 4.0, 0.25)
         + silk.grid(_xnc, _xnc - 4, P13_A_Y - 2.4, P13_A_Y - 4.0, 0.25), 1.0, 0, required=False)
if SP.misses:
    print('  silk: no room for', SP.misses)

# ---------------------------------------------------------------- planes
def zone(layer, netname, prio=0, pts=None):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net(netname))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.3))
    z.SetMinThickness(MM(0.2))
    z.SetThermalReliefGap(MM(0.4))
    z.SetThermalReliefSpokeWidth(MM(0.4))
    o = z.Outline()
    o.NewOutline()
    for (mx, my) in (pts or outline):
        o.Append(MM(X0 + mx), MM(Y0 - my))
    board.Add(z)
    return z


zone(pcbnew.In1_Cu, 'GND')
zone(pcbnew.In2_Cu, '+3V3')
# In2 GND island under the B.Cu TMDS sections (tmds.py): those pairs need a
# GND reference too; the rest of In2 stays +3V3 (round 2, issue 0045)
if TM['island']:
    zi = zone(pcbnew.In2_Cu, 'GND', 1, [(0, 0)])
    o = zi.Outline()
    o.RemoveAllContours()
    for (x0, y0, x1, y1) in TM['island']:
        o.NewOutline()
        for (mx, my) in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            o.Append(MM(X0 + mx), MM(Y0 - my))
    try:
        o.Simplify()                   # union of the rectangles (one GND island)
    except TypeError:
        o.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST)

# ---------------------------------------------------------------- 12 V tracks
def track(a, b, netname, width=1.5, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(a)
    t.SetEnd(b)
    t.SetWidth(MM(width))
    t.SetLayer(layer)
    t.SetNet(net(netname))
    board.Add(t)


def padpos(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            return p.GetPosition()
    raise KeyError((ref, num))


p12 = by_cluster['P12'][0]
p13 = by_cluster['P13'][0]
vin = padpos(pwrj, '1')
# P13 VIN (rows 1-2): short hop from the 12 V connector
a = padpos(p13, 'A1')
track(vin, pcbnew.VECTOR2I(vin.x, a.y + MM(3.0)), '+12V')
track(pcbnew.VECTOR2I(vin.x, a.y + MM(3.0)), pcbnew.VECTOR2I(a.x, a.y + MM(3.0)), '+12V')
track(pcbnew.VECTOR2I(a.x, a.y + MM(3.0)), a, '+12V')
for r in ('A1', 'A2'):
    pass
track(padpos(p13, 'A1'), padpos(p13, 'A2'), '+12V', 1.0)
track(padpos(p13, 'A1'), padpos(p13, 'B1'), '+12V', 1.0)
track(padpos(p13, 'B1'), padpos(p13, 'B2'), '+12V', 1.0)
track(padpos(p13, 'A2'), padpos(p13, 'B2'), '+12V', 1.0)
# P12 VIN: up behind the cut-out on the bottom layer
# (it steps out around the RJ45 part of the cut-out: >= 3 mm from every cut edge)
route = [(ROW1_X, 9.0), (N0X1 + 3.0, 9.0), (N0X1 + 3.0, N1Y0 - 3.0), (N1X1 + 3.0, N1Y0 - 3.0),
         (N1X1 + 3.0, 81.0), (ROW1_X, 81.0)]
track(padpos(p13, 'B1'), K(*route[0]), '+12V', 1.5, pcbnew.B_Cu)
for u, v in zip(route, route[1:]):
    track(K(*u), K(*v), '+12V', 1.5, pcbnew.B_Cu)
track(K(*route[-1]), padpos(p12, 'A1'), '+12V', 1.5, pcbnew.B_Cu)
track(padpos(p12, 'A1'), padpos(p12, 'A2'), '+12V', 1.0)
track(padpos(p12, 'A1'), padpos(p12, 'B1'), '+12V', 1.0)
track(padpos(p12, 'B1'), padpos(p12, 'B2'), '+12V', 1.0)
track(padpos(p12, 'A2'), padpos(p12, 'B2'), '+12V', 1.0)

# ---------------------------------------------------------------- TMDS + buck tracks
LAYER = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
VIA_D_STD = 0.6


def via_at(netname, mx, my, d=VIA_D_STD, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(K(mx, my))
    v.SetWidth(MM(d))
    v.SetDrill(MM(drill))
    v.SetNet(net(netname))
    board.Add(v)


for (ly, w, pts) in HAND_12V:
    for a, b in zip(pts, pts[1:]):
        track(K(*a), K(*b), '+12V', w, pcbnew.F_Cu if ly == 'F' else pcbnew.B_Cu)
for (mx, my) in HAND_12V_VIAS:
    via_at('+12V', mx, my, 0.8, 0.4)
for (layer, netname, w, a, b) in TM['tracks']:
    track(K(*a), K(*b), netname, w, LAYER[layer])
for (netname, mx, my) in TM['vias']:
    via_at(netname, mx, my)
_u10 = [r for r in by_cluster.get('EXPA', []) if nl[r]['value'] == 'TCA6424ARGJR']
if _u10:
    # TCA6424A: ADDR (26) and GND (25) into the exposed pad, a via in the EP
    _pd = {p.GetNumber(): p.GetPosition() for p in fps[_u10[0]].Pads()}
    # each straight inwards into the exposed pad (pin 25 is past the EP's edge:
    # down past the corner, then across)
    # pin 26 straight into the EP; pin 25 (past the EP's edge) joins pin 26
    # just outside the package
    track(_pd['26'], pcbnew.VECTOR2I(_pd['26'].x, _pd['33'].y), 'GND', 0.2)
    _o = _pd['25'].y - MM(0.65)
    track(_pd['25'], pcbnew.VECTOR2I(_pd['25'].x, _o), 'GND', 0.2)
    track(pcbnew.VECTOR2I(_pd['25'].x, _o), pcbnew.VECTOR2I(_pd['26'].x, _o), 'GND', 0.2)
    track(pcbnew.VECTOR2I(_pd['26'].x, _o), _pd['26'], 'GND', 0.2)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(_pd['33'])
    v.SetWidth(MM(0.6))
    v.SetDrill(MM(0.3))
    v.SetNet(net('GND'))
    board.Add(v)
if by_cluster.get('BUCK'):
    ux, uy = BUCK_AT

    def bt(netname, w, pts, layer=pcbnew.F_Cu):
        for u, v in zip(pts, pts[1:]):
            track(K(ux + u[0], uy + u[1]), K(ux + v[0], uy + v[1]), netname, w, layer)
    bt('+12V', 0.3, [(-1.6, 0.0), (-1.6, -0.95)])                        # EN tied to VIN
    bt('+12V', 0.5, [(-0.7, -0.95), (-0.7, -2.4)])                       # VIN -> 100 nF
    bt('GND', 0.5, [(0.7, -0.95), (0.7, -2.4)])                          # GND -> 100 nF
    bt('+12V', 0.5, [(-0.7, -2.4), (-1.4, -3.1), (-1.4, -4.7)])          # 100 nF -> 10 uF
    bt('GND', 0.5, [(0.7, -2.4), (1.4, -3.1), (1.4, -4.7)])
    bt('BUCK_SW', 0.6, [(1.6, 0.0), (3.0, 0.0)])                         # SW -> L1
    bt('BUCK_BST', 0.3, [(0.75, 1.0), (0.7, 2.9)])                       # BST -> cap
    bt('BUCK_SW', 0.3, [(1.71, 2.9), (2.9, 1.7), (2.9, 1.0)])            # cap -> SW (L1 pad)
    bt('+5V', 0.8, [(7.65, 0.0), (7.65, -6.6)])                          # L1 -> output caps
    bt('+5V', 0.25, [(-1.137, 0.95), (-1.8, 1.6)])                       # FB: pin 1 -> via
    bt('+5V', 0.25, [(-1.8, 1.6), (-1.8, 4.0), (7.65, 4.0), (7.65, -2.1)], pcbnew.B_Cu)
    via_at('+5V', ux - 1.8, uy + 1.6)
    via_at('+5V', ux + 7.65, uy - 2.1)

# ---------------------------------------------------------------- plane fan-out
# SMD pads on GND / +3V3 get a short stub and a via into the In1 / In2 plane
# (Freerouting does not connect SMD pads to planes by itself). Parts that are
# not routed yet (route.EXCLUDED_CLUSTERS) are left alone.
from route import EXCLUDED_CLUSTERS  # noqa: E402
VIA_D, VIA_DRILL, STUB_W, FAN_CLR = 0.6, 0.3, 0.25, 0.25
STUB_CLR = 0.14                   # stub to other copper (board rule 0.127): fine-pitch pads


def _rect_dist(px, py, r):
    dx = max(r[0] - px, 0.0, px - r[2])
    dy = max(r[1] - py, 0.0, py - r[3])
    return (dx * dx + dy * dy) ** 0.5


def _seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L))
    qx, qy = ax + t * vx - px, ay + t * vy - py
    return (qx * qx + qy * qy) ** 0.5


fan_obst_pads = []        # (net, bbox mm)
for f in fps.values():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        fan_obst_pads.append((p.GetNetname(), (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                                               pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())), p))
fan_obst_trk = [(t.GetNetname(), (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)),
                 (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)), pcbnew.ToMM(t.GetWidth()))
                for t in board.GetTracks() if t.GetClass() != 'PCB_VIA']
fan_obst_trk += [(t.GetNetname(), (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)),
                  (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)), VIA_D)
                 for t in board.GetTracks() if t.GetClass() == 'PCB_VIA']
fan_vias = []
# pads whose ground connection tmds.py draws itself
fan_skip = set()
for port in hdmi_pads:
    for r in by_cluster['HDMI%dJ' % port]:
        fan_skip.update((r, k) for k in ('2', '5', '8', '11', '17'))
    for r in by_cluster['HDMI%d' % port]:
        if nl[r]['value'] == 'TPD4E05U06':
            fan_skip.update((r, k) for k in ('3', '8'))
res_boxes = []            # filled below from RESERVED (kept clear of fan-out vias too)


def _fan_ok(netname, pad, vx, vy, sx, sy):
    rv = VIA_D / 2
    bb = pad.GetBoundingBox()
    own = (pcbnew.ToMM(bb.GetLeft()) + STUB_W / 2, pcbnew.ToMM(bb.GetTop()) + STUB_W / 2,
           pcbnew.ToMM(bb.GetRight()) - STUB_W / 2, pcbnew.ToMM(bb.GetBottom()) - STUB_W / 2)
    for n, r, p in fan_obst_pads:
        if p is pad:
            continue
        lim = rv + FAN_CLR
        if _rect_dist(vx, vy, r) < lim:
            return False
        if n != netname:
            # stub from the pad to the via (the part inside its own pad is pad copper)
            for k in range(11):
                x = sx + (vx - sx) * k / 10
                y = sy + (vy - sy) * k / 10
                if _rect_dist(x, y, own) == 0.0:
                    continue
                if _rect_dist(x, y, r) < STUB_W / 2 + STUB_CLR:
                    return False
    for n, a, b, w in fan_obst_trk:
        if n != netname and _seg_dist(vx, vy, a, b) < rv + w / 2 + FAN_CLR:
            return False
        if n != netname:                    # the stub against other nets' tracks
            for k in range(11):
                x = sx + (vx - sx) * k / 10
                y = sy + (vy - sy) * k / 10
                if _seg_dist(x, y, a, b) < STUB_W / 2 + w / 2 + STUB_CLR:
                    return False
    for (x, y) in fan_vias:
        if ((x - vx) ** 2 + (y - vy) ** 2) ** 0.5 < VIA_D + FAN_CLR:
            return False
    mx, my = vx - X0, Y0 - vy
    if not (1.0 < mx < REAR - 1.0 and Y_BOT + 1.0 < my < Y_TOP - 1.0):
        return False
    for (_, ny0, nx1, ny1) in NOTCHES:
        if mx < nx1 + 1.0 and ny0 - 1.0 < my < ny1 + 1.0:
            return False
    for hx, hy in MIMAS_HOLES + support:
        if (mx - hx) ** 2 + (my - hy) ** 2 < 4.2 ** 2:
            return False
    return True


def fanout(reserved):
    n_ok, failed = 0, []
    for ref, f in sorted(fps.items()):
        if nl[ref]['cluster'] in EXCLUDED_CLUSTERS:
            continue
        fc = f.GetPosition()
        for p in f.Pads():
            netname = p.GetNetname()
            if netname not in ('GND', '+3V3') or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if (ref, p.GetNumber()) in fan_skip:
                continue
            if nl[ref]['value'] == 'TCA6424ARGJR' and p.GetNumber() in ('25', '26', '33'):
                continue                    # tied to the exposed pad and its via
            sx, sy = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
            # prefer pointing away from the part centre
            ox, oy = sx - pcbnew.ToMM(fc.x), sy - pcbnew.ToMM(fc.y)
            L = (ox * ox + oy * oy) ** 0.5 or 1.0
            dirs = [(ox / L, oy / L), (0, -1), (0, 1), (-1, 0), (1, 0),
                    (0.707, 0.707), (-0.707, 0.707), (0.707, -0.707), (-0.707, -0.707)]
            done = False
            for d in (0.9, 1.1, 1.3, 1.6, 2.0, 2.4, 2.8):
                for (ux, uy) in dirs:
                    vx, vy = sx + ux * d, sy + uy * d
                    if netname == '+3V3' and any(r[0] - 0.8 < vx - X0 < r[2] + 0.8 and r[1] - 0.8 < Y0 - vy < r[3] + 0.8
                                                 for r in reserved):
                        continue            # +3V3 vias must land outside the In2 GND island
                    if _fan_ok(netname, p, vx, vy, sx, sy):
                        vx, vy = round(vx, 3), round(vy, 3)
                        t = pcbnew.PCB_TRACK(board)
                        t.SetStart(p.GetPosition())
                        t.SetEnd(pcbnew.VECTOR2I(MM(vx), MM(vy)))
                        t.SetWidth(MM(STUB_W))
                        t.SetLayer(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
                        t.SetNet(net(netname))
                        board.Add(t)
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(pcbnew.VECTOR2I(MM(vx), MM(vy)))
                        v.SetWidth(MM(VIA_D))
                        v.SetDrill(MM(VIA_DRILL))
                        v.SetNet(net(netname))
                        board.Add(v)
                        fan_vias.append((vx, vy))
                        n_ok += 1
                        done = True
                        break
                if done:
                    break
            if not done:
                failed.append('%s.%s' % (ref, p.GetNumber()))
    print('  plane fan-out: %d vias%s' % (n_ok, ('; no room: ' + ' '.join(failed)) if failed else ''))


# JB1 GND pins: the escape vias of the neighbouring JTAG pins leave one
# thermal spoke on In1; connect them to the plane solidly instead.
for cl in ('JTAG0J', 'JTAG1J', 'JTAG2J', 'JTAG3J'):
    for p in only(cl).Pads():
        if p.GetNetname() == 'GND':
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
# Same for the header GND/3V3 pins: the TMDS escapes and the In2 GND island
# edge leave some of them a single spoke; they carry the board's supply.
for cl in ('P12', 'P13'):
    for p in only(cl).Pads():
        if p.GetNetname() in ('GND', '+3V3'):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def _bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


fanout(TM['island'])

# ---------------------------------------------------------------- stored routing
from route import apply_tracks  # noqa: E402
n_tr = apply_tracks(board, net, os.path.join(PROJ, 'tracks-shield.json'))
if n_tr:
    print('  routing: %d tracks from tracks-shield.json' % n_tr)

ds.SetBoardThickness(MM(1.6))
ds.m_MinClearance = MM(0.1)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(MM(0.127))
nc.SetTrackWidth(MM(0.2))
out = os.path.join(PROJ, NAME + '.kicad_pcb')
board.SetFileName(out)
# The filler occasionally leaves a plane empty (seen with the stored routing):
# fill all zones together (so the In2 GND island knocks out the +3V3 plane
# by priority) and retry until every plane has copper.
zl = list(board.Zones())
for attempt in range(6):
    pcbnew.ZONE_FILLER(board).Fill(zl)
    empty = [z for z in zl if not (z.GetFilledArea() > 0 or z.CalculateFilledArea() > 0)]
    if not empty:
        break
else:
    sys.exit('zone fill failed: ' + ', '.join('%s on %s' % (z.GetNetname(), board.GetLayerName(z.GetLayer()))
                                              for z in empty))
pcbnew.SaveBoard(out, board)
print('shield %.1f x %.1f mm (Mimas y %.1f .. %.1f)' % (REAR, Y_TOP - Y_BOT, Y_BOT, Y_TOP))
for cl, (y0, y1) in sorted(placed_slots.items(), key=lambda kv: -kv[1][1]):
    print('  rear %-7s Mimas y %7.2f .. %7.2f' % (cl, y0, y1))
json.dump({'board_mm': [REAR, Y_TOP - Y_BOT], 'y_top': Y_TOP, 'y_bot': Y_BOT,
           'rear_slots': placed_slots}, open(os.path.join(PROJ, 'out', 'placement.json'), 'w'), indent=1)
