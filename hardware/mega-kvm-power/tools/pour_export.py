"""Export the power nets' copper for tools/pour_cut.py (run with KiCad's Python):

  flatpak run --command=python3 org.kicad.KiCad tools/pour_export.py [board] > out/pour-copper.json

Per net and copper layer: the union of zone fills, pads and tracks as polygons (outline + holes, mm, board
origin); the net's vias (position, drill); every pad of the net (for terminals) as a polygon per layer.
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'mega-kvm-power-half', 'mega-kvm-power-half.kicad_pcb')
b = pcbnew.LoadBoard(path)
MM = pcbnew.FromMM
OX = OY = 100.0
NETS = ['IN1_RAW', 'IN2_RAW', 'IN3_RAW', 'V1', 'V2', 'V3', 'VS1', 'VS2', 'VS3', 'VBUS', 'VIN5VA', 'VIN5VB',
        'B5VA', 'B5VB', 'OUT5VA', 'OUT5VB', 'OUT0', 'OUT1', 'OUT2', 'OUT3', 'AON12', 'GND']
LAYERS = {'F': pcbnew.F_Cu, 'In2': pcbnew.In2_Cu, 'B': pcbnew.B_Cu}


def chain(c):
    return [(round(pcbnew.ToMM(c.CPoint(i).x) - OX, 3), round(pcbnew.ToMM(c.CPoint(i).y) - OY, 3))
            for i in range(c.PointCount())]


def polys(s):
    s.Simplify()
    return [{'outline': chain(s.Outline(i)), 'holes': [chain(s.Hole(i, j)) for j in range(s.HoleCount(i))]}
            for i in range(s.OutlineCount())]


def net(n):
    return n.lstrip('/')


out = {'nets': {}, 'vias': [], 'pads': {}}
for name in NETS:
    if name == 'GND':
        continue
    per = {}
    for ln, lay in LAYERS.items():
        s = pcbnew.SHAPE_POLY_SET()
        for z in b.Zones():
            if net(z.GetNetname()) == name and z.IsOnLayer(lay) and not z.GetIsRuleArea():
                f = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lay))
                f.Unfracture()
                s.BooleanAdd(f)
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if net(p.GetNetname()) == name and p.IsOnLayer(lay):
                    q = pcbnew.SHAPE_POLY_SET()
                    p.TransformShapeToPolygon(q, lay, 0, MM(0.01), pcbnew.ERROR_INSIDE)
                    s.BooleanAdd(q)
        for t in b.GetTracks():
            if net(t.GetNetname()) == name and (t.GetClass() == 'PCB_VIA' or t.GetLayer() == lay):
                q = pcbnew.SHAPE_POLY_SET()
                t.TransformShapeToPolygon(q, lay, 0, MM(0.01), pcbnew.ERROR_INSIDE)
                s.BooleanAdd(q)
        per[ln] = polys(s)
    out['nets'][name] = per
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' and net(t.GetNetname()) in NETS:
        c = t.GetPosition()
        out['vias'].append([net(t.GetNetname()), round(pcbnew.ToMM(c.x) - OX, 3), round(pcbnew.ToMM(c.y) - OY, 3),
                            round(pcbnew.ToMM(t.GetDrillValue()), 3)])
for fp in b.GetFootprints():
    for p in fp.Pads():
        if net(p.GetNetname()) in NETS:
            k = '%s.%s' % (fp.GetReference(), p.GetNumber())
            for ln, lay in LAYERS.items():
                if p.IsOnLayer(lay):
                    q = pcbnew.SHAPE_POLY_SET()
                    p.TransformShapeToPolygon(q, lay, 0, MM(0.01), pcbnew.ERROR_INSIDE)
                    out['pads'].setdefault(k, {}).setdefault(ln, []).extend(polys(q))
            out['pads'].setdefault(k, {})['tht'] = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:      # every hole of the pad (a part may repeat a number)
                c = p.GetPosition()
                out['pads'][k].setdefault('holes', []).append(
                    [round(pcbnew.ToMM(c.x) - OX, 3), round(pcbnew.ToMM(c.y) - OY, 3),
                     round(pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y)), 3)])
json.dump(out, sys.stdout)
