"""Generate the project-local footprints in lib/mega-kvm-power.pretty.

* Texas_RPW0010A: TPS25947xx VQFN-HR-10 2x2 mm. Pad geometry follows the
  TI RPW0010A example board layout (SLVSFC9C p.70) as read from the
  datasheet text: signal pads 0.6 x 0.25 mm on a 0.45 mm pitch at the
  outer edge (land width 2.4 mm), IN/OUT bars 0.30 x 1.75 mm.
  CHECK AGAINST THE TI DRAWING BEFORE FAB.
* Texas_RPA0010A: TPS5683x / TPS56637 VQFN-HR-10 3x3 mm (issue 0055
  round 16). Pads from the TI RPA0010A example board layout (SLVSGM3B
  p.32, drawing 4224047/A): pins 1-4 0.6 x 0.25 at x -1.4, pitch 0.5;
  pins 5/7/10 0.25 x 0.6; SW (6) 0.25 x 1.7; PGND (9) 0.4 x 2.1; VIN (8)
  0.4 x 2.1 bar with three 0.56 mm fingers. CHECK AGAINST THE TI DRAWING
  BEFORE FAB.
* Molex 8981 4-pin peripheral power header (5.08 mm pitch, 1.57 mm pins),
  vertical, e.g. Molex 15-24-4048 / TE 1-350945-0 class. CHECK HOLE SIZES AND
  PEG POSITIONS AGAINST THE CHOSEN PART.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib', 'mega-kvm-power.pretty')


def head(name, descr, smd=True):
    return ['(footprint "%s"' % name, '\t(version 20241229)', '\t(generator "pcbnew")',
            '\t(generator_version "10.0")', '\t(layer "F.Cu")', '\t(descr "%s")' % descr,
            '\t(attr %s)' % ('smd' if smd else 'through_hole'),
            '\t(property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            '\t(property "Value" "%s" (at 0 2.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))' % name]


def line(x1, y1, x2, y2, layer, w=0.12):
    return '\t(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))' % (x1, y1, x2, y2, w, layer)


def rect(x1, y1, x2, y2, layer, w=0.05):
    return '\t(fp_rect (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (fill no) (layer "%s"))' % (x1, y1, x2, y2, w, layer)


def smd_rect(num, x, y, w, h):
    return ('\t(pad "%s" smd rect (at %g %g) (size %g %g) (layers "F.Cu" "F.Paste" "F.Mask"))' % (num, x, y, w, h))


def smd(num, x, y, w, h):
    return ('\t(pad "%s" smd roundrect (at %g %g) (size %g %g) (layers "F.Cu" "F.Paste" "F.Mask") '
            '(roundrect_rratio 0.2))' % (num, x, y, w, h))


def tht(num, x, y, d, drill, shape='circle'):
    return ('\t(pad "%s" thru_hole %s (at %g %g) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask"))'
            % (num, shape, x, y, d, d, drill))


def rpw():
    """Land pattern per TI TPS25947 datasheet p.73 "EXAMPLE BOARD LAYOUT", drawing 4225183/A (checked by the
    lead 2026-12-09): IN/OUT bars 0.30 x 2.40 (past the body at both ends), corner pins 1/4/7/10 L-shaped
    (0.60 x 0.30 pad + 0.25 mm arm out to y +-1.20), pins 2/3/8/9 0.60 x 0.25."""
    name = 'Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm'
    L = head(name, 'TI RPW0010A VQFN-HR-10 2x2 mm 0.45 mm pitch (TPS25947xx). Pads from TI example layout; '
                   'checked against TI 4225183/A land pattern by the lead 2026-12-09.')
    corner = {'1': (-1, -1), '4': (-1, 1), '10': (1, -1), '7': (1, 1)}
    for num, x, y in (('1', -0.9, -0.675), ('2', -0.9, -0.225), ('3', -0.9, 0.225), ('4', -0.9, 0.675),
                      ('7', 0.9, 0.675), ('8', 0.9, 0.225), ('9', 0.9, -0.225), ('10', 0.9, -0.675)):
        if num in corner:
            sx, sy = corner[num]
            L.append(smd(num, sx * 0.9, sy * 0.7, 0.6, 0.3))
            L.append(smd_rect(num, sx * 0.725, sy * 0.95, 0.25, 0.5))      # arm out to y +-1.20
        else:
            L.append(smd(num, x, y, 0.6, 0.25))
    L.append(smd('5', -0.25, 0, 0.3, 2.4))    # IN
    L.append(smd('6', 0.25, 0, 0.3, 2.4))     # OUT
    L.append(rect(-1.0, -1.0, 1.0, 1.0, 'F.Fab', 0.1))
    L.append(rect(-1.45, -1.45, 1.45, 1.45, 'F.CrtYd'))
    L.append('\t(fp_circle (center -1.3 -1.2) (end -1.2 -1.2) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS"))')
    L.append(')')
    return name, L


def rpa():
    name = 'Texas_RPA0010A_VQFN-HR-10_3x3mm'
    L = head(name, 'TI RPA0010A VQFN-HR-10 3x3 mm (TPS56837/TPS56637/TPS56A37). Pads from TI example layout '
                   '4224047/A; verify before fab.')
    for i, y in enumerate((-0.75, -0.25, 0.25, 0.75)):   # 1 EN, 2 FB, 3 AGND, 4 PG
        L.append(smd(str(i + 1), -1.4, y, 0.6, 0.25))
    L.append(smd('5', -0.93, 1.4, 0.25, 0.6))     # SS
    L.append(smd('6', 0.37, 0.85, 0.25, 1.7))     # SW
    L.append(smd('7', 0.87, 1.4, 0.25, 0.6))      # BOOT
    L.append(smd('8', 0.95, -0.65, 0.4, 2.1))     # VIN bar
    for y in (-0.75, -0.25, 0.25):                # VIN fingers
        L.append(smd('8', 1.40, y, 0.62, 0.25))
    L.append(smd('9', -0.21, -0.65, 0.4, 2.1))    # PGND
    L.append(smd('10', -0.93, -1.4, 0.25, 0.6))   # MODE
    L.append(rect(-1.5, -1.5, 1.5, 1.5, 'F.Fab', 0.1))
    L.append(rect(-1.95, -1.95, 1.95, 1.95, 'F.CrtYd'))
    L.append(line(-1.6, -1.6, -1.2, -1.6, 'F.SilkS'))
    L.append('\t(fp_circle (center -1.75 -1.15) (end -1.65 -1.15) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS"))')
    L.append(')')
    return name, L


def molex8981():
    name = 'Molex_8981_PeripheralPower_1x04_P5.08mm_Vertical'
    L = head(name, 'Molex 8981-series 4-pin peripheral (5.25in drive) power header, vertical, 5.08 mm pitch. 1=+12V 2=GND 3=GND 4=+5V. Verify against chosen part.', smd=False)
    for i in range(4):
        L.append(tht(str(i + 1), i * 5.08, 0, 3.2, 2.0, 'rect' if i == 0 else 'circle'))
    # housing about 21.8 x 8.6 mm, chamfered corners on the pin-4 side marks keying
    x0, x1, y0, y1 = -3.25, 18.49, -4.3, 4.3
    L.append(rect(x0, y0, x1, y1, 'F.Fab', 0.1))
    L.append(rect(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, 'F.CrtYd'))
    L += [line(x0 - 0.1, y0 - 0.1, x1 + 0.1, y0 - 0.1, 'F.SilkS'), line(x0 - 0.1, y1 + 0.1, x1 + 0.1, y1 + 0.1, 'F.SilkS'),
          line(x0 - 0.1, y0 - 0.1, x0 - 0.1, y1 + 0.1, 'F.SilkS'), line(x1 + 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, 'F.SilkS')]
    L.append('\t(fp_text user "+12V" (at 0 -5.4 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L[6] = '\t(attr through_hole)'
    L.append(')')
    return name, L


def te350211():
    """TE Commercial MATE-N-LOK 350211-1, the 4-pin 5.25-inch drive power header (round 17g), from TE customer
    drawing 350211 rev U6: pitch 5.08 mm, PCB holes 1.78 +-0.08 mm (4 places, no pegs), housing 23.24 x 8.26 mm
    (25.40 x 9.65 mm over the end and bottom tabs), height 9.53 mm, chamfered inner corners on one long side.
    Pin 1 = +12 V (yellow), 2-3 GND, 4 = +5 V (red), as the drive-power standard."""
    name = 'TE_MATE-N-LOK_350211-1_1x04_P5.08mm_Vertical'
    L = head(name, 'TE 350211-1 Commercial MATE-N-LOK 4-pin PC drive power header, vertical, 5.08 mm, holes 1.78 mm '
                   '(TE drawing 350211). 1=+12V 2=GND 3=GND 4=+5V', smd=False)
    for i in range(4):
        L.append(tht(str(i + 1), -i * 5.08, 0, 3.0, 1.8, 'rect' if i == 0 else 'circle'))
    # body centred on the pin row: x from pin 1 (0) to pin 4 (-15.24)
    xc = -7.62
    x0, x1, y0, y1 = xc - 11.62, xc + 11.62, -4.13, 4.13
    L.append(rect(x0, y0, x1, y1, 'F.Fab', 0.1))
    L.append(rect(xc - 12.7 - 0.25, y0 - 0.25, xc + 12.7 + 0.25, y1 + 1.39 + 0.25, 'F.CrtYd'))
    L += [line(x0 - 0.1, y0 - 0.1, x1 + 0.1, y0 - 0.1, 'F.SilkS'), line(x0 - 0.1, y1 + 0.1, x1 + 0.1, y1 + 0.1, 'F.SilkS'),
          line(x0 - 0.1, y0 - 0.1, x0 - 0.1, y1 + 0.1, 'F.SilkS'), line(x1 + 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, 'F.SilkS'),
          # chamfered-corner (polarising) side
          line(x0 + 1.2, y0 + 0.9, x0 + 2.4, y0 - 0.1, 'F.SilkS'), line(x1 - 1.2, y0 + 0.9, x1 - 2.4, y0 - 0.1, 'F.SilkS')]
    L.append('\t(fp_text user "+12V" (at 0 5.9 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L.append(')')
    return name, L


def mkds5_2():
    """Phoenix Contact MKDS 5/ 2-9,52 (1714971), from Phoenix drawing 00866522 rev 02 (03.03.2025, "MKDS 5/..-9.52"):
    pitch 9.52 +-0.15 mm, first pin 4.76 mm from the body end, body 19.04 x 12.52 mm, 21.5 mm high, pins 0.9 mm square,
    footprint hole 1.3 mm ("for information only"; 1.4 mm used: 0.9 mm square = 1.27 mm diagonal), pin row 7.92 mm
    behind the wire-entry face and 4.60 mm in front of the back face. 30 A (UL), 0.2-6 mm2 / AWG 24-10."""
    name = 'Phoenix_MKDS-5-2-9.52_1x02_P9.52mm_Horizontal'
    L = head(name, 'Phoenix MKDS 5/2-9,52 (1714971) 2-pole PCB screw terminal, 9.52 mm, 30 A, wire entry at -y '
                   '(Phoenix drawing 00866522/02)', smd=False)
    L.append(tht('1', 0, 0, 4.0, 1.4, 'rect'))
    L.append(tht('2', 9.52, 0, 4.0, 1.4))
    x0, x1, y0, y1 = -4.76, 14.28, -7.92, 4.60          # y0 = wire-entry face
    L.append(rect(x0, y0, x1, y1, 'F.Fab', 0.1))
    L.append(rect(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, 'F.CrtYd'))
    L += [line(x0 - 0.1, y1 + 0.1, x1 + 0.1, y1 + 0.1, 'F.SilkS'),        # silk stops 0.6 mm short of the entry face
          line(x0 - 0.1, y0 + 0.6, x0 - 0.1, y1 + 0.1, 'F.SilkS'), line(x1 + 0.1, y0 + 0.6, x1 + 0.1, y1 + 0.1, 'F.SilkS')]
    L.append(')')
    return name, L


def molex455860005():
    """Molex 455860005 Mini-Fit Jr PCI Express 8-circuit right-angle header, from Molex drawing 455860000-SD rev A4
    (2024-05-24), "recommended hole layout ... viewed from component side": pins 1.80 +-0.05 mm (8), pitch 4.20, row
    spacing 4.20 +-0.10 (circuits 1-4 in the row nearer the mating face, circuit 1 at the left when the face points
    up, circuit 5 behind circuit 1), board-lock pegs 3.00 +-0.05 mm (2) at 12.60 mm spacing, 7.30 +-0.08 mm from the
    circuit-1 row towards the face; mating face 6.6 mm beyond the pegs (13.9 mm from the circuit-1 row); housing
    18.00 wide, 12.8 deep, 9.6 high. Note 6: not designed for current sharing; note 15: the tin version (455860105)
    is the PCIe-CEM compliant one."""
    name = 'Molex_PCIe_455860005_2x04_P4.20mm_Horizontal'
    L = head(name, 'Molex 455860005 Mini-Fit Jr PCI Express 8-pin right-angle header (drawing 455860000-SD rev A4); '
                   'mating face at -y, 13.9 mm from the pin-1 row', smd=False)
    for i in range(4):
        L.append(tht(str(i + 1), i * 4.2, 0, 2.6, 1.8, 'rect' if i == 0 else 'circle'))
        L.append(tht(str(i + 5), i * 4.2, 4.2, 2.6, 1.8))
    for x in (0, 12.6):
        L.append('\t(pad "" np_thru_hole circle (at %g -7.3) (size 3 3) (drill 3) (layers "*.Cu" "*.Mask"))' % x)
    x0, x1, y0, y1 = 6.3 - 9.0, 6.3 + 9.0, -13.9, -1.1                 # housing 18.0 x 12.8 from the mating face
    L.append(rect(x0, y0, x1, y1, 'F.Fab', 0.1))
    L.append(rect(x0 - 0.5, y0 - 0.5, x1 + 0.5, 4.2 + 1.3 + 0.5, 'F.CrtYd'))
    L += [line(x0 - 0.1, y0 + 0.6, x0 - 0.1, y1 + 0.1, 'F.SilkS'), line(x1 + 0.1, y0 + 0.6, x1 + 0.1, y1 + 0.1, 'F.SilkS'),
          line(x0 - 0.1, y1 + 0.1, -1.6, y1 + 0.1, 'F.SilkS'), line(13.9, y1 + 0.1, x1 + 0.1, y1 + 0.1, 'F.SilkS')]
    L.append(')')
    return name, L


SYSFP = os.environ.get(
    'KICAD_FOOTPRINT_DIR_HOST',
    '/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Footprints/x86_64/stable/active/files/footprints')


def msop10_narrow():
    """KiCad's MSOP-10 with 0.28 mm instead of 0.35 mm wide pads: 0.22 mm
    pad-to-pad gap at 0.5 mm pitch, which meets the 0.2 mm clearance (2 oz
    copper) that the stock footprint (0.15 mm gap) does not.  EMC2302 land
    pattern in the Microchip drawing is 0.30 mm wide; 0.28 is within reflow
    tolerance for 0.17-0.27 mm leads."""
    name = 'MSOP-10_3x3mm_P0.5mm_Pad0.28'
    src = open(os.path.join(SYSFP, 'Package_SO.pretty', 'MSOP-10_3x3mm_P0.5mm.kicad_mod')).read()
    src = src.replace('(footprint "MSOP-10_3x3mm_P0.5mm"', '(footprint "%s"' % name, 1)
    src = src.replace('(size 1.5 0.35)', '(size 1.5 0.28)')
    return name, src.rstrip('\n').split('\n')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for fn in (rpw, rpa, molex8981, te350211, mkds5_2, molex455860005, msop10_narrow):
        name, lines = fn()
        with open(os.path.join(OUT, name + '.kicad_mod'), 'w') as f:
            f.write('\n'.join(lines) + '\n')
        print('wrote', name)
