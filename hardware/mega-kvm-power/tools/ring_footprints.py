"""Copies of KiCad library THT footprints with the plated ring widened for JLC's
2 oz rule (PTH annular ring >= 0.254 mm; the library JST PH pads have 0.225 mm).
Run with KiCad's Python (tools/build_all.sh does):
  flatpak run --command=python3 org.kicad.KiCad tools/ring_footprints.py
Writes <name>_R26 into lib/mega-kvm-power.pretty (pads grown to drill + 2 x 0.26 mm
in their narrow direction; pitch 2.0 mm leaves 0.73 mm between pads)."""
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SYSFP = os.environ.get('KICAD_FOOTPRINT_DIR', '/app/extensions/Library/footprints')
OUT = os.path.join(HERE, '..', 'lib', 'mega-kvm-power.pretty')
RING = 0.26
PARTS = [('Connector_JST', 'JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical'),
         ('Connector_JST', 'JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical')]

for lib, name in PARTS:
    fp = pcbnew.FootprintLoad(os.path.join(SYSFP, lib + '.pretty'), name)
    for pad in fp.Pads():
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            sz, dr = pad.GetSize(), pad.GetDrillSize()
            need = dr.x + 2 * pcbnew.FromMM(RING)
            pad.SetSize(pcbnew.VECTOR2I(max(sz.x, need), max(sz.y, need)))
    new = name + '_R26'
    fp.SetFPID(pcbnew.LIB_ID('mega-kvm-power', new))
    fp.SetLibDescription(fp.GetLibDescription() + ' (pads widened: PTH ring >= %.2f mm for 2 oz copper)' % RING)
    pcbnew.FootprintSave(OUT, fp)
    os.replace(os.path.join(OUT, name + '.kicad_mod'), os.path.join(OUT, new + '.kicad_mod')) \
        if os.path.exists(os.path.join(OUT, name + '.kicad_mod')) else None
    print('wrote', new)
