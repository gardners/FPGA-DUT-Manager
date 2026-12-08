"""Half-board placement (issue 0055 owner round 17, 2026-12-09); registered as
placement.BOARDS['half'].

115 x 138.5 mm; two identical halves sit side by side in the old 230 mm
footprint. Origin rear-left, y grows towards the front (inputs on the front
edge, as on the one board). Rear edge, left to right: CH0-3 screw terminals |
Mimas Mini-Fit + GS105 jack (always-on) | 5VA / 5VB JST VH columns.
Middle: VBUS pour (left) with the bulk caps, LDO and the two buck input
eFuses; the I2C housekeeping column (x 57-79.5); the always-on corridor
(x 79.8-83.6) down to the 2 x 2 fan block (x 59.6-110.3, y 63.4-97.6).
Left-edge pocket (x 1-12, y 43.6-69): I2C IN J5, STATUS J4, ID jumpers
JP3/JP4; right edge: I2C OUT J6 (y 67-77), so the OUT of the left half is
next to the IN of the right half. Front strip: the round-12 input stage, with
the LTC4417, LED logic and master/link connectors moved into x 62-110.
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
        # VBUS bulk, 3.3 V, OVLO
        'C1': (18.5, 47), 'C2': (32, 47), 'C3': (28, 56, 90),
        'U10': (20, 58), 'C4': (16.5, 62.5), 'C5': (23.5, 62.5),
        'R1': (28, 60.2), 'D1': (31, 60.2), 'R2': (34.5, 57), 'R3': (37.5, 57), 'C6': (40.5, 59),
        'C504': (47.5, 79.5, 0), 'C505': (49.5, 83.5, 90), 'C516': (56, 92, 90),
        # left-edge pocket: I2C IN, STATUS, ID jumpers
        'J5': (3.5, 47.5, 270), 'J4': (9.5, 46.5), 'JP3': (3.5, 57.5), 'JP4': (3.5, 65.3),
        # right edge: I2C OUT
        'J6': (112.5, 70, 270),
        # housekeeping column (x 57-79.5, y 36-63)
        'U11': (62, 41), 'U12': (73, 41),
        'U14': (61.5, 51.5), 'U15': (61.5, 56), 'U18': (76, 57.5),
        'C401': (67, 51.5, 90), 'C402': (67, 56, 90), 'R410': (69.5, 51.5, 90), 'R411': (69.5, 56, 90),
        'R403': (72, 51.5, 90), 'R404': (74.5, 51.5, 90), 'C408': (72, 56, 90),
        'R7': (58.5, 47, 90), 'R13': (61, 47, 90), 'R14': (63.5, 47, 90), 'R400': (66, 47, 90),
        'C400': (68.5, 47, 90), 'C7': (71, 47, 90), 'R401': (73.5, 47, 90), 'R402': (76, 47, 90),
        'R15': (58.5, 60.5, 90), 'R16': (61, 60.5, 90), 'R8': (63.5, 60.5, 90), 'R9': (66, 60.5, 90),
        'D14': (75.3, 61.5, 0),
        'H1': (3.5, 40), 'H2': (3.5, 76.5), 'H3': (111.7, 8), 'H4': (111.5, 135), 'H5': (111.5, 99.5),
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
                 'J50', 'J51', 'J52', 'J53', 'J54', 'D507', 'D508', 'D509', 'U13', 'C405', 'C514', 'C515']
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
        'R502': (84, 124.5, 0), 'R503': (88, 124.5, 90), 'R504': (90.5, 124.5, 90), 'C506': (93, 124.5, 90),
        'R505': (95.5, 124.5, 90), 'R506': (98, 124.5, 90), 'C507': (100.5, 124.5, 90), 'D513': (104, 124.5, 90),
        'R544': (88, 120.5, 90), 'R545': (90.5, 120.5, 90),
        'J55': (97.5, 132), 'JP2': (105, 129.5),
    })
    for k, ref in enumerate(['R507', 'R508', 'R509', 'R540', 'R541', 'R542']):
        H[ref] = (93 + 2.5 * k, 104.5, 90)

    col5 = [84.5 + 14.7 * i for i in range(2)]
    in5 = [44, 51]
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
            R['rctl']: (68.5 + 2.5 * i, 60.5, 90),
            R['rflt']: (78.5, 47 + 4.5 * i, 90),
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

    return {
        'name': 'mega-kvm-power-half',
        'origin': (100, 100),
        'size': (115, 138.5),
        'fab_refs': ['J6'],          # reference text would overhang the right edge
        'place': H,
        'zones': [
            ('GND', 'B', [(0.5, 0.5), (114.5, 0.5), (114.5, 138), (0.5, 138)]),
            ('VBUS', 'F', [(1, 24.1), (62.5, 24.1), (62.5, 27.3), (56, 27.3), (56, 85.6), (1, 85.6), (1, 69.4),
                           (12.3, 69.4), (12.3, 43.6), (1, 43.6)]),
            ('VS1', 'F', [(1, 86), (34, 86), (34, 97.6), (1, 97.6)]),
            ('VS2', 'F', [(34.5, 86), (49, 86), (49, 97.6), (34.5, 97.6)]),
            ('VS3', 'F', [(49.5, 86), (59.3, 86), (59.3, 97.6), (49.5, 97.6)]),
            ('V1', 'F', [(1, 98), (34, 98), (34, 104.8), (25.5, 104.8), (25.5, 113.5), (1, 113.5)]),
            ('V2', 'F', [(34.5, 98), (49, 98), (49, 104.8), (50.5, 104.8), (50.5, 113.5), (26, 113.5),
                         (26, 105.2), (34.5, 105.2)]),
            ('V3', 'F', [(49.5, 98), (62, 98), (62, 104.8), (76, 104.8), (76, 113.5), (51, 113.5),
                         (51, 105.2), (49.5, 105.2)]),
            # always-on: rear-mid outlets, corridor x 79.8-83.6, fan block
            ('AON12', 'F', [(56.5, 1), (83.6, 1), (83.6, 63.4), (110.3, 63.4), (110.3, 97.6), (59.6, 97.6),
                            (59.6, 63.4), (79.8, 63.4), (79.8, 23.9), (56.5, 23.9)]),
        ] + zones5 + [('OUT%d' % n, 'F', [(2.1 + n * 13.5, 1), (14.9 + n * 13.5, 1),
                                         (14.9 + n * 13.5, 23.9), (2.1 + n * 13.5, 23.9)]) for n in range(4)],
        'vias': vias5,
        'texts': [('MEGA-KVM power half v0.5  2 oz Cu', 30, 76, 'F', 1.2),
                  ('IN1 BANANA 25A', 17.5, 137.3, 'F', 0.8), ('IN2 PCIe 15A', 46, 137.3, 'F', 0.8),
                  ('IN3 MOLEX 10A', 69, 137.3, 'F', 0.8), ('ROCKER', 88.5, 137.3, 'F', 0.8),
                  ('LINK', 99, 137.3, 'F', 0.8),
                  ('5V BUCK INPUT EFUSES', 47.5, 40.2, 'F', 0.8),
                  ('CH0 12V', 8.5, 14.7, 'F', 0.8), ('CH3 12V', 49, 14.7, 'F', 0.8),
                  ('MIMAS (always on)', 62, 10.5, 'F', 0.8),
                  ('I2C IN', 3.5, 42.6, 'F', 0.8), ('I2C 1 GND 2 SDA 3 SCL   ID: JP3 = bit 0, JP4 = bit 1', 22, 71, 'F', 0.8),
                  ('I2C OUT', 112, 65.5, 'F', 0.8),
                  ('STATUS', 9.5, 43, 'F', 0.8),
                  ('FANS 1 GND 2 +12V 3 TACH 4 PWM', 96, 62.2, 'F', 0.8)]
                 + [('5V%s 5V ONLY' % five_volt.HALF_TAGS[i], cx + 4.4, 13.3, 'F', 0.8) for i, cx in enumerate(col5)]
                 + [('FAN%d' % k, fan_cells[k][0] + 7.6, fan_cells[k][1] + 9.4, 'F', 0.8) for k in range(4)],
    }
