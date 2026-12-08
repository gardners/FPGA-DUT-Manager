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
* I2C IN / I2C OUT (JST PH 4-pin: GND, VIO, SDA, SCL; wired 1:1) so identical
  boards daisy-chain with identical cables.  VIO is the controller's logic
  supply (reference only).  A TCA9517A repeater per half translates between
  the VIO bus and the local 3.3 V bus and is high impedance when this half is
  unpowered; a 2-bit ID (JP3/JP4) sets the addresses: MCP23017 0x20 + ID,
  TCA9548A 0x70 + ID, TMP75 0x48 + ID (the chain is its own bus).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kigen import Schematic, write_project  # noqa: E402
import input_stage  # noqa: E402
import five_volt  # noqa: E402
from parts import (EFUSE_A, FAN_CTRL, FAN_HDR, FAN_SW, FP_C1206,  # noqa: E402,F401
                   HOLE_M3, I2C_MUX, LDO, LED_G, NFET, SS34, TSENS, c, r)

NAME = 'mega-kvm-power-half'
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', NAME)

S = Schematic(NAME, 'MEGA-KVM power half-board (2 per KVM): 4 x 12 V, 2 x 5 V, always-on, fans, I2C',
              paper='A1', rev='0.5')

# Round 17b (owner, 2026-12-09): THT where possible -> MCP23017-E/SP (SPDIP-28) in a socket.
EXPANDER = dict(lib='Interface_Expansion:MCP23017x-x-SP', fp='Package_DIP:DIP-28_W7.62mm_Socket',
                value='MCP23017-E/SP',
                fields={'LCSC': 'C647352 (only 97 in stock on 2026-12-09; same chip in SOIC-28: MCP23017-E/SO C47023, '
                                '2,836, needs the SOIC-28W footprint)',
                        'MPN': 'Microchip MCP23017-E/SP 16-bit I2C I/O expander, SPDIP-28, in a 28-pin 0.3 in '
                               'DIP socket; GPA7/GPB7 output-only on current silicon',
                        'Assembly': 'THT (socket); the IC is plugged in at assembly'})
# Round 17b: VIO-referenced chain bus <-> local 3.3 V bus.  TCA9517A rather than the PCA9306 the lead named:
# the PCA9306 needs VREF1 <= VREF2 - 0.6 V (VREF1 <= 3.3 V), so with the local 3.3 V on VREF2/EN it cannot take a
# 5 V controller, and with VIO on VREF2/EN an unpowered half would not be isolated.  The TCA9517A has an A side
# of 0.9-5.5 V and a B side of 2.7-5.5 V in either order, and high-impedance I2C pins when either side is off.
REPEATER = dict(lib='Logic_LevelTranslator:TCA9517ADGK', fp='Package_SO:MSOP-8_3x3mm_P0.65mm', value='TCA9517ADGKR',
                fields={'LCSC': 'C201698', 'MPN': 'TI TCA9517ADGKR level-shifting I2C repeater, A 0.9-5.5 V, '
                                                  'B 2.7-5.5 V, high-Z when unpowered, 5.5 V tolerant'})

def P(part, ref, x, y, nets, value=None, dnp=False, nc=(), fp=None, fields=None, rot=0):
    f = dict(part.get('fields', {}))
    f.update(fields or {})
    return S.place(part['lib'], ref, value or part['value'], x, y, nets,
                   footprint=fp or part.get('fp', ''), dnp=dnp, nc=nc, fields=f, rot=rot)


def conn(n, ref, x, y, nets, value, fp, fields=None):
    lib = 'Connector_Generic:Conn_01x%02d' % n
    return S.place(lib, ref, value, x, y, nets, footprint=fp, fields=fields or {})


# ---------------------------------------------------------------- eFuse cells (as round 16)
RILM = '665'     # ILIM = 3334 / RILM = 5.0 A   (TPS25947 eq. 5)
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
        P(r('14k7'), 'R%d' % (base + 1), x + step, y, {'1': en[1], '2': 'GND'})
    P(r(RILM), 'R%d' % (base + 2), x + 2 * step, y, {'1': 'ILM%d' % i, '2': 'GND'},
      fields={'Note': 'ILIM 5.0 A (3334/R); 750R = 4.45 A for UL 2367'})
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
                 'LCSC': 'TBD: JLC-stocked KF128/DG128-5.08-2P clone (THT, machine/wave assembled)'})

# Always-on cell
bx, by = 12.7, 81.28
efuse_cell(8, bx, by, EFUSE_A, (None, 'EN_AON'), 'AON12', '~{FLT_AON}', 'Always-on 12 V, 5 A shared')
S.box(bx + 96.52, by, bx + 96.52 + 92, by + 58, 'Always-on loads (1 Mimas, GS105, 4 fans)')
ax = bx + 96.52
FP_MF2 = 'Connector_Molex:Molex_Mini-Fit_Jr_5566-02A_2x01_P4.20mm_Vertical'
conn(2, 'J20', ax + 15.24, by + 15.24, {'1': 'AON12', '2': 'GND'}, 'MIMAS 12V', FP_MF2,
     fields={'MPN': 'Molex 39-28-1023 (5566-02A) Mini-Fit Jr 2-pin vertical, 9 A',
             'LCSC': 'TBD', 'Note': 'to the shield power input -> Mimas header VIN (issue 0045)'})
S.place('Connector:Barrel_Jack_Switch', 'J22', 'GS105 12V', ax + 7.62, by + 35.56,
        {'1': 'AON12', '2': 'GND', '3': 'GND'},
        footprint='Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal',
        fields={'MPN': 'CUI PJ-102AH 2.1 mm, 2.5 A', 'LCSC': 'TBD',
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
            fields={'Value2': '470uF 25V low-ESR', 'LCSC': 'TBD (470uF 25V 10x10 SMD)'})
P(c('10u', '25V', FP_C1206), 'C3', bx + 48.26, by + 20.32, {'1': 'VBUS', '2': 'GND'})
P(LDO, 'U10', bx + 66.04, by + 17.78, {'IN': 'VBUS', 'OUT': '+3V3', 'GND': 'GND'})
P(c('1u', '50V'), 'C4', bx + 55.88, by + 27.94, {'1': 'VBUS', '2': 'GND'})
P(c('1u', '16V'), 'C5', bx + 78.74, by + 27.94, {'1': '+3V3', '2': 'GND'})
P(r('4k7'), 'R1', bx + 10.16, by + 43.18, {'1': 'VBUS', '2': 'LEDVB'})
P(LED_G, 'D1', bx + 17.78, by + 50.8, {'A': 'LEDVB', 'K': 'GND'}, rot=90)
P(r('113k'), 'R2', bx + 35.56, by + 43.18, {'1': 'VBUS', '2': 'OVLO'},
  fields={'Note': 'OVLO 14.8 V shared by the 7 VBUS eFuses (4 x 12 V, always-on, 2 x 5 V buck input U65/U66)'})
P(r('10k'), 'R3', bx + 43.18, by + 43.18, {'1': 'OVLO', '2': 'GND'})
P(c('100n'), 'C6', bx + 50.8, by + 43.18, {'1': 'OVLO', '2': 'GND'})
S.text('VBUS 12 V of THIS half only (no link to the other half). Sum of limits\n'
       '4 x 5 A + 5 A + 2 x 5 A exceeds the PCIe/Molex inputs: see the per-half budget.', bx + 2.54, by + 53.34, 1.27)

# ---------------------------------------------------------------- MCP23017 + chain I2C + ID
bx, by = 302.26, 81.28
S.box(bx, by, bx + 104.14, by + 130.56,
      'MCP23017 U11 (0x20 + ID): switches all 6 outputs; I2C IN/OUT chain via TCA9517A U18; ID')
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
  fields={'LCSC': 'TBD (0603 blue, JLC basic)', 'Note': 'LOCATE (GPA7)'})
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
# TCA9517A: A side = chain bus at VIO (controller logic level), B side = local 3.3 V bus.
P(REPEATER, 'U18', bx + 25.4, by + 86.36,
  {'VCCA': 'VIO', 'SCLA': 'SCL', 'SDAA': 'SDA', 'GND': 'GND', 'EN': '+3V3', 'SDAB': 'LSDA', 'SCLB': 'LSCL',
   'VCCB': '+3V3'},
  fields={'Note': 'A = chain (VIO 0.9-5.5 V), B = local 3.3 V; EN from the local 3.3 V: an unpowered half is '
                  'high impedance on both sides'})
P(c('100n'), 'C408', bx + 7.62, by + 81.28, {'1': '+3V3', '2': 'GND'})
P(c('100n'), 'C410', bx + 7.62, by + 91.44, {'1': 'VIO', '2': 'GND'})
P(r('4k7'), 'R15', bx + 45.72, by + 81.28, {'1': '+3V3', '2': 'LSDA'}, fields={'Note': 'local SDA pull-up'})
P(r('4k7'), 'R16', bx + 53.34, by + 81.28, {'1': '+3V3', '2': 'LSCL'}, fields={'Note': 'local SCL pull-up'})
for k, net in enumerate(['SDA', 'SCL']):
    P(r('10k'), 'R%d' % (8 + k), bx + 66.04 + k * 7.62, by + 81.28, {'1': 'VIO', '2': net},
      fields={'Note': 'chain pull-up to VIO (each half 10 k; 4 halves = 2.5 k = 2 mA at 5 V, inside the 3 mA I2C '
                      'sink spec; DNP on some halves if the controller adds its own)'})
I2C_PINS = {'1': 'GND', '2': 'VIO', '3': 'SDA', '4': 'SCL'}
for ref, lab, x in (('J5', 'I2C IN', bx + 12.7), ('J6', 'I2C OUT', bx + 43.18)):
    S.place('Connector_Generic:Conn_01x04', ref, lab, x, by + 106.68, I2C_PINS,
            footprint='Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical',
            fields={'MPN': 'JST B4B-PH-K-S 2.0 mm 4-pin vertical', 'LCSC': 'C131334',
                    'Note': '1 GND, 2 VIO (controller logic supply 1.8-5.5 V, reference only, in), 3 SDA, 4 SCL. '
                            'J5 and J6 are wired 1:1: identical PH 4-pin cables chain the halves. '
                            'PH is used for nothing else on the board'})
S.pwr_flag('VIO', bx + 22.86, by + 121.92)

# mounting holes
for k in range(5):
    S.place(HOLE_M3['lib'], 'H%d' % (1 + k), 'M3', 213.36 + 7.62 + k * 12.7, 205.74, {}, footprint=HOLE_M3['fp'])

S.text('Notes (half-board, 0055 round 17)\n'
       '* Two identical halves per KVM; each has its own inputs and VBUS. No power link between halves.\n'
       '* Every output is switched by U11 over I2C; EN pull-downs keep them off at power-up / reset / U11 unpowered.\n'
       '* No output can change voltage: 12 V = screw terminals CH0-3, 5 V = JST VH 5VA/5VB only.\n'
       '* eFuse = TPS259470A (auto-retry): 7 on VBUS. 5 V outlets: TPS25970A after a TPS56837 buck.\n'
       '* I2C chain: J5 IN = J6 OUT (1:1): GND, VIO, SDA, SCL; VIO = controller logic level (1.8-5.5 V), U18 translates.\n'
       '* Copper: 2 oz both layers. See docs/hardware/power-board.md "Two half-boards (round 17)".',
       213.36, 154.94, 1.5)

# ---------------------------------------------------------------- input stage (0047 round 12)
input_stage.build(S, P, 609.6, 15.24)

# ---------------------------------------------------------------- 5 V outlets (issue 0055 round 17)
five_volt.build_half(S, P, 12.7, 228.6)

if __name__ == '__main__':
    os.makedirs(OUTDIR, exist_ok=True)
    S.write(OUTDIR)
    write_project(OUTDIR, NAME)
    print('wrote', OUTDIR)
