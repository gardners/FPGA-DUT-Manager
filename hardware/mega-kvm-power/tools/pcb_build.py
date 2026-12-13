"""Build a placed, unrouted board from the generator netlist (run with KiCad's
Python, e.g. `flatpak run --command=python3 org.kicad.KiCad tools/pcb_build.py main`).

Footprints get their schematic symbol path, so DRC --schematic-parity checks
the board against the schematic.  Placement, outline and power polygons are
in tools/placement.py; nothing is routed (only polygons sketched).
"""
import json
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import placement  # noqa: E402

SYSFP = os.environ.get('KICAD_FOOTPRINT_DIR', '/app/extensions/Library/footprints')
PROJFP = os.path.join(HERE, '..', 'lib', 'mega-kvm-power.pretty')
MM = pcbnew.FromMM


def vec(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def load_fp(fpid):
    lib, name = fpid.split(':')
    path = PROJFP if lib == 'mega-kvm-power' else os.path.join(SYSFP, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit('footprint not found: ' + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def add_outline(board, pts):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(vec(*a))
        s.SetEnd(vec(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        board.Add(s)


def add_zone(board, nets, net, layer, pts, prio=0, name=None):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets[net])
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.3))
    z.SetMinThickness(MM(0.25))
    if net == 'GND':
        # owner hand-solders the THT parts with an ordinary iron (lead 2026-12-09): GND zones connect through-hole
        # pads with thermal reliefs (SMD pads solid); the high-current GND pins stay solid on F.Cu through a
        # per-layer zone_connection rule in the .kicad_dru
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(MM(0.5))
        z.SetThermalReliefSpokeWidth(MM(0.8))
    else:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if name:
        z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(x), MM(y))
    board.Add(z)
    return z


def add_text(board, text, x, y, layer=pcbnew.F_SilkS, size=1.5, mirror=False, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(vec(x, y))
    if rot:
        t.SetTextAngleDegrees(rot)
    t.SetLayer(layer)
    t.SetTextSize(vec(size, size))
    t.SetTextThickness(MM(max(size * 0.15, 0.15)))
    if mirror:
        t.SetMirrored(True)
    board.Add(t)


def build(which):
    cfg = placement.BOARDS[which]
    name = cfg['name']
    pdir = os.path.join(HERE, '..', cfg.get('dir', name))
    parts = json.load(open(os.path.join(pdir, name + '.netlist.json')))
    board = pcbnew.BOARD()
    nlayers = cfg.get('layers', 2)
    board.SetCopperLayerCount(nlayers)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(1.6))

    nets = {}
    for ref, p in parts.items():
        for pad, net in p['pads'].items():
            if net and net not in nets:
                ni = pcbnew.NETINFO_ITEM(board, net if net.startswith('unconnected-') else '/' + net)
                board.Add(ni)
                nets[net] = ni

    ox, oy = cfg['origin']
    missing = []
    for ref, p in sorted(parts.items()):
        if not p['footprint']:
            continue
        fp = load_fp(p['footprint'])
        fp.SetReference(ref)
        fp.SetValue(p['value'])
        fp.SetPath(pcbnew.KIID_PATH('/' + p['uuid']))
        if p.get('dnp'):
            fp.SetDNP(True)
        fp.SetExcludedFromBOM(not p.get('in_bom', True))
        for k, v in p.get('fields', {}).items():
            if k not in ('Datasheet', 'Description'):
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
        small = re.match(r'(Resistor_SMD:|Capacitor_SMD:|LED_SMD:|Diode_SMD:|Package_TO_SOT_SMD:|Jumper:|mega-kvm-power:MSOP)',
                         p['footprint'])
        if small or ref in cfg.get('fab_refs', ()):   # dense passives (or listed): reference on the fab layer
            ref_t = fp.Reference()
            ref_t.SetLayer(pcbnew.F_Fab)
        if cfg.get('silk_min'):     # JLC legend: text >= 1.0 mm high, lines >= 0.15 mm
            hmin, tmin = cfg['silk_min']
            for t in [fp.Reference(), fp.Value()] + [i for i in fp.GraphicalItems() if isinstance(i, pcbnew.PCB_TEXT)]:
                if t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                    if t.GetTextHeight() < MM(hmin):
                        t.SetTextSize(pcbnew.VECTOR2I(MM(hmin), MM(hmin)))
                    if t.GetTextThickness() < MM(tmin):
                        t.SetTextThickness(MM(tmin))
        board.Add(fp)
        if cfg.get('min_ring'):     # JLC 2 oz: PTH annular ring >= 0.254 mm (library PH pads have 0.225)
            for pad in fp.Pads():
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    sz, dr = pad.GetSize(), pad.GetDrillSize()
                    need = dr.x + 2 * MM(cfg['min_ring'])
                    if min(sz.x, sz.y) < need:
                        pad.SetSize(pcbnew.VECTOR2I(max(sz.x, need), max(sz.y, need)))
        for pad in fp.Pads():
            net = p['pads'].get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        if ref not in cfg['place']:
            missing.append(ref)
            continue
        x, y, rot, side = (list(cfg['place'][ref]) + [0, 'F'])[:4]
        fp.SetPosition(vec(ox + x, oy + y))
        if side == 'B':
            fp.Flip(vec(ox + x, oy + y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
    if missing:
        raise SystemExit('no placement for: ' + ' '.join(missing))

    w, h = cfg['size']
    add_outline(board, [(ox, oy), (ox + w, oy), (ox + w, oy + h), (ox, oy + h)])
    gnd_fill = cfg.get('gnd_fill', False)
    if gnd_fill:     # F.Cu GND fill under everything else (lowest priority)
        add_zone(board, nets, 'GND', pcbnew.F_Cu, [(ox + 0.5, oy + 0.5), (ox + w - 0.5, oy + 0.5),
                                                  (ox + w - 0.5, oy + h - 0.5), (ox + 0.5, oy + h - 0.5)], 0)
    if nlayers == 4:     # In1 and In2: unbroken GND planes over the whole board
        for lay in (pcbnew.In1_Cu, pcbnew.In2_Cu):
            add_zone(board, nets, 'GND', lay, [(ox + 0.5, oy + 0.5), (ox + w - 0.5, oy + 0.5),
                                               (ox + w - 0.5, oy + h - 0.5), (ox + 0.5, oy + h - 0.5)], 0)
    for z in cfg['zones']:
        net, layer, pts = z[:3]
        prio = z[3] if len(z) > 3 else (1 if gnd_fill and net != 'GND' else 0)
        lay = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu, 'In1': pcbnew.In1_Cu, 'In2': pcbnew.In2_Cu}[layer]
        add_zone(board, nets, net, lay, [(ox + a, oy + b) for a, b in pts], prio)
    for layer, (xa, ya, xb, yb) in cfg.get('pour_keepouts', []):
        ra = pcbnew.ZONE(board)
        ra.SetIsRuleArea(True)
        ra.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu)
        ra.SetDoNotAllowZoneFills(True)
        ra.SetDoNotAllowTracks(False)
        ra.SetDoNotAllowVias(False)
        ra.SetDoNotAllowPads(False)
        ra.SetDoNotAllowFootprints(False)
        ol = ra.Outline()
        ol.NewOutline()
        for px, py in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)):
            ol.Append(MM(ox + px), MM(oy + py))
        board.Add(ra)
    vd, vdr = cfg.get('via_size', (0.8, 0.4))
    for net, x, y in cfg.get('vias', []):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(vec(ox + x, oy + y))
        v.SetWidth(MM(vd))
        v.SetDrill(MM(vdr))
        v.SetNet(nets[net])
        board.Add(v)
    for net, x1, y1, x2, y2, tw in cfg.get('gen_tracks', []):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(vec(ox + x1, oy + y1))
        t.SetEnd(vec(ox + x2, oy + y2))
        t.SetWidth(MM(tw))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(nets[net])
        board.Add(t)
    if cfg.get('efuse_bars'):
        efuse_bars(board)
    import route
    have_routing = bool(cfg.get('tracks')) and not os.environ.get('NO_TRACKS') and \
        os.path.exists(os.path.join(pdir, cfg['tracks']))
    if cfg.get('gnd_fanout'):
        import fanout
        nf, miss = fanout.gnd_fanout(board, nets['GND'], (ox, oy, w, h), *cfg.get('fanout_via', (vd, vdr)),
                                     fixed=cfg.get('fanout_fixed'))
        print('GND fanout: %d vias; no room at %s' % (nf, ' '.join(miss) or '-'))
    for t in cfg.get('texts', []):
        txt, x, y = t[:3]
        side = t[3] if len(t) > 3 else 'F'
        size = t[4] if len(t) > 4 else 1.5
        if cfg.get('silk_min'):
            size = max(size, cfg['silk_min'][0])
        add_text(board, txt, ox + x, oy + y, pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS,
                 size, mirror=(side == 'B'), rot=t[5] if len(t) > 5 else 0)

    for net, layer, pts, prio in cfg.get('late_zones', []):
        add_zone(board, nets, net, {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}[layer], [(ox + a, oy + b_) for a, b_ in pts], prio)
    for net, x, y in cfg.get('late_vias', []):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(vec(ox + x, oy + y))
        v.SetWidth(MM(vd))
        v.SetDrill(MM(vdr))
        v.SetNet(nets[net])
        board.Add(v)
    n_tracks = 0
    if cfg.get('tracks'):
        import route
        n = n_tracks = route.apply_tracks(board, {k.lstrip('/'): v for k, v in nets.items()}, os.path.join(pdir, cfg['tracks']))
        if n:
            print('applied %d stored tracks from %s' % (n, cfg['tracks']))
            # hand-placed tracks for what the router left open (tools/hand_route.py); after the GND fan-out,
            # whose vias the stored routing was made around
            nm = route.apply_tracks(board, {k.lstrip('/'): v for k, v in nets.items()},
                                    os.path.join(pdir, cfg.get('manual_tracks', 'manual-tracks.json')))
            if nm:
                print('applied %d hand-placed tracks' % nm)
    board.BuildConnectivity()   # island removal needs it; without it the fill varies run to run
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    if cfg.get('power_stitch') and n_tracks and not os.environ.get('NO_PSTITCH'):
        import fanout
        np_ = 0
        for pnet, region, pitch in cfg['power_stitch']:
            np_ += len(fanout.power_stitch(board, nets[pnet], (ox, oy, w, h), vd, vdr, pitch, region))
        board.BuildConnectivity()
        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())
        print('power stitching (F.Cu <-> B.Cu copies): %d vias' % np_)
    if cfg.get('stitch') and n_tracks:
        import fanout
        added = fanout.stitch(board, nets['GND'], (ox, oy, w, h), vd, vdr, cfg['stitch'])
        board.BuildConnectivity()
        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())
        nr = fanout.prune(board, nets['GND'], added)
        if nr:
            board.BuildConnectivity()
            filler = pcbnew.ZONE_FILLER(board)
            filler.Fill(board.Zones())
        print('GND stitching: %d vias (%d island-only removed)' % (len(added) - nr, nr))
        for _ in range(4 if nlayers == 2 else 0):   # 2 layers: GND pieces cut off by the routing get a via
            nh = fanout.heal(board, nets['GND'], (ox, oy, w, h), vd, vdr)
            if not nh:
                break
            board.BuildConnectivity()
            filler = pcbnew.ZONE_FILLER(board)
            filler.Fill(board.Zones())
            print('GND healing: %d vias' % nh)
    out = os.path.join(pdir, name + '.kicad_pcb')
    board.Save(out)
    set_copper_2oz(out, nlayers)
    print('wrote', out, len(parts), 'parts')


def efuse_bars(board):
    """TI RPW0010A (TPS259470A / TPS25970A): IN (pad 5) and OUT (pad 6) are parallel 0.3 mm bars 0.2 mm apart,
    between the two pin rows, so copper can only reach them at their ends, and a pour (0.3 mm clearance) cannot
    get there. IN leaves its -x (or -y) end and OUT its +x (or +y) end on a 0.3 mm track that runs 1.1 mm into the
    IN / OUT pour, which carries the current from there (the bars themselves are 0.3 mm wide)."""
    for fp in board.GetFootprints():
        if 'RPW0010A' not in fp.GetFPID().GetLibItemName().wx_str():
            continue
        bars = {q.GetNumber(): q for q in fp.Pads() if q.GetNumber() in ('5', '6')}
        # each bar leaves the end that points into its own pour (IN behind, OUT in front, or the other way)
        p5 = bars['5']
        bb5, c5 = p5.GetBoundingBox(), p5.GetPosition()
        horiz = bb5.GetWidth() > bb5.GetHeight()
        probe = pcbnew.VECTOR2I(c5.x - MM(2.5), c5.y) if horiz else pcbnew.VECTOR2I(c5.x, c5.y - MM(2.5))
        owners = sorted([z for z in board.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.F_Cu)
                         and z.Outline().Contains(probe)], key=lambda z: -z.GetAssignedPriority())
        in_first = bool(owners) and owners[0].GetNetCode() == p5.GetNetCode()
        for num, sgn in (('5', -1 if in_first else 1), ('6', 1 if in_first else -1)):
            p = bars[num]
            bb = p.GetBoundingBox()
            c = p.GetPosition()
            # run 0.6 mm past the pour-free channel around the eFuse (if any), at least 1.1 mm
            ln = MM(1.1)
            for ra in board.Zones():
                if ra.GetIsRuleArea() and ra.GetDoNotAllowZoneFills() and ra.Outline().Contains(c):
                    rb = ra.Outline().BBox()
                    if bb.GetWidth() > bb.GetHeight():
                        edge = rb.GetLeft() if sgn < 0 else rb.GetRight()
                        ln = max(ln, abs(edge - (c.x + sgn * bb.GetWidth() // 2)) + MM(0.6))
                    else:
                        edge = rb.GetTop() if sgn < 0 else rb.GetBottom()
                        ln = max(ln, abs(edge - (c.y + sgn * bb.GetHeight() // 2)) + MM(0.6))
            if bb.GetWidth() > bb.GetHeight():
                end = pcbnew.VECTOR2I(c.x + sgn * bb.GetWidth() // 2, c.y)
                far = pcbnew.VECTOR2I(end.x + sgn * ln, c.y)
            else:
                end = pcbnew.VECTOR2I(c.x, c.y + sgn * bb.GetHeight() // 2)
                far = pcbnew.VECTOR2I(c.x, end.y + sgn * ln)
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(c)
            t.SetEnd(far)
            t.SetWidth(MM(0.3))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(p.GetNet())
            board.Add(t)


def set_copper_2oz(path, nlayers=2):
    """Insert the stackup: 2 layers with 70 um (2 oz) copper, or JLC's 4-layer 1.6 mm JLC04161H-7628 build
    (7628 prepreg 0.2104 mm, 1.065 mm core) with 2 oz outer and 1 oz inner copper."""
    t = open(path).read()
    top = ('(stackup\n'
           '\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n'
           '\t\t\t(layer "F.Paste" (type "Top Solder Paste"))\n'
           '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))\n'
           '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.07))\n')
    if nlayers == 4:
        mid = ('\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))\n'
               '\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))\n'
               '\t\t\t(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))\n'
               '\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.035))\n'
               '\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))\n')
    else:
        mid = '\t\t\t(layer "dielectric 1" (type "core") (thickness 1.44) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))\n'
    stack = (top + mid +
             '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.07))\n'
             '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))\n'
             '\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))\n'
             '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n'
             '\t\t\t(copper_finish "HAL lead-free")\n'
             '\t\t\t(dielectric_constraints no)\n'
             '\t\t)')
    if '(stackup' in t:
        t = re.sub(r'\(stackup.*?\n\t\t\)', stack, t, count=1, flags=re.S)
    else:
        t = t.replace('(setup', '(setup\n\t\t' + stack, 1)
    open(path, 'w').write(t)


if __name__ == '__main__':
    for w in sys.argv[1:] or ['main', 'inputs']:
        build(w)
