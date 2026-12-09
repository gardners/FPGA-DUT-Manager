"""MEGA-KVM power HALF-BOARD (issue 0055 owner round 17, 2026-12-09; issue 0047).

Two identical half-boards replace the single 230 x 138.5 mm board (round 16).
Each half is self-contained, with no power link to the other half:

* its own inputs: banana pair, PCIe 8-pin, Molex 8981, LTC4417 priority
  selection (tools/input_stage.py, as before), its own VBUS and its own
  master rocker connector J54 (round 17b: a rocker on each half, no link);
* 4 fixed 12 V DUT channels CH0-3 (TPS259470A eFuses, screw terminals);
* 2 fixed 5 V outlets 5VA/5VB (12 V -> 5 V TPS56837 buck + input/output
  eFuses, JST VH "5V ONLY"; tools/five_volt.py with half=True);
* the always-on group: its own eFuse, 1 Mimas outlet, the GS105 barrel jack
  (fitted on both halves, one used), 4 PWM fan headers (2 x EMC2302 behind
  the half's TCA9548A), a TMP75;
* every output is switched by the half's MCP23017 over I2C (owner,
  2026-12-09): no CTRL lines, no control header, no status header; nothing
  can change an output's voltage.  All EN lines have pull-downs: off at
  power-up, while the expander is in reset/unpowered and while its pins are
  inputs (the MCP23017 power-on state);
* I2C IN / I2C OUT (JST PH 3-pin: GND, SDA, SCL; wired 1:1) so identical
  boards daisy-chain with identical cables: a plain 3.3 V bus, no level
  translator (owner, round 17c), so the controller must be 3.3 V.  A
  TCA4307 (3.3 V on both sides) isolates the local devices, because the
  MCP23017's SDA/SCL clamp to its VDD; the chain pull-ups come from the
  half's own 3.3 V through a Schottky, so an unpowered half neither clamps
  nor back-powers the bus; a 2-bit ID (JP3/JP4) sets the addresses: MCP23017 0x20 + ID,
  TCA9548A 0x70 + ID, TMP75 0x48 + ID (the chain is its own bus).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kigen import Schematic, write_project  # noqa: E402
import input_stage  # noqa: E402
import five_volt  # noqa: E402
from parts import (BAT54WS, EFUSE_A, FAN_CTRL, FAN_HDR, FAN_SW, FP_C1206,  # noqa: E402,F401
                   HOLE_M3, I2C_MUX, LDO, LED_G, NFET, SS34, TSENS, c, r)

NAME = 'mega-kvm-power-half'
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', NAME)

S = Schematic(NAME, 'MEGA-KVM power half-board (2 per KVM): 4 x 12 V, 2 x 5 V, always-on, fans, I2C',
              paper='A1', rev='0.5')

# Round 17e (owner): SMD, JLC-assembled -> MCP23017-E/SO, SOIC-28W (the DIP socket of 17b is gone).
EXPANDER = dict(lib='Interface_Expansion:MCP23017x-x-SO', fp='Package_SO:SOIC-28W_7.5x17.9mm_P1.27mm',
                value='MCP23017-E/SO',
                fields={'LCSC': 'C47023 (2,836 in stock 2026-12-09; MCP23017T-E/SO C629440, 1,319, same part on tape)',
                        'MPN': 'Microchip MCP23017-E/SO 16-bit I2C I/O expander, SOIC-28W; GPA7/GPB7 output-only on '
                               'current silicon'})
# Round 17d: "5V IN" for a 5 V Arduino: TCA9517A, B side (VCCB, ~0.5 V buffered low) = the Arduino's 5 V bus,
# A side (VCCA, hard low, no offset) = the shared 3.3 V chain. SCPS245E: any supply order (9), I/Os 5.5 V tolerant
# and drivers off while VCCB < 2.5 V or VCCA < 0.8 V, A side may meet other buffers / accelerators (7.1).
REPEATER = dict(lib='Logic_LevelTranslator:TCA9517ADGK', fp='Package_SO:MSOP-8_3x3mm_P0.65mm', value='TCA9517ADGKR',
                fields={'LCSC': 'C201698', 'MPN': 'TI TCA9517ADGKR level-shifting I2C repeater, A 0.9-5.5 V, '
                                                  'B 2.7-5.5 V, high-Z when unpowered, 5.5 V tolerant'})
# Round 17c: same-voltage isolation buffer, because the MCP23017's SDA/SCL clamp to its VDD (DS20001952D abs max
# "-0.6V to (VDD + 0.6V)" on all pins, IIK for VI > VDD).
TCA4307 = dict(lib='mega-kvm-power:TCA4307', fp='Package_SO:MSOP-8_3x3mm_P0.65mm', value='TCA4307DGKR',
               fields={'LCSC': 'C880333', 'MPN': 'TI TCA4307DGKR hot-swap I2C buffer, powered-off high-impedance '
                                                'SDA/SCL, stuck-bus recovery, MSOP-8'})

def P(part, ref, x, y, nets, value=None, dnp=False, nc=(), fp=None, fields=None, rot=0):
    f = dict(part.get('fields', {}))
    f.update(fields or {})
    return S.place(part['lib'], ref, value or part['value'], x, y, nets,
                   footprint=fp or part.get('fp', ''), dnp=dnp, nc=nc, fields=f, rot=rot)


def conn(n, ref, x, y, nets, value, fp, fields=None):
    lib = 'Connector_Generic:Conn_01x%02d' % n
    return S.place(lib, ref, value, x, y, nets, footprint=fp, fields=fields or {})


# ---------------------------------------------------------------- eFuse cells (as round 16)
RILM = '680'     # ILIM = 3334 / RILM = 4.90 A (TPS25947 eq. 5); round 17f: JLC basic (was 665 = 5.01 A)
CDVDT = '2n2'    # SR = 2000 pF / C = ~0.9 V/ms -> 0.45 A into 470 uF
CITIMER = '4n7'  # blanking = C * 1.51 V / 1.8 uA = ~4 ms


def efuse_cell(i, bx, by, part, en, out, flt, term):
    """One eFuse with its passives. i = cell index (0..3 = CH0-3, 8 = always-on)."""
    base = 100 + 10 * i
    u = 'U%d' % (i + 1)
    S.box(bx, by, bx + 92, by + 58, '%s: %s' % (u, term))
    ux, uy = bx + 30.48, by + 20.32
    P(part, u, ux, uy, {'IN': 'VBUS', 'EN/UVLO': en[1], 'OVLO': 'OVLO', 'DVDT': 'DVDT%d' % i,
                        'ITIMER': 'ITMR%d' % i, 'OUT': out, '~{FLT}': flt, 'ILM': 'ILM%d' % i,
                        'GND': 'GND'}, nc=('AUXOFF',))
    y = by + 45.72
    x = bx + 7.62
    step = 7.62
    if en[0] is not None:            # expander-controlled: series R + 20k pull-down
        P(r('1k'), 'R%d' % (base + 0), x, y, {'1': en[0], '2': en[1]},
          fields={'Note': 'from MCP23017 U11 (push-pull output once configured)'})
        P(r('20k'), 'R%d' % (base + 1), x + step, y, {'1': en[1], '2': 'GND'},
          fields={'Note': 'off while U11 is unpowered, in reset or its pin is an input (power-on default)'})
    else:                            # always-on: UVLO divider from VBUS (~9.4 V rising)
        P(r('100k'), 'R%d' % (base + 0), x, y, {'1': 'VBUS', '2': en[1]})
        P(r('15k'), 'R%d' % (base + 1), x + step, y, {'1': en[1], '2': 'GND'},
          fields={'Note': 'UVLO 1.2 V x 115/15 = 9.2 V rising (round 17f, basic; was 14k7 = 9.36 V)'})
    P(r(RILM), 'R%d' % (base + 2), x + 2 * step, y, {'1': 'ILM%d' % i, '2': 'GND'},
      fields={'Note': 'ILIM 4.90 A (3334/R, 680R); 750R = 4.45 A for UL 2367'})
    P(c(CDVDT, '50V'), 'C%d' % (base + 0), x + 3 * step, y, {'1': 'DVDT%d' % i, '2': 'GND'})
    P(c(CITIMER, '50V'), 'C%d' % (base + 1), x + 4 * step, y, {'1': 'ITMR%d' % i, '2': 'GND'})
    P(r('10k'), 'R%d' % (base + 3), x + 5 * step, y, {'1': '+3V3', '2': flt})
    P(c('1u', '50V', FP_C1206), 'C%d' % (base + 2), x + 6 * step, y, {'1': 'VBUS', '2': 'GND'})
    P(c('1u', '50V', FP_C1206), 'C%d' % (base + 3), x + 7 * step, y, {'1': out, '2': 'GND'})
    P(r('4k7'), 'R%d' % (base + 4), x + 8 * step, y, {'1': out, '2': 'LED%d' % i})
    P(LED_G, 'D%d' % (base + 1), x + 9 * step + 2.54, y + 7.62, {'A': 'LED%d' % i, 'K': 'GND'}, rot=90)
    P(SS34, 'D%d' % (base + 0), bx + 60.96, by + 12.7, {'K': out, 'A': 'GND'}, rot=90,
      fields={'Note': 'negative-spike clamp on OUT (TI 8.3 layout)'})


FP_TERM = 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'

for n in range(4):
    bx, by = 12.7 + n * 96.52, 15.24
    efuse_cell(n, bx, by, EFUSE_A, ('CH%d_CTRL' % n, 'EN%d' % n), 'OUT%d' % n, '~{FLT%d}' % n,
               'CH%d fixed 12 V, 5 A (U11 GPA%d on, GPB%d /FLT)' % (n, n, n))
    conn(2, 'J%d' % (10 + n), bx + 76.2, by + 22.86, {'1': 'OUT%d' % n, '2': 'GND'},
         'CH%d 12V' % n, FP_TERM,
         fields={'MPN': '2-pole 5.08 mm PCB screw terminal, MKDS 1,5/2-5,08 class (13.5 A); '
                        'pin 1 = + (OUTn), pin 2 = - (GND)',
                 'LCSC': 'C474952 (Cixi Kefa KF128-5.08-2P-AA, 24 A rated, 27.8k in stock 2026-12-09)',
                 'Assembly': 'THT'})

# Always-on cell
bx, by = 12.7, 81.28
efuse_cell(8, bx, by, EFUSE_A, (None, 'EN_AON'), 'AON12', '~{FLT_AON}', 'Always-on 12 V, 5 A shared')
S.box(bx + 96.52, by, bx + 96.52 + 92, by + 58, 'Always-on loads (1 Mimas, GS105, 4 fans)')
ax = bx + 96.52
FP_MF2 = 'Connector_Molex:Molex_Mini-Fit_Jr_5566-02A_2x01_P4.20mm_Vertical'
conn(2, 'J20', ax + 15.24, by + 15.24, {'1': 'AON12', '2': 'GND'}, 'MIMAS 12V', FP_MF2,
     fields={'MPN': 'Molex 39-28-1023 (5566-02A) Mini-Fit Jr 2-pin vertical, 9 A',
             'LCSC': 'C234186 (Molex 39281023, 17.5k in stock 2026-12-09)', 'Assembly': 'THT',
             'Note': 'to the shield power input -> Mimas header VIN (issue 0045)'})
S.place('Connector:Barrel_Jack_Switch', 'J22', 'GS105 12V', ax + 7.62, by + 35.56,
        {'1': 'AON12', '2': 'GND', '3': 'GND'},
        footprint='Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal',
        fields={'MPN': 'CUI PJ-102AH 2.1 mm, 5 A', 'Assembly': 'THT',
                'LCSC': 'C3096093 (129 in stock 2026-12-09; CUI PJ-102A C20518877, 1,465, same land pattern, 2.5 A)',
                'Note': 'fitted on both halves, one used: male-male 5.5/2.1 lead to the Netgear GS105'})
S.text('4 x 4-pin PWM fans: see the fan section below.', ax + 38.1, by + 22.86, 1.27)

# ---------------------------------------------------------------- fans (issue 0052), 4 per half
# Per header: BSP452 smart high-side switch from the always-on group; PWM through a
# 2N7002 inverter, so an unpowered / reset / watchdog-expired EMC2302 means full speed.
for k in range(4):
    bx, by = 12.7 + k * 96.52, 154.94
    base = 300 + 10 * k
    S.box(bx, by, bx + 92, by + 55.88, 'FAN%d: switch + PWM inverter + tach' % k)
    P(FAN_SW, 'U%d' % (30 + k), bx + 22.86, by + 17.78,
      {'Vbb': 'AON12', 'IN': 'FANIN%d' % k, 'GND': 'GND', 'OUT': 'FANPWR%d' % k})
    P(r('10k'), 'R%d' % (base + 0), bx + 7.62, by + 20.32, {'1': 'AON12', '2': 'FANIN%d' % k},
      fields={'Note': 'BSP452 IN tied on (input current <= 100 uA, IN may go to Vbb)'})
    P(FAN_HDR, 'J%d' % (30 + k), bx + 50.8, by + 17.78,
      {'1': 'GND', '2': 'FANPWR%d' % k, '3': 'FTACH%d' % k, '4': 'FPWM%d' % k}, value='FAN%d' % k,
      fields={'Note': '1 GND, 2 +12 V, 3 TACH, 4 PWM (Intel 4-wire); 3-pin fans run at full speed'})
    P(NFET, 'Q%d' % (30 + k), bx + 22.86, by + 43.18, {'G': 'PWMG%d' % k, 'S': 'GND', 'D': 'FPWM%d' % k},
      fields={'Note': 'PWM inverter: EMC2302 PWM polarity must be set to inverted (reg 2Ah)'})
    P(r('100k'), 'R%d' % (base + 1), bx + 7.62, by + 43.18, {'1': 'PWMG%d' % k, '2': 'GND'},
      fields={'Note': 'gate pull-down: FET off (fan full speed) unless the EMC2302 drives push-pull high'})
    P(r('4k7'), 'R%d' % (base + 2), bx + 38.1, by + 40.64, {'1': '+3V3', '2': 'FPWM%d' % k},
      fields={'Note': 'PWM pull-up for fans without an internal one'})
    P(r('10k'), 'R%d' % (base + 3), bx + 66.04, by + 40.64, {'1': '+3V3', '2': 'FTACH%d' % k},
      fields={'Note': 'tach pull-up (open-collector tach); to 3V3 so the EMC2302 never sees > 3.6 V'})
    P(r('1k'), 'R%d' % (base + 4), bx + 78.74, by + 40.64, {'1': 'FTACH%d' % k, '2': 'TACH%d' % k},
      fields={'Note': 'series protection on the long tach lead'})

# ---------------------------------------------------------------- local I2C devices
bx, by = 408.94, 15.24
S.box(bx, by, bx + 172.72, by + 196.6,
      'Local I2C (behind U18): TCA9548A 0x70+ID -> 2 x EMC2302-1 (0x2E), TMP75 0x48+ID')
mux = {'A0': 'ID0', 'A1': 'ID1', 'A2': 'GND', '~{RESET}': 'MUXRST', 'SDA': 'LSDA', 'SCL': 'LSCL',
       'VCC': '+3V3', 'GND': 'GND'}
for m in range(2):
    mux['SD%d' % m] = 'FSDA%d' % m
    mux['SC%d' % m] = 'FSCL%d' % m
S.place(I2C_MUX['lib'], 'U12', I2C_MUX['value'], bx + 30.48, by + 55.88, mux,
        footprint=I2C_MUX['fp'], nc=tuple('S%s%d' % (l, k) for k in range(2, 8) for l in 'DC'),
        fields=dict(I2C_MUX['fields'], Note='0x70 + ID; channel m (0-1) = fan controller U14+m'))
P(c('100n'), 'C400', bx + 12.7, by + 22.86, {'1': '+3V3', '2': 'GND'})
P(r('10k'), 'R400', bx + 12.7, by + 99.06, {'1': '+3V3', '2': 'MUXRST'})
for m in range(2):
    P(r('4k7'), 'R%d' % (401 + 2 * m), bx + 55.88 + 7.62 * m, by + 99.06, {'1': '+3V3', '2': 'FSDA%d' % m})
    P(r('4k7'), 'R%d' % (402 + 2 * m), bx + 55.88 + 7.62 * m, by + 114.3, {'1': '+3V3', '2': 'FSCL%d' % m})
for m in range(2):
    ex, ey = bx + 129.54, by + 27.94 + m * 43.18
    P(FAN_CTRL, 'U%d' % (14 + m), ex, ey,
      {'SMDATA': 'FSDA%d' % m, 'SMCLK': 'FSCL%d' % m, 'VDD': '+3V3', 'GND': 'GND',
       'PWM1': 'PWMG%d' % (2 * m), 'TACH1': 'TACH%d' % (2 * m),
       'PWM2': 'PWMG%d' % (2 * m + 1), 'TACH2': 'TACH%d' % (2 * m + 1),
       'CLK': 'FCLK%d' % m, '~{ALERT}': None},
      fields={'Note': 'behind mux channel %d; fans %d and %d' % (m, 2 * m, 2 * m + 1)})
    P(c('100n'), 'C%d' % (401 + m), ex + 22.86, ey + 7.62, {'1': '+3V3', '2': 'GND'})
    P(r('10k'), 'R%d' % (410 + m), ex - 22.86, ey + 7.62, {'1': 'FCLK%d' % m, '2': 'GND'},
      fields={'Note': 'CLK unused (internal clock); pulled down, not tied, as it can be set to an output'})
P(TSENS, 'U13', bx + 30.48, by + 132.08,
  {'SDA': 'LSDA', 'SCL': 'LSCL', 'O.S.': None, 'A0': 'ID0', 'A1': 'ID1', 'A2': 'GND',
   '+Vs': '+3V3', 'GND': 'GND'},
  fields={'Note': '0x48 + ID: on the input FET copper (hottest parts); O.S. not used (no /INT on the chain: the host polls)'})
P(c('100n'), 'C405', bx + 12.7, by + 119.38, {'1': '+3V3', '2': 'GND'})
S.text('Bring-up, per controller m = 0..1 (mux at 0x70 + ID):\n'
       '  write 0x70+ID <- (1 << m)         select mux channel m\n'
       '  0x2E reg 2Bh <- 03h               PWM1/2 push-pull\n'
       '  0x2E reg 2Ah <- 03h               PWM1/2 inverted (2N7002 inverts again)\n'
       '  0x2E reg 30h / 40h <- duty        fan 2m / 2m+1, 00h-FFh = 0-100 %\n'
       '  0x2E reg 20h <- 60h               keep the 4 s watchdog armed (WD_EN)\n'
       'Deselect the mux (write 00h) before addressing another half: all EMC2302 are 0x2E.\n'
       'See docs/hardware/power-board.md "Two half-boards".', bx + 76.2, by + 162.56, 1.27)

# ---------------------------------------------------------------- power entry, 3.3 V
bx, by = 205.74, 81.28
S.box(bx, by, bx + 92, by + 58, 'VBUS (from the input stage), 3.3 V, bulk')
S.pwr_flag('VBUS', bx + 22.86, by + 12.7)
S.pwr_flag('GND', bx + 22.86, by + 27.94)
for k in range(2):
    S.place('Device:C_Polarized', 'C%d' % (1 + k), '470u 25V', bx + 33.02 + k * 7.62, by + 20.32,
            {'1': 'VBUS', '2': 'GND'}, footprint='Capacitor_SMD:CP_Elec_10x10',
            fields={'Value2': '470uF 25V polymer', 'LCSC': 'C5246547',
                    'MPN': 'HV1E477M1010PZ 470 uF 25 V polymer, D10 x L10 mm SMD (16.7k in stock 2026-12-09); '
                           'aluminium alternative Lelon VZL471M1ETE-1010L C2902802'})
P(c('10u', '25V', FP_C1206), 'C3', bx + 48.26, by + 20.32, {'1': 'VBUS', '2': 'GND'})
P(LDO, 'U10', bx + 66.04, by + 17.78, {'IN': 'VBUS', 'OUT': '+3V3', 'GND': 'GND'})
P(c('1u', '50V'), 'C4', bx + 55.88, by + 27.94, {'1': 'VBUS', '2': 'GND'})
P(c('1u', '16V'), 'C5', bx + 78.74, by + 27.94, {'1': '+3V3', '2': 'GND'})
P(r('4k7'), 'R1', bx + 10.16, by + 43.18, {'1': 'VBUS', '2': 'LEDVB'})
P(LED_G, 'D1', bx + 17.78, by + 50.8, {'A': 'LEDVB', 'K': 'GND'}, rot=90)
P(r('56k'), 'R2', bx + 35.56, by + 43.18, {'1': 'VBUS', '2': 'OVLO'},
  fields={'Note': 'OVLO 14.8 V shared by the 7 VBUS eFuses (4 x 12 V, always-on, 2 x 5 V buck input U65/U66)'})
P(r('4k99'), 'R3', bx + 43.18, by + 43.18, {'1': 'OVLO', '2': 'GND'},
  fields={'Note': 'OVLO 1.2 V x 60.99/4.99 = 14.67 V (14.46-14.95 V); round 17f basic values (was 113k/10k = 14.76 V)'})
P(c('100n'), 'C6', bx + 50.8, by + 43.18, {'1': 'OVLO', '2': 'GND'})
S.text('VBUS 12 V of THIS half only (no link to the other half). Sum of limits\n'
       '4 x 5 A + 5 A + 2 x 5 A exceeds the PCIe/Molex inputs: see the per-half budget.', bx + 2.54, by + 53.34, 1.27)

# ---------------------------------------------------------------- MCP23017 + chain I2C + ID
bx, by = 302.26, 81.28
S.box(bx, by, bx + 104.14, by + 130.56,
      'MCP23017 U11 (0x20 + ID): switches all 6 outputs; 3.3 V I2C IN/OUT chain via TCA4307 U18; ID')
ex, ey = bx + 25.4, by + 40.64
nets = {'SDA': 'LSDA', 'SCK': 'LSCL', 'INTA': None, 'INTB': None, 'V_{DD}': '+3V3', 'V_{SS}': 'GND',
        'A0': 'ID0', 'A1': 'ID1', 'A2': 'GND', '~{RESET}': 'EXRST'}
for k in range(4):
    nets['GPA%d' % k] = 'CH%d_CTRL' % k           # outputs: 12 V channels on
    nets['GPB%d' % k] = '~{FLT%d}' % k            # inputs: 12 V channel faults
nets.update({'GPA4': '5VA_CTRL', 'GPA5': '5VB_CTRL',    # outputs: 5 V outlets on
             'GPA6': '~{VALID1}',                         # input: banana selected
             'GPA7': 'IDLED',                             # output only: locate LED
             'GPB4': '5VA_OK', 'GPB5': '5VB_OK',          # inputs: outlet live and not faulted
             'GPB6': '~{FLT_AON}'})                       # input
S.place(EXPANDER['lib'], 'U11', EXPANDER['value'], ex, ey, nets, footprint=EXPANDER['fp'],
        nc=('NC', 'GPB7'),
        fields=dict(EXPANDER['fields'],
                    Note='0x20 + ID (A2 low). GPA0-3 CH0-3 on, GPA4/5 5VA/5VB on, GPA7 locate LED (outputs); '
                         'GPA6 /VALID1; GPB0-3 /FLT0-3, GPB4/5 5VA/5VB OK, GPB6 /FLT_AON (inputs); GPB7 unused '
                         '(output-only pin: set as output, driven low)'))
P(c('100n'), 'C7', bx + 50.8, by + 10.16, {'1': '+3V3', '2': 'GND'})
P(r('10k'), 'R7', bx + 50.8, by + 25.4, {'1': '+3V3', '2': 'EXRST'},
  fields={'Note': '/RESET pull-up; with C11 a ~1 ms power-on reset (all pins inputs = every output off)'})
P(c('100n'), 'C11', bx + 58.42, by + 25.4, {'1': 'EXRST', '2': 'GND'})
P(r('1k'), 'R17', bx + 50.8, by + 50.8, {'1': 'IDLED', '2': 'IDLEDA'},
  fields={'Note': 'locate LED: the host sets GPA7 to find this half'})
P(LED_G, 'D15', bx + 50.8, by + 60.96, {'A': 'IDLEDA', 'K': 'GND'}, rot=90, value='blue',
  fields={'LCSC': 'C2986058', 'MPN': 'Everlight 19-217/BHC-ZL1M2RY/6T 0603 blue', 'Note': 'LOCATE (GPA7)'})
# ID straps: open = 0, shunt fitted = 1 (2-bit, up to 4 halves)
for b in range(2):
    P(r('10k'), 'R%d' % (13 + b), bx + 66.04 + b * 7.62, by + 25.4, {'1': 'ID%d' % b, '2': 'GND'},
      fields={'Note': 'ID%d = 0 without the shunt' % b})
    S.place('Connector_Generic:Conn_01x02', 'JP%d' % (3 + b), 'ID%d' % b, bx + 68.58 + b * 10.16, by + 10.16,
            {'1': 'ID%d' % b, '2': '+3V3'},
            footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
            fields={'MPN': '2.54 mm 1x2 pin header + shunt (jumper cap) for ID%d' % b,
                    'LCSC': 'C2902690 (1x2 2.54 mm header, 948 in stock 2026-12-09; any 1x2 works); shunt C100114, '
                            'fitted at box assembly',
                    'Note': 'shunt = ID%d is 1. Half 0: no shunts; half 1: JP3 only' % b})
# TCA4307: chain bus (IN) <-> local 3.3 V bus (OUT). Same voltage both sides: isolation, not translation.
P(TCA4307, 'U18', bx + 25.4, by + 86.36,
  {'VCC': '+3V3', 'EN': '+3V3', 'SDAIN': 'SDA', 'SCLIN': 'SCL', 'SDAOUT': 'LSDA', 'SCLOUT': 'LSCL', 'GND': 'GND'},
  nc=('READY',), fields={'Note': 'IN = chain, OUT = this half; high-Z below UVLO (TCA4307 7.3.5), so an unpowered '
                                 'half does not load the chain'})
P(c('100n'), 'C408', bx + 7.62, by + 81.28, {'1': '+3V3', '2': 'GND'})
P(r('4k7'), 'R15', bx + 45.72, by + 81.28, {'1': '+3V3', '2': 'LSDA'}, fields={'Note': 'local SDA pull-up'})
P(r('4k7'), 'R16', bx + 53.34, by + 81.28, {'1': '+3V3', '2': 'LSCL'}, fields={'Note': 'local SCL pull-up'})
P(BAT54WS, 'D14', bx + 66.04, by + 71.12, {'A': '+3V3', 'K': 'VPU'}, rot=180,
  fields={'Note': 'chain pull-up supply: a dead half\'s 3.3 V rail cannot sink the chain; bus high ~3.0-3.3 V'})
for k, net in enumerate(['SDA', 'SCL']):
    P(r('10k'), 'R%d' % (8 + k), bx + 66.04 + k * 7.62, by + 81.28, {'1': 'VPU', '2': net},
      fields={'Note': 'chain pull-up, fitted on every half so each half works alone (2 halves = 5 k, 4 = 2.5 k)'})
# 5V IN (round 17d): a 5 V Arduino joins the 3.3 V chain through U19 on whichever half it plugs into.
P(REPEATER, 'U19', bx + 76.2, by + 111.76,
  {'VCCA': 'A3V3', 'SCLA': 'SCL', 'SDAA': 'SDA', 'GND': 'GND', 'EN': 'ARD5V', 'SDAB': 'ASDA', 'SCLB': 'ASCL',
   'VCCB': 'ARD5V'},
  fields={'Note': 'A = shared 3.3 V chain (VCCA = A3V3 from U20, reference only), B = Arduino (VCCB = its 5 V, '
                  'powers the part); EN tied to VCCB. Works whether or not this half is powered; off and high-Z '
                  'without an Arduino'})
P(dict(lib='Regulator_Linear:XC6206PxxxMR', fp='Package_TO_SOT_SMD:SOT-23-3', value='XC6206P332MR-G',
       fields={'LCSC': 'C5446', 'MPN': 'Torex XC6206P332MR-G 3.3 V 200 mA LDO, 6 V in, JLC basic (742k in stock)'}),
  'U20', bx + 76.2, by + 137.16, {'VI': 'ARD5V', 'VO': 'A3V3', 'GND': 'GND'},
  fields={'Note': 'A3V3 for U19 VCCA (and the A-side pull-ups) from the Arduino 5 V: independent of this half'})
P(c('1u', '16V'), 'C412', bx + 63.5, by + 137.16, {'1': 'ARD5V', '2': 'GND'}, fields={'Note': 'XC6206 CIN 1 uF'})
P(c('1u', '16V'), 'C413', bx + 88.9, by + 137.16, {'1': 'A3V3', '2': 'GND'}, fields={'Note': 'XC6206 CL 1 uF'})
P(BAT54WS, 'D16', bx + 63.5, by + 147.32, {'A': 'A3V3', 'K': 'VPUA'}, rot=180,
  fields={'Note': 'A-side pull-up supply: an unused 5V IN (no Arduino) cannot load the chain'})
for k, net in enumerate(['SDA', 'SCL']):
    P(r('10k'), 'R%d' % (22 + k), bx + 76.2 + k * 7.62, by + 147.32, {'1': 'VPUA', '2': net},
      fields={'Note': 'chain pull-up from the Arduino side: the bus stays high even when no half is powered'})
P(c('100n'), 'C409', bx + 96.52, by + 106.68, {'1': 'ARD5V', '2': 'GND'})
P(c('100n'), 'C411', bx + 96.52, by + 116.84, {'1': '+3V3', '2': 'GND'})
for k, net in enumerate(['ASDA', 'ASCL']):
    P(r('10k'), 'R%d' % (20 + k), bx + 60.96 + k * 7.62, by + 121.92, {'1': 'ARD5V', '2': net},
      fields={'Note': '5 V side pull-up to the Arduino 5 V (Wire\'s internal pull-ups are only ~30-50 k)'})
S.place('Connector_Generic:Conn_01x04', 'J7', '5V IN', bx + 86.36, by + 127.0,
        {'1': 'GND', '2': 'ARD5V', '3': 'ASDA', '4': 'ASCL'},
        footprint='mega-kvm-power:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical_R26',
        fields={'MPN': 'JST B4B-PH-K-S 2.0 mm 4-pin vertical', 'LCSC': 'C131334',
                'Note': '5 V Arduino only: 1 GND, 2 +5V (from the Arduino: supplies U19 only), 3 SDA, 4 SCL. 4 pins so '
                        'it cannot be swapped with the 3-pin 3.3 V headers. One controller per chain'})
S.pwr_flag('ARD5V', bx + 96.52, by + 127.0)
I2C_PINS = {'1': 'GND', '2': 'SDA', '3': 'SCL'}
for ref, lab, x in (('J5', '3V3 IN', bx + 12.7), ('J6', '3V3 OUT', bx + 43.18)):
    S.place('Connector_Generic:Conn_01x03', ref, lab, x, by + 106.68, I2C_PINS,
            footprint='mega-kvm-power:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical_R26',
            fields={'MPN': 'JST B3B-PH-K-S 2.0 mm 3-pin vertical', 'LCSC': 'C131339',
                    'Note': '1 GND, 2 SDA, 3 SCL: plain 3.3 V I2C (3.3 V controller only). J5 and J6 are wired 1:1: '
                            'identical PH 3-pin cables chain the halves. PH is used for nothing else on the board'})

# mounting holes
for k in range(5):
    S.place(HOLE_M3['lib'], 'H%d' % (1 + k), 'M3', 213.36 + 7.62 + k * 12.7, 205.74, {}, footprint=HOLE_M3['fp'])

S.text('Notes (half-board, 0055 round 17)\n'
       '* Two identical halves per KVM; each has its own inputs and VBUS. No power link between halves.\n'
       '* Every output is switched by U11 over I2C; EN pull-downs keep them off at power-up / reset / U11 unpowered.\n'
       '* No output can change voltage: 12 V = screw terminals CH0-3, 5 V = JST VH 5VA/5VB only.\n'
       '* eFuse = TPS259470A (auto-retry): 7 on VBUS. 5 V outlets: TPS25970A after a TPS56837 buck.\n'
       '* I2C chain: J5 3V3 IN = J6 3V3 OUT (1:1): GND, SDA, SCL at 3.3 V; U18 TCA4307 isolates this half when off.\n'
       '* J7 5V IN (PH 4-pin): a 5 V Arduino joins the chain through U19 TCA9517A. One controller per chain.\n'
       '* Copper: 2 oz both layers. See docs/hardware/power-board.md "Two half-boards (round 17)".',
       213.36, 154.94, 1.5)

# ---------------------------------------------------------------- input stage (0047 round 12)
input_stage.build(S, P, 609.6, 15.24, r502='100R', half=True)

# ---------------------------------------------------------------- 5 V outlets (issue 0055 round 17)
five_volt.build_half(S, P, 12.7, 228.6)

if __name__ == '__main__':
    os.makedirs(OUTDIR, exist_ok=True)
    S.write(OUTDIR)
    # JLCPCB 2-layer, 2 oz outer (jlcpcb.com/capabilities/pcb-capabilities, 2026-12-09): track/space >= 0.16 mm,
    # PTH annular ring >= 0.254 mm, copper >= 0.2 mm from a routed edge, legend text >= 1.0 mm high / 0.15 mm
    # line. Our rules keep a margin: 0.2 mm track and space, 0.25 mm rings (vias are 0.26-0.275), 0.3 mm edge.
    # The annular-ring rules for vias and PTH pads are in mega-kvm-power-half.kicad_dru.
    write_project(OUTDIR, NAME, rules={
        'min_clearance': 0.2, 'min_track_width': 0.2, 'min_via_diameter': 0.8, 'min_via_annular_width': 0.25,
        'min_through_hole_diameter': 0.3, 'min_hole_clearance': 0.25, 'min_hole_to_hole': 0.25,
        'min_copper_edge_clearance': 0.3, 'min_silk_clearance': 0.0, 'min_text_height': 1.0,
        'min_text_thickness': 0.15},
        default_class={'clearance': 0.2, 'track_width': 0.25, 'via_diameter': 0.82, 'via_drill': 0.3})
    print('wrote', OUTDIR)
