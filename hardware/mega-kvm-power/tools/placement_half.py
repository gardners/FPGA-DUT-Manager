"""Half-board placement (issue 0055 owner round 17, 2026-12-09); registered as
placement.BOARDS['half'].

115 x 138.5 mm; two identical halves sit side by side in the old 230 mm
footprint. Origin rear-left, y grows towards the front (inputs on the front
edge, as on the one board). Rear edge, left to right: CH0-3 screw terminals |
Mimas Mini-Fit + GS105 jack (always-on) | 5VA / 5VB JST VH columns.
Middle: the logic pocket on the left (x 1-27, y 40.4-80.9: I2C IN J5,
TCA4307 U18, ID jumpers JP3/JP4, the MCP23017 U11 (SOIC-28W), the 5V IN LDO U20 and
its passives); the VBUS pour (x 27.6-56, and full width at y 24-40 and
81-86) with the bulk caps, LDO and the two buck input eFuses; the fan/mux
column (x 57-79.5); the always-on corridor (x 79.8-83.6) down to the 2 x 2
fan block (x 59.6-110.3, y 63.4-97.6). Right edge: I2C OUT J6 at the same
depth as J5, so the OUT of the left half is next to the IN of the right half.
Front strip: the round-12 input stage, with the LTC4417, LED logic and the
rocker connector moved into x 62-110 (round 17b: no master link).
"""
import five_volt


def build(MAIN):
    """MAIN: the one-board placement (the input-stage positions are reused)."""
    H = {}
    for n in range(4):
        cx = 3.5 + n * 13.5
        base = 100 + 10 * n
        H['J%d' % (10 + n)] = (cx + 5.08, 7, 180)
        H['U%d' % (n + 1)] = (cx + 2.5, 24, 90)
        H['D%d' % base] = (cx + 5, 17, 0)
        H['D%d' % (base + 1)] = (cx + 10.5, 21.5, 90)        # output-live LED, next to the terminal
        H['R%d' % (base + 4)] = (cx + 10.5, 17.5, 90)
        for k, ref in enumerate(['R%d' % (base + 0), 'R%d' % (base + 1), 'R%d' % (base + 2), 'C%d' % (base + 0),
                                 'C%d' % (base + 1), 'R%d' % (base + 3)]):
            H[ref] = (cx + (k % 3) * 3.2, 28.5 + (k // 3) * 2.2, 0)
        H['C%d' % (base + 2)] = (cx + 0.5, 34, 0)
        H['C%d' % (base + 3)] = (cx + 5, 20.6, 0)
    cx = 57.5      # always-on cell
    H.update({'U9': (cx + 2.5, 24, 90), 'D180': (cx + 5, 17, 0), 'D181': (cx + 10.5, 21.5, 90),
              'R184': (cx + 10.5, 17.5, 90), 'C182': (cx + 0.5, 34, 0), 'C183': (cx + 5, 20.6, 0)})
    for k, ref in enumerate(['R180', 'R181', 'R182', 'C180', 'C181', 'R183']):
        H[ref] = (cx + (k % 3) * 3.2, 28.5 + (k // 3) * 2.2, 0)
    H.update({
        'J20': (59.5, 4.5, 90), 'J22': (76, 14.5, 180),
        # VBUS bulk, 3.3 V, OVLO (VBUS pour x 27.6-56)
        'C2': (35, 47), 'C1': (35, 60), 'C3': (53.5, 63, 90),
        'U10': (47, 63), 'C4': (45, 70), 'C5': (49, 70),
        'R1': (29.5, 70), 'D1': (32.5, 70), 'R2': (35.5, 70), 'R3': (38.5, 70), 'C6': (41.5, 70),
        'C504': (47.5, 79.5, 0), 'C505': (49.5, 83.5, 90), 'C516': (56, 92, 90),
        # left logic pocket: I2C IN + repeater, ID jumpers, MCP23017 (DIP-28 socket) and its passives
        'J7': (3.5, 46.5, 270), 'J5': (3.5, 59, 270),
        'U19': (8.7, 47, 90), 'C409': (8.2, 51.5), 'U18': (8.7, 56, 90), 'C408': (8.2, 60.3),
        'D14': (8.2, 62.5), 'R8': (8.2, 64.7), 'R9': (8.2, 66.5), 'R20': (8.2, 68.3), 'R21': (8.2, 70.1),
        'C411': (8.2, 71.9),
        'U11': (16.8, 52),
        # 5V IN LDO (A3V3) and A-side pull-ups (round 17e)
        'U20': (14, 65.5), 'C412': (14, 69), 'C413': (14, 71.5), 'D16': (19, 65.5), 'R22': (19, 68.5), 'R23': (19, 70.5),
        'C7': (24.8, 42.5), 'R7': (24.8, 44.5), 'C11': (24.8, 46.5), 'R13': (24.8, 48.5), 'R14': (24.8, 50.5),
        'R17': (24.8, 52.5), 'D15': (24.8, 54.5), 'R15': (24.8, 56.5), 'R16': (24.8, 58.5),
        'JP3': (24.8, 61.5), 'JP4': (24.8, 68),
        # right edge: I2C OUT, same depth as J5
        'J6': (112.5, 64.5, 270),
        # fan controller / mux column (x 57-79.5, y 36-58)
        'U12': (64, 41), 'C400': (70, 38.5, 90), 'R400': (72.5, 38.5, 90),
        'R401': (70, 43, 90), 'R402': (72.5, 43, 90), 'R403': (75, 43, 90), 'R404': (77.5, 43, 90),
        'U14': (62, 50), 'U15': (62, 55),
        'C401': (67.5, 50, 90), 'C402': (67.5, 55, 90), 'R410': (70, 50, 90), 'R411': (70, 55, 90),
        'H1': (3.5, 40), 'H2': (3.5, 77), 'H3': (111.7, 8), 'H4': (111.5, 120.5), 'H5': (111.5, 99.5),
    })
    fan_cells = []
    for k in range(4):
        ox, oy = (59, 84.5)[k // 2], (64, 81)[k % 2]
        fan_cells.append((ox, oy))
        base = 300 + 10 * k
        H['J%d' % (30 + k)] = (ox + 3, oy + 4.5, 0)
        H['U%d' % (30 + k)] = (ox + 20, oy + 5, 0)
        H['Q%d' % (30 + k)] = (ox + 3, oy + 12.5, 0)
        for i in range(5):
            H['R%d' % (base + i)] = (ox + 7 + 2.5 * i, oy + 12.5, 90)
    # input stage: FETs, chains, fuses, front connectors and LEDs as on the one board
    for ref in (['Q501', 'Q502', 'Q503', 'Q504', 'Q505', 'Q506', 'Q507', 'Q508', 'Q512', 'Q513', 'F1', 'F2', 'F3',
                 'D508', 'D509', 'U13', 'C405', 'C514', 'C515']
                + ['D%d' % (500 + n) for n in (1, 2, 3)] + ['C%d' % (500 + n) for n in (1, 2, 3)]
                + ['D%d' % (503 + n) for n in (1, 2, 3)]
                + ['R%d' % (500 + 10 * n + k) for n in (1, 2, 3) for k in range(3)]):
        H[ref] = MAIN[ref]
    for n in (1, 2, 3):        # gate drive (datasheet Fig. 8): CS, RS, DS per channel, below the fan block
        H['C%d' % (510 + n)] = (64 + 5 * (n - 1), 100, 90)
        H['R%d' % (500 + 10 * n + 3)] = (66.5 + 5 * (n - 1), 100, 90)
        H['D%d' % (509 + n)] = (65.25 + 5 * (n - 1), 103.3, 90)
    H.update({
        'U50': (86, 108, 0), 'R543': (80.5, 104, 90), 'R501': (80.5, 108, 90), 'C517': (80.5, 112, 90),
        'Q509': (94, 110), 'Q510': (99, 110), 'Q511': (104, 110),
        # round 17g front edge: IN1 screw terminal (wire entry to the front), drive-power header, right-angle
        # PCIe header (mating face at the front edge, latch on top), rocker; master passives moved behind them
        'J50': (17, 130.58, 180), 'D507': (24.5, 123.6),
        'J53': (76.24, 131),
        'J52': (97.5, 124.6, 180),
        'J54': (103.8, 132), 'JP2': (104, 127),
        'R502': (84.5, 114.6, 0), 'R503': (88.5, 114.6, 0), 'R504': (91.6, 114.6, 0), 'C506': (94.7, 114.6, 0),
        'R505': (97.8, 114.6, 0), 'R506': (100.9, 114.6, 0), 'C507': (104.0, 114.6, 0),
    })
    for k, ref in enumerate(['R507', 'R508', 'R509', 'R540', 'R541', 'R542']):
        H[ref] = (93 + 2.5 * k, 104.5, 90)

    col5 = [84.5 + 14.7 * i for i in range(2)]
    in5 = [46.5, 53]
    band5 = [52.6, 55.2]
    zones5, vias5 = [], []
    for i, cx in enumerate(col5):
        R = five_volt.refs(i, half=True)
        t = five_volt.HALF_TAGS[i]
        p = {
            R['j']: (cx + 2.4, 7.5, 0),
            R['rled']: (cx + 11.6, 14.4, 0), R['dled']: (cx + 11.6, 16.2, 0),   # output-live LED by the VH
            R['dclamp']: (cx + 4.4, 15.6, 0), R['cout_o']: (cx + 10.3, 19.4, 0),
            R['uo']: (cx + 3.0, 22.0, 90),
            R['rilm_o']: (cx + 1.6, 25.6, 0), R['cdv_o']: (cx + 4.8, 25.6, 0),
            R['cit_o']: (cx + 8.0, 25.6, 0), R['cov']: (cx + 11.2, 25.6, 0),
            R['rovt']: (cx + 1.6, 27.2, 0), R['rovb']: (cx + 4.8, 27.2, 0),
            R['rpgt']: (cx + 8.0, 27.2, 0), R['rpgb']: (cx + 11.2, 27.2, 0),
            R['rkpt']: (cx + 1.6, 28.8, 0), R['rkpb']: (cx + 4.8, 28.8, 0),
            R['l']: (cx + 6.6, 44.0, 90),
            R['cff']: (cx + 13.2, 39.0, 90), R['cbst']: (cx + 13.2, 48.3, 90),
            R['ub']: (cx + 6.6, 54.2, 180),
            R['rfbt']: (cx + 10.6, 52.6, 0), R['rfbb']: (cx + 10.6, 54.2, 0), R['rmode']: (cx + 10.6, 55.8, 0),
            R['cin1']: (cx + 1.4, 59.5, 90), R['cin2']: (cx + 4.0, 59.5, 90), R['cin3']: (cx + 6.6, 59.5, 90),
            R['cin_hf']: (cx + 9.2, 59.5, 90),
            R['ui']: (in5[i], 50.0, 270), R['cin_vbus']: (in5[i], 43.4, 0),
            R['rilm_i']: (in5[i] - 1.6, 45.6, 0), R['cdv_i']: (in5[i] + 1.6, 45.6, 0),
            R['cit_i']: (in5[i] - 1.6, 47.2, 0), R['ren']: (in5[i] + 1.6, 47.2, 0),
            R['rctl']: (73 + 2.5 * i, 50, 90),
        }
        for k in range(4):
            p[R['cout%d' % (k + 1)]] = (cx + 1.4 + 2.6 * k, 33.0, 90)
        H.update(p)
        a, b = cx - 0.2, cx + 14.2
        zones5 += [
            ('OUT5V' + t, 'F', [(a, 1), (b, 1), (b, 21.9), (a, 21.9)]),
            ('B5V' + t, 'F', [(a, 22.1), (b, 22.1), (b, 43.9), (a, 43.9)]),
            ('SW5V' + t, 'F', [(cx + 4.3, 44.1), (cx + 8.9, 44.1), (cx + 8.9, 52.85), (cx + 4.3, 52.85)]),
            ('VIN5V' + t, 'F', [(a, 51.6), (cx + 3.9, 51.6), (cx + 3.9, 53.25), (cx + 5.95, 53.25),
                                (cx + 5.95, 56.5), (b, 56.5), (b, 62.7), (a, 62.7)]),
        ]
        # input eFuse island (F, over the VBUS pour) and the B.Cu strip to the column's VIN5V pour
        x0, y0 = in5[i], band5[i]
        zones5.append(('VIN5V' + t, 'F', [(x0 - 3, 50.1), (x0 + 3, 50.1), (x0 + 3, y0 + 2.0), (x0 - 3, y0 + 2.0)], 1))
        xe = cx + 3.8
        zones5.append(('VIN5V' + t, 'B', [(x0 - 2.6, y0), (xe, y0), (xe, y0 + 2.0), (x0 - 2.6, y0 + 2.0)], 1))
        ym = y0 + 1.0
        for dy in (-0.5, 0.5):
            for dx in (-1.2, 0.0, 1.2):
                vias5.append(('VIN5V' + t, x0 + dx, ym + dy))
            for dx in (0.8, 2.0, 3.2):
                vias5.append(('VIN5V' + t, cx + dx, ym + dy))

    cfg = {
        'name': 'mega-kvm-power-half',
        'tracks': 'tracks-half.json',      # routing (tools/route.sh); applied unless NO_TRACKS=1
        'origin': (100, 100),
        'size': (115, 138.5),
        'fab_refs': ['J5', 'J6', 'J7', 'J50', 'U18', 'U19', 'JP3', 'JP4', 'U71', 'U72',
                     'J10', 'J11', 'J12', 'J13', 'J61', 'J62', 'U50',
                     # round 19: every hand-fitted THT part gets a "REF function" silk label instead
                     'F1', 'F2', 'F3', 'J20', 'J22', 'J30', 'J31', 'J32', 'J33', 'J52', 'J53', 'J54',
                     'H1', 'H2', 'H3', 'H4', 'H5'],   # crowded or edge refs: fab layer (silk labels instead)
        'place': H,
        'zones': [
            ('GND', 'B', [(0.5, 0.5), (114.5, 0.5), (114.5, 138), (0.5, 138)]),
            ('VBUS', 'F', [(1, 24.1), (62.5, 24.1), (62.5, 27.3), (56, 27.3), (56, 85.6), (1, 85.6), (1, 80.9),
                           (27.4, 80.9), (27.4, 40.4), (1, 40.4)]),
            ('VS1', 'F', [(1, 86), (34, 86), (34, 97.6), (1, 97.6)]),
            ('VS2', 'F', [(34.5, 86), (49, 86), (49, 97.6), (34.5, 97.6)]),
            ('VS3', 'F', [(49.5, 86), (59.3, 86), (59.3, 97.6), (49.5, 97.6)]),
            ('V1', 'F', [(1, 98), (34, 98), (34, 104.8), (25.5, 104.8), (25.5, 113.5), (1, 113.5)]),
            ('V2', 'F', [(34.5, 98), (49, 98), (49, 104.8), (50.5, 104.8), (50.5, 113.5), (26, 113.5),
                         (26, 105.2), (34.5, 105.2)]),
            ('V3', 'F', [(49.5, 98), (62, 98), (62, 104.8), (76, 104.8), (76, 113.5), (51, 113.5),
                         (51, 105.2), (49.5, 105.2)]),
            # round 17g: IN1 (25 A) from the J50 screw terminal's +12 V pin to the F1 holder
            ('IN1_RAW', 'F', [(4.5, 116.3), (11, 116.3), (11, 122), (20.5, 122), (20.5, 134.8), (13, 134.8),
                              (13, 127.5), (4.5, 127.5)]),
            # always-on: rear-mid outlets, corridor x 79.8-83.6, fan block
            ('AON12', 'F', [(56.5, 1), (83.6, 1), (83.6, 63.4), (110.3, 63.4), (110.3, 97.6), (59.6, 97.6),
                            (59.6, 63.4), (79.8, 63.4), (79.8, 23.9), (56.5, 23.9)]),
        ] + zones5 + [('OUT%d' % n, 'F', [(2.1 + n * 13.5, 1), (14.9 + n * 13.5, 1),
                                         (14.9 + n * 13.5, 23.9), (2.1 + n * 13.5, 23.9)]) for n in range(4)],
        'vias': vias5,
        'texts': [('MEGA-KVM power half v0.5', 42, 76, 'F', 1.0),
                  ('GND', 7.5, 124.9, 'F', 0.8), ('+12V', 17, 124.9, 'F', 0.8), ('IN1 25A', 12.2, 137.6, 'F', 0.8),
                  ('IN3 DRIVE 10A', 68.6, 137.6, 'F', 0.8), ('ROCKER', 106.3, 137.6, 'F', 0.8),
                  ('5V BUCK INPUT EFUSES', 49.5, 40.2, 'F', 0.8),
                  ('CH0 12V', 8.5, 14.7, 'F', 0.8), ('CH3 12V', 49, 14.7, 'F', 0.8),
                  ('MIMAS (always on)', 62, 10.5, 'F', 0.8),
                  ('5V IN', 3.5, 43.0, 'F', 0.8), ('3V3 IN', 3.5, 67.3, 'F', 0.8), ('ID1 ID0', 25.2, 74.2, 'F', 0.8),
                  ('3V3 IN/OUT: 1 GND 2 SDA 3 SCL   5V IN: 1 GND 2 +5V 3 SDA 4 SCL', 23.5, 80, 'F', 0.8),
                  ('3V3 OUT', 112, 74.5, 'F', 0.8),
                  ('FANS 1 GND 2 +12V 3 TACH 4 PWM', 96, 62.2, 'F', 0.8)]
                 + [('5V%s 5V ONLY' % five_volt.HALF_TAGS[i], cx + 4.4, 13.3, 'F', 0.8) for i, cx in enumerate(col5)]
                 + [('FAN%d' % k, fan_cells[k][0] + 7.6, fan_cells[k][1] + 9.4, 'F', 0.8) for k in range(4)],
    }
    return routing_fixes(rotate180(cfg))


def rotate180(cfg):
    """Round 17h (owner: "Put these connectors at the rear, not the front ... It's going to be bare, not in a box
    to begin with"): the whole layout is turned 180 degrees about the board centre. Inputs (J50 IN1 terminal, J52
    PCIe, J53 drive power) with the fuses, input FETs and LTC4417 are now on the REAR edge (y = 0); the outputs
    (CH0-3, 5VA/5VB, Mimas, GS105) on the FRONT edge (y = 138.5); 3V3 IN / 5V IN on the right edge, 3V3 OUT on the
    left. The coordinates above are in the pre-rotation frame (inputs at y = 138.5); texts keep their reading
    direction (only their positions turn)."""
    W, Hh = cfg['size']

    def pt(x, y):
        return (round(W - x, 3), round(Hh - y, 3))

    place = {}
    for ref, v in cfg['place'].items():
        v = list(v) + [0, 'F'][len(v) - 2:]
        x, y = pt(v[0], v[1])
        place[ref] = (x, y, (v[2] + 180) % 360, v[3])
    zones = [(z[0], z[1], [pt(x, y) for x, y in z[2]]) + tuple(z[3:]) for z in cfg['zones']]
    vias = [(n, ) + pt(x, y) for n, x, y in cfg.get('vias', [])]
    texts = [(t[0], ) + pt(t[1], t[2]) + tuple(t[3:]) for t in cfg.get('texts', [])]
    out = dict(cfg)
    out.update(place=place, zones=zones, vias=vias, texts=texts)
    return out


# ----------------------------------------------------------------------------------------------------------------
# Round 18 (2026-12-09, routing for the JLC order): changes in the FINAL frame (after rotate180: origin rear-left,
# inputs on the rear edge y = 0, outputs on the front edge y = 138.5). See docs/hardware/power-board.md "Routing".

def _col5(i):
    """5 V column offset in x (final frame): column A (5VA, J61) is i = 0, column B (5VB, J62) i = 1, 14.7 mm left."""
    return -14.7 * i


def routing_fixes(cfg):
    place = dict(cfg['place'])
    zones = list(cfg['zones'])
    vias = list(cfg['vias'])
    texts = list(cfg['texts'])

    # Fuse holders turned 180 deg (input pads on the LEFT): IN1 runs straight from J50 pin 1 down to F1, and the
    # IN2/IN3 feeds cross only once (IN3 on B.Cu). The holders are symmetric, so only the pads swap sides.
    for f in ('F1', 'F2', 'F3'):
        x, y, rot, side = place[f]       # the footprint anchor is pad 1 (not the centre): keep the centre
        place[f] = (round(x - 12.8, 3), round(y - 2.5, 3), (rot + 180) % 360, side)
    # input-selected LEDs out of the IN2 polygon: a row of three between F2 and F1, labelled IN3 IN2 IN1
    place['D509'] = (81.5, 14.9, place['D509'][2], 'F')
    place['D508'] = (86.0, 14.9, place['D508'][2], 'F')
    texts.append(('IN3  IN2  IN1', 86.0, 12.6, 'F', 1.0))
    # legend at JLC's 1.0 mm minimum: long lines split or moved where they do not run over pads or the edge
    moved = {'FANS 1 GND 2 +12V 3 TACH 4 PWM': ('FANS: 1 GND 2 +12V 3 TACH 4 PWM', 22.0, 39.4),
             '3V3 IN/OUT: 1 GND 2 SDA 3 SCL   5V IN: 1 GND 2 +5V 3 SDA 4 SCL': ('3V3: 1GND 2SDA 3SCL', 97.5, 59.3),
             '3V3 OUT': ('3V3 OUT', 5.2, 63.7), '5V BUCK INPUT EFUSES': ('5V BUCK INPUT EFUSES', 65.5, 99.8),
             '5VA 5V ONLY': ('5VA 5V ONLY', 26.1, 136.9), '5VB 5V ONLY': ('5VB 5V ONLY', 11.4, 136.9)}
    nt = []
    for t in texts:
        if t[0] in moved:
            txt, x, y = moved[t[0]]
            t = (txt, t[1] if x is None else x, t[2] if y is None else y) + tuple(t[3:])
        nt.append(t)
    texts = [t for t in nt if t[0] not in ('CH0 12V', 'CH3 12V')] + [('5V: 1GND 2+5V 3SDA 4SCL', 97.5, 61.0, 'F', 1.0)]
    texts += [('CH%d 12V' % n, round(108.96 - 13.5 * n, 2), 124.95, 'F', 1.0) for n in range(4)]

    # 5 V buck columns: hot loop per TPS56837 layout guidance (input HF cap straddling VIN/PGND, BST cap at the
    # pins, feed-forward cap beside the FB divider, SW copper only from the pin to the inductor)
    for i, t in enumerate(('A', 'B')):
        dx = _col5(i)
        R = five_volt.refs(i, half=True)
        bx, by = 23.9 + dx, 84.7                       # buck centre (moved 0.4 mm to the front)
        place[R['ub']] = (bx, by, place[R['ub']][2], 'F')
        for k, c in enumerate(('cin1', 'cin2', 'cin3')):
            x, y, rot, side = place[R[c]]
            place[R[c]] = (round(x - 1.0, 3), round(y - 0.6, 3), rot, side)
        place[R['cin_hf']] = (24.4 + dx, 81.65, 180, 'F')    # GND pad over PGND (pin 9), VIN pad over VIN (pin 8)
        place[R['cbst']] = (27.4 + dx, 86.6, 0, 'F')         # BST pad by pin 7, SW pad in the SW copper
        place[R['cff']] = (17.3 + dx, 89.1, 90, 'F')         # FB pad next to the FB divider
    # RPW0010A eFuses: IN/OUT bars vertical, so the bars' ends face the IN pour (behind) and the OUT pour (in
    # front) and the signal pins face sideways into a small pour-free channel (pour_keepouts below), from which
    # their stubs reach vias; before, the pins faced straight into the pours and their escapes cut the copper
    # that feeds the bars
    channels = []

    def put(ref, x, y, rot):
        place[ref] = (round(x, 3), round(y, 3), rot, 'F')

    # 12 V cells (CH0-3) and the always-on cell: the eFuse in the middle of its column, its passives in two
    # stacks beside it (EN/FLT side left, DVDT/ILM/ITMR side right, signal pads facing the pins), all inside a
    # pour-free channel; VBUS reaches the IN bar from behind and OUT leaves the OUT bar to the front through
    # solid copper (the passives used to sit in the VBUS path between the strip and the eFuse)
    cells = [(100 + 10 * n, 'U%d' % (n + 1), 100.1 - 13.5 * n + 6.4) for n in range(4)] + [(180, 'U9', 54.0)]
    for base, u, xc in cells:
        r = lambda k: 'R%d' % (base + k)       # noqa: E731
        c = lambda k: 'C%d' % (base + k)       # noqa: E731
        put(u, xc, 114.5, 0)
        put(r(0), xc - 4.2, 112.7, 0)          # CH_CTRL | EN   (U9: VBUS | EN_AON, the UVLO divider top)
        put(r(1), xc - 4.2, 114.3, 180)        # EN | GND
        put(r(3), xc - 4.2, 115.9, 0)          # +3V3 | FLT
        put(c(1), xc + 4.2, 112.7, 0)          # ITMR | GND
        put(r(2), xc + 4.2, 114.3, 0)          # ILM | GND   (room for the GND pin's via between pins and stack)
        put(c(0), xc + 4.2, 115.9, 0)          # DVDT | GND
        put(c(3), xc - 1.225, 117.9, 180)      # output cap: its OUT pad right under the OUT bar
        channels.append(('F', (round(xc - 6.1, 3), 111.6, round(xc + 6.1, 3), 116.75)))
        if base != 180:                        # output-live LED and its resistor 1.3 mm to the front
            x, y, rot, side = place['D%d' % (base + 1)]
            place['D%d' % (base + 1)] = (x, 118.3, rot, side)
            x, y, rot, side = place['R%d' % (base + 4)]
            place['R%d' % (base + 4)] = (x, 122.3, rot, side)
    # 5 V output eFuses (U61/U62): same idea, the passives left of a B5V spine that runs from the output caps
    # down to the IN bar, the three timing/limit parts right of it
    for i in range(2):
        dx = _col5(i)
        R = five_volt.refs(i, half=True)
        put(R['uo'], 24.8 + dx, 116.5, 0)
        # left: the four parts to GND in one column (GND pads right, vias between the columns), the two B5V
        # pull-ups and the OK pull-up in the next (B5V pads toward the spine)
        for ref, x, y, rot in ((R['rpgb'], 17.6, 109.3, 0), (R['rovb'], 17.6, 110.9, 0),
                               (R['cov'], 17.6, 112.5, 0), (R['rkpb'], 17.6, 114.1, 0),
                               (R['rpgt'], 21.6, 109.3, 180), (R['rovt'], 21.6, 110.9, 180),
                               (R['rkpt'], 21.6, 112.5, 0),
                               (R['cit_o'], 29.0, 115.0, 0), (R['rilm_o'], 29.0, 116.6, 0), (R['cdv_o'], 29.0, 118.2, 0)):
            put(ref, x + dx, y, rot)
        channels.append(('F', (round(22.6 + dx, 3), 115.0, round(27.3 + dx, 3), 118.0)))
    # 5 V input eFuses (U65/U66): a 1 mm VBUS lane from each IN bar straight to the front, over its input cap's
    # VBUS pad into the solid VBUS strip; the passives in three columns beside the lanes
    for u, xu in (('U66', 62.0), ('U65', 68.5)):
        put(u, xu, 88.5, 0)
        channels.append(('F', (round(xu - 3.5, 3), 87.25, round(xu + 3.5, 3), 89.75)))
    for ref, x, y, rot in (('R642', 58.7, 90.7, 180), ('C641', 58.7, 92.3, 180),
                           ('C642', 65.5, 91.7, 0), ('R641', 65.5, 93.3, 0), ('R602', 65.5, 94.9, 0),
                           # U65's three: vertical, signal pad up, right under their escape vias
                           ('C601', 69.6, 92.6, 270), ('R601', 71.2, 92.6, 270), ('C602', 72.8, 92.6, 270),
                           ('C643', 63.2, 97.0, 0), ('C603', 69.72, 97.0, 0)):
        put(ref, x, y, rot)
    lanes = [('VBUS', 61.75, 90.4, 61.75, 98.0, 1.0), ('VBUS', 68.25, 90.4, 68.25, 98.0, 1.0)]
    # LTC4417 turned 180 deg: its gate / source-sense / input-sense pins (13-24) now face east, towards the
    # FETs and the V / VS pours they sense, and EN / UV / OV / VALID (1-12) face west, towards the master-switch
    # and LED logic; the HYS resistor follows pin 3 to the west side
    x, y, rot, side = place['U50']
    place['U50'] = (x, y, (rot + 180) % 360, side)
    place['R501'] = (24.4, 32.6, 90, 'F')
    # zones replaced below
    drop = {('IN1_RAW', 'F'), ('V1', 'F'), ('V2', 'F'), ('V3', 'F'),
            ('VIN5VA', 'F'), ('VIN5VB', 'F'), ('VIN5VA', 'B'), ('VIN5VB', 'B'), ('SW5VA', 'F'), ('SW5VB', 'F')}
    zones = [z for z in zones if (z[0], z[1]) not in drop]
    # VBUS reaches down beside the always-on eFuse (U9's IN bar now points into it)
    zones = [(z[0], z[1], [(x, 103.0) if (z[0] == 'VBUS' and y == 111.2) else (x, y) for x, y in z[2]]) + tuple(z[3:])
             for z in zones]
    # VBUS behind the logic pocket: the banana FETs' drains (Q503/Q504, up to 25 A) feed the corridor through
    # this strip; 4.7 mm was too thin (IPC ~50 K at 25 A), so the pocket's rear edge moves from y 57.6 to 64.6
    # (11.7 mm: ~15 K) up to H2
    def vbus_fix(pts):
        out = []
        for x, y in pts:
            if (x, y) == (114.0, 57.6):
                out += [(114.0, 57.6), (107.2, 57.6), (107.2, 64.6)]
            elif (x, y) == (87.6, 57.6):
                out.append((87.6, 64.6))
            else:
                out.append((x, y))
        return out
    zones = [(z[0], z[1], vbus_fix(z[2])) + tuple(z[3:]) if (z[0], z[1]) == ('VBUS', 'F') else z for z in zones]
    vias = [v for v in vias if not v[0].startswith('VIN5V')]

    zones += [
        # IN1 (25 A): J50 pin 1 straight down to F1's input pads, both layers (J50 and F1 are THT)
        ('IN1_RAW', 'F', [(93.0, 4.6), (101.3, 4.6), (101.3, 22.7), (93.0, 22.7)], 2),
        ('IN1_RAW', 'B', [(93.0, 4.6), (101.3, 4.6), (101.3, 22.7), (93.0, 22.7)], 2),
        # IN2 (PCIe, 15 A fuse): F.Cu band from J52 pins 1-3 over the drive header's pins to F2's input pads;
        # above J52 pin 4 (GND) it necks to 3.7 mm, so a B.Cu copy carries part of it to x 35.5
        ('IN2_RAW', 'F', [(15.4, 8.4), (36.6, 8.4), (36.6, 9.6), (76.3, 9.6), (76.3, 22.6), (69.6, 22.6),
                          (69.6, 16.0), (33.0, 16.0), (33.0, 12.1), (27.9, 12.1), (27.9, 15.4), (15.4, 15.4)], 2),
        ('IN2_RAW', 'B', [(15.4, 8.4), (35.6, 8.4), (35.6, 12.1), (27.9, 12.1), (27.9, 15.4), (15.4, 15.4)], 2),
        # IN3 (drive header, 10 A fuse): B.Cu from J53 pin 1 to F3's input pads (crosses under the IN2 band)
        ('IN3_RAW', 'B', [(36.3, 5.3), (41.6, 5.3), (41.6, 11.4), (51.2, 11.4), (51.2, 22.6), (36.3, 22.6)], 2),
        # fused inputs: each V pour now reaches up to its fuse holder's output pads (right-hand pads)
        # (round 18: each V pour also reaches up beside its fuse holder to y 22.9, so the fused current has a
        # second way round the input TVS, whose GND pad sits in the path)
        ('V1', 'F', [(114.0, 40.5), (81.0, 40.5), (81.0, 33.7), (89.5, 33.7), (89.5, 25.0), (101.6, 25.0),
                     (101.6, 22.9), (104.0, 22.9), (104.0, 16.6), (114.0, 16.6)], 2),   # round 19: full width beside F1
        ('V2', 'F', [(80.5, 40.5), (66.0, 40.5), (66.0, 33.7), (64.5, 33.7), (64.5, 25.0), (76.7, 25.0),
                     (76.7, 22.9), (79.2, 22.9),
                     (79.2, 16.6), (86.2, 16.6), (86.2, 25.0), (89.0, 25.0), (89.0, 33.3), (80.5, 33.3)], 2),
        ('V3', 'F', [(65.5, 40.5), (53.0, 40.5), (53.0, 33.7), (39.0, 33.7), (39.0, 25.0), (51.7, 25.0),
                     (51.7, 22.9), (54.2, 22.9),
                     (54.2, 16.6), (61.2, 16.6), (61.2, 25.0), (64.0, 25.0), (64.0, 33.3), (65.5, 33.3)], 2),
        # 5 V input eFuse islands (on the VBUS pour) and their B.Cu strips to the buck columns. Strip B runs
        # behind column A (y 73.9-76.1) so the B.Cu under buck A's hot loop stays GND.
        ('VIN5VA', 'F', [(65.5, 83.9), (71.5, 83.9), (71.5, 88.4), (65.5, 88.4)], 3),
        ('VIN5VB', 'F', [(56.6, 73.8), (59.6, 73.8), (59.6, 81.3), (65.0, 81.3), (65.0, 88.4), (59.0, 88.4),
                         (59.0, 82.0), (56.6, 82.0)], 3),
        ('VIN5VA', 'B', [(27.6, 83.9), (71.1, 83.9), (71.1, 85.6), (27.6, 85.6)], 2),
        ('VIN5VB', 'B', [(12.2, 73.9), (59.6, 73.9), (59.6, 76.1), (12.2, 76.1)], 2),
    ]
    for (vx, vy) in ((33.7, 10.5), (34.9, 10.5), (33.7, 11.6), (34.9, 11.6)):
        vias.append(('IN2_RAW', vx, vy))
    for x in (67.3, 68.5, 69.7):
        for y in (84.35, 85.15):
            vias.append(('VIN5VA', x, y))
    for x in (28.1, 29.3, 30.4):
        for y in (84.35, 85.15):
            vias.append(('VIN5VA', x, y))
    for x in (57.0, 58.0, 59.0):      # round 19: 6 vias (>= 1 A each) at each strip end
        for y in (74.5, 75.5):
            vias.append(('VIN5VB', x, y))
    for x in (12.9, 14.15, 15.4):
        for y in (74.5, 75.5):
            vias.append(('VIN5VB', x, y))
    for i, t in enumerate(('A', 'B')):
        dx = _col5(i)
        def sh(pts):
            return [(round(x + dx, 3), y) for x, y in pts]
        top = 73.7 if t == 'B' else 75.8
        vin = [(21.7, 75.8), (30.7, 75.8), (30.7, 85.75), (24.45, 85.75), (24.45, 81.0), (21.7, 81.0)]
        if t == 'B':        # strip B lands at the top of column B: the pour reaches up over the strip's vias
            # round 19: its current comes down the right-hand edge past the input caps' GND pads: 0.6 mm wider
            vin = [(21.7, 75.8), (26.9, 75.8), (26.9, top), (31.3, top), (31.3, 85.75)] + vin[3:]
        zones.append(('VIN5V' + t, 'F', sh(vin), 3))
        # PGND: input caps' GND, the HF cap and pin 9 joined on F.Cu, with a via farm to the B.Cu plane
        zones.append(('GND', 'F', sh([(16.9, 75.3), (22.4, 75.3), (22.4, 75.45), (21.65, 75.45), (21.65, 79.15), (29.3, 79.15), (29.3, 80.95),
                                      (24.3, 80.95), (24.3, 83.6), (23.35, 83.6), (23.35, 80.95), (21.65, 80.95),
                                      (21.65, 81.4), (16.9, 81.4)]), 4))
        for vx in (17.4, 18.65, 19.9):
            for vy in (77.0, 78.3, 79.6):
                vias.append(('GND', round(vx + dx, 3), vy))
        # SW node: only pin 6 (track added by pcb_build), the BST cap's SW pad and the inductor pad
        zones.append(('SW5V' + t, 'F', sh([(21.6, 86.75), (25.8, 86.75), (25.8, 87.3), (27.45, 87.3), (27.45, 85.95),
                                           (29.0, 85.95), (29.0, 92.0), (21.6, 92.0)]), 5))
    # B5V bridge on B.Cu: the output caps' GND pads (y 106.4-107.6) lie across the B5V path from the inductor to
    # the output eFuse, leaving only 0.2 mm gaps on F.Cu; a B.Cu B5V pour under the caps, stitched above the caps
    # and in the spine to the eFuse, carries the 5 A past them
    late_zones, late_vias = [], []      # added after the GND fan-out (which the stored routing was made around)
    for i, t in enumerate(('A', 'B')):
        dx = _col5(i)
        late_zones.append(('B5V' + t, 'B', [(round(x + dx, 3), y) for x, y in (
            (18.2, 98.0), (30.4, 98.0), (30.4, 108.6), (25.9, 108.6), (25.9, 111.7), (22.3, 111.7), (22.3, 108.6),
            (18.2, 108.6))], 2))
        # round 19: 10 vias above the caps, 6 in the spine (>= 1 A each: 5 A on B.Cu)
        for vx, vy in ((19.0, 102.4), (20.4, 102.4), (27.4, 102.4), (28.8, 102.4), (30.0, 102.4),
                       (19.0, 101.2), (20.4, 101.2), (27.4, 101.2), (28.8, 101.2), (30.0, 101.2),
                       (23.55, 109.75), (24.6, 109.75), (25.65, 109.75), (23.55, 110.9), (24.6, 110.9), (25.65, 110.9)):
            late_vias.append(('B5V' + t, round(vx + dx, 3), vy))
    # VIN5V B.Cu strips 0.3 mm wider on their free side (a signal track/via beside each strip trims its fill)
    late_zones += [('VIN5VA', 'B', [(27.6, 83.6), (71.1, 83.6), (71.1, 84.1), (27.6, 84.1)], 3),
                   ('VIN5VB', 'B', [(12.2, 75.9), (59.6, 75.9), (59.6, 76.4), (12.2, 76.4)], 3)]
    # round 19 (owner 2026-12-09): every hand-fitted THT part labelled "REF function" on the silkscreen, with
    # polarity / pin names where orientation matters (texts: text, x, y, side, size[, rotation])
    relabel = {'IN1 25A': 'J50 IN1 12V 25A', '+12V': '+12V', 'GND': '- GND', 'IN3 DRIVE 10A': 'J53 DRIVE PWR',
               'ROCKER': 'J54 ROCKER', 'MIMAS (always on)': 'J20 MIMAS 12V',
               '5VA 5V ONLY': 'J61 5VA 5V ONLY', '5VB 5V ONLY': 'J62 5VB 5V ONLY', '3V3 OUT': 'J6 3V3 OUT',
               'FAN0': 'J30 FAN0', 'FAN1': 'J31 FAN1', 'FAN2': 'J32 FAN2', 'FAN3': 'J33 FAN3'}
    relabel.update({'CH%d 12V' % n: 'J1%d CH%d 12V' % (n, n) for n in range(4)})
    gone = {'3V3 IN', '5V IN', 'ID1 ID0', '3V3: 1GND 2SDA 3SCL', '5V: 1GND 2+5V 3SDA 4SCL'}
    texts = [(relabel.get(t[0], t[0]),) + tuple(t[1:]) for t in texts if t[0] not in gone]
    # J53: +12V / +5V alone on the rear line above pins 1 and 4, the name on its own line under the chamfer note
    texts = [t if t[0] != 'J53 DRIVE PWR' else (t[0], 46.4, 14.5) + tuple(t[3:]) for t in texts]
    texts += [('F1 25A', 102.6, 24.4, 'F', 1.0), ('F2 15A', 77.6, 24.4, 'F', 1.0), ('F3 10A', 52.6, 24.4, 'F', 1.0),
              ('J52 PCIe 8-pin', 23.8, 21.1, 'F', 1.0),
              ('+5V', 54.0, 1.6, 'F', 1.0), ('chamfers this side', 46.4, 12.9, 'F', 1.0),
              ('J22 GS105 12V', 32.4, 128.4, 'F', 1.0, 90), ('+', 36.6, 124.0, 'F', 1.0),
              ('+', 55.5, 130.0, 'F', 1.0),
              ('+', 28.1, 128.2, 'F', 1.0), ('+', 13.4, 128.2, 'F', 1.0),
              # the 2 mm JST PH headers have no room for a name per pin: a pin legend beside them
              ('J5 3V3 IN', 112.0, 69.2, 'F', 1.0, 90), ('J7 5V IN', 108.9, 88.5, 'F', 1.0, 90),
              ('J5 J6 3V3: 1GND 2SDA 3SCL', 97.5, 59.3, 'F', 1.0), ('J7 5V: 1GND 2+5V 3SDA 4SCL', 97.5, 61.0, 'F', 1.0),
              ('1GND 2SDA 3SCL', 7.2, 65.25, 'F', 1.0),
              ('JP4 ID1', 88.2, 69.2, 'F', 1.0, 90), ('JP3 ID0', 88.2, 75.7, 'F', 1.0, 90)]
    texts += [('+', round(106.4 - 13.5 * n, 2), 127.6, 'F', 1.0) for n in range(4)]
    # round 19 (owner: widen every power neck): B.Cu copies of the high-current pours, stitched to F.Cu at both
    # ends (power_stitch below), so F + B together carry the fuse current at <= 10 K rise
    for z in list(zones):
        if z[0] in ('V1', 'V2', 'VBUS') and z[1] == 'F':
            late_zones.append((z[0], 'B', z[2], 1))
    # IN2: the band past J52's GND pin 4 is only 3.7 mm (pin 4 below, J52's peg above); a second F.Cu path over
    # the peg, along the rear edge, to the band
    late_zones.append(('IN2_RAW', 'F', [(15.4, 0.8), (36.9, 0.8), (36.9, 9.5), (45.0, 9.5), (45.0, 16.0), (31.6, 16.0),
                                        (31.6, 12.1), (15.4, 12.1)], 3))
    late_zones.append(('IN2_RAW', 'F', [(36.9, 9.3), (69.6, 9.3), (69.6, 16.3), (36.9, 16.3)], 4))   # band 9.3-16.3
    for lx in (61.75, 68.25):     # the 5 V input eFuses' 1 mm VBUS lanes, widened where the neighbours allow
        late_zones.append(('VBUS', 'F', [(lx - 0.75, 90.6), (lx + 0.75, 90.6), (lx + 0.75, 98.2), (lx - 0.75, 98.2)], 4))
    late_zones.append(('VIN5VB', 'F', [(56.6, 80.8), (59.8, 80.8), (59.8, 84.0), (56.6, 84.0)], 4))
    late_zones.append(('IN2_RAW', 'B', [(15.4, 0.8), (35.6, 0.8), (35.6, 12.1), (15.4, 12.1)], 3))
    power_stitch = [
        ('IN2_RAW', (15.6, 0.9, 35.5, 12.0), 1.5),           # B.Cu copy's end, back up to the F.Cu band
        ('V1', (82.0, 23.0, 114.0, 33.5), 2.0), ('V1', (82.0, 33.5, 114.0, 40.6), 1.6),
        ('V2', (64.5, 23.0, 89.0, 33.5), 2.0), ('V2', (64.5, 33.5, 81.0, 40.6), 1.6),
        ('VBUS', (52.5, 52.9, 114.0, 60.0), 2.5), ('VBUS', (52.5, 96.0, 114.0, 110.5), 2.5),
        ('VBUS', (59.0, 60.0, 88.0, 96.0), 3.0),
    ]
    out = dict(cfg)
    out.update(place=place, zones=zones, vias=vias, texts=texts,
               late_zones=late_zones, late_vias=late_vias, power_stitch=power_stitch,
               layers=4,                    # owner 2026-12-09: JLC 4-layer (In1/In2 GND planes)
               gnd_fill=True,               # F.Cu GND fill under all other pours
               gnd_fanout=True,             # a via per F.Cu GND pad (tools/fanout.py)
               stitch=3.0,                  # post-route GND stitching grid (mm)
               via_size=(1.0, 0.45),        # power / stitching vias: 0.275 mm ring (JLC 2 oz PTH >= 0.254)
               fanout_via=(0.9, 0.38),      # GND fan-out vias: 0.26 mm ring
               efuse_bars=True,             # tracks out of the RPW0010A IN/OUT bars
               silk_min=(1.0, 0.15),        # JLC legend minimum (text height, line width)
               pour_keepouts=channels,      # no pour (tracks allowed) around the eFuse signal pins
               # U66: GND pin 8's via down to the right, clear of the escape vias of pins 7/9/10
               fanout_fixed={'U66.8': [(1.0, 0.0), (1.6, 0.6), (1.6, 1.725)],
                             'C642.2': [(0.0, 1.6), 'novia'], 'R641.2': [(0.0, 1.6), 'novia'],   # GND pads chained down
                             'R602.2': [(0.0, 1.4)],
                             'U65.8': [(1.0, 0.0), (1.6, 0.6), (1.6, 1.725)],
                             'C601.2': [(1.6, 0.0), 'novia'], 'R601.2': [(1.6, 0.0), 'novia'],
                             'C602.2': [(0.0, 1.1)], 'C2.2': [(0.0, 2.6)]})
    # the buck's SW pin 6 sits 0.25 mm from BST pin 7: a short track joins it to the SW copper below
    # and the analog GND pin 3 joins PGND pin 9 across the gap between FB (pin 2) and PG (pin 4)
    out['gen_tracks'] = [g for i in range(2) for g in (
        ('SW5V' + 'AB'[i], 24.27 + _col5(i), 85.6, 24.27 + _col5(i), 87.3, 0.25),
        ('GND', 22.5 + _col5(i), 84.95, 23.69 + _col5(i), 84.95, 0.25))] + lanes
    return out
