"""5 V DUT outputs of the power board (issue 0055; owner round 16, 2026-12-08;
round 17, 2026-12-09: the half-board uses two chains, both I2C-switched, `half=True`).

Four 5 V outputs, each with its own 12 V -> 5 V buck, so each can deliver
5 A and all of them work from every input (banana, PCIe, Molex):

  * J61-J63 "DUT5-7 5V ONLY": channels 5-7, selected per channel by JP5-JP7
    (shunt 1-2 = the 12 V output DUTn, 2-3 = the 5 V output, none = both off),
    switched by the shield's CTRL5-7 like the 12 V outputs;
  * J64 "K325T 5V ONLY": the K325T outlet (was the 6 V outlet J70), switched
    by the power board's TCA9535 U11 P1.5, /FLT on P1.6, output live on P1.7.

One chain per output (the generic block `chain()` below, used four times):

  VBUS --Ui TPS259470A (input eFuse: 5 A, OVLO 14.8 V shared)--> VIN5Vx
       --Ub TPS56837 (8 A buck, 500 kHz, 3.3 uH, 5.10 V)--> B5Vx
       --Uo TPS25970A (output eFuse: ILIM 6.0 A, OVLO 5.9 V, EN = buck PG)--> OUT5Vx --> JST VH 2-pin

* The control net (EN5Vn / K5V_EN, 20 k pull-down) drives both the input
  eFuse EN/UVLO and the buck EN: off = buck unpowered and shut down.  When it
  drops, the buck's PG goes low at once and opens the output eFuse.
* Input eFuse: isolates a failed buck (shorted input capacitor or FET) from
  VBUS instead of taking the Mimas and the network down, resets itself
  (auto-retry), reports on /FLT, and keeps VBUS spikes above 14.8 V off the
  buck (the buck itself is rated 28 V, above the 24.4 V TVS clamp).
* Output eFuse: the current limit (6.0 A, below the buck's own 6.9 A minimum
  limit, so the eFuse is what trips and /FLT reports it) and the 5.9 V OVLO
  that opens within 1.2 us if the buck's high-side FET shorts, so 12 V can
  never reach a 5 V DUT.  It closes only once the buck reports power good.
* Faults: both eFuses' /FLT wire-OR onto /FLTn of channel n (pull-up in the
  12 V cell; only one output of a channel can be enabled) or onto ~FLTK.
"""
from parts import (BUCK5, C10U50, C100P, C120P, C22U25, EFUSE_A, EFUSE_HI, FP_C1206, L_BUCK5, LED_G, SS34, c, r)

CHANNELS = (5, 6, 7)
TAGS = ('5', '6', '7', 'K')          # chain index 0..3 (legacy one-board design, round 16)
HALF_TAGS = ('A', 'B')               # half-board (round 17): outlets 5VA, 5VB, both on the MCP23017
FP_VH2 = 'Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical'

RILM_IN = '665'      # input eFuse ILIM 3334 / 665 = 5.0 A (TPS25947 eq. 5)
CDVDT_IN = '1n'      # input eFuse ~2 V/ms: VIN5V up in ~6 ms (only the buck's ~20 uF input caps)
RILM_OUT = '953'     # output eFuse ILIM 5747 / 953 = 6.03 A (TPS2597 eq. 5), about 5.5-6.4 A
# 0055 round 17f: JLC basic values on the half-board (set points in power-board.md "Resistor values")
HALF_VALUES = dict(rilm_i='680', rilm_o='1k', rovt='470k', rovb='120k', cff='100p')
CDVDT_OUT = '3n3'    # output eFuse 3300 / 3300 pF = 1.0 V/ms: 1 A into a 1000 uF DUT input capacitor
CITIMER = '4n7'      # ~4 ms (TPS25947) / ~3.6 ms (TPS2597) overcurrent blanking


def g(n):
    """Schematic grid (2.54 mm)."""
    return n * 2.54


# Passive roles per chain, numbered in this order from base + 1 per prefix (R, C, D),
# so that the schematic and the board placement (placement.py) agree on references.
ROLES_R = ['rilm_i', 'ren', 'rmode', 'rfbt', 'rfbb', 'rilm_o', 'rovt', 'rovb', 'rpgt', 'rpgb', 'rled']
ROLES_R_K = ['rctl', 'rflt', 'rkpt', 'rkpb']          # K325T outlet only
ROLES_R_H = ['rctl', 'rkpt', 'rkpb']                  # half-board outlets: /FLT joins the PG divider (no rflt)
ROLES_C = ['cdv_i', 'cit_i', 'cin_vbus', 'cin1', 'cin2', 'cin3', 'cin_hf', 'cbst', 'cff',
           'cout1', 'cout2', 'cout3', 'cout4', 'cdv_o', 'cit_o', 'cov', 'cout_o']
ROLES_D = ['dclamp', 'dled']


def is_i2c(i, half=False):
    """Chain switched by the TCA9535 (K325T outlet in round 16, every chain on the half-board)."""
    return half or i == 3


def refs(i, half=False):
    """References of chain i (legacy 0..3 = DUT5, DUT6, DUT7, K325T; half 0..1 = 5VA, 5VB): role -> reference."""
    base = 600 + 40 * i
    d = dict(uo='U%d' % (61 + i), ui='U%d' % (65 + i), ub='U%d' % (71 + i), l='L%d' % (61 + i), j='J%d' % (61 + i))
    extra = ROLES_R_H if half else (ROLES_R_K if is_i2c(i) else [])
    for prefix, roles in (('R', ROLES_R + extra), ('C', ROLES_C), ('D', ROLES_D)):
        for k, role in enumerate(roles):
            d[role] = '%s%d' % (prefix, base + 1 + k)
    return d


def nets(i, half=False):
    if half:
        t = HALF_TAGS[i]
        # 0055 round 17b: the MCP23017 has 8 usable inputs, so each outlet reports one line, 5Vx_OK:
        # the OUT divider (high = output live) with both eFuses' open-drain /FLT on the same node.
        ok = '5V%s_OK' % t
        return dict(en='EN5V' + t, vin='VIN5V' + t, b='B5V' + t, out='OUT5V' + t, flt=ok,
                    ctrl='5V%s_CTRL' % t, pg=ok, tag=t)
    t = TAGS[i]
    return dict(en=('EN5V%s' % t) if i < 3 else 'K5V_EN', vin='VIN5V' + t, b='B5V' + t, out='OUT5V' + t,
                flt=('~{FLT%s}' % t) if i < 3 else '~{FLTK}', ctrl='K5V_CTRL', pg='K5V_PG', tag=t)


# half-board: MCP23017 U11 pins of each chain (control out, OK in = live and not faulted)
HALF_PINS = {0: ('GPA4', 'GPB4', 'GPB4'), 1: ('GPA5', 'GPB5', 'GPB5')}


def chain(S, P, i, bx, by, half=False):
    """One 12 V -> 5 V, 5 A output: input eFuse, buck, output eFuse, connector."""
    R, N = refs(i, half), nets(i, half)
    t = N['tag']
    i2c = is_i2c(i, half)
    if half:
        title = '5V%s 5V ONLY (MCP23017 U11 %s on, %s 5V%s_OK = live and no fault)' % (t, HALF_PINS[i][0],
                                                                                      HALF_PINS[i][1], t)
    elif i < 3:
        title = 'DUT%s 5V ONLY (shares CTRL%s with the 12 V output via JP%s)' % (t, t, t)
    else:
        title = 'K325T 5V ONLY (TCA9535 U11 P1.5 on, P1.6 /FLT, P1.7 output live)'
    S.box(bx, by, bx + g(112), by + g(30), '%s: 12 V -> 5.1 V, 5 A: %s' % (R['j'], title))

    # ---------------------------------------------------------------- input eFuse
    ux, uy = bx + g(10), by + g(9)
    P(EFUSE_A, R['ui'], ux, uy,
      {'IN': 'VBUS', 'EN/UVLO': N['en'], 'OVLO': 'OVLO', 'DVDT': 'DVI5V' + t, 'ITIMER': 'ITI5V' + t,
       'OUT': N['vin'], '~{FLT}': N['flt'], 'ILM': 'ILI5V' + t, 'GND': 'GND'}, nc=('AUXOFF',),
      fields={'Note': 'buck input eFuse: isolates a failed buck from VBUS; off = buck unpowered'})
    y, x = by + g(21), bx + g(3)
    V = HALF_VALUES if half else dict(rilm_i=RILM_IN, rilm_o=RILM_OUT, rovt='392k', rovb='100k', cff='120p')
    P(r(V['rilm_i']), R['rilm_i'], x, y, {'1': 'ILI5V' + t, '2': 'GND'},
      fields={'Note': 'ILIM 3334/R: %.2f A' % (3334 / float(V['rilm_i']))})
    P(c(CDVDT_IN, '50V'), R['cdv_i'], x + g(3), y, {'1': 'DVI5V' + t, '2': 'GND'},
      fields={'Note': '~2 V/ms (TPS25947: 2000 pF / C)'})
    P(c(CITIMER, '50V'), R['cit_i'], x + g(6), y, {'1': 'ITI5V' + t, '2': 'GND'})
    P(c('1u', '50V', FP_C1206), R['cin_vbus'], x + g(9), y, {'1': 'VBUS', '2': 'GND'})
    if not i2c:
        P(r('20k'), R['ren'], x + g(12), y, {'1': N['en'], '2': 'GND'},
          fields={'Note': 'EN pull-down: off when JP%s is not on 2-3, no shunt, or the shield is off' % t})
    else:
        P(r('1k'), R['rctl'], x + g(12), y - g(12), {'1': N['ctrl'], '2': N['en']},
          fields={'Note': 'from U11 %s (push-pull once the host configures it as an output)'
                          % (HALF_PINS[i][0] if half else 'P1.5')})
        P(r('20k'), R['ren'], x + g(12), y, {'1': N['en'], '2': 'GND'},
          fields={'Note': 'outlet off while the U11 pin is an input (power-on default), U11 reset or unpowered'})
        if not half:
            P(r('10k'), R['rflt'], x + g(15), y - g(12), {'1': '+3V3', '2': N['flt']},
              fields={'Note': '/FLT of both eFuses of this outlet (open drain, wire-OR) -> U11 P1.6'})

    # ---------------------------------------------------------------- buck
    bux, buy = bx + g(40), by + g(9)
    P(BUCK5, R['ub'], bux, buy,
      {'VIN': N['vin'], 'EN': N['en'], 'MODE': 'MD5V' + t, 'BOOT': 'BST5V' + t, 'SW': 'SW5V' + t,
       'FB': 'FB5V' + t, 'PG': 'PG5V' + t, 'AGND': 'GND', 'PGND': 'GND'}, nc=('SS',),
      fields={'Note': 'EN from the control net: on/off together with the input eFuse; SS open = 1.8 ms soft start'})
    y, x = by + g(21), bx + g(27)
    for k in range(3):
        P(C10U50, R['cin%d' % (k + 1)], x + g(3 * k), y, {'1': N['vin'], '2': 'GND'},
          fields={'Note': '3 x 10 uF: input ripple ~2.5 A rms at 5 A out'} if k == 2 else None)
    P(c('100n', '50V'), R['cin_hf'], x + g(9), y, {'1': N['vin'], '2': 'GND'})
    P(r('10k'), R['rmode'], x + g(12), y, {'1': 'MD5V' + t, '2': 'GND'},
      fields={'Note': 'MODE 10.0 k: 500 kHz, ILIM-1 (valley 6.0 / 7.2 / 8.5 A min/typ/max), TPS5683x table 6-1'})
    P(c('100n', '25V'), R['cbst'], bux + g(10), buy - g(7), {'1': 'BST5V' + t, '2': 'SW5V' + t},
      fields={'Note': 'BOOT - SW'})
    S.place(L_BUCK5['lib'], R['l'], L_BUCK5['value'], bux + g(18), buy - g(4), {'1': 'SW5V' + t, '2': N['b']},
            footprint=L_BUCK5['fp'], fields=dict(L_BUCK5['fields']))
    S.pwr_flag(N['b'], bux + g(24), buy - g(8))
    x = bx + g(52)
    P(r('75k'), R['rfbt'], x, y, {'1': N['b'], '2': 'FB5V' + t},
      fields={'Note': 'VOUT = 0.6 V x (1 + 75k / 10k) = 5.10 V (FB +-1.5 % over temperature)'})
    P(r('10k'), R['rfbb'], x + g(3), y, {'1': 'FB5V' + t, '2': 'GND'})
    P(C120P if not half else C100P, R['cff'], x + g(6), y, {'1': N['b'], '2': 'FB5V' + t},
      fields={'Note': 'feed-forward, 100-200 pF for 5 V (TPS5683x table 7-2)'})
    for k in range(4):
        P(C22U25, R['cout%d' % (k + 1)], x + g(9 + 3 * k), y, {'1': N['b'], '2': 'GND'},
          fields={'Note': '4 x 22 uF 1206: ~40 uF effective at 5 V (TI: 2 x 22 uF 1210 typical)'} if k == 3 else None)

    # ---------------------------------------------------------------- output eFuse
    ox_, oy_ = bx + g(78), by + g(9)
    P(EFUSE_HI, R['uo'], ox_, oy_,
      {'IN': N['b'], 'EN/UVLO': 'PG5V' + t, 'OVLO': 'OVO5V' + t, 'DVDT': 'DVO5V' + t, 'ITIMER': 'ITO5V' + t,
       'OUT': N['out'], '~{FLT}': N['flt'], 'ILM': 'ILO5V' + t, 'GND': 'GND'}, nc=('DNC',),
      fields={'Note': 'closes only on buck power good; OVLO 5.9 V opens within 1.2 us (shorted buck high-side FET)'})
    y, x = by + g(21), bx + g(73)
    P(r(V['rilm_o']), R['rilm_o'], x, y, {'1': 'ILO5V' + t, '2': 'GND'},
      fields={'Note': ('ILIM 5747 / 1000 = 5.75 A (about 5.3-6.2 A): above 5 A continuous, below the buck limit' if half else 'ILIM 5747 / 953 = 6.03 A (5.5-6.4 A): above 5 A continuous, below the buck limit')})
    P(c(CDVDT_OUT, '50V'), R['cdv_o'], x + g(3), y, {'1': 'DVO5V' + t, '2': 'GND'}, fields={'Note': '1.0 V/ms'})
    P(c(CITIMER, '50V'), R['cit_o'], x + g(6), y, {'1': 'ITO5V' + t, '2': 'GND'})
    P(r(V['rovt']), R['rovt'], x + g(9), y, {'1': N['b'], '2': 'OVO5V' + t},
      fields={'Note': 'OVLO 1.20 V x 4.92 = 5.90 V rising, 5.36 V falling'})
    P(r(V['rovb']), R['rovb'], x + g(12), y, {'1': 'OVO5V' + t, '2': 'GND'})
    P(c('100n'), R['cov'], x + g(15), y, {'1': 'OVO5V' + t, '2': 'GND'})
    P(r('100k'), R['rpgt'], x + g(18), y, {'1': N['b'], '2': 'PG5V' + t},
      fields={'Note': 'buck PG pull-up and output eFuse EN divider: EN = 1.63 V at 5.1 V; UVLO 3.7 V'})
    P(r('47k'), R['rpgb'], x + g(21), y, {'1': 'PG5V' + t, '2': 'GND'})
    P(c('1u', '50V', FP_C1206), R['cout_o'], x + g(24), y, {'1': N['out'], '2': 'GND'})
    # outlet
    P(SS34, R['dclamp'], bx + g(92), by + g(7), {'K': N['out'], 'A': 'GND'}, rot=90,
      fields={'Note': 'negative-spike clamp on OUT (TI layout guidance)'})
    led = 'LED5V' + t
    P(r('1k'), R['rled'], bx + g(97), by + g(5), {'1': N['out'], '2': led},
      fields={'Note': '3 mA: output-live LED, also bleeds an unloaded output'})
    P(LED_G, R['dled'], bx + g(97), by + g(11), {'A': led, 'K': 'GND'}, rot=90)
    if i2c:
        P(r('10k'), R['rkpt'], bx + g(102), by + g(5), {'1': N['out'], '2': N['pg']})
        P(r('15k' if half else '20k'), R['rkpb'], bx + g(102), by + g(11), {'1': N['pg'], '2': 'GND'},
          fields={'Note': ('3.06 V at 5.1 V, 3.54 V at the 5.9 V OVLO (MCP23017 pin max VDD + 0.6 = 3.9 V; GPIO VIH 1.63 V); low when the '
                           'outlet is off or either eFuse pulls /FLT low -> U11 %s' % HALF_PINS[i][2]) if half else
                          '3.4 V at 5.1 V (4.0 V at the 5.9 V OVLO); TCA9535 high above ~3.5 V on %s; -> U11 P1.7'
                          % N['out']})
    lab = ('5V%s 5V ONLY' % t) if half else ('DUT%s 5V ONLY' % t) if i < 3 else 'K325T 5V ONLY'
    S.place('Connector_Generic:Conn_01x02', R['j'], lab, bx + g(108), by + g(9),
            {'1': N['out'], '2': 'GND'}, footprint=FP_VH2,
            fields={'MPN': 'JST B2P-VH(LF)(SN) 2-pin 3.96 mm vertical, 10 A, friction lock, polarised; '
                           'mates VHR-2N (C595405) + SVH-21T-P1.1 (C160349); pin 1 = +5 V, pin 2 = GND',
                    'LCSC': 'C160315', 'Assembly': 'THT',
                    'Note': 'every 5 V output uses VH: not a screw terminal (12 V) or Mini-Fit Jr (Mimas)'})
    if not i2c:
        n = CHANNELS[i]
        S.place('Connector_Generic:Conn_01x03', 'JP%d' % n, 'CH%d 12V|5V' % n, bx + g(4), by + g(27),
                {'1': 'EN%d' % n, '2': 'CSEL%d' % n, '3': N['en']},
                footprint='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
                fields={'MPN': '2.54 mm 1x3 pin header + 2.54 mm shunt (jumper cap)',
                        'LCSC': 'C2932698 (1x3 2.54 mm header); shunt C100114 fitted at box assembly',
                        'Note': 'shunt 1-2 = DUT%d 12 V, 2-3 = DUT%d 5 V, none = both off' % (n, n)})


def build_half(S, P, ox, oy):
    """Half-board (round 17): two fixed 5 V outlets, both switched by the MCP23017 U11."""
    for i in range(2):
        chain(S, P, i, ox + i * g(116), oy, half=True)
    S.text('5 V outlets (issue 0055 round 17): fixed 5 V, JST VH, each its own 12 V -> 5 V buck; no channel switches voltage.\n'
           'Off: control net low -> input eFuse open (buck unpowered), buck EN low, PG low -> output eFuse open.\n'
           'On: VIN5V ramps (~2 V/ms), buck soft-starts (1.8 ms), PG high -> output eFuse ramps OUT at 1 V/ms.\n'
           'Host: set the U11 output bits to 0 FIRST, then the configuration (see power-board.md "Two half-boards").',
           ox, oy + g(33), 1.27)


def build(S, P, ox, oy):
    for i in range(4):
        chain(S, P, i, ox + (i % 2) * g(116), oy + (i // 2) * g(31))
    S.text('5 V outputs (issue 0055 round 16): each its own 12 V -> 5 V buck, so all four work from every input.\n'
           'Off: control net low -> input eFuse open (buck unpowered), buck EN low, PG low -> output eFuse open.\n'
           'On: VIN5V ramps (~2 V/ms), buck soft-starts (1.8 ms), PG high -> output eFuse ramps OUT at 1 V/ms.\n'
           'K325T host (I2C 0x24): write 03h bit 5 = 0 FIRST, then 07h = DFh; on = 03h bit 5 = 1.',
           ox, oy + g(62), 1.27)
