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
        'origin': (100, 100),
        'size': (115, 138.5),
        'fab_refs': ['J5', 'J6', 'J7', 'J50', 'U18', 'U19', 'JP3', 'JP4'],   # crowded or edge refs: fab layer (silk labels instead)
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
    return rotate180(cfg)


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
