# MEGA-KVM power board (issue 0047)

Status: draft **v0.5 (2026-12-09, owner round 17): two identical
half-boards**, each 115 x 138.5 mm with its own inputs, 4 fixed 12 V
channels, 2 fixed 5 V outlets, the always-on group and 4 fans, every output
switched over I2C by an MCP23017 on its own 3.3 V I2C chain (rounds 17b/17c): see
**"Two half-boards (round 17)"**, which supersedes
the one-board text below where they differ. Earlier: v0.4 (2026-11-27: **one board**, owner round 12; earlier:
round 5, round 9 and the fan control of issue 0052; issue 0055: 5 V DUT
outputs. **2026-12-08, owner round 16: four 5 V outputs (DUT5-7 and the
K325T outlet), each with its own 12 V -> 5 V, 5 A buck**; the Molex 5 V
passthrough and the 6 V outlet are gone). The schematic passes
ERC and the placed board passes DRC with schematic parity. Polygons are
sketched; the board is **not routed**.

KiCad 10 projects: `hardware/mega-kvm-power/`

| Path | What |
|---|---|
| `mega-kvm-power-half/` | **the power half-board** (round 17, 115 x 138.5 mm, two identical per KVM): see "Two half-boards (round 17)" |
| `attic/mega-kvm-power-main/` | **legacy, in the attic (0075, do not order) (round 16)**, the one board (rebuilt with `LEGACY=1`; the case still reads it until it follows round 17): 3 inputs with LTC4417CGN priority selection, master-switch connector, 8 switched DUT outputs (channels 5-7 switchable to 5 V, issue 0055), a K325T 5 V outlet, four 12 V -> 5 V 5 A bucks (0055 round 16), the always-on group, 8 PWM fan headers with I2C fan control, temperature (horizontal, 230 x 138.5 mm, at the front of the KVM deck) |
| `attic/mega-kvm-power-inputs/` | **legacy, in the attic (0075, do not order)** (round 12): the separate input board (v0.3, 126 x 64 mm). Kept in the tree, not built or developed |
| `attic/mega-kvm-power-inputs-lm74700/` | **legacy, in the attic (0075, do not order)**: JLC-stocked fallback input board (schematic only): 3 x LM74700-Q1 ideal diodes + P-FET switches + LM339 priority logic. Its circuit still applies if the LTC4417 cannot be sourced, but it would have to be ported into the one board |
| `lib/` | project symbols (TPS259470, TPS25970, TPS56837, PMOS_TDSON8, NMOS_TDSON8, TVS_Uni, LTC4417 copy, BSP452) and footprints (TI RPW0010A and RPA0010A, Molex 8981, MSOP-10 with 0.28 mm pads) |
| `tools/` | generators: **`gen_half.py` + `placement_half.py`** (the half-board, round 17), `gen_main.py` + `input_stage.py` (the schematic), `five_volt.py` (the four 5 V buck outputs, 0055 round 16; `six_volt.py` is gone), `placement.py` + `pcb_build.py` (board), `build_all.sh` (one board; `LEGACY=1` also rebuilds `gen_inputs.py` / `gen_inputs_lm74700.py`); helpers `check_board.sh main\|inputs` (one board + ERC/DRC), `fpdump.py` (placed courtyards/pads), `fpbbox.py` (library footprint extents) |
| `out/` | schematic PDFs, ERC/DRC reports, BOM and CPL CSVs, 3D renders (top/bottom PNG) |

The schematics and boards are **generated**. Edit the Python and run
`hardware/mega-kvm-power/tools/build_all.sh`; do not edit the
`.kicad_sch`/`.kicad_pcb` by hand until we switch to manual routing. At
that point the generator stops being the source, and this note will say so.
The labels sit on the pin ends, without wires. That is
ugly but exact; KiCad's netlist and the PCB parity check agree.

## Two half-boards (round 17)

Owner round 17 (2026-12-09, issue 0055), with the owner's refinements and
answers of the same day (rounds 17b and 17c). **This section is the current
design.** Where the round-16 sections below disagree with it (8 DUT outputs
on one board, JP5-JP7 12/5 V selectors, CSEL, the control header J3 and its
CTRL lines, PRESENT, the STATUS header, the K325T outlet J64, TCA9535 at
0x24, J5 I2C 1x5 with /INT and 3V3), they describe the superseded one
board and are kept for history.

KiCad project `hardware/mega-kvm-power/mega-kvm-power-half/` (generator
`tools/gen_half.py`, placement `tools/placement_half.py`, the 5 V chains
from `tools/five_volt.py` with `half=True`, the input stage from
`tools/input_stage.py`). `tools/build_all.sh` builds it; `LEGACY=1` also
rebuilds the round-16 one board (`gen_main.py`, `attic/mega-kvm-power-main/`),
which the case generator still reads until the case follows round 17.
Results (2026-12-09, round 17h): **ERC 0, DRC 0** with schematic parity
(unrouted: 499 unconnected pads, as in round 16), 309 footprints: 277 SMD parts on the JLC BOM/CPL (54 lines), 24 hand-fitted THT parts (`out/`).

### What changed and why

* **Two identical halves**, each **115 x 138.5 mm**; side by side they take
  today's 230 x 138.5 mm footprint at the front of the KVM deck. Owner's
  reasons: redundancy against failure, and cheaper assembly of several
  identical boards. One design, ordered twice (no panel).
* **Each half is a complete supply**: its own banana pair, PCIe 8-pin and
  Molex 8981 inputs with fuses, TVS and LTC4417 priority selection
  (unchanged circuit), its own VBUS, 3.3 V LDO and **its own master rocker**
  (J54, JST XH 3-pin; owner: "rocker on each half"). **No power link and no
  master link between halves**, so the halves run from separate sources
  (owner: "that's the whole point of this").
* **Per half: 4 fixed 12 V channels CH0-CH3** (TPS259470A, 5 A, screw
  terminals J10-J13) and **2 fixed 5 V outlets 5VA/5VB** (J61/J62, JST VH
  "5V ONLY"; each its own TPS259470A input eFuse, TPS56837 buck and
  TPS25970A output eFuse, 5 A continuous, as round 16).
  **No channel can switch voltage**: JP5-JP7, the CSEL nets and the 12/5 V
  choice are gone; a connector's voltage is fixed by the copper (screw
  terminal = 12 V, VH = 5 V). The K325T uses one of the four 5 V outlets.
* **Every output is switched over I2C** by the half's MCP23017 (owner: it
  "simplifies the wiring loom from Arduino (or FPGA board) to the chain of
  power boards"). The CTRL lines, the 11-pin control header J3, PRESENT and
  the STATUS header are gone: **faults are read over I2C only**. The power
  chain is **its own I2C bus**, driven by the controller (an Arduino or an
  FPGA board); **the shield has no connection to the power board any more**.
* **Always-on group per half**: its own eFuse U9 (5 A, auto-retry, UVLO
  ~9.4 V), **one** Mimas outlet J20 (Mini-Fit Jr 2-pin), the GS105 barrel
  jack J22 (fitted on both halves, one used), **4 fan headers** J30-J33
  (BSP452 each) with 2 x EMC2302 behind the half's TCA9548A, a TMP75 on the
  input-FET copper.
* **Output-live LEDs**: every output has a green LED next to its connector,
  fed from the output itself, so it lights only when the output is live and
  also bleeds an unloaded output: CH0-3 D101/D111/D121/D131 (4.7 k, ~2 mA,
  at the terminal), 5VA/5VB D602/D642 (1 k, ~3 mA, beside the VH), always-on
  D181 (4.7 k, between the Mimas and GS105 connectors). A blue **LOCATE**
  LED D15 on MCP23017 GPA7 lets the host identify a half.
* **Round 17c**: the chain is a plain 3.3 V bus (no translator, 3.3 V
  controller only); a TCA4307 isolates each half's local devices.

### I2C chain: a plain 3.3 V bus (round 17c)

| Ref | Connector | Pins |
|---|---|---|
| J5 "3V3 IN" (right edge since round 17h) | JST PH 3-pin vertical, B3B-PH-K-S (C131339, 63.9k in stock, $0.05) | 1 GND, 2 SDA, 3 SCL |
| J6 "3V3 OUT" (left edge since round 17h) | same part | same pins, wired 1:1 to J5 (pass-through) |
| J7 "5V IN" (right edge, next to J5; round 17d) | JST PH 4-pin vertical, B4B-PH-K-S (C131334, 132k, $0.05) | 1 GND, 2 +5V (from the Arduino), 3 SDA, 4 SCL: for a 5 V Arduino, see "5V IN" below |

* **Owner (round 17c): no level translator on the bus.** The chain is a
  plain **3.3 V** I2C bus and the controller must be a 3.3 V device (a
  3.3 V Arduino-class board or an FPGA board). No supply, no /INT, no
  PRESENT on the chain; the host polls.
* **One connector type, identical cables**: a PH 3-pin to PH 3-pin cable
  (pin 1 to 1) goes from the controller to the first half's IN and from each
  OUT to the next IN. IN is on the right edge and OUT on the left edge (round 17h), so
  the right half's OUT is next to the left half's IN. PH 2.0 mm is used for
  nothing else on the board (rocker XH, fans KK-style), so a chain cable
  cannot land on 12 V.

#### Unpowered half: datasheet check of the bus-facing chips

Each half must work alone, and the halves may run from separate sources, so
a half whose 3.3 V is off must neither clamp the bus low nor be powered
from it.

| Chip | Datasheet evidence | Unpowered behaviour on SDA/SCL |
|---|---|---|
| **MCP23017** (U11) | DS20001952D, "Absolute Maximum Ratings": "Voltage on all other pins with respect to VSS (except VDD) ... -0.6V to (VDD + 0.6V)"; "Input clamp current, IIK (VI < 0 or VI > VDD) ... +-20 mA" | **Clamps to VDD.** With its VDD at 0 V a high bus forward-biases the clamp into the dead 3.3 V rail (LDO output, pull-ups, every 3.3 V load): the bus is held near one diode drop and the rail is back-powered. **Must be isolated.** |
| TCA9548A (U12) | SCPS207H, 5.1 Absolute Maximum Ratings: "VI Input voltage -0.5 7 V" (not tied to VCC); Features: "5-V Tolerant inputs", "Supports hot insertion"; "All I/O pins are 5V tolerant" | No clamp to VCC; hot-insertion rated. |
| TMP75 (U13) | SBOS288M, 6.1 Absolute Maximum Ratings: "Input voltage TMP75 SCL, SDA, A1, A0 -0.3 6.5 V" (the A2 pin, by contrast, is "(V+)+0.3") | No clamp to V+ on SDA/SCL. (No explicit powered-off leakage figure.) |
| EMC2302 (U14/U15) | behind the TCA9548A | not on the chain |

So one chip (the MCP23017) clamps, and **a same-voltage isolation buffer
is needed**. It is isolation, not level translation: 3.3 V on both sides.

#### The buffer: TCA4307 (U18), 3.3 V both sides

TCA4307DGKR (C880333, 9,513 in stock, $2.69), datasheet SCPS270B:

* **Powered off**: 7.3.5 "When the supply voltage is below the UVLO
  threshold, the I2C and digital I/O pins are a high impedance state to
  prevent leakage currents from flowing through the device." VCC and EN come
  from the half's 3.3 V, so a dead half's U18 is high impedance on the chain
  side and its local devices (MCP23017, TCA9548A, TMP75) are cut off.
* **Hot insertion / power-up**: 7.3.1/7.4.2: "Once the buses are idle or a
  stop bit on the IN side is detected, the TCA4307 connects the buses";
  7.3.2: 1 V pre-charge through 100 k. So a half that powers up while the
  controller is talking to the other half joins cleanly.
* **Static offset**: 7.4.3: "the driven-low side of the device is reflected
  on the opposite side, but with a small offset voltage ... pulled low to
  100 mV, the output side will be pulled to roughly 160 mV" (~60 mV per
  buffer). Every path controller -> target crosses exactly **one** buffer,
  so a target's low reaches the controller at VOL + ~60 mV (< 0.5 V; 3.3 V
  VIL 0.3 x VDD = 1.0 V).
* **Several buffers on one bus**: 8.2.1.1 recommends at most two in series
  ("It is recommended to limit the number of buffers in series to two"):
  we have one. 8.2.1.2 warns about a **common node** shared by several
  buffers when the *controller is also behind a buffer* (Figure 8-3: a
  controller's low plus one offset plus another can bounce the node over
  the ~0.6 V rise-time-accelerator threshold and make the other buffers'
  accelerators fire). Our chain is the backplane/card topology the part is
  made for: the **controller sits directly on the shared node (the IN
  sides)** and drives it to its own VOL with no offset; a target's low
  reaches the node through one buffer (VOL + 60 mV). The other halves'
  buffers only see that low and repeat it into their own, idle, local
  buses. The Figure 8-3 bounce needs a second offset stage on the
  controller side, which we do not have. Keep the bus at 100 kHz (the
  datasheet also notes possible fast-mode limits with stacked buffers).
* **Rise-time accelerators**: 7.3.3 / 8.2.2: the RTA needs a 1.25 V/us
  slew from the pull-ups, R <= 800e3 x (VCC(min) - 0.6) / C(pF), and
  "RPU <= 45 kOhm for VCC = 3.3 V". With 10 k per half (5 k for two
  halves) and well under 100 pF of chain capacitance this holds (one 10 k
  alone allows up to ~190 pF). Each powered half's RTAs help the edge;
  an unpowered half's buffer is inert.

#### Pull-ups

* **Chain (IN side)**: 10 k on SDA and SCL on **every half** (owner Q4:
  each half must work alone), fed from the half's 3.3 V **through a
  BAT54WS (D14)**, so a dead half's rail cannot sink the bus through its own
  pull-ups. Bus high level ~3.0 V (one Schottky drop; the TCA4307 RTA then
  lifts it towards 3.3 V on each edge); 3.3 V CMOS VIH = 0.7 x 3.3 = 2.3 V.
  Two halves = 5 k (0.66 mA), four = 2.5 k (1.3 mA): well inside 3 mA.
  The controller may add its own 3.3 V pull-ups (4.7-10 k) or none.
* **Local (OUT side)**: 4.7 k to the local 3.3 V (R15/R16). The fan
  controllers behind the TCA9548A keep their own 4.7 k per channel.

#### 5V IN: a 5 V Arduino on the 3.3 V chain (round 17d)

Owner: "dual I2C headers, one for 5V arduino and one for 3.3V. For arduino
it would go in to that one on the first board, then chain via 3.3V out to
3.3V in I2C on the 2nd board." Each half has J7 "5V IN" (PH **4-pin**, so a
3-pin 3.3 V cable cannot go in) and behind it a **TCA9517ADGKR** (U19,
C201698, 15,156 in stock, $0.49), datasheet SCPS245E:

* **Wiring**: B side (SDAB/SCLB, VCCB = the Arduino's +5V on J7 pin 2) to
  the Arduino; A side (SDAA/SCLA, VCCA = the half's 3.3 V) on the **shared
  3.3 V chain** (the J5/J6 side of the TCA4307, where a 3.3 V controller
  would sit), so the Arduino is just another controller on the chain. EN
  tied to VCCB (7.3.2: "an active-high enable (EN) input with an internal
  pull-up to VCCB"). 10 k pull-ups to the Arduino's 5 V on SDAB/SCLB (R20/R21;
  Wire's internal pull-ups are ~30-50 k).
* **Who powers it**: 7.1 "VCCA is only used to provide the 0.3 x VCCA
  reference to the A-side input comparators and for the power-good-detect
  circuit. The TCA9517A logic and all I/Os are powered by the VCCB pin."
  So the Arduino's 5 V supplies U19 (a few mA); the half's 3.3 V is only a
  reference.
* **Supply order and unpowered states**: 9 "VCCB and VCCA can be applied in
  any sequence at power up ... keeps the output drivers turned off until
  VCCB is above 2.5V and the VCCA is above 0.8V"; 7.1 "All inputs and I/Os
  are over-voltage tolerant to 5.5V, even when the device is unpowered
  (VCCB and/or VCCA = 0V)"; the revision history notes "Deleted VCCA < VCCB
  from the Design Requirements list". So an unused 5V IN (no Arduino, VCCB
  = 0) and a half whose 3.3 V is off (VCCA = 0) both leave the chain alone.
* **Offsets and accelerators**: the B side has the ~0.5 V buffered low
  (7.3.3); it faces the Arduino only (ATmega328P TWI VIL 0.3 x 5 V = 1.5 V,
  so 0.5 V reads low). The A side "drives a hard low" with an input
  threshold of 0.3 x VCCA = 1.0 V, and "the A-side can be connected directly
  to any other buffer with static- or dynamic-offset voltage" (7.1); only
  "the B-side cannot be connected to a device with rise time accelerators".
  So the A side may share the chain with the TCA4307s' IN sides and their
  accelerators. A target's low reaches the chain at its VOL + ~60 mV
  (TCA4307), well under the A side's 1.0 V threshold.
* **One controller per chain**: use either one 5V IN (on any half) or one
  3.3 V controller on a 3V3 IN, never both, and never two 5V INs.
* **Round 17e: the Arduino side supplies U19 completely**, so the Arduino
  can plug into **any** half, powered or not. U20 (Torex XC6206P332MR-G,
  C5446, JLC basic, 6 V max input, 1 uF in/out per its datasheet) makes
  **A3V3** from J7's +5V and feeds U19's VCCA (reference only, microamps)
  in place of the half's own 3.3 V. With VCCB and VCCA both from the
  Arduino, U19 works even when its half is dead; that half's TCA4307 is
  high-Z below UVLO (TCA4307 7.3.5), so nothing on the dead half is
  back-fed through the chain.
* **A-side pull-ups from the Arduino side**: 10 k (R22/R23) from A3V3
  through a BAT54WS (D16), so the chain idles high even when no half is
  powered (TI: "each side of the repeater must have a pullup resistor"; a
  floating A side could read low and hold the Arduino's bus low). The diode
  keeps an unused 5V IN (no Arduino) from loading the chain. The chain high
  level is ~3.0 V (D14/D16 drops); the A-side threshold is 0.3 x VCCA =
  1.0 V, met for any chain level from 0 to 3.3 V, whether the chain is
  pulled up by U19's own resistors only or also by the live halves.

#### MCP23017 outputs drive the enables directly (no output buffer)

Each enable is MCP23017 GPIO -> 1 k -> EN node -> 20 k to GND:

* High: MCP23017 1.1 DC Characteristics D090, "VOH VDD - 0.7 V at IOH =
  -3.0 mA" (the load here is ~0.16 mA). With VDD = 3.17 V (L78L33 low
  limit): EN >= (3.17 - 0.7) x 20/21 = **2.35 V** worst case (~3.0 V
  typical).
* Thresholds: TPS25947 (TPS259470A, SLVSFC9C) 6.5 "VUVLO(R) UVLO Rising threshold
  1.183 / 1.20 / 1.223 V", "VUVLO(F) 1.076 / 1.09 / 1.116 V"; TPS2597
  (TPS25970A, SLVSGG5D; driven by the buck's PG, not the expander) 1.183-1.228 V;
  TPS56837 (SLVSGM3B) "VEN_ON EN rising 1.18 / 1.26 V", "VEN_OFF EN falling 1 / 1.07 V"
  (its 1 uA EN pull-up + 3 uA hysteresis current adds < 0.1 V across the
  20 k). EN abs max: 6.5 V (TPS25947/TPS2597), 6 V (TPS56837); EN <= 3.3 V here.
* Low: D080 "VOL 0.6 V at IOL = 8.0 mA" -> EN <= 0.57 V, below every
  falling threshold (>= 1.0 V). Unpowered or in reset: pins are inputs
  (high impedance), the 20 k holds EN at 0 V.
* So **no level-shifting buffer is needed** on the expander outputs.

### Address map (2-bit ID; the chain is its own bus)

ID jumpers: **JP3 = ID bit 0, JP4 = ID bit 1** (right of the MCP23017, JP3 above JP4; silk "ID0 ID1"; 1x2 2.54 mm headers +
shunts, fitted at box assembly; open = 0, shunt = 1; 10 k pull-downs
R13/R14). Half 0 (left): no shunts. Half 1 (right): JP3 only. IDs 2-3 are
free for more halves at no extra cost.

| Device | ID 0 | ID 1 | ID 2 | ID 3 | Notes |
|---|---|---|---|---|---|
| U11 **MCP23017** expander (outputs, faults, OK) | **0x20** | **0x21** | 0x22 | 0x23 | A2 = 0, A1A0 = ID |
| U12 TCA9548A I2C switch | **0x70** | **0x71** | 0x72 | 0x73 | A2 = 0, A1A0 = ID |
| U13 TMP75 (input FETs) | **0x48** | **0x49** | 0x4A | 0x4B | A2 = 0, A1A0 = ID |
| U14/U15 EMC2302-1 | 0x2E behind U12 ch. 0/1 | same | same | same | every half's fan controllers are 0x2E: **write 00h to one half's switch before selecting another half's** |

All addresses are distinct across the four IDs. The chain does not share
the shield's or the front panel's bus, so their 0x20/0x22/0x25-0x27 do not
matter (if a controller ever puts both on one bus, the MCP23017 range
collides with them).

### U11 MCP23017 (0x20 + ID): pins and use

**MCP23017-E/SO, SOIC-28W** (C47023, 2,836 in stock, $1.76; round 17e:
the owner wants the board SMD and JLC-assembled, so the 17b DIP socket is
gone; MCP23017T-E/SO C629440 is the same part on tape), powered from the
local 3.3 V.
Current Microchip silicon makes **GPA7 and GPB7 output-only**: GPA7 drives
the LOCATE LED, GPB7 is unused (set it as an output, low).

| Pin | Dir | Net | Meaning |
|---|---|---|---|
| GPA0-3 | out | CH0-3_CTRL | 12 V channel CH0-3 on (1 k series, 20 k pull-down at each eFuse EN) |
| GPA4 / GPA5 | out | 5VA_CTRL / 5VB_CTRL | 5 V outlet on (1 k series, 20 k pull-down on EN5VA/B: input eFuse EN + buck EN) |
| GPA6 | in | /VALID1 | low = banana input valid (= selected, top priority): full 12 V budget |
| GPA7 | out | IDLED | LOCATE LED D15 (blue, 1 k) |
| GPB0-3 | in | /FLT0-3 | 12 V channel faults (low; pulse on every auto-retry) |
| GPB4 / GPB5 | in | 5VA_OK / 5VB_OK | high = outlet live **and** no fault: the 10 k / 15 k divider from OUT5Vx (3.06 V at 5.1 V, 3.54 V at the 5.9 V OVLO, under the MCP23017's VDD + 0.6 V) with both eFuses' open-drain /FLT on the same node |
| GPB6 | in | /FLT_AON | always-on eFuse fault |

* The MCP23017 has 14 usable inputs-or-outputs plus two output-only pins;
  with 6 enables the half has 8 inputs, so each 5 V outlet reports one OK
  line instead of separate /FLT and PG: the host knows whether it switched
  the outlet on, so OK low while on = fault (or output collapsed).
* **Everything off by hardware** at power-up, during /RESET (10 k + 100 n,
  ~1 ms) and while U11 is unpowered: MCP23017 pins come up as inputs and
  every enable has a 20 k pull-down behind its 1 k series resistor.
* Registers (IOCON.BANK = 0, power-on default): 00h IODIRA, 01h IODIRB
  (1 = input), 12h GPIOA, 13h GPIOB, 14h OLATA, 15h OLATB.
* **Bring-up**: write **14h (OLATA) <- 00h and 15h (OLATB) <- 00h first**,
  then **00h (IODIRA) <- 40h** (GPA0-5 and GPA7 outputs, GPA6 input) and
  **01h (IODIRB) <- 7Fh** (GPB7 output, the rest inputs). Then OLATA bit n
  = output on (bits 0-3 = CH0-3, bit 4 = 5VA, bit 5 = 5VB, bit 7 = LOCATE).
  Poll 12h/13h. If IODIRA reads FFh, the half lost power and reset: redo
  the bring-up.
* Output mapping for a host that thinks in DUT numbers: DUT n = half
  n div 4, channel n mod 4 (half 0 = DUT0-3, half 1 = DUT4-7); 5 V outlets
  5V0-3 = half 0 5VA/5VB, half 1 5VA/5VB.

### Controller wiring

| Controller | Connection |
|---|---|
| 3.3 V Arduino-class (Due, Zero, Nano 33, ESP32, RP2040/Pico) | GND, SDA, SCL straight to J5 of half 0 |
| FPGA board (e.g. a Mimas A7 header pin pair on a 3.3 V bank) | GND, SDA, SCL to J5; open-drain I2C master in the FPGA (drive low or release) |
| **5 V Arduino (Uno, Nano, Mega)** | **J7 "5V IN" of any half** (PH 4-pin): 1 GND, 2 the Arduino's 5 V pin, 3 SDA (A4 / pin 20), 4 SCL (A5 / pin 21). U19 translates (powered from the Arduino, so the half need not be on); the 3V3 OUT / 3V3 IN cable chains the halves as usual. Never also connect a 3.3 V controller |

One cable from the controller to half 0's J5 (or, for a 5 V Arduino,
half 0's J7), one from half 0's J6 to half 1's J5 (more halves continue the
chain). Exactly one controller per chain. The controller may power up
before or after the halves.

### Master switch per half

Each half has its own rocker connector **J54** (JST XH 3-pin: 1 SUPPLY,
2 LOAD, 3 GND) and JP2 bypass, unchanged from round 12. Off = that half's
VBUS off = all of its outputs off, including its Mimas, GS105 jack and
fans. The front panel needs **two rocker holes** (one per half). The J55
master link of round 17 is removed (owner, round 17b).

### Per-half input budget (12 V)

| Load | Current at 12 V |
|---|---|
| Always-on: 1 Mimas (0.5-1 A), GS105 (~0.5 A, on one half only), 4 fans (0.08-0.2 A each; ~2 x at start), 3.3 V logic | **~2-2.5 A** running (up to ~3 A at power-on) |
| 2 x 5 V outlets at 5 A | **4.54 A** (2 x 2.27 A; 5.2 A at a 10.5 V input) |
| Always-on + both 5 V outlets full | **~6.8-7.0 A** |

| Input (fuse) | Limit | Left for the four 12 V channels (5 V outlets full) | With both 5 V outlets off |
|---|---|---|---|
| Banana (25 A) | ~20 A design point | ~13 A (the 4 channels' limits sum to 20 A) | ~17.5 A |
| **PCIe 8-pin** (15 A) | **12.5 A** (150 W spec) | **~5.5 A** | ~10 A |
| **Molex 8981** (10 A) | **10 A** | **~3 A** | ~7.5 A |

The split solves round 16's budget problem: each half carries half the 5 V
load (two bucks instead of four), so the full-load 5 V case now fits inside
the PCIe and Molex limits on every half, with a few amps left for the 12 V
channels. The host can read GPA6 (/VALID1) to know whether a half runs from
the banana input (full budget) and budget the 12 V channels accordingly;
the fuses and eFuses remain the hard limit.

### Placement (115 x 138.5 mm, origin rear-left; round 17h: inputs at the rear)

Owner (round 17h): "Put these connectors at the rear, not the front ... It's
going to be bare, not in a box to begin with." The whole layout was turned
180 degrees (`placement_half.rotate180()`), so the high-current input path
(connectors, fuses, input FETs, LTC4417) stays short and wide, now along the
rear edge, and the outputs face the front.

* **Rear edge** (y 0), left to right: rocker J54 (x 3.2-14.2), PCIe J52
  (right-angle, mating face at the rear edge, x 14.3-33.3, 20 mm deep),
  drive-power header J53 (x 33.4-59.4, pin 1 +12 V at x 38.8), IN1 screw
  terminal J50 (x 92.7-112.8, wire entry at the rear edge; pin 1 +12 V at
  x 98.0, pin 2 GND at x 107.5; silk +12V / GND). Behind them the fuse
  holders F1-F3, the input FETs and the LTC4417.
* **Front edge** (y 138.5), left to right: 5VB/5VA JST VH J62/J61, GS105
  jack J22, Mimas Mini-Fit J20, CH3..CH0 screw terminals J13..J10 (CH0 at
  the right), each with its output-live LED.
* **Right edge**: 3V3 IN J5 (pins at x 111.5, y 75.5-79.5) and 5V IN J7
  (y 86-92), next to the logic pocket (MCP23017, TCA4307, TCA9517A, ID
  jumpers). **Left edge**: 3V3 OUT J6 (pins at x 2.5, y 70-74). Two halves
  side by side therefore chain right-to-left: the controller goes to the
  right half's 3V3 IN (or 5V IN), the right half's 3V3 OUT (on its left
  edge) to the left half's 3V3 IN (on its right edge), so **half 0 is now
  the right-hand half**.
* Middle: VBUS pour, the mux / fan-controller column, the always-on
  corridor and the 2 x 2 fan block (fan headers reachable from above).
* **Mounting holes (M3)**: H1 (111.5, 98.5), H2 (111.5, 61.5), H3 (3.3,
  130.5), H4 (3.5, 18.0), H5 (3.5, 39.0) (x from the left edge, y from the
  rear edge).
* Bare bench use: every connector is on an edge or plugged from above; the
  first boards run without a case.

### Power-path widths (round 19, 2026-12-09): every neck widened

Owner 2026-12-09: "So how much effort to rework it to avoid this problem? If we need to defer ordering a day or so,
that's okay, compared with things bursting into flames." Target: no point of a power path narrower than the IPC-2221
external-layer width for its fuse / current limit.

**Target widths** (IPC-2221 external, I = 0.048 dT^0.44 A^0.725, A in mil^2, 2 oz = 70 um):

| Current | 10 K rise | 20 K rise |
|---|---|---|
| 25 A (IN1, V1, VBUS trunk) | 12.7 mm | 8.4 mm |
| 15 A (IN2, V2) | 6.3 mm | 4.1 mm |
| 10 A (IN3, V3) | 3.6 mm | 2.4 mm |
| 5 A (eFuse feeds, VIN5V, B5V, OUT5V, CH0-3, AON12) | 1.4 mm | 0.9 mm |

(The lead's approximate figures, 12 / 6 / 3.5 / 1.2 mm, are the 10 K column; the board is held to that.)

**How it is measured**: `tools/pour_export.py` (KiCad Python) exports each power net's copper on F.Cu and B.Cu,
its vias and plated holes; `tools/pour_cut.py` (host numpy/scipy) rasterises it at 0.1 mm and computes the
**minimum cut** between the path's terminals as a maximum flow: the smallest total copper width any line separating
source and sink has to cross, summed over F.Cu and B.Cu, with each via limited to 1 A (and each plated hole in
proportion to its circumference). Grid edges carry Cauchy-Crofton weights, so a cut's capacity is its Euclidean
length in any direction (a few per cent). Terminals are pads, or circles at the eFuse bar feeds, so the 0.3 mm
bar tracks themselves are not counted (they are the eFuse's own pins). The old `tools/pour_widths.py` (widest
single path, one layer) is kept for reference; it under-reports pours with parallel paths.

**What changed** (all added after the GND fan-out as `late_zones` / `late_vias`, so the fan-out and the stored
routing stay valid; In1.Cu stays one unbroken GND plane):

* **B.Cu copies of V1, V2 and VBUS** under their F.Cu pours, joined to F.Cu at both ends by
  `fanout.power_stitch()` (238 vias in total: V1/V2 near the fuses and above the FETs, VBUS below the output FETs
  and along the eFuse row, sparse in the corridor). The B.Cu signal tracks that would have cut them (LTC4417 sense
  lines, ~VALID1, OVLO, LSDA/LSCL, the 5 V eFuse control nets) were ripped and re-routed by `tools/hand_route.py`,
  mostly on In2.Cu; the router may cross a power pour on B.Cu only in short hops (`soft` pours, cost per step), so
  no copy is cut through.
* **V1**: the F.Cu pour now runs full width (to x 114) beside F1.
* **IN2**: a second F.Cu path along the rear edge over J52's peg, the band past J53 widened to y 9.3-16.3, and a
  B.Cu copy under J52 with 1.5 mm-pitch vias back to F.Cu.
* **VBUS lanes to the 5 V input eFuses**: 1.5 mm pours over the 1 mm lanes.
* **VIN5V**: 6 vias at each end of both B.Cu strips (was 4); VIN5VB's F.Cu island joined over 3 mm (was a 0.6 mm
  corner); buck B's VIN column 0.6 mm wider down its right-hand edge (buck A's PGND pour starts 0.3 mm further right).
* **B5V bridge** (B.Cu, under the output caps): 10 vias above the caps (was 5), 6 in the spine (was 2), spine
  widened to x 22.3-25.9.

**Result: minimum cut, F.Cu only / F.Cu + B.Cu (mm of 2 oz copper), before (b1122e1) and after:**

| Path | A | need 10 K | before F / F+B | after F / F+B |
|---|---|---|---|---|
| IN1: J50 -> F1 | 25 | 12.7 | 7.8 / 15.7 | 7.8 / **15.7** |
| IN2: J52 -> F2 | 15 | 6.3 | 3.5 / 4.8 | 6.1 / **6.3** |
| IN3: J53 -> F3 (B.Cu) | 10 | 3.6 | 0 / 5.0 | 0 / **5.0** |
| V1: F1 -> FET drains | 25 | 12.7 | 6.8 / 6.8 | 9.4 / **18.9** |
| V2: F2 -> FET drain | 15 | 6.3 | 4.1 / 4.1 | 4.1 / **11.3** |
| V3: F3 -> FET drain | 10 | 3.6 | 6.4 / 6.4 | 6.4 / **6.4** |
| VBUS trunk: output FETs -> all eFuse feeds | 25 | 12.7 | 7.9 / 7.9 | 7.9 / **20.1** |
| VBUS -> each 12 V / AON eFuse feed | 5 | 1.4 | 2.2-2.6 | **2.4-2.6** |
| VBUS -> U65 / U66 IN (lanes) | 5 | 1.4 | 1.7 / 1.3 | **1.7 / 1.3** (1.3 = at U66's IN bar end) |
| VIN5VA: U65 OUT -> buck A VIN | 5 | 1.4 | 0 / 1.1 | 0 / **1.6** |
| VIN5VB: U66 OUT -> buck B VIN | 5 | 1.4 | 0 / 0.9 | 0 / **1.5** |
| B5VA / B5VB: inductor -> output eFuse IN | 5 | 1.4 | 0.3 / 0.9 | 0.3 / **2.0** |
| OUT5VA / OUT5VB -> J61 / J62 | 5 | 1.4 | 2.5 | **2.5** |
| CH0-CH3: eFuse OUT -> J10-J13 | 5 | 1.4 | 2.0-2.5 | **2.0-2.5** |
| AON12: U9 OUT -> J20 / J22 / fans | 5 | 1.4 | 2.5 | **2.5** |

Every path now meets the 10 K width except the U66 VBUS lane at 1.3 mm, measured right where it meets the eFuse's
IN bar (pins at 0.45 mm pitch around it; 1.3 mm is still above the 20 K width, 0.9 mm). IN2 sits exactly at its
10 K width. The before column of this table replaces the round-18 "Narrowest width" estimates below, which were read
off the pour outlines. GND after the change: F.Cu 128, In1 1, In2 36, B.Cu 56 fill pieces (B.Cu now shares its area
with the power copies), every In2 / B.Cu piece holding a GND via, KiCad islands 0; In1 one piece.

### Silkscreen (round 19, owner 2026-12-09)

"In general, when we have THT parts I like to have silkscreen to make it unambiguous what goes where." Every
hand-fitted THT part carries "REF function" (1.0 mm, outside its courtyard where there is room; the references
themselves moved to F.Fab): F1 25A / F2 15A / F3 10A, J50 IN1 12V 25A (+12V / - GND at the pins), J52 PCIe 8-pin,
J53 DRIVE PWR (own line under "chamfers this side" on the chamfered edge) with +12V above pin 1 and +5V above pin 4, J54 ROCKER, J20
MIMAS 12V, J22 GS105 12V, J10-J13 CH0-CH3 12V and J61/J62 5VA/5VB 5V ONLY with "+" at pin 1, J30-J33 FAN0-FAN3
(the fans' net numbering), JP4 ID1 / JP3 ID0, J5 3V3 IN, J6 3V3 OUT, J7 5V IN. The 2 mm JST PH headers have no room
for a name at each pin: their pin legend ("J5 J6 3V3: 1GND 2SDA 3SCL", "J7 5V: 1GND 2+5V 3SDA 4SCL", and one under
J6) sits beside them, pin 1 is the square pad. DRC: no silk-to-pad or silk-over-edge warnings.

### Routing (round 18, 2026-12-09): 4 layers, 2 oz outer, JLCPCB

**Owner 2026-12-09: 4 layers** ("Q1: 4-layer probably makes sense."), after the
2-layer attempt below cut the B.Cu GND plane into 55 pieces. Board: JLC 4-layer
1.6 mm, stackup JLC04161H-7628 (7628 prepreg 0.2104 mm, core 1.065 mm),
**2 oz outer, 1 oz inner**. Layers: F.Cu parts + all high-current pours (as
designed for 2 layers); **In1.Cu solid GND; In2.Cu solid GND** (unbroken: no
VBUS was needed there, the F.Cu VBUS pours stay under ~15 K at 25 A);
B.Cu signals + a GND fill, stitched. Every through via and THT GND pad lands
on both GND planes, so the GND fan-out vias of the SMD pads join them directly.

**Status (2026-12-09 18:35): routed, DRC 0 / unconnected 0 / ERC 0 with schematic parity; NOT ORDERABLE until the lead verifies** (`out/fab/README.md`). A clean `tools/build_all.sh` reproduces this board from `mega-kvm-power-half/tracks-half.json` (Freerouting, run 12) plus `mega-kvm-power-half/manual-tracks.json` (hand-placed tracks/vias, applied after the stored routing). In2.Cu is a signal layer with a stitched GND fill (kept out from under the buck SW nodes and inductors); In1.Cu is one unbroken GND plane. GND fill pieces: F.Cu 124, In1 1, In2 23, B.Cu 16 (after the thermal-relief change); every GND zone has island removal "always", KiCad flags 0 islands, and every piece on In2/B.Cu contains a GND via, pad or track (4 F.Cu slivers of 0.4 x 0.4 mm at the buck PGND pads hold no via but touch a GND pad; KiCad keeps them as connected). The RPW0010A land pattern follows TI 4225183/A (lead's check).

**Thermal reliefs (lead 2026-12-09, for hand soldering)**: all GND zones connect through-hole pads with reliefs (KiCad "reliefs for PTH": 0.5 mm gap, 0.8 mm spokes; SMD pads stay solid). The high-current GND pins (J50 pin 2, J52 and J53 GND pins, J10-J13, J20, J22, J61/J62) are solid on F.Cu and B.Cu and relieved on In1/In2: KiCad 10 has no per-layer pad override, so this is a layer-scoped `zone_connection solid` rule (`(layer outer)`) in `.kicad_dru`. Outer rather than F.Cu only because J10-J13, J20, J22 and J61/J62 have no F.Cu GND copper around their GND pins (their return runs on B.Cu and the planes). Python's zone filler does not load `.kicad_dru`, so `build_all.sh` now refills with `kicad-cli pcb drc --refill-zones --save-board`. While doing this it turned out the `.kicad_dru` values had no units (KiCad 10 read `0.25` as nm, so the annular-ring and inner hole-clearance rules did nothing); they now carry `mm` and the board still passes DRC 0.

**Hand finishing (after Freerouting)**: `tools/hand_route.py` (grid A* over F/In2/B, jobs in JSON: net, from/to pad/point/piece, window, width 0.2, clearance 0.21, grid 0.05, optional escape radius around the end pads) closed the open connections and appends to `manual-tracks.json`; `tools/drc_fix.py` narrows clearance-violating tracks and removes dangling vias/stubs from either JSON file. Placement changes made while finishing: U65/U66 passives regrouped (U65's three vertical under their escape vias, the other column at x 65.5), LTC4417 U50 turned 180 deg, V1-V3 pours reach up beside their fuse holders to y 22.9 (a second way round the input TVS), D15's GND pad routed by hand, an OVLO via moved out of the VBUS corridor, a stray 5VB_OK via above U9 removed. Two additions are placed after the GND fan-out (`late_zones` / `late_vias` in `placement_half.py`, so the stored routing stays valid): a **B.Cu B5V bridge** under each buck's output caps (the caps' GND pads leave only 0.2 mm gaps in the F.Cu B5V path; the bridge, stitched by 7 vias, carries the current past them) and the VIN5V B.Cu strips widened 0.3 mm on their free side.

**Measured narrowest widths** (`tools/pour_widths.py`: the net's copper on the layer is shrunk until the two terminals separate, i.e. the bottleneck of the widest single path; parallel paths are not added, so the real cross-section is often larger). Board of `cfcfbe9` (round 18, unrouted) -> this board: IN1 8.3 -> 8.3 (F and B each); IN2 3.7 -> 3.7; IN3 5.3 -> 5.3; V1 5.9 -> 5.9; **V2 2.2 -> 2.2** (short neck between the input TVS D502's GND pad and C502/R520-522 near x 74, y 29; a wider path runs beside it); V3 5.9 -> 5.9; VBUS (FETs to each 12 V eFuse IN feed) 4.2 -> 4.2; VIN5VA/B F columns 4.5/4.1 (1.1 to the HF cap) unchanged; VIN5VA/B B.Cu strips 1.7/2.2 -> 1.8/2.3; **B5VA/B 0.4 -> 1.7** (F.Cu alone still 0.4 between the output caps' GND pads; 1.7 with the B.Cu bridge); OUT5VA/B 3.7 -> 3.7; OUT0 6.8, OUT1-3 6.5 unchanged; AON12 6.4 / 5.9 / 3.4 (to J20 / J22 / fan block) unchanged. Nothing got narrower. The "Narrowest width" column of the table below was estimated from the pour outlines before routing and is optimistic for V1-V3, VBUS, OUT0-3, B5V and OUT5V; the measured figures above are the ones to use.

**Flow (reproducible from the generator).** `tools/route.sh` builds the board
without stored tracks, exports a Specctra DSN (`tools/route.py export`),
runs Freerouting 2.5.0 headless, imports the SES and stores the tracks and
vias in `mega-kvm-power-half/tracks-half.json`; `tools/pcb_build.py` adds
them to the generated board, so `tools/build_all.sh` keeps the routing.
After a placement or netlist change run `tools/route.sh` again (DRC in
`build_all.sh` reports anything the stored tracks no longer fit).
`tools/fab.sh` (run by `build_all.sh`) writes the JLC package to
`out/fab/` and copper-only PNGs per layer (`out/*-f-cu.png`, `*-b-cu.png`).

* **High-current copper is polygons, not routed tracks**: they go to
  Freerouting as planes (so their pads count as connected) and are covered
  by keepouts (0.5 mm raster, 1 mm inside the outline, with 1.6 mm windows
  around every other-net pad), so signals never cut a pour; they cross on
  B.Cu. Freerouting routes the signals (0.25 mm, 0.82/0.30 mm vias) and short
  power stubs (VBUS/AON12 0.8 mm, +3V3 0.4 mm, other power pads 0.4 mm).
* **GND is not routed**: B.Cu is a GND pour over the whole board, F.Cu a GND
  fill under every other pour; each F.Cu GND pad gets its own fan-out via
  (`tools/fanout.py`, 0.9/0.38 mm), and after routing a 3 mm grid of
  stitching vias (1.0/0.45 mm) goes wherever a via fits inside both GND
  fills (vias that would only join two otherwise empty fill islands are
  dropped).

**Rules (JLCPCB capabilities page, read 2026-12-09,
jlcpcb.com/capabilities/pcb-capabilities)**: multilayer, 2 oz outer: minimum
track/space **0.15 / 0.15 mm** (2-layer 2 oz: 0.16); inner layers: **via hole
to copper >= 0.2 mm, PTH hole to copper >= 0.3 mm** (in `.kicad_dru`; the GND
planes keep 0.3 mm from all other-net copper anyway); PTH annular ring **>= 0.254 mm** for 2 oz;
soldermask bridge needs >= 0.20 mm pad spacing (2 oz, any colour); copper
>= 0.2 mm from a routed edge; legend >= 1.0 mm text, >= 0.15 mm line. The
board rules (`gen_half.py` -> `.kicad_pro`, plus `.kicad_dru`): 0.2 mm
clearance and track, 0.25 mm minimum ring on vias and PTH pads (all vias are
0.26-0.275 mm), 0.3 mm copper to edge, 1.0 mm / 0.15 mm legend. The JST PH
headers (J5-J7) use copies of KiCad's footprints with pads widened to a
0.26 mm ring (`tools/ring_footprints.py`, `*_R26`). Pours keep 0.3 mm.

**The 0.45 mm-pitch eFuses (TI RPW0010A)**: pads 0.25 mm, gaps exactly
0.20 mm (also between the 0.30 mm IN/OUT bars). That meets JLC's 2 oz
track/space (0.16) with margin and our 0.2 mm rule exactly, and sits at the
2 oz mask-bridge limit (0.20): JLC may open the mask across a pin row, the
copper clearance is unaffected. No 4-layer or 1 oz change needed.
The bars can only be reached at their ends (a pour with 0.3 mm clearance
cannot touch a bar 0.2 mm from the other one): `pcb_build.efuse_bars()`
runs a 0.3 mm track from the IN bar's end into the IN pour and from the OUT
bar's opposite end into the OUT pour (1.1 mm, into solid copper). All nine
RPW0010A eFuses were turned so the bars point at the pours (IN behind, OUT
in front) and the signal pins face sideways into a pour-free channel (rule
area: no pour, tracks allowed). **The eFuse cells were rebuilt around the
current path**: in the 12 V and always-on cells the passives used to sit
between the VBUS strip and the eFuse, i.e. in the IN current path, and the
router's escapes cut that copper; now the eFuse sits in the middle of its
column with its six passives in two stacks beside it (EN / FLT side left,
DVDT / ILM / ITIMER side right, signal pads facing the pins) inside a
12 x 5 mm channel, so VBUS comes down to the IN bar through solid copper
and OUT leaves to the front the same way (the output cap's OUT pad sits
right under the OUT bar). The 5 V output eFuses (U61/U62) got the same
treatment (a 2 mm B5V spine from the output caps to the IN bar, passives
beside it); the 5 V input eFuses (U65/U66) get a 1 mm VBUS lane from each
IN bar over its input cap's VBUS pad into the VBUS strip.

**Pours, current and temperature rise** (IPC-2221 external, 2 oz = 70 um;
width needed for a 10 K / 20 K rise: 25 A 12.7 / 8.4 mm, 15 A 6.3 / 4.1,
10 A 3.6 / 2.4, 5 A 1.4 / 0.9, 3 A 0.7 / 0.4):

| Path | Current | Copper | Narrowest width | Rise (IPC, long-trace) |
|---|---|---|---|---|
| IN1: J50 pin 1 -> F1 | 25 A (fuse) | F.Cu + B.Cu, straight down (fuse holders turned 180 deg) | 8.3 mm each layer | ~4 K (one layer alone ~20 K) |
| IN2: J52 pins 1-3 -> F2 | 15 A (fuse) | F.Cu band over the drive header's pins; B.Cu copy at J52 (4 vias back to F) | 6.4 mm band; 3.7 mm neck above J52 pin 4 (GND) for ~5 mm, both layers | band ~10 K, neck ~5 K per layer |
| IN3: J53 pin 1 -> F3 | 10 A (fuse) | **B.Cu** (crosses under the IN2 band) | 5.3 mm | ~5 K |
| V1 / V2 / V3: fuse -> TVS, input caps -> input FETs | 25 / 15 / 10 A | F.Cu, from the fuse holders' output pads | ~14 mm | < 9 K |
| VS1-3 (between the back-to-back FETs) | 25 / 15 / 10 A | F.Cu, FET source pads | 33 / 14 / 10 mm | < 3 K |
| VBUS: output FETs -> eFuse row | 25 A | F.Cu: the banana FETs' drains feed a strip behind the logic pocket (widened from 4.7 to 11.7 mm: the pocket's rear edge moved from y 57.6 to 64.6), then a 28 mm corridor beside the pocket, then the eFuse strip (y 98-111, now free of parts) | 11.7 mm behind the pocket; 28 mm corridor; strip 13 mm | ~15 K / ~3 K / ~3 K |
| eFuse IN/OUT bars | 5 A | 0.3 mm track from each bar end, through the pour-free channel, 0.6 mm into the pour (1.1-3 mm long; the bars themselves are 0.3 mm) | 0.3 mm, short, both ends in solid copper | ~1-3 K from its own I2R (conduction to both ends); the eFuse's own 0.7-1.1 W dominates |
| 5 V input eFuse VBUS lanes (U65/U66) | 2.3-2.6 A (5 A limit) | 1 mm F.Cu track from the IN bar over the input cap's VBUS pad into the VBUS strip | 1.0 mm | ~4 K at 2.6 A |
| OUT0-3 -> screw terminals | 5 A | F.Cu columns | 12.8 mm | < 1 K |
| AON12 (always-on: Mimas, GS105, fans) | 5 A (eFuse) | F.Cu; fan corridor 3.8 mm (fans only) | 3.8 mm | ~2 K |
| 5 V input eFuse -> buck column (VIN5VA/B) | 2.3-2.6 A (5 A eFuse limit) | B.Cu strips 1.7 / 2.2 mm with 4-6 vias per end | 1.7 mm | ~2 K |
| Buck VIN corridor to the input caps | ~2.6 A + ripple | F.Cu | 1.1 mm | ~4 K at 2.6 A |
| B5VA/B (inductor -> output caps -> output eFuse) | 5 A | F.Cu | 14 mm | < 1 K |
| OUT5VA/B -> JST VH | 5 A | F.Cu | 14 mm | < 1 K |
| GND return | 25 A | B.Cu pour (whole board) + F.Cu fill + ~340 vias | > 40 mm | < 1 K |

**Thermal reasoning.** The heat sources are the input FETs (up to ~0.9 W
each at 25 A on IN1, ~1.3 W for the single PCIe pair at 15 A), the 12 V
eFuses (0.7-1.1 W at 5 A), the bucks (~0.8 W each) and inductors (~0.4 W).
All of them sit on large 2 oz pours of their own nets on F.Cu: the FET
drains on the V/VBUS pours, the sources on the VS pours, the eFuses between
the VBUS strip and their OUT column, so the copper next to each part is
10-30 mm wide. B.Cu stays one GND plane (the only B.Cu cuts are the IN1/IN2
copies at the rear-right/left corners, IN3 under the IN2 band and the two
VIN5V strips), which spreads heat and carries the return current. The
copper itself is a small contributor (rises above are all < 10 K except the
short IN2 neck); the parts' own junction rises are as estimated in "Ratings
and sizing" and "Efficiency, heat". **Measure on the bench**: F1-F3 and the
input FETs at the fuse current, the eFuse row at 4 x 5 A, the buck corner at
2 x 5 A.

**5 V bucks (TPS56837, TI layout guidance)**: the 100 nF HF input cap
(C607/C647) now straddles VIN (pin 8) and PGND (pin 9) directly above the
IC; the 22 uF input caps' GND pads join PGND on F.Cu through a GND pour
(priority above VIN) with a 9-via farm to the B.Cu plane beside them; the
analog GND pin 3 joins pin 9 on F.Cu; the BST cap (C608/C648) sits at pins
6/7 with its SW pad in the SW pour; the SW pour is only pin 6 (0.25 mm
track), the BST cap's SW pad and the inductor pad (~6 x 5 mm); the
feed-forward cap (C609/C649) moved next to the FB divider, so the FB node
is a few mm long and on the side away from SW. VIN5VB's B.Cu strip now runs
behind column A (y 74-76) so the B.Cu under buck A's hot loop is GND.

**2-layer attempt (2026-12-09, superseded by the 4-layer board above)**: placement, pours, fan-out, keepouts and the
route/fab flow are done and reproducible; ERC 0. The last 2-layer routing
(`tracks-half.json`, Freerouting 50 + 30 incremental passes) leaves 9 open
signal connections (LTC4417 sense pins V1/V2/VS1/VS3, OVLO, ITI5VA,
ITI5VB/ILI5VB, ID1), 8 small DRC items (two 0.19 mm clearances from
Freerouting's geometry, dangling vias) and 38 GND fill disconnections (B.Cu
plane cut into pieces by the signal tracks). `out/fab/` is not committed:
do not order this state. Two ways on:

* **4 layers (recommended)**: JLC 4-layer 1.6 mm, outer 2 oz (JLC offers 1 or
  2 oz finished outer copper on multilayer; 2 oz outer: 0.15/0.15 mm
  track/space, PTH ring >= 0.254 mm), inner 1 oz: In1 solid GND, In2 solid GND
  (or VBUS under the VBUS corridor). The F.Cu pours, fan-out vias (they then
  land on In1), keepouts and the route flow stay; B.Cu becomes all signals,
  so routing converges and GND is solid. About 1.5-2 h of agent time
  (stackup, inner zones, rules, re-route, 4-layer Gerbers, docs); the board
  costs more at JLC (check the quote: 4 layers + 2 oz outer).
* **Stay on 2 layers**: shrink the pours that carry little current (the fan
  block's AON12, parts of the output columns) to free F.Cu for signal
  channels, and reserve B.Cu GND spines front-to-rear that signals may not
  cut. Several hours with an uncertain result; GND stays a slotted plane.

**Placement changes for routing** (all in `placement_half.routing_fixes()`,
final frame): fuse holders F1-F3 turned 180 deg (input pads left); input LEDs
D508/D509 moved next to D507 (labelled IN3 IN2 IN1); the eFuse cells as
above (the output-live LEDs of CH0-3 1.3 mm further to the front); buck
passives as above; legend at 1.0 mm, long lines split or moved off pads.

**Keepouts for the router** (`tools/route.py`): besides the pours, one
passage: the fan block's AON12 bottom edge lies over the VIN5VB strip, so
the EMC2302 PWM / tach lines cross it on F.Cu through a gap at x 36-55.5
(it only trims the edge of the pour). Narrow copper (B.Cu strips, pours
under 6 mm) is kept out right up to its outline; windows apply per layer
(an F.Cu pad opens no window in a B.Cu strip).

### New parts (JLC stock checked with jlcsearch, 2026-12-09)

| Part | Use | LCSC | Stock / price |
|---|---|---|---|
| Microchip MCP23017-E/SO (SOIC-28W) | U11 output/status expander | C47023 (MCP23017T-E/SO C629440) | 2,836, $1.76 (1,319) |
| Torex XC6206P332MR-G | U20 5V IN reference LDO (round 17e) | C5446 (JLC basic) | 742k, $0.13 |
| BAT54WS + 2 x 10 k | D16, R22/R23 5V IN A-side pull-ups (round 17e) | C124205, C25804 | |
| TI TCA4307DGKR | U18 chain isolation buffer (3.3 V both sides) | C880333 | 9,513, $2.69 |
| TI TCA9517ADGKR | U19 5V IN translator (round 17d) | C201698 | 15,156, $0.49 |
| BAT54WS | D14 chain pull-up supply | C124205 | as round 13 |
| JST B3B-PH-K-S | J5/J6 3V3 IN/OUT | C131339 | 63.9k, $0.05 |
| JST B4B-PH-K-S | J7 5V IN | C131334 | 132k, $0.05 |
| 1x2 2.54 mm header + shunt | JP3/JP4 ID | C2902690 (any 1x2 header) + C100114 shunt | 948; shunts loose, fitted at box assembly |
| 0603 blue LED + 1 k | D15/R17 LOCATE | TBD (JLC basic) | |

Also: J54's XH 3-pin is C144394 (B3B-XH-A, 48k; the note said C144395
"verify"). Removed from the half (vs round 16): J3 (CTRL 1x11), J4 STATUS,
JP1 (3V3 to I2C), JP5-JP7, J21 (second Mimas), J34-J37 + U34-U37 (fans
4-7), U16/U17 (EMC2302 2-3), U5-U8 (12 V eFuses 4-7), the third/fourth 5 V
chains (U63/U64, U67/U68, U73/U74, J63/J64), the TCA9535, R4-R6, R10/R12,
and the 5 V outlets' separate /FLT pull-ups. Per half 302 placed parts; two
halves need 2 x the BOM (`out/mega-kvm-power-half-bom.csv` is per board).
Evaluated and not used: TCA9517A as the chain translator (round 17b;
the chain stays plain 3.3 V, the TCA9517A now only serves 5V IN), PCA9306 (VREF1 <=
VREF2 - 0.6 V: no fixed orientation serves 1.8-5.5 V controllers and
isolates a dead half), TCA9539/TCA9535 (owner prefers THT; MCP23017 is
1.8-5.5 V and THT-available).

### Assembly: JLC (SMD) + hand-fitted THT (rounds 17e-17h)

Owner (round 17f): **JLC assembles the SMD parts only**; every THT part is
left off the JLC files and hand-fitted by the owner, bought from DigiKey.

Files (written by `tools/build_all.sh` via `tools/jlc_export.py`, THT data
in `tools/tht_parts.py`):

* `out/mega-kvm-power-half-jlc-bom.csv`: Comment, Designator, Footprint,
  LCSC (54 lines, SMD only). Every line has an LCSC number.
* `out/mega-kvm-power-half-jlc-cpl.csv`: Designator, Mid X, Mid Y, Layer,
  Rotation (277 SMD placements; KiCad page coordinates, the same as the
  Gerbers).
* `out/mega-kvm-power-half-tht-bom.csv`: the hand-fitted THT parts (Ref,
  Qty per board, Description, Manufacturer, MPN, DigiKey part number, unit
  USD at the quantity for 2 and for 5 boards, notes), then a separate
  "cable side" section with the mating housings and crimps for the looms.

#### Hand-fitted THT parts (DigiKey, looked up 2026-12-09)

| Ref | Qty/board | Part | MPN | DigiKey | USD qty 1 / 10 | Footprint check |
|---|---|---|---|---|---|---|
| F1-F3 | 3 | ATO blade fuse holder, PCB, 30 A | Littelfuse 178.6165.0002 | WK6265-ND | 5.72 / 4.379 | KiCad footprint is drawn for this part |
| J10-J13 | 4 | 2-pole 5.08 mm screw terminal, 13.5 A | Phoenix Contact 1715721 (MKDS 1,5/2-5,08) | 277-1263-ND | 1.16 / 0.955 | footprint drawn for this part (the JLC clone KF128 is no longer needed) |
| J20 | 1 | Mini-Fit Jr 2-pin vertical | Molex 0039281023 (5566-02A) | WM3800-ND | 0.63 / 0.539 | drawn for 5566-02A |
| J22 | 1 | barrel jack 2.0/5.5 mm | Same Sky (CUI) PJ-102AH | CP-102AH-ND | 0.83 / 0.702 | drawn for this part |
| J30-J33 | 4 | 4-pin fan header | Molex 0470531000 (47053-1000) | WM4330-ND | 0.56 / 0.479 | KiCad FanPinHeader is the 47053 pattern |
| J5, J6 | 2 | JST PH 3-pin vertical | B3B-PH-K-S(LF)(SN) | 455-1705-ND | 0.16 / 0.136 | drawn for this part |
| J7 | 1 | JST PH 4-pin vertical | B4B-PH-K-S(LF)(SN) | 455-1706-ND | 0.20 / 0.166 | drawn for this part |
| J54 | 1 | JST XH 3-pin vertical | B3B-XH-A(LF)(SN) | 455-2248-ND | 0.13 / 0.11 | drawn for this part |
| J61, J62 | 2 | JST VH 2-pin vertical | B2P-VH(LF)(SN) | 455-1639-ND | 0.16 / 0.134 | drawn for this part |
| J53 | 1 | drive-power header (mates a PC PSU 5.25-inch drive plug), 12 A | TE 350211-1 (Commercial MATE-N-LOK) | A1212-ND (stock 0 on 2026-12-09; 100 due 22-Jan-2027) | 1.56 / 1.327 | **new footprint from TE drawing 350211 rev U6** (`mega-kvm-power:TE_MATE-N-LOK_350211-1`): 5.08 mm, holes 1.78 +-0.08 mm (was 2.0), no pegs, housing 23.24 x 8.26 mm (25.40 x 9.65 over the tabs) |
| J52 | 1 | PCIe 8-pin input, right angle, PCIe keyed, board lock | **Molex 0455860005** (Mini-Fit Jr PCI Express, 45586, gold flash; owner: live with gold flash, the tin 455860105 is not stocked) | 0455860005-ND, 3,406 in stock on 2026-12-09 | 4.94 / 4.198 | footprint from Molex drawing 455860000-SD rev A4 (`Molex_PCIe_455860005`, 4.20 x 4.20 mm grid, pegs dia 3.0) |
| J50 | 1 | IN1 input terminal, 2-pole 9.52 mm, 30 A (UL), AWG 24-10 / 0.2-6 mm2 | Phoenix Contact 1714971 (MKDS 5/ 2-9,52) | 277-1271-ND (20k in stock) | 1.91 / 1.323 | footprint from Phoenix drawing 00866522/02 (`Phoenix_MKDS-5-2-9.52`, drill 1.4 mm, pads 4.0 mm) |
| JP3, JP4 | 2 | 1x2 2.54 mm header + shunt | e.g. Sullins PEC02SAAN | to look up | ~0.10 | generic |

#### Inputs on the rear edge (rounds 17g/17h)

* **IN1 (bench supply)**: one 2-pole **Phoenix MKDS 5/2-9,52** (1714971) screw
  terminal J50 (30 A UL, 0.2-6 mm2 / AWG 24-10), wire entry at the rear
  edge. The owner's panel-mount 4 mm banana sockets (bought locally) are
  wired to it with 10-12 AWG, ring lugs on the socket studs and bootlace
  ferrules into the terminal; on the bare board, bench leads go straight
  into it. Silk **+12V** (pin 1) / **GND** (pin 2). IN1 runs from J50 pin 1
  to F1 on a 5.5-6.5 mm F.Cu polygon (2 oz; ~20-25 K rise at 25 A on this
  short run; widen or add B.Cu when routing).
  **Footprint checked** against Phoenix drawing **00866522 rev 02
  (03.03.2025, "MKDS 5/..-9.52")**: pitch 9.52 +-0.15 mm; first pin 4.76 mm
  from the body end; body 19.04 x 12.52 mm, 21.5 mm high; pins 0.9 mm
  square; pin row 7.92 mm behind the wire-entry face (4.60 mm from the
  back). Phoenix's footprint hole is 1.3 mm "for information only"; we use
  **1.4 mm** (0.9 mm square pin = 1.27 mm diagonal) with 4.0 mm pads. The
  wire-entry side was read from the drawing's views (first-angle
  projection): confirm on the first part.
* **IN2 (PCIe)**: **Molex 455860005**, right-angle PCIe-keyed 8-pin
  (Mini-Fit Jr PCI Express), mating face at the rear board edge (flush, no
  overhang), latch on top. **Footprint checked** against Molex drawing
  **455860000-SD rev A4 (2024-05-24)**, "recommended hole layout ... viewed
  from component side": pins dia 1.80 +-0.05 mm (8), pitch 4.20, row spacing
  **4.20** +-0.10 (KiCad's 5569-08A2, 5.5 mm, did not fit), circuits 1-4 in
  the row nearer the mating face, circuit 1 at the left when looking from
  above with the face away from you, circuit 5 behind circuit 1;
  board-lock pegs dia 3.00 +-0.05 mm, 12.60 mm apart, 7.30 +-0.08 mm from the
  circuit-1 row towards the face; mating face 6.6 mm beyond the pegs
  (13.9 mm from the circuit-1 row); housing 18.0 wide, 12.8 deep, 9.6 high.
  Pin functions follow the PCIe 8-pin standard: 1-3 +12 V, 4-8 GND (sense
  pins grounded). Drawing notes: "part is not designed for current
  sharing"; "the tin plated version complies with PCIe-CEM spec". **Part:
  455860005** (gold flash). The owner first chose tin 455860105 ("Tin is
  fine"), then, as no distributor lists it, "we'll live with goldflash". The drawing's part table
  lists 455860005 (plating GS = select gold) and 455860105 (MS = matte tin)
  with the same third-generation polarisation, nylon housing, tray packing
  and standard pins on all 8 circuits, and one hole layout for the
  family ("455860*0*"): the plating suffix is the only difference, so the
  footprint is shared. DigiKey has no listing for 455860105 (2026-12-09);
  455860005 is stocked (0455860005-ND).
* **IN3 (PC drive power)**: J53 = TE 350211-1 (footprint from TE drawing
  350211 rev U6: 5.08 mm, holes 1.78 +-0.08 mm, no pegs, 23.24 x 8.26 mm),
  vertical, plugged from above. Pin order (drive-power standard): **1 +12 V
  (yellow), 2-3 GND (black), 4 +5 V (red, not connected)**. Rating **12 A**
  (DigiKey), above the 10 A ATO fuse F3.

Cable side (separate section of the CSV, for the owner's looms): JST VHR-2N
+ SVH-21T-P1.1 (5 V leads), PHR-3 / PHR-4 + SPH-002T-P0.5S (I2C chain /
5V IN), XHP-3 + SXH-001T-P0.6 (rocker), Molex 5557-02R 0039012020 +
0039000039 crimps (Mimas lead), a male-male 2.1/5.5 mm barrel lead (GS105),
4 mm banana plugs and ATO fuses (25/15/10 A). DigiKey numbers for these are
"to look up".

#### JLC SMD side

Every SMD part has an LCSC number. Stock notes (jlcsearch, 2026-12-09; it
shows no stock figure for many standard parts, so recheck in JLC's BOM
tool): **LTC4417 C688500: 20** (buy early / global sourcing); inductor
BCIHP1040SC-3R3M C2921228: 236 (check its pads against the FXL1040 land
pattern); MCP23017-E/SO C47023: 2,836; polymer 470 uF C5246547: 16.7k.

Rotations: `tools/jlc_export.py` writes KiCad's rotation unchanged
(`ROT_OFFSET` is empty). Check these in JLC's placement preview: TI
VQFN-HR (project footprints), Infineon TDSON-8, SOT-223, SOT-89, SOT-23 /
SOT-23-3, the diodes (SMA, SMC, SOD-123, SOD-323), the polymer caps, the
0603 LEDs, MSOP-10 (project footprint), MSOP-8, SOIC-8, SOIC-28W,
TSSOP-24, SSOP-24 and the inductor.

#### Resistor values moved to JLC basic parts (round 17f)

Checked against the datasheet equations (TPS25947 SLVSFC9C: ILIM = 3334 /
RILM, VUVLO(R) / VOV(R) 1.183-1.223 V; TPS2597 SLVSGG5D: ILIM = 5747 /
RILM, VOV(R) 1.183-1.228 V; TPS56837: VOUT = 0.6 x (1 + Rt/Rb)):

| Ref(s) | Function | Old | New | Old set point | New set point (min-max) | Verdict |
|---|---|---|---|---|---|---|
| R102/112/122/132/182 (+ R601/R641 5 V input eFuses) | eFuse ILIM | 665 | **680** | 5.01 A | **4.90 A** (about 4.4-5.4 A at the datasheet's +-10 %) | moved; 5 A outputs, limit 2 % lower |
| R606/R646 | 5 V output eFuse ILIM | 953 | **1 k** | 6.03 A | **5.75 A** (about 5.3-6.2 A, from the 1.65 k / 750 R rows) | moved; still above 5 A continuous and below the buck's limit |
| R607/R647 + R608/R648 | 5 V output OVLO | 392 k / 100 k | **470 k / 120 k** | 5.90 V | **5.90 V** (5.82-6.01 V) | moved, unchanged |
| R181 | always-on UVLO | 100 k / 14.7 k | 100 k / **15 k** | 9.36 V | **9.20 V** (9.07-9.40 V) | moved; LTC4417 UV (10.53 V) still governs |
| R2/R3 | shared OVLO, 7 VBUS eFuses | 113 k / 10 k | **56 k / 4.99 k** | 14.76 V | **14.67 V** (14.46-14.95 V) | moved; still above the LTC4417 OV (14.03 V) |
| R502 | rocker supply limiter, 1206 | 47 R | **100 R** | 0.25 A short / 1 V at 20 mA | 0.12 A short / 2 V at 20 mA lamp | moved |
| C609/C649 (cap) | buck feed-forward | 120 pF | **100 pF** (C0G, basic) | in TI's 100-200 pF range | same range | moved |
| R510/520/530, R511/521/531 | LTC4417 UV/OV dividers (1M27 / 33k2 / 100k) | 1M27, 33k2 | **kept** | UV 10.53 V, OV 14.03 V | - | kept extended: the basic values nearest (e.g. 1 M / 27 k / 75 k) move OV to 14.7 V (above the eFuse OVLO) or UV to 10.2 V; not worth it |
| all other resistors | | basic already | | | | |

Remaining extended lines on the JLC BOM: **21 of 54** (ICs, FETs, the TVS,
polymer caps, inductor, LEDs, and 2 resistor values: 1M27 and 33k2).

#### Cost estimate (2026-12-09)

USD, parts only; excludes PCB fabrication, JLC assembly and setup fees,
JLC's minimum-quantity buys of cheap passives, shipping and GST. JLC prices
from jlcsearch at the order quantity, plus $3 per extended line per order;
DigiKey THT prices as above (round 17g: all board-side THT parts priced;
the panel banana sockets, fuses and loom parts are bought locally and not
included).

| | 2 boards (per board) | 5 boards (per board) |
|---|---|---|
| JLC SMD parts | $71.3 | $65.6 |
| JLC extended-part fees (21 x $3 per order) | $31.5 | $12.6 |
| DigiKey THT (board side; round 17g, panel banana sockets bought locally) | ~$35 | ~$30 |
| **Total per board** | **~$138 USD = ~A$210** | **~$108 USD = ~A$164** |

Exchange rate: 1 USD = 1.521 AUD (open.er-api.com, 2026-12-09).

### Fans

Each half drives 4 of the 8 fans; the boards stay identical (owner, Q5:
"half and half"). Which fan plugs into which half is cabling: **spread
each area over both halves**, so losing one half leaves every area some
airflow. Suggested: half 0 FAN0-3 = KVM front 0, plate A 0, plate A 1,
plate B 0; half 1 FAN0-3 = KVM front 1, plate A 2, plate B 1, plate B 2.

### Round 17c: open questions (defaults taken, veto-able)

Answered: 17b Q1 (no translator: plain 3.3 V bus), Q2 (DIP is fine for 1-5
boards), Q3 (one OK line per 5 V outlet), Q4 (10 k pull-ups on every half).

1. **Isolation buffer.** Rec: TCA4307 per half (3.3 V both sides), as
   built: the MCP23017 clamps SDA/SCL to its VDD, and TI's common-node
   caveat does not apply with the controller directly on the shared bus.
   Alt: no buffer, with the MCP23017 moved behind a TCA9548A channel (the
   switch and TMP75 do not clamp), saving $2.69 per half but making the
   host select a mux channel before every expander access, and a mux fault
   would then also block output control. Reply "1 rec" or "1 alt".
2. Unchanged from round 16 (see "5 V DUT outputs: open questions"): 5.1 vs
   5.0 V, no reverse blocking on the TPS25970A, buck corner heat (~3.5 W
   per half), large DUT input capacitance, inductor stock.

### Round 17f/17g: questions answered

17f Q1 (PCIe: right-angle 0455860005 from the front), Q2 (banana: bought
locally, now on the panel, wired to a screw terminal), Q3 (TE 350211-1).
Round 17h: the MKDS 5 and 455860105/455860005 footprints are now drawn from the
manufacturer drawings (see "Inputs on the rear edge"). Still open before
fab: TE 350211-1 stock (0 at DigiKey on 2026-12-09), the MKDS 5 wire-entry
side on the first part.

### Changes needed elsewhere (not done here)

**Case** (`hardware/mega-kvm-case/config.py`, case agent):

1. `POWER_MAIN['pcb']` -> two boards:
   `../mega-kvm-power/mega-kvm-power-half/mega-kvm-power-half.kicad_pcb`,
   placed twice side by side (x offset 115 mm, or 115 + gap if a gap is
   wanted between them); fallback size 115 x 138.5 each. Until then the case
   reads the legacy round-16 board, whose outline is the same 230 x 138.5.
2. **Mounting holes (round 17h)**: per half H1 (111.5, 98.5), H2 (111.5,
   61.5), H3 (3.3, 130.5), H4 (3.5, 18.0), H5 (3.5, 39.0) (board-local, x from
   the left edge, y from the rear edge); the round-16 holes no longer exist.
   **Round 17h: the first boards run bare (no case); the case comes later,
   and every connector position below is flipped front-to-rear compared with
   round 17g.**
3. **Two rocker holes** on the front panel (`FRONT['rocker']`, and the 0050
   front-panel layout / `panel-holes.json`): one master rocker per half,
   each on a 3-wire lead to that half's J54.
4. **DUT leads**: `ITEMS['dut_power']` stays 8 x 12 V DC leads (4 per half)
   but `'extra': ['6V']` becomes **four 5 V leads** (2 per half; e.g.
   `['5V', '5V', '5V', '5V']`, one of which feeds the K325T). The "6V"
   label is obsolete since round 16.
5. **Inputs (round 17h: on the REAR edge)**:
   * **Banana sockets** stay panel-mount (bought locally), wired to each
     half's J50 screw terminal, now at x 92.7-112.8 on the rear edge, so the
     sockets belong on the **rear panel** (four holes, about 8-12 mm each),
     or the leads run from the front panel to the rear of the board.
   * **PCIe**: J52's mating face is on the rear edge at x 14.3-33.3 from each
     half's left edge, ~9.6 mm above the board: the PSU lead plugs in from the
     rear (a ~22 x 14 mm rear-panel opening per half if the board edge sits
     at the rear panel, else inside the case).
   * **Drive power J53** (x 33.4-59.4, rear edge) and the **rocker J54**
     (x 3.2-14.2, rear edge) are plugged from above; the rocker lead runs to
     the front panel's two rocker holes.
   * **Outputs now face the front**: CH0-3 screw terminals, 5VA/5VB VH, Mimas
     Mini-Fit and GS105 jack on the front edge, so the DUT leads leave
     towards the front/side of the deck.
6. Cables and connectors: **three I2C headers per half**, all vertical on
   the board, plugged from above: J7 "5V IN" (PH 4-pin) and J5 "3V3 IN"
   (PH 3-pin) on the **right** edge, J6 "3V3 OUT" (PH 3-pin) on the **left**
   edge (round 17h; half 0 is the right-hand half).
   A cable from the controller (PH 4-pin to J7 for a 5 V Arduino, or PH
   3-pin to J5 for a 3.3 V controller) and a short PH 3-pin from half 0's J6
   to half 1's J5; room for the controller near the halves.

**Shield** (`docs/hardware/shield-pinplan.md`, `hardware/mega-kvm-shield/`,
shield agent): **no connection to the power board any more.**

1. The 1x11 keyed power-control header (PWR_CTL0-7 + PRESENT) can go:
   expander A P2.0-7 (PWR_CTL0-7) and expander B P0.7 (PWRB_PRESENT) are
   free for other uses or can be removed. The FPGA's `shield_io.vhd` write of
   PWR_CTL (MGMT key 0x0062) becomes dead.
2. The shield does not drive the power chain's I2C (a 3.3 V bus from a
   separate 3.3 V controller) and needs no PH connector for it; the power chain's addresses (0x20-0x23, 0x48-0x4B,
   0x70-0x73, 0x2E behind the switches) live on their own bus.
3. The shield's 12 V input still comes from a Mimas outlet (J20) of a half.

## Block diagram

> The sections from here on describe the **round-16 one board** (8 DUT
> outputs, JP5-JP7, the CTRL header, the shield I2C bus). They still hold for the circuits the
> half-board reuses unchanged (input stage, eFuse cells, 5 V chains, fans),
> but not for counts, references, connectors or addresses: see "Two
> half-boards (round 17)".


```
 one board (horizontal, front of the KVM deck); inputs on the front edge, plugged from the open top
 ------------------------------------------------------------------------------------------------
 banana 4 mm --F1 25 A--TVS--V1--[Q501 Q502 (Q512) | Q503 Q504 (Q513)]--+
 PCIe 8-pin  --F2 15 A--TVS--V2--[Q505             | Q506            ]--+--VBUS--> 8 x TPS259470A (5 A) --> DUT0..7 terminals
 Molex 4-pin --F3 10 A--TVS--V3--[Q507             | Q508            ]--+    |
   (pin 4 +5 V not used since 0055 round 16)                                 |
                 (LTC4417 U50: V1 > V2 > V3)                                 +--> 1 x TPS259470A (5 A) --> AON12: 2 x Mimas,
 V1/V2/V3 --diode-OR--> VIN_OR --> J54 --> front-panel rocker --> EN              GS105 barrel, 8 x BSP452 --> FAN0..7
 input-selected LEDs D507-D509 by the connectors; TMP75 0x48 on the FET copper   CTRL 1x11 from the shield, STATUS,
                                                                                 J5 I2C: TCA9548A -> 4 x EMC2302
 CTRL5-7 --1 k--> JP5-7 (shunt 1-2: 12 V eFuse EN5-7 | 2-3: 5 V chain EN5V5-7 | none: both off)
 4 x: VBUS --TPS259470A (5 A)--VIN5Vx--TPS56837 8 A buck--B5Vx 5.1 V--TPS25970A (6.0 A, OVLO 5.9 V)--> JST VH "5V ONLY"
      x = 5, 6, 7: J61-J63 (EN5V5-7 from JP5-7) | x = K: J64 "K325T 5V ONLY" (K5V_EN from TCA9535 U11 P1.5)
 TCA9535 U11 (0x24, fitted): P1.1 <- /VALID1 (banana selected), P1.5 -> K325T on, P1.6 <- /FLTK, P1.7 <- K5V_PG
```

* **One input at a time, automatic priority:** the LTC4417 connects the
  highest-priority valid input (after 256 ms validation) through
  back-to-back P-FETs, so two PSUs never feed each other. Valid window per
  input (dividers 1.27 M / 33.2 k / 100 k, 1.000 V +-1.5 % comparators, 30 mV
  internal hysteresis, checked against the datasheet in round 13): UV drops
  out at 10.53 V and comes back at 10.85 V; OV trips at 14.03 V rising and
  clears at 13.61 V.
* **Master on/off** (owner round 4): a backlit SPST rocker on the front
  panel, on a 3-wire cable to J54 on the front edge of the board. It switches the LTC4417 EN,
  not the 25 A. The supply comes from VIN_OR, a diode-OR of the three
  fused inputs (B5819W), which exists before VBUS. LOAD goes to EN through
  100 k / 33 k (3 V). The lamp sits between LOAD and GND, so it lights from
  12 V only when the switch is on. Off, cable unplugged or switch broken
  means EN is low and VBUS is off, so **every output is off, including the
  always-on Mimas/switch/fan group**. JP2 (solder jumper) bridges the
  switch for bench use.
* **Outputs:** eFuses only, no relays (owner round 2). EN comes straight
  from the shield's 3.3 V logic (EN/UVLO threshold 1.2 V). The 20 k pull-downs
  keep every output off while the shield is unplugged, unpowered or in reset (its
  TCA6424A outputs are high-Z at reset).

## Input selection: why the LTC4417, and the fallback

**The LTC4417 is a gate controller.** It carries no load current itself. It
only drives the gates of external back-to-back P-FETs. The current rating is
set by those FETs, their copper and the fuses. Small-current figures in
its datasheet (gate drive, VALID sink, the "5 A typical" in some
parametric tables) describe the controller or ADI's example, not a
limit. Here each path is 3 mOhm BSC030P03NS3G FETs:

| Path | FETs | Current per FET | Rds(on) hot (~1.4 x 4 mOhm at Vgs ~ -6 V) | Loss per FET | Total |
|---|---|---|---|---|---|
| banana, 20 A | 2 parallel per side (4) | 10 A | ~5.6 mOhm | ~0.56 W | ~2.2 W |
| banana, 25 A (fuse) | 2 parallel per side (4) | 12.5 A | ~5.6 mOhm | ~0.88 W | ~3.5 W |
| PCIe, 15 A | 1 per side (2) | 15 A | ~5.6 mOhm | ~1.26 W | ~2.5 W |
| Molex, 10 A | 1 per side (2) | 10 A | ~5.6 mOhm | ~0.56 W | ~1.1 W |

A TDSON-8 on a few cm2 of 2 oz copper is about 40-50 K/W, so the worst
case is +35-60 K. A full 25 A is the fuse value; 20 A continuous is the
design point. For the PCIe path at a full 15 A continuous, a second FET pair would
halve the loss. The pads are cheap; add them when routing if the bench
shows it is needed.

**Third banana pair and spacing (0047 round 9):** the banana path has pads
for a third parallel pair, **Q512/Q513, DNP** by default. Fitted, the 25 A
case drops to ~8.3 A per FET, ~0.39 W each, ~2.3 W in total, spread over six
parts. On the v0.4 board every back-to-back pair is its own column, 11-14 mm
from the next (banana x = 6, 17, 28; PCIe 42; Molex 56): the output FET's
drain up on the VBUS pour, the input FET's drain down on its Vn pour, the
sources facing each other on the VSn pour. The TMP75 (0x48) sits on the VS
copper between the banana columns and the PCIe pair.

**Package:** the default part is **LTC4417CGN**, the 24-lead narrow SSOP
(ADI GN24 package, drawing 05-08-1641). It has gull-wing leads and **no
exposed pad**; only the UF (4 x 4 QFN) version has one. The pin map and
footprint were checked against the datasheet (Rev. G) in round 13: see
"LTC4417 datasheet check" below. LCSC lists C688500 (CGN) with very low stock, and the
IGN/HGN variants (C688508, C117306) at zero. Order it through **JLC global
sourcing / parts pre-order** so JLC places it like any other part; no hand
fitting.

**Soft start and gate drive** (owner round 5, reworked in round 13 to the
datasheet's Figure 8). At master-on the LTC4417 itself soft-starts the first
channel it connects: it regulates the gate so VOUT rises at about 5 V/ms
(until a channel disconnects or 32 ms pass), so about 1 mF of VBUS
capacitance charges at about 5 A. On top of that each channel has the
datasheet's slew-rate network, which matters when it switches to a
higher-voltage input: **RS** 1 k from the Gn pin to the FET gates (net GTn,
R513/R523/R533), a **BAT54WS** across RS for a fast turn-off (D510-D512,
anode at the pin), and **CS** 22 nF from the gates to VBUS (C511-C513).
Each VSn has a **CVS** 1 uF bypass to GND (C514-C516). Datasheet rules:
CS >= 10 x Crss(max) of the output FETs in parallel; CVS >= 10 x CS; and
0.79 x RS x CS (17 us here) adds to the switch-over gap, so the VBUS droop
at a change-over is about I x (2 + 8 + 17 us) / C_VBUS, ~0.5 V at 20 A into
1 mF. A bigger CS or RS lowers the inrush but deepens that droop. Values to
be set on the bench. FET SOA at master-on: about 5 A at up to 12 V for about
2.4 ms is far inside the BSC030P03NS3G 10 ms SOA (confirm on its chart).

### LTC4417 datasheet check (round 13)

Checked against ADI's LTC4417 datasheet Rev. G (`docs/datasheets/ltc4417.pdf`,
git-ignored):

| Item | Datasheet | Board before round 13 | Now |
|---|---|---|---|
| Pin map, GN-24 | 1 EN, 2 /SHDN, 3 HYS, 4 UV1, 5 OV1, 6 UV2, 7 OV2, 8 UV3, 9 OV3, 10-12 /VALID1-3, 13 GND, 14 CAS, 15 VOUT, 16 G3, 17 VS3, 18 G2, 19 VS2, 20 G1, 21 VS1, 22 V3, 23 V2, 24 V1 | same | unchanged (correct) |
| Package | GN24: 0.150 in narrow SSOP, body 8.56-8.74 x 3.81-3.99 mm, 0.635 mm pitch, no pad | `SSOP-24_3.9x8.7mm_P0.635mm` | unchanged (correct) |
| HYS | ground it for the internal 30 mV, or RHYS to GND for 63 mV/RHYS; "connect to ground when not used" | R501 DNP: **HYS floating** | R501 fitted as 0 R |
| Gate slew network | Fig. 8: RS between Gn and the gates, Schottky across RS, CS gates -> VOUT | CS + 1 k in series from the Gn pin to VBUS (the driver overpowers it, so it limited nothing) | RS, DS, CS per Fig. 8 |
| VS bypass | CVS on every VSn (0.1-1 uF in every application, >= 10 x CS) | none | 1 uF on VS1-3 |
| VOUT pin | 100 R / 10 nF filter to ride through input/output shorts (Fig. 10) | direct to VBUS | R543 100 R / C517 10 nF |
| /VALID outputs | 2 mA abs max | LEDs on 680 R from 3.3 V: up to ~2 mA | 1 k (about 1.3 mA) |
| UV/OV | 1.000 V +-1.5 %, 30 mV hysteresis, top-UV-OV-bottom string | as designed | unchanged: UV 10.53/10.85 V, OV 14.03/13.61 V |
| EN, /SHDN | thresholds 1.1 V / 0.8 V, 3 uA pull-ups, 36 V max | 3 V from 100 k / 33 k | unchanged (EN sits at 0.1 V with the switch open) |
| CAS | leave open if unused | NC | unchanged |
| V1-V3 bypass, TVS | TVS on every input; bidirectional if reverse connection must be blocked | 1 uF + unidirectional SMCJ15A | unchanged on purpose: a reversed supply forward-biases the TVS and blows the input fuse |

**JLC-stocked fallback** (`mega-kvm-power-inputs-lm74700`, schematic only,
ERC clean). Every part is leaded and stocked:

* per input: an **LM74700-Q1** (SOT-23-6, C2941042) ideal-diode controller
  with an N-FET (BSC014N04LS, 1.4 mOhm, C2760081). Inputs can never feed
  each other or back-feed. Then a P-FET high-side switch (BSC030P03NS3G).
  Two in parallel each for the banana path.
* priority logic: one TL431 2.5 V reference and two LM339 quad comparators
  (SOIC-14, C7948). Their open-collector outputs wire-AND onto
  ON1..ON3, which are pulled up from the rocker's LOAD terminal:
  ON1 = rocker & V1 ok, ON2 = rocker & V2 ok & !V1 ok,
  ON3 = rocker & V3 ok & !V1 ok & !V2 ok ("ok" = above 10.4 V).
* ONn drives a 2N7002 that pulls the P-FET gate to Vgs = -6 V through
  100 k / 100 k. A 47 nF gate-to-VBUS Miller capacitor gives the soft start
  (~1.3 V/ms). The "selected" LED sits in the same pull-down path.
* The ideal diodes make the switch-over safe: when a higher-priority input
  appears, the lower P-FET turns off slowly (soft-start RC), but neither PSU
  can feed the other.

Why the LTC4417 stays the default: one IC does UV/OV validation, the
256 ms validation timer, hysteresis, break-before-make switching and the
VALID outputs, all with fewer parts and less layout. The fallback needs about 30
more parts, and its comparators have no hysteresis or timer (add them if it
chatters). Use the fallback if JLC cannot source the LTC4417 in time. Its
connectors, fuses and TVS are the same, so the board outline would not
change.

**Why not three cascaded eFuses?** eFuses that carry 20 A or more (TI
TPS25985/TPS25984, TPS1663 with an external FET, and so on) come in QFN or
other packages with exposed power pads. Each has its own current limit and
thermal limits, and needs heavy thermal vias. Three of them plus the same
priority logic is possible, but it costs about 3 x the money, adds a few
mOhm or more per path, and makes every part a pad-only package, which the
owner wants to avoid. Over-current
protection is already done by the fuses and the per-output 5 A eFuses, so the input
path does not need a limiter.

**Hidden-pad audit** (owner round 5: no concealed or exposed pads that would
need hand-fitting): all input-path parts are leaded or TDSON-8 (which JLC
machine-places). The one exception is the **TPS259470 eFuse** (RPW, a
2 x 2 mm QFN-HR with leads under the body and no thermal pad). It is stocked
(C3662793) and machine-placed by JLC, never hand-fitted. No 5 A eFuse with
reverse blocking comes in a leaded package. The 5 V outputs (round 16) add
four more of these, four TPS25970A (the same RPW package) and four
**TPS56837** bucks in the RPA VQFN-HR (3 x 3 mm, leads under the body,
**no exposed pad**: the same kind of package as the eFuses, machine-placed
by JLC). No leaded buck is rated >= 6 A (see "Converter choice").

## Connectors

### Inputs (front edge of the board)

The board's origin is its rear-left corner; x runs along the 230 mm front
edge (y = 138.5 mm), from the left. All connectors are vertical, on the top
side, plugged from above through the open top of the KVM unit.

| Ref | Part | x (mm from left edge) | Pins | Rating | Fuse |
|---|---|---|---|---|---|
| J50/J51 | 4 mm PCB-mount banana sockets, red +12 V / black GND (24.243.1/.2, C7437321/C7437322, 24 A, THT) | 8.0 / 27.05 (19.05 mm pitch), centres 7.5 mm from the edge | 1 each | 24 A (20 A design point; owner round 13: the 25 A fuse is accepted) | F1 25 A ATO |
| J52 | PCIe 8-pin (Mini-Fit Jr 2x4 vertical header, PCIe keying) | 35.3-54.4 (pin 1 at 38.5) | 1-3 +12 V, 4-8 GND (sense pins tied to GND) | 150 W = 12.5 A by spec | F2 15 A ATO |
| J53 | Molex 8981 4-pin peripheral ("5.25-inch drive") male header | 57.3-80.0 (pin 1 at 61.0) | 1 +12 V, 2-3 GND, 4 +5 V **not connected** (0055 round 16: the 5 V outputs have their own bucks) | ~11 A per contact | F3 10 A ATO |
| J54 | JST XH 3-pin to the front-panel rocker | 83-94 (pin 1 at 86.0) | 1 SUPPLY (VIN_OR via 47 R), 2 LOAD/EN_SW (lamp +), 3 GND (lamp -) | signal | - |
| D507/D508/D509 | green LEDs "IN1/IN2/IN3 selected", just behind each connector | 17.5 / 50 / 67 | - | - | - |

The fuse holders (F1-F3) sit in a row 21 mm behind the front edge, also
reachable from above. No power connector passes through the front panel.
(F4, the Molex 5 V fuse of 0055, was removed in round 16.)

Each input: blade fuse, then **SMCJ15A** unidirectional TVS (Vrwm 15 V,
clamp 24.4 V at 61.5 A, below the 28 V abs max of the TPS25947 and the
36 V of the LTC4417). A reversed supply forward-biases the TVS and blows
the fuse. LED logic: LED1 = /VALID1; LED2 = /VALID2 and not /VALID1;
LED3 = /VALID3 and neither of the others (Q510/Q511; Q509 for LED2). The LEDs run from the
board's 3.3 V LDO on VBUS, so they are dark when the master switch is off.

### Main board

| Ref | Pins | Notes |
|---|---|---|
| J10-J17 "DUT0-7 12V" | 1 + (OUTn), 2 - (GND) | 2-pole 5.08 mm **screw terminal** per DUT (MKDS 1,5/2-5,08 class, 13.5 A; JLC-stocked KF128/DG128 clone), for leads that end in barrel plugs (owner round 5) |
| J20/J21 "MIMAS0/1 12V" | 1 +12 V (always on), 2 GND | Molex Mini-Fit Jr 2-pin (5566-02A), 9 A, latching, polarised: goes to the shield's 12 V input, then Mimas header VIN (0045) |
| J22 "GS105 12V" | centre +12 V | CUI PJ-102AH 2.1 mm jack; needs a male-male 5.5/2.1 lead |
| J61-J63 "DUT5-7 5V ONLY", **J64 "K325T 5V ONLY"** | 1 +5 V (OUT5V5-7, OUT5VK), 2 GND | **JST VH 2-pin** vertical B2P-VH (C160315), 3.96 mm, 10 A per contact, friction-lock latch, polarised. Rear edge, 14.7 mm pitch: pin 1 at x 172.4 / 187.1 / 201.8 / 216.5, y 7.5 (round 16; J61-J63 moved 1.6-2.2 mm left, J64 replaces the 6 V Micro-Fit J70). Mates VHR-2N (C595405) + SVH-21T-P1.1 crimps (C160349, 18-22 AWG). Nothing else on the board uses VH, so a 5 V lead cannot land on a 12 V output (issue 0055). Each is fed by its own 5 A buck: see "5 V DUT outputs" |
| JP5-JP7 "CH5-7 12V/5V" | 1 EN5-7 (12 V eFuse), 2 CSEL (CTRLn via 1 k), 3 EN5V5-7 (5 V chain) | 1x3 2.54 mm header (C2932698) + shunt (C100114), by J3 at x 100/105/110. See "5 V DUT outputs" |
| J30-J37 "FAN0-7" | 1 GND, 2 +12 V, 3 TACH, 4 PWM | Molex 47053-1000 4-pin PWM fan header (C240840). FAN0-1 KVM front panel, FAN2-4 shelf fan plate A, FAN5-7 plate B. 3-pin fans fit and run at full speed. See "Fans, I2C and temperature" |
| **J3 "CTRL"** | see below | from the shield's 1x11 keyed header |
| J4 "STATUS" 1x10 | 1 GND, 2-9 /FLT0-7, 10 /FLT_AON | open drain, 10 k pull-ups to the local 3.3 V (fan tach moved to I2C). /FLT5-7 = channel 5-7 fault, from whichever output (12 V eFuse, or the 5 V chain's input or output eFuse) JP5-7 selects (wire-OR, 0055) |
| J5 "I2C" 1x5 | 1 GND, 2 3V3 (only via JP1), 3 SDA, 4 SCL, 5 /INT | shield I2C bus: fan controllers (via the mux), TMP75, TCA9535 U11 (fitted since 0055 round 15: it switches the K325T outlet). /INT is a wire-OR of every ALERT and the TCA9535 /INT, 10 k pull-up (R12) |

### Control header (J3): pin order (adopted by the owner, round 5)

Single row, 2.54 mm, 11 positions. **Pin 2 is the key:** pull pin 2 out of
the header and block hole 2 of the plug. Pin 2 is off-centre, so the plug cannot go
on reversed; the middle pin (6) would not key.

| Pin | Signal | Direction (power board view) |
|---|---|---|
| 1 | GND | - |
| 2 | KEY (no pin) | - |
| 3-10 | CTRL0..CTRL7 = DUT0..DUT7 power on (active high, 3.3 V) | in, 1 k series, 20 k pull-down to GND. CTRL5-7 switch the 12 V **or** the 5 V output of their channel, as JP5-7 select (0055) |
| 11 | PRESENT | out: 3.3 V through 10 k when the power board is connected **and powered**; the shield should pull it down (100 k) |

One cable from the **master shield** drives all 8 outputs (owner round
5). The shield pin plan (`docs/hardware/shield-pinplan.md`) drives
PWR_CTL0..7 from expander A (TCA6424A at 0x22) P2.0-7. It must route them to
pins 3-10 in this order and read PRESENT on a spare expander input, with a
100 k pull-down. PRESENT is "power board present and powered", which is not the same
as the shield's own SHD_FEAT1 strap.

## Ratings and sizing

| Item | Value | Basis |
|---|---|---|
| VBUS | 12 V nominal, **25 A** max (input fuse F1), 300 W | banana input; PCIe input 15 A, Molex 10 A |
| DUT outputs | 8 x 5.0 A current limit (R_ILM = 665 R: I = 3334 / R) | TPS25947 eq. 5; 750 R (4.45 A) if UL 2367 recognition matters |
| Always-on group | 5.0 A shared, auto-retry; UVLO ~9.4 V (100 k / 14.7 k) | 2 Mimas (polyfuse 2.6 A each, ~0.5-1 A real) + GS105 (~0.5 A) + 8 x 120 mm fans (0.08-0.2 A each running, ~2 x that while starting). Running: ~2.6-4.1 A. **Master-on is the tight moment**: every fan starts at 100 % together with the Mimas boards; measure it (see the fan section) |
| Fan headers | BSP452 per header: 160 mOhm, current limit 0.7 A min / 1.5 A typ / 2.4 A max, thermal shutdown with auto-restart | a shorted fan lead is limited to <= 2.4 A, so it cannot pull the always-on group into its 5 A limit |
| Overvoltage | all 13 VBUS eFuses (8 DUT, always-on, the 4 x 5 V buck inputs U65-U68) open above **14.8 V** (shared OVLO divider 113 k / 10 k) | the Mimas has no OVP of its own (0045 facts); the bucks are rated 28 V anyway |
| 5 V outputs (0055 round 16) | 4 x 5.10 V, **5 A continuous**, output ILIM 6.03 A (953 R, 5.5-6.4 A), OVLO 5.90 V; from VBUS **+2.27 A at 12 V each at 5 A out (2.6 A at 10.5 V), 9.1 A for all four** | see "5 V DUT outputs" and its budget table |
| Inrush per output | ~0.9 V/ms (C_dVdt 2.2 nF), 0.45 A into 470 uF | TPS25947 eq. 4 |
| Overcurrent blanking | ~4 ms (C_ITIMER 4.7 nF), up to 2 x ILIM meanwhile | |
| Sum of limits | 8 x 5 + 5 + 4 x 5 (5 V buck inputs) = 65 A > 25 A input | the input fuse/PSU is the real total limit. **The four 5 V outputs at full load plus the always-on group already exceed the PCIe spec and the Molex input**: see "5 V outputs: input budget" |
| 5 V output eFuses | TPS25970A: ILIM 6.03 A (953 R), OVLO 5.90 V rising / 5.36 V falling (392 k / 100 k), 1.0 V/ms (3.3 nF), ~3.6 ms blanking (4.7 nF), auto-retry, EN = buck PG | TPS2597 eq. 4-6 |
| eFuse dissipation | 5 A x 5 A x 28-45 mOhm = 0.7-1.1 W, about 30-47 K rise (RthJA 41.7 K/W EVM) | continuous 5 A per DUT is not expected |
| Input FETs | BSC030P03NS3G, 3 mOhm; banana: 2 in parallel per side, 12.5 A each = ~0.5 W (pads for a third pair Q512/Q513, DNP); PCIe 15 A single = ~0.7 W | |
| Copper | **2 oz** both layers (stackup set in the boards) | |
| Polygon width | VBUS >= 12.5 mm on each layer at 25 A for a 10 K rise (IPC-2221, external, 70 um); >= 1 mm per 5 A output (polygons are wider) | main VBUS pour ~36 mm, joined directly to the output FETs' drains (v0.4, sketch) |
| Board-to-board | none since round 12 (one board) | |
| 3.3 V | L78L33 (30 V input, 100 mA) | FLT/tach/PWM pull-ups, PRESENT, 4 x EMC2302, mux, TMP75, TCA9535 (~1 uA + 0.15 mA into the K5V_EN pull-down), 3 input LEDs: < 30 mA, ~0.25 W in the SOT-89 (the 5 V output LEDs run from their own outputs, not from here) |

Output discharge: the TPS25947 has no quick-output-discharge. The 4.7 k
LED resistor on each output (about 2.5 mA) bleeds an unloaded output down.
An SS34 Schottky from OUT to GND clamps negative spikes on cable unplug
or short, as TI recommends. The TPS25947 blocks reverse current, so a DUT
that is powered elsewhere cannot back-feed VBUS.

## Key parts and why (JLCPCB / LCSC)

LCSC numbers as of 2026-11-27. "JLC basic" means a library part with no extended
fee. Check stock when ordering.

| Part | Use | LCSC | Why / sourcing |
|---|---|---|---|
| TI **TPS259470ARPWR** | 13 eFuses: 8 x 12 V DUT, always-on, 4 x 5 V buck input U65-U68 (auto-retry) | C3662799 (stocked: 3.8k on 2026-11-27, **7,651 on 2026-12-08**, $1.38 / $0.88 at 100) | 5.5 A, 28 mOhm, true reverse blocking, adjustable ILIM/OVLO/dVdt, EN works with 3.3 V logic, FLT output. **Auto-retry** (owner 2026-11-27, because the latch-off TPS259470L, C3662793, showed 0 stock): a shorted DUT is retried by the eFuse itself; /FLTn pulses on every retry, so the host sees the fault and can switch CTRLn off. The L part is a drop-in (same footprint and pins) if latch-off is wanted later. |
| ADI **LTC4417CGN** | 3-input priority PowerPath (gate controller) | C688500, **0 in stock at JLC on 2026-11-27** (was ~3) | Leaded SSOP-24, no exposed pad. Order through JLC global sourcing / parts pre-order; JLC places it, no hand-fitting. The fallback board is fully stocked (see above). |
| TI **LM74700QDBVRQ1** (fallback) | ideal diode, 3 x | C2941042 (stocked) | SOT-23-6, leaded |
| Infineon **BSC014N04LS** (fallback) | ideal-diode N-FETs | C2760081 | 40 V, 1.4 mOhm, TDSON-8 |
| TI **LM339DR** + TL431 (fallback) | priority logic | C7948 / TBD | SOIC-14 / SOT-23 |
| Infineon **BSC030P03NS3G** | 8 x input P-FETs | C152375 (stocked) | -30 V, 3 mOhm, PG-TDSON-8. A VBsemi second source (C7524921, 3.2 mOhm) exists. |
| **SMCJ15A** | input TVS x 3 | C2834490 (MDD) | 1500 W, clamps below every downstream abs max. |
| SS34 / B5819W / 2N7002 | output clamps / diode-OR / LED logic | C8678 / C8598 / C8545 | JLC basic parts (verify). |
| Diodes **BAT54WS-7-F** | LTC4417 gate turn-off diodes D510-D512 (round 13) | C124205 (43.8k), $0.10 | SOD-323, 30 V Schottky. |
| **TCA9535PWR** | status/control expander U11, **fitted since 0055 round 15** (was DNP) | C130204 (extended), 11.9k in stock, $1.28 | /FLT0-7 on P0, /FLT_AON P1.0, **/VALID1 P1.1** (round 16, was 5V_PRESENT), EN5V5-7 P1.2-1.4, **P1.5 = K325T outlet enable (output), P1.6 = /FLTK, P1.7 = K5V_PG**. Address **0x24** (A2 high, R5-R7 fitted), clear of the shield's 0x20/0x22. See "TCA9535 U11 (0x24)". |
| TI **TPS56837RPAR** (round 16) | 4 x 5 V buck U71-U74 | **C22428366, 9,527 in stock on 2026-12-08**, $2.49 (1-9) | 4.5-28 V in, 8 A, 20.4/9.5 mOhm FETs, D-CAP3, Eco-mode, 500 kHz, MODE-selectable current limit, PG, 1.8 ms soft start, VQFN-HR-10 3 x 3 mm (no exposed pad). Pin-compatible: TPS56637RPAR (6 A, C841386, 1,672) and TPS56A37RPAR (10 A, C22392669, 11,071); MODE table to re-check if swapped. Why: see "Converter choice" |
| Changjiang **FXL1040-3R3-M** (round 16) | 4 x buck inductor L61-L64 | C167229, $0.26 (jlcsearch shows no stock figure for this series; the 4R7 sibling had 13.5k on 2026-11-27: **confirm before ordering**) | 3.3 uH, 11.8 mOhm, Irms 11 A, Isat 16 A, molded 11.5 x 10 mm. Second source Sunlord MWSA1004S-3R3MT (C408483, same size and ratings) |
| Samsung CL31A106KBHNNNE / CL31A226KAHNNNE | per buck: input 3 x 10 uF 50 V / output 4 x 22 uF 25 V, 1206 X5R | C13585 / C12891 (JLC basic) | |
| TI **TPS25970ARPWR** (round 16) | 4 x 5 V output eFuse U61-U64 | **C5219036, 2,986 in stock on 2026-12-08**, $0.97 | 2.7-23 V, 7 A continuous, 9.8 mOhm, ILIM 0.87-7.7 A (5747 / R_ILM), adjustable OVLO (1.2 us), FLT, auto-retry. Same RPW0010A package and pin numbers as the TPS259470 (pin 3 DNC). Single FET: **no reverse blocking** (see the 5 V open questions). Why not the TPS259470: its ILIM stops at 5.5 A |
| JST **B2P-VH(LF)(SN)** (0055) | 4 x 5 V output connectors J61-J64 | C160315, **167k in stock on 2026-12-08**, $0.06 | THT, 10 A per contact. Cable side VHR-2N (C595405, 23k) + SVH-21T-P1.1 (C160349, 274k). |
| 1x3 2.54 mm header + shunt (0055) | JP5-JP7 channel selectors | C2932698 (4.5k, $0.02) + C100114 shunt (339k, $0.01) | Shunts are loose parts, fitted at box assembly. |
| L78L33ACUTR | 3.3 V, 30 V input | TBD | Survives the TVS clamp level. (AP7381, 40 V, is not at LCSC.) |
| Microchip **EMC2302-1-AIZL-TR** | 4 x fan controller (2 fans each) | C626969, 217 in stock, $3.14 (1-9) / $2.66 (10+) | MSOP-10, no pad. 26 kHz PWM, tach per fan, watchdog to 100 %. Fixed address 0x2E, hence the mux. Extended part. |
| TI **TCA9548APWR** | I2C switch for the four EMC2302 | C130026, $0.70 (1-9) | TSSOP-24. Address 0x70. LCSC showed 2.5-9k in stock in recent snapshots; confirm. |
| Infineon **BSP452** | 8 x fan-header protection | C58074, 24k in stock, $1.53 (1-9) / $1.26 (10+) / $0.95 (100+) | SOT-223 (tab = Vbb, a visible lead, not a hidden pad). |
| TI **TMP75AIDR** | temperature, input FETs (0x48) | C30389, 4.4k, $0.29 | SOIC-8, LM75 pinout. UMW second source C5158044 (19k). |
| Molex **47053-1000** | 8 x 4-pin fan header | C240840, 21k, $0.18 | THT |
| Passives | 0603 resistors and capacitors | 10 k C25804, 100 k C25803, 4.7 k C23162, 1 k C21190, 20 k C4184, 0 R C21189, 100 R C22775, 100 n C14663; others TBD | JLC basic where possible. |
| **THT connectors** | banana sockets, ATO fuse holders (Littelfuse 178.6165), PCIe and Molex headers, screw terminals, Mini-Fit 2-pin, barrel jack, JST XH 3-pin | mostly TBD | JLC does THT assembly for stocked parts. Pick JLC-stocked equivalents when ordering. The panel-mount banana sockets (nut-fixed, through the panel) are mechanical and fitted at box assembly. |

Fuse holders: ATO blade (Littelfuse FLR 178.6165), so 10/15/25 A fuses
are cheap and easy to swap. The holder's current rating must be checked
against 25 A before ordering.

## 5 V DUT outputs (issue 0055, owner round 16)

History: 2026-11-27 three 5 V outputs J61-J63 fed from the Molex pin 4
(PSU 5 V) through F4, 3 A each; round 15 added a 6 V outlet J70 for a
K325T board with its own 4 A buck. Owner round 16 (2026-12-08): the K325T
resets under load at ~3 A, so **every 5 V output gets its own supply with
5 A**, and the K325T outlet becomes 5 V too ("for consistency with 5 V
boards"). Generator: `tools/five_volt.py` (one block, `chain()`, used four
times); `six_volt.py` is gone.

```
 4 x (x = 5, 6, 7, K):
 VBUS --Ui TPS259470A--VIN5Vx--Ub TPS56837--SW5Vx--L 3.3 uH--B5Vx (5.10 V)--Uo TPS25970A--OUT5Vx--> J61-J64 JST VH
        5 A, OVLO 14.8 V        8 A, 500 kHz                  4 x 22 uF       6.03 A, OVLO 5.9 V        SS34, LED
        (shared OVLO net)       EN, PG, MODE 10 k               75 k / 10 k    EN = PG (100 k / 47 k)
 control net ENx (20 k to GND) --+-- Ui EN/UVLO
                                 +-- Ub EN
 /FLT of Ui and Uo --> /FLT5-7 (channel n, pull-up in the 12 V cell) or ~FLTK (10 k, U11 P1.6)

 DUT5-7:  CTRLn --1 k-- CSELn = JPn pin 2; pin 1 = ENn (12 V eFuse), pin 3 = EN5Vn (5 V chain)
 K325T:   TCA9535 U11 P1.5 --1 k-- K5V_EN;  OUT5VK --10 k / 20 k--> K5V_PG (U11 P1.7)
```

What was removed: the Molex 5 V path, i.e. **F4** (10 A ATO and holder),
**D600 SMBJ5.0A**, C600/C601, the **5V_PRESENT divider** R601/R602,
**D601** "5V" LED and R603, the shared 5 V OVLO divider, the +5V/+5V_RAW
B.Cu strips; J53 pin 4 is now not connected (no-connect in the
schematic, the header pin stays). The 6 V outlet (U71-U73, L70, D730,
D740/D741, the 0.1 % feedback pair and the Micro-Fit J70). References
6xx/7xx and U61-U74 are reused by the new chains. **U11 P1.1** (was
5V_PRESENT) now reads **/VALID1** (banana input selected), for the input
budget below.

### Why each part

* **One buck per output** (owner): each output gets 5 A regardless of the
  others, and all four work from every input (banana, PCIe, Molex). The
  load moves onto the 12 V bus: see the budget.
* **Buck TPS56837** (8 A, 28 V): an 8 A part at 5 A keeps its current
  limit (valley 6.0 A min, ILIM-1 option) above the eFuse's, runs cool
  (20.4 / 9.5 mOhm FETs) and is rated above every VBUS spike (TVS clamp
  24.4 V, VIN abs max 32 V), so it could even sit on VBUS without the input
  eFuse. Best stock of the family. See "Converter choice".
* **Input eFuse per buck** (TPS259470A, 5 A, OVLO 14.8 V shared): a failed
  buck (a shorted input capacitor or switch FET) would otherwise pull
  VBUS, i.e. the Mimas
  boards, the switch and the fans, down until the input fuse blows. The
  eFuse limits that to 5 A, retries by itself and reports on /FLT; off =
  buck unpowered. A shared input eFuse would need ~13 A (TPS259827, 4 x 4
  QFN, $4.90) and one fault would take all four outputs down; a fuse per
  buck is one-shot (board rework after a buck failure). Four TPS259470A
  cost ~$5.50 with passives and use the part the board already has 9 of.
* **Output eFuse TPS25970A** (ILIM 6.03 A): the TPS259470 tops out at 5.5 A,
  too close to 5 A. The TPS25970A is the 7 A sibling in the **same RPW
  package and pinout**, 9.8 mOhm, adjustable OVLO, auto-retry, /FLT, JLC
  stocked. It keeps the round-15 guarantee: **OVLO 5.90 V opens it within
  1.2 us**, so a shorted buck high-side FET (12 V on B5Vx) never reaches a
  5 V DUT. Its EN/UVLO comes from the buck's **PG** (open drain, 100 k pull-up
  from B5Vx, 47 k to GND: 1.63 V at 5.1 V), so the output closes only once
  the buck is in regulation and opens at once when the buck stops, is
  disabled, or sees output OV (PG low above 115 % = 5.87 V) or UV.
* **JST VH 2-pin** for all four (owner): one 5 V lead type; nothing else
  on the board is VH.

### Converter choice (checked on jlcsearch, 2026-12-08)

Wanted: synchronous buck >= 6 A, VIN >= 17 V (VBUS <= 14.03 V in operation,
14.8 V OVLO, TVS clamp 24.4 V), JLC/LCSC stock.

| Part | Vin max | Iout | Package | LCSC, stock, price | Verdict |
|---|---|---|---|---|---|
| **TI TPS56837RPAR** | **28 V** | **8 A** | VQFN-HR-10 3 x 3, no exposed pad | **C22428366, 9,527, $2.49** | **chosen** |
| TI TPS56637RPAR | 28 V | 6 A | same footprint (pin-compatible) | C841386, 1,672, $2.55 | drop-in; less stock, 6 A part at 5 A |
| TI TPS56A37RPAR | 28 V | 10 A | same footprint | C22392669, 11,071, $2.08 | drop-in; higher short-circuit current |
| TI TPS566238PRQFR / TPS566231RQFR | 18 V | 6 A | VQFN-HR 1.5 x 2 | C2876603, 3,920, $0.43 / C2870135, 1,883 | cheap, but 18 V and a tiny package to cool at 5 A |
| TI TPS566242DRLR | 16 V | 6 A | SOT-563 | C5219277, 444 | 16 V, low stock |
| TI TPS568230RJER, TPS54620RGYR | 18 / 17 V | 8 / 6 A | VQFN with exposed pad | C2878938, 2,075 / C29438, 15.6k | exposed pad |
| Silergy SY8368AQQC | 28 V | 8 A | QFN-12 3 x 3 | C207642, 9,929, $0.65 | possible cheaper second source (other footprint, thinner datasheet) |
| Silergy SY8286ARAC, SY8366HQQC | 23 / 28 V | 6 A | QFN with exposed pad | C178251 / C178253 | exposed pad |
| TI TPS565201 (round 15) | 17 V | 5 A | TSOT-23-6 | C327676 | 5 A part: no margin at 5 A |

No leaded (SOT/TSOT) buck reaches 6 A. The RPA package has its leads under
the body like the RPW eFuses (no exposed pad), and JLC machine-places it.

**Output eFuse choice:** TPS25970ARPWR (C5219036, 2,986, $0.97) over the
TPS259470A (5.5 A max ILIM), TPS25974A (circuit breaker with PG instead of
/FLT, C3662834, $4.77), TPS16630 (60 V, ILIM tops out at 6 A, HTSSOP with
exposed pad) and TPS259827 (15 A, 4 x 4 QFN, $4.90).

### Values (per chain)

| Item | Part | Value | Why |
|---|---|---|---|
| Output voltage | R_FBT 75.0 k / R_FBB 10.0 k (1 %), C_FF 120 pF | 0.6 V x 8.5 = **5.10 V** (4.93-5.27 V worst case, ~+-2.3 % RSS) | +0.1 V offsets the eFuse and the lead at 5 A (veto-able: 73.2 k = 4.99 V). TI table 7-2: 73.2 k / 10 k for 5 V, C_FF 100-200 pF |
| Frequency, current limit | R_MODE 10.0 k | 500 kHz, **ILIM-1**: valley 6.0 / 7.2 / 8.5 A | lowest-loss frequency for 12 -> 5 V; buck output limit >= 6.0 + ripple/2 = 6.9 A, above the eFuse's 6.4 A maximum |
| Inductor | FXL1040-3R3-M, 3.3 uH | ripple 1.78 A p-p at 12 V (2.1 A at 14.8 V) | TI table 7-2 for 5 V / 500 kHz; peak at the buck limit ~9.6 A typ (10.3 A at the 8.5 A max valley), Isat 16 A; Irms 11 A |
| Output caps | 4 x 22 uF 25 V X5R 1206 | ~40 uF effective at 5 V | TI: 2 x 22 uF 1210 typical (35 uF), 10 x 22 uF max |
| Input caps | 3 x 10 uF 50 V X5R 1206 + 100 nF | | input ripple I x sqrt(D(1-D)) = 2.5 A rms at 5 A |
| Soft start | SS open | 1.8 ms | |
| Buck EN | control net (20 k pull-down) | EN 1.18 V rising, abs max 6 V | on/off with the input eFuse |
| Input eFuse | TPS259470A, R_ILM 665 R, 1 nF dV/dt, 4.7 nF ITIMER | 5.0 A, ~2 V/ms | ~2.3 A at 5 A out (3.4 A at the output limit and 10.5 V) |
| Output eFuse ILIM | R_ILM 953 R | 5747 / 953 = **6.03 A** (5.5-6.4 A) | minimum above the 5 A design load, maximum below the buck's 6.9 A minimum: the eFuse trips first and /FLT reports it. Up to 2 x ILIM for ~3.6 ms (4.7 nF), during which the buck limits at ~7-9 A |
| Output eFuse OVLO | 392 k / 100 k, 100 nF | 5.90 V rising, 5.36 V falling | as the old 5 V outputs; 5 V barrel boards' regulators are usually rated 6-7 V |
| Output eFuse EN | 100 k (B5Vx -> PG) / 47 k | 1.63 V at 5.1 V; UVLO 3.70 V / 3.44 V | PG pull-up and divider in one; < 5 V recommended max |
| Output dV/dt | 3.3 nF | 1.0 V/ms (3300 / C pF) | 1 A into a 1000 uF DUT input capacitor, 5 ms ramp |
| Output | SS34 to GND, 1 uF, 1 k + green LED | | negative-spike clamp, LED (3 mA) shows the output is live and bleeds an unloaded output |

**Voltage at the DUT** at 5 A: 5.10 V at the buck, minus the output eFuse
(0.05-0.07 V) and copper (~0.01 V) = ~5.03-5.05 V at the VH header; an
18 AWG lead of 0.5 m adds ~0.1 V (21 mOhm loop) plus the VH contacts, so the
DUT sees ~4.9 V at 5 A and ~5.0 V at 3 A.

### Efficiency, heat (estimates, per chain at 5 A out, VBUS 12 V)

| Where | Loss | Basis |
|---|---|---|
| Buck conduction | ~0.45 W | 20.4 / 9.5 mOhm x 1.3 hot, D = 0.43 |
| Buck switching, gate, dead time | ~0.35 W | ~8 ns edges at 500 kHz |
| Inductor | ~0.4 W | 11.8 mOhm x 1.2 hot x 25 A^2 + core |
| Output eFuse | 0.25-0.35 W | 9.8 mOhm (hot ~13) x 25 A^2 |
| Input eFuse | 0.15-0.23 W | 28-45 mOhm x 2.3 A^2 |
| **Total** | **~1.7-1.8 W** | 25.5 W out, ~27.3 W in: **~93.5 %**, **2.27 A at 12 V** (2.6 A at 10.5 V) |

* **Buck:** RthJA 68 K/W (JEDEC, no vias), 30 K/W on TI's 4-layer EVM. On
  2 oz two-layer copper with the VIN/SW/B5V pours and GND vias under PGND,
  expect ~40-50 K/W: **+32-40 K** at 0.8 W; at 45 C inside the box ~85 C
  (TJ max 150 C, thermal shutdown above that).
* **Inductor** ~+20 K; **output eFuse** RthJA 50-72 K/W: +15-25 K; input
  eFuse +8 K.
* **All four at 5 A: ~7 W in the 58 x 63 mm rear-right corner**, next to
  the fan block. The fans must move air over it (FAN0-1 on the KVM front
  panel); measure the corner on the bench.
* At the output limit (6.4 A max) a chain draws ~35 W from VBUS: 2.95 A at
  12 V, 3.4 A at 10.5 V; input eFuse limit 5 A.

### 5 V outputs: input budget

Every 5 V output now loads VBUS. The LTC4417 selects one input; **nothing
on the board limits the total below that input's fuse**: the 5 V and 12 V
eFuses limit each output, not the sum.

12 V current, VBUS 12 V (x 1.14 at the 10.5 V UV limit):

| Load | Typical | At full rating |
|---|---|---|
| 4 x 5 V outputs | K325T ~3 A out = 1.35 A; other boards 1-2 A out each = 0.45-0.9 A | **4 x 5 A out = 9.1 A** (10.4 A at 10.5 V); at the output limits 11.8 A |
| Always-on group (2 Mimas, GS105, 8 fans) | 2.6-4.1 A running | 5 A eFuse limit |
| 8 x 12 V DUT outputs | MEGA65s: well below their 5 A limits | 8 x 5 A |
| **4 x 5 V full + always-on** | | **13.2 A** (14.5 A at 10.5 V) |

| Input | Continuous rating | 4 x 5 V full + always-on (13.2 A) | Left for the 12 V DUT outputs |
|---|---|---|---|
| Banana (F1 25 A) | 20 A design point (24 A sockets) | fits | ~6.8 A (11.8 A to the fuse) |
| PCIe 8-pin (F2 15 A) | 12.5 A (150 W by spec; Mini-Fit HCS contacts carry more) | **0.7 A over the PCIe spec**, 1.8 A under the fuse | none within the spec |
| Molex 8981 (F3 10 A) | 10 A (fuse; contact ~11 A) | **3.2 A over** | none |
| LTC4417 FET path | banana 2 FETs per side; PCIe / Molex 1 per side | PCIe/Molex at 13.2 A: ~1 W per FET, +40-50 K | |

**What happens with every output at full load on the weakest input
(Molex):** VBUS draws >= 13.2 A (plus any 12 V DUT load) through the 10 A
ATO fuse F3 and one FET pair. Nothing limits it earlier: the 5 V outputs do
not brown out, and the LTC4417 only checks voltage. F3 carries 130-150 %
and opens after seconds to tens of minutes (ATO time-current curve), or the
PSU's 12 V OCP trips first. Either way **VBUS is lost and every output goes
off, the always-on Mimas boards, switch and fans included**; the Molex is
the lowest-priority input, so there is nothing to fall back to. On PCIe the
same load is within the 15 A fuse but over the 150 W connector spec; the
PSU's OCP on that cable is the real limit.

This does not fit, so it is reported rather than hidden (options, owner to
choose; see the open questions):

* **A (recommended now): host power budget.** U11 P1.1 now reads /VALID1,
  so the supervisor knows whether the banana input (the only one with the
  full budget) is selected. On PCIe or Molex it enables at most a budgeted
  number of 5 V outputs (e.g. Molex: one 5 V output at full load plus
  ~3 A of 12 V DUTs; PCIe: two). Real loads (K325T ~3 A) are well below
  5 A, so typical setups fit.
* **B:** run a full rack from the banana input (a 12 V 20 A supply).
* **C (hardware):** a second PCIe 8-pin input in parallel with the first
  (two cables from the PSU, 25 A), an input-stage change.
* **D:** lower the output ILIM where 5 A is not needed (e.g. 3.5 A on
  DUT5-7, 6 A only on the K325T): saves 4.4 A of worst case.

### Control and status

* **DUT5-7** (unchanged selection): the shield's CTRL5-7 drive the 12 V or
  the 5 V output of their channel through **JP5-JP7** (1x3 header + shunt;
  1-2 = 12 V, 2-3 = 5 V, no shunt = both off, fail-safe). The 5 V chain's
  control net EN5Vn (20 k pull-down, by the selector) switches both its
  input eFuse and its buck, so a channel set to 12 V has its buck
  unpowered. Move a shunt only with the channel off. Shunts are loose
  parts (C100114), fitted at box assembly.
* **K325T outlet J64**: U11 **P1.5** -> 1 k -> K5V_EN (20 k pull-down: off
  while P1.5 is an input, i.e. after every expander reset); **P1.6** =
  ~FLTK (both K eFuses, 10 k pull-up); **P1.7** = K5V_PG (OUT5VK through
  10 k / 20 k: 3.4 V at 5.1 V, high above ~3.5 V, 4.0 V at the OVLO).
* **On:** VIN5Vx ramps (~2 V/ms); the buck starts at ~4.2 V input and
  soft-starts in 1.8 ms; PG releases, the output eFuse ramps OUT5Vx at
  1.0 V/ms; the green LED by the connector lights.
* **Off:** the control net goes low: the buck stops at once and pulls PG
  low, which opens the output eFuse within microseconds; the input eFuse
  opens and the buck's input decays. Only the LED and 1 uF remain on the
  output side.
* **Faults:** both eFuses' /FLT wire-OR onto /FLTn (channels 5-7: the
  10 k pull-up in the 12 V cell; only one output of a channel can be
  enabled, so /FLTn means "channel n faulted" either way) or ~FLTK. Both
  are auto-retry parts: a short pulses /FLT roughly every 110 ms; the host
  should switch the channel off after a few retries. A buck that never
  reaches regulation shows as "on but not live": for the K325T P1.5 high
  with P1.7 low; for DUT5-7 no direct readback beyond EN5Vn (P1.2-1.4).
* **Back-feed:** the TPS25970A has one FET, so a DUT powered from elsewhere
  (e.g. USB) can back-feed B5Vx through its body diode while the output is
  off. That only charges the buck's output caps and dividers; harmless
  (see the open questions).

### TCA9535 U11 (0x24): pins and register-level use

| Pin | Dir | Signal | Meaning |
|---|---|---|---|
| P0.0-P0.7 | in | /FLT0-7 | DUT0-7 fault, low = fault (5-7: the 12 V eFuse or either 5 V chain eFuse) |
| P1.0 | in | /FLT_AON | always-on eFuse fault |
| **P1.1** | in | **/VALID1** | **low = banana input selected** (full 12 V budget); high = PCIe or Molex (round 16; was 5V_PRESENT) |
| P1.2-P1.4 | in | EN5V5-7 | channel 5-7 on and set to 5 V |
| **P1.5** | **out** | K5V_CTRL -> K5V_EN | **K325T outlet on** (1 = on) |
| **P1.6** | in | ~FLTK | K325T input or output eFuse fault, low = fault |
| **P1.7** | in | K5V_PG | K325T outlet live (OUT5VK above ~3.5 V) |

Registers (command byte, then data; 7-bit address 0x24): 00h/01h Input Port
0/1 (read), 02h/03h Output Port 0/1 (default FFh), 04h/05h Polarity
Inversion (default 00h), 06h/07h Configuration (1 = input, default FFh).

* **Initialise (every time the host connects, and whenever 07h reads back
  FFh):** write **03h <- DFh first** (P1.5 output latch = 0; the default FFh
  would switch the outlet on the moment the pin becomes an output), then
  **07h <- DFh** (P1.5 output, everything else stays an input). Port 0 is
  never written.
* **Outlet on:** 03h <- FFh. **Off:** 03h <- DFh (only bit 5 matters).
* **Status:** read 00h (bit n = /FLTn) and 01h: bit 0 /FLT_AON, bit 1
  /VALID1 (0 = banana), bits 2-4 EN5V5-7, bit 5 the P1.5 pin as driven,
  bit 6 /FLTK, bit 7 K5V_PG. Healthy and on: 01h bits 7..5 = 1 1 1.
  Commanded on with bit 7 low for more than ~50 ms, or bit 6 low: fault.
* **/INT:** any input change pulls /INT (J5 pin 5, shared with the fan
  controllers and TMP75) low until the input ports are read; read 00h and
  01h in the /INT handler. A change of the selected input (bit 1) also
  interrupts: re-check the 5 V budget then.
* **Keep-alive:** a TCA9535 power-on reset (master switch cycled, VBUS
  brown-out) silently turns the outlet off (config back to FFh). Reading 07h
  in the fan keep-alive loop (every ~2 s) and re-initialising on FFh
  restores the host's intended state.

Host control needs a supervisor change: the shield's I2C master today only
runs the shield expanders. To be done with the fan control (follow-up).

### Layout

* **Four columns** in the rear-right corner, 14.4 mm wide at 14.7 mm pitch
  (x 170-228.3, y 1-62.7): DUT5, DUT6, DUT7, K325T from the left. Rear to
  front in each: the JST VH header on the edge (pin 1 at x 172.4 / 187.1 /
  201.8 / 216.5, y 7.5; J64 clears H5), the OUT5Vx pour with clamp, LED
  and output cap, the output eFuse (OUT north, IN south), the B5Vx pour
  with the eFuse passives, 4 x 22 uF and the inductor's north pad, a small
  SW5Vx pour from the inductor's south pad to the buck's SW pin, the buck
  (rotated 180: SW north, VIN west, FB/MODE/PG east, its FB divider and
  MODE resistor beside it) and the VIN5Vx pour with the input caps.
  Route the SW node short, keep FB away from it, GND vias under PGND
  (TPS5683x layout section).
* **Input eFuses U65-U68** on the main VBUS pour (x 111-135, y 43-51),
  each OUT into a small F.Cu VIN5Vx island, then a **B.Cu strip** per chain
  (2 mm, y 52.6-62.4, ~3 A each) to its column, with vias at both ends.
  The strips cut the B.Cu GND plane: stitch GND around them when routing.
* The fan block moved 4 mm forward (rows at y 64 + 17 k, 17 mm pitch); the
  always-on pour reaches it down a corridor at x 146-169.3. The U11 address
  straps R5/R7/R8 moved to y 71 (off the input eFuse islands).
* The board outline, the mounting holes and the connectors the case reads
  (J10-J17, J50-J54) did not move; `hardware/mega-kvm-case` rebuilt: rack
  "Conflicts / problems: none" (outputs not committed: only PNG/file order
  changed).

### 5 V DUT outputs: open questions

Defaults taken in round 16 (veto-able): TPS56837 (8 A) rather than the
TPS56637 (6 A); a TPS259470A input eFuse per buck; output ILIM 6.03 A;
5.10 V set point; OVLO 5.90 V; output eFuse EN from the buck's PG; U11 P1.1
= /VALID1; J64 (VH) replaces J70; fan rows moved 4 mm.

1. **Input budget** (see the table): all four 5 V outputs at 5 A plus the
   always-on group exceed the Molex input by 3.2 A and the PCIe spec by
   0.7 A. Rec: **A** (host budget from P1.1 /VALID1) now, plus B for heavy
   racks. Alt: C (second PCIe input, hardware) or D (lower ILIMs on
   DUT5-7). Reply "5V budget: A" / "C" / "D".
2. **Set point 5.10 V** (offsets ~0.1-0.15 V of eFuse and lead drop at
   5 A). Rec: keep. Alt: 4.99 V (R_FBT 73.2 k). Reply "5V: 5.1" / "5.0".
3. **Reverse current:** the TPS25970A blocks no reverse current; a DUT
   powered from elsewhere back-feeds the buck output through it while off
   (harmless). Rec: accept. Alt: TPS259470A as the output eFuse (true
   reverse blocking, but 5.5 A max ILIM, i.e. ~5 A outputs with no margin).
4. **Shunt default at assembly:** 1-2 (12 V) on JP5-JP7. Rec: yes.
5. **Rear lead holes:** the case has 8 DUT holes plus one extra (the K325T
   lead), enough for one lead per channel. Its label still says "6V"
   (`ITEMS['dut_power']['extra'] = ['6V']` in `hardware/mega-kvm-case/config.py`).
   Rec: case agent renames it to `['K325T']` (or `['5V']`); three more holes
   only if both leads of channels 5-7 stay plugged in.
6. **Heat:** ~7 W in the corner at 4 x 5 A. Rec: measure on the bench with
   the fans running; no change now.
7. **Large DUT input capacitance:** D-CAP3 is specified up to 10 x 22 uF;
   a DUT's bulk electrolytic sits behind the eFuse and 0.5 m of lead
   (decoupling it). Rec: check the K325T's start-up and load steps on the
   bench.
8. **Inductor stock:** jlcsearch shows no stock figure for FXL1040-3R3-M
   (C167229) or MWSA1004S-3R3MT (C408483). Rec: confirm at order time;
   both share the footprint.

## Fans, I2C and temperature (issue 0052)

### What is on the main board

* **8 x 4-pin PWM headers** J30-J37 (Molex 47053-1000; 1 GND, 2 +12 V,
  3 TACH, 4 PWM). FAN0-1: the two 120 mm fans on the KVM front panel.
  FAN2-4: shelf fan plate A. FAN5-7: shelf fan plate B (long leads through
  the cable loops). They are fed from the **always-on group** (AON12), so the
  master rocker still switches them.
* **Per-header protection: BSP452** smart high-side switch (SOT-223). Its
  IN is tied on through 10 k from AON12.
* **PWM:** each EMC2302 PWM output drives a **2N7002 inverter**: gate with a
  100 k pull-down, drain on the fan's PWM pin with a 4.7 k pull-up to 3.3 V
  (fans have their own pull-up as well). FET off = fan PWM high = 100 %.
* **Tach:** 10 k pull-up to 3.3 V, 1 k in series into the EMC2302 TACH pin.
  The pull-up goes to the controller's own 3.3 V rail, so the datasheet rule
  "pull-up no higher than 3.6 V while the part is unpowered" holds.
* **Controllers: 4 x EMC2302-1** (2 fans each: fans 2m and 2m+1 on
  controller m) behind a **TCA9548A** I2C switch (channel m = controller m,
  4.7 k pull-ups on each used channel). Every ALERT (EMC2302, TMP75)
  wire-ORs onto /INT (J5 pin 5, R12 10 k pull-up).
* **Temperature (round 12): one TMP75 at 0x48**, on the VS copper between
  the banana FET columns and the PCIe pair, ~50 mm in front of the eFuse
  row. With the inputs on the same board one sensor is enough: the input
  FETs are the only multi-watt heat source (2-3.5 W at 20-25 A); the eFuses
  dissipate ~1 W each only at a full 5 A and have their own thermal
  shutdown, and they share the same 2 oz copper and air. The second sensor
  (0x49) and the J6/J8 cable are gone.

### Why these parts

**Controller.** Requirements: 25 kHz PWM, at least 3 independent channels
(better one per fan), tach on every fan, pad-free, JLC/LCSC stock, a free
address. Checked on LCSC/JLC (jlcsearch) on 2026-11-27:

| Part | Fans (PWM/tach) | Package | LCSC stock | Verdict |
|---|---|---|---|---|
| Microchip EMC2301 | 1/1 | MSOP-8 | C148036, ~2k | pad-free, but one fan and a fixed 0x2F |
| **Microchip EMC2302-1 / -2** | 2/2 | **MSOP-10, no pad** | C626969: 217 / C626970: 55 | **chosen (4 x -1)**; fixed 0x2E / 0x2F |
| Microchip EMC2303 / EMC2305 | 3 / 5 | QFN-12/16 with EP | 1 / 21 | exposed pad: out |
| Maxim MAX31790 | 6/6 | TQFN-28 with EP | 250 | exposed pad: out |
| onsemi ADT7473 / ADT7470 | 3/4, 4/4 | QSOP-16 | 26 / none | too few tachs, no stock |
| TI AMC6821 | 1/1 | SSOP-16 | 146 | one fan per $2.82 part |
| 8-bit MCU (CH32V003 etc.) | any | TSSOP/SOP | plenty | firmware to write and maintain: last resort, not needed |

No pad-free part covers 8 fans with 8 tachs. Four 2-channel EMC2302s do.
They have no address pins (0x2E for -1, 0x2F for -2), so a TCA9548A gives
each its own downstream bus. All four are the -1 variant, which has the
better stock. Result: **one PWM and one tach per fan**, 8 independent
channels. The "3 groups" requirement (KVM pair, plate A, plate B) is met by
writing the same duty to a group's fans.

Datasheet: Microchip DS20006532A (EMC2301/2/3/5). 26 kHz default PWM base
(within the Intel 21-28 kHz window), 0.5 % RPM accuracy, VDD 3.0-3.6 V,
TACH/SMBus pins 5 V tolerant, MSOP-10 with no exposed pad (only the QFN
variants have one).

**Power-on and failure behaviour (fans on).** The EMC2302 powers up with
Fan Setting = 00h, open-drain output and normal polarity: the pin sinks,
the 2N7002 gate stays low, the FET is off, and the fan sees PWM high =
**100 %**. The same happens when the 3.3 V is missing, the controller is
dead or missing, or the mux is stuck. The EMC2302's own watchdog (4 s
without SMBus access after power-up, or all the time if WD_EN is set)
drives "full scale". With the inverted polarity the host sets, plus the
hardware inverter, that is again 100 %. So the safe fixed duty is **100 %**
(loud but safe) until the host programs a curve. The fans spin up at full
speed for a moment at every master-on, as in a PC. (Only the QFN
EMC2303/5 can strap a lower default speed with resistors.)

### Register-level usage (host or FPGA)

I2C addresses on the shield bus (7-bit):

| Address | Device | Where |
|---|---|---|
| 0x20, 0x22 | TCA6424A expanders | shield |
| 0x24 | TCA9535 U11 (fitted since 0055 round 15; K325T outlet control, faults, selected input) | power main board; pins and registers in "5 V DUT outputs" |
| 0x25, 0x26 | expanders | front panel |
| 0x27 / 0x3F | PCF8574(A) LCD backpack | front panel |
| 0x48 | TMP75, input FETs (between FETs and eFuses) | power board |
| 0x70 | TCA9548A I2C switch | power main board |
| 0x2E | 4 x EMC2302-1 behind the switch (channel m = controller m) | power main board; visible only while its channel is selected |

**Select a controller:** write one byte to 0x70: `1 << m` (m = 0..3);
write 00h to deselect all. Then talk to 0x2E. Fan `f` (0..7) is on
controller `m = f / 2`, channel `f % 2 + 1` (registers 3xh for channel 1,
4xh for channel 2).

**Initialise each controller** (after selecting it):

| Reg | Write | Meaning |
|---|---|---|
| 2Bh PWM Output Config | 03h | PWM1/PWM2 push-pull (they drive the 2N7002 gates) |
| 2Ah PWM Polarity Config | 03h | both inverted, because the 2N7002 inverts again |
| 2Dh PWM BaseF123 | 00h (default) | 26 kHz base |
| 31h / 41h PWM Divide | 01h (default) | no division: 26 kHz at the fan |
| 32h / 42h Fan Configuration 1 | 2Bh (default) | direct-setting mode (ENAG = 0); RANGE 01 = 1000 rpm minimum, tach multiplier 2; 5 edges (2-pole fan) |
| 20h Configuration | 60h | DIS_TO stays 1 (plain I2C, no SMBus timeout); **WD_EN = 1**: if the host stops touching this controller for 4 s, it drives its fans to 100 % |
| 29h Fan Interrupt Enable | 03h | stall, spin-up and drive-fail of both fans assert ALERT (/INT) |

Writing a Fan Setting register ends the one-shot power-up watchdog, so
WD_EN is set to keep the 4 s watchdog as a continuous dead-host failsafe.
The software lock (EFh) is not needed.

**Set a duty:** Fan Setting 30h (channel 1) / 40h (channel 2) = 00h..FFh
for 0..100 %. Many fans stop below ~20 %, some at 0 %.

**Read speed:** TACH Reading high byte 3Eh / 4Eh (count bits 12:5) first,
then the low byte 3Fh / 4Fh (count bits 4:0 in bits 7:3; reading the high
byte latches the low). `count = (hi << 5) | (lo >> 3)`,
`rpm = 3932160 * 2 / count` with the default RANGE (multiplier 2). Count
1FFFh (FFh, F8h) means stopped or no tach.

**Status:** Fan Status 24h (bit 7 WATCH = watchdog fired, bit 2 DVFAIL,
bit 1 FNSPIN, bit 0 FNSTL); Fan Stall Status 25h, Spin Status 26h, Drive
Fail Status 27h (bit 0 = channel 1, bit 1 = channel 2). Read them to clear
them once the condition has gone; that releases ALERT. Product ID FDh = 36h
(EMC2302), Manufacturer ID FEh = 5Dh: a presence check per channel.

**Keep-alive:** with WD_EN set, read each controller (the tach, say) at
least every 2 s. If the host or FPGA stops, all fans reach 100 % within 4 s.

**TMP75 (0x48):** temperature register 00h, two bytes, MSB first:
`t = (int16)(b0 << 8 | b1) / 256.0` deg C. Configuration 01h (default 00h:
comparator mode, ALERT active low, 9-bit; write 60h for 12-bit). T_LOW 02h /
T_HIGH 03h default to 75 / 80 deg C: ALERT pulls /INT low above T_HIGH until
the temperature falls below T_LOW. Suggested host policy: ramp the fans
with the hotter sensor from ~40 deg C, report both temperatures in the
heartbeat, and cut DUT power (CTRL lines) above ~85 deg C at the input FETs.

### Per-header protection: eFuse or PTC

Owner: "if eFuses are cheap, why not? Otherwise resettable fuses".

* **Small 12 V eFuses for 0.5-1 A** (TI TPS2595x/TPS25947x, Toshiba
  TCKE8xx and similar) come in WSON/QFN with exposed or hidden pads, or the
  0.45 mm RPW package. None at this voltage is in SOT/SOIC with JLC stock.
* The leaded equivalent is a **smart high-side switch**. Stocked at LCSC:
  Infineon **BSP452** (SOT-223, C58074, 24k in stock, 160 mOhm, current
  limit 0.7 A min / 1.5 A typ / 2.4 A max, 5-34 V, thermal shutdown with
  auto-restart), ITS4141N (SOT-223, C538473, 1.7k, 200 mOhm, 12-45 V),
  ITS4140N (C454920, 1 Ohm). The BSP452 is the best stocked and carries a
  120 mm fan (0.1-0.3 A) with margin.
* **PTC fallback:** 0.5 A hold / 1 A trip, 1206, 30 V, e.g. JK-nSMD050-30
  (C720075, 435k in stock, $0.03).

| | BSP452 | 0.5 A PTC |
|---|---|---|
| Cost per header | $1.53 (1-9), $1.26 (10+), $0.95 (100+) | $0.03 |
| Per board (8 headers) | ~$10-12 at prototype quantities | ~$0.25 |
| Hard short on a fan lead | limited to <= 2.4 A within microseconds, then thermal cycling; the rest of the always-on group never notices | ~5 A (the always-on eFuse limit) until the PTC trips, tens of ms to seconds later: the always-on eFuse hits its limit and timer and **resets both Mimas boards and the switch** |
| Stalled fan | the fan's own locked-rotor protection; the switch stays on | same |

**Choice: BSP452.** About $1.30 per header buys isolation: a pinched lead
in a shelf's cable loop cannot take down the supervisors and the network.
With a PTC the fault is still cleared, but only after the always-on group
has dropped out. SOT-223 has a visible tab, not a hidden pad, so it meets
the owner's rule. If cost matters more, a 1206 PTC in place of the switch
is a small schematic and placement change.

### Things to measure

* **Master-on inrush of the always-on group** with all 8 fans and both
  Mimas boards. If it trips the 5 A limit (auto-retry would make it a
  restart loop), either raise the always-on limit (R182; the TPS259470 goes
  to 5.5 A), or feed the fan switches from VBUS instead of AON12. They keep
  their own limit; they would lose the 14.8 V OVLO, but the TVS clamps and
  the BSP452 turns off at 34 V.
* Fan PWM edges on the 1-2 m shelf leads at 26 kHz (the 4.7 k pull-up and
  the cable capacitance give a few microseconds of rise time; fine for the
  Intel spec, check on the scope).

## Current sensing on the DUT rails (study, round 13; not on the board yet)

The owner asked (round 13) what per-DUT current measurement would cost. This
is an estimate only; nothing is on the board yet.

### The eFuse already has a current monitor

The TPS259470's **ILM pin is both the current-limit setting and an analog
load-current monitor** (TI SLVSFC9C, section 7.3.6). The pin sources
I_MON = G_IMON x I_OUT into R_ILM, so the voltage across R_ILM follows the
load current:

* G_IMON = 182 uA/A typical, 165-200 uA/A min/max (datasheet table, 0.5 A to
  5.5 A, below the current limit). With R_ILM = 665 R: **V_ILM = 0.121 V/A**,
  i.e. 36 mV at 0.3 A, 121 mV at 1 A, 0.61 V at the 5 A limit. The limit
  itself trips when V_ILM reaches about 0.61 V (I_LIM = 3334 / R_ILM), and
  during the overcurrent blanking time it can reach about 2 x that (1.2 V).
* Accuracy (datasheet Fig. 6-16, over process and temperature): about
  -8/+9 % at 0.5 A, +-6 % at 1 A, +-5 % from 2 A up. Below 0.5 A it is
  not specified, and no zero-current offset is given: expect +-10-15 % at
  0.3 A until a bench check says otherwise. R_ILM (1 %) adds to that.
* A one-point calibration per channel (a known load, e.g. 1-2 A, stored by
  the host) removes most of each part's gain error. What is left is drift
  with temperature and the curve's shape: an estimated few % at load, more
  at 0.3 A.

**Rules for using the pin** (from the datasheet and how the pin works):

1. **At most 50 pF on the ILM pin** (TI note: "sensitive to capacitive
   loading"), so no filter capacitor directly on the pin and no long
   trace before an isolating resistor.
2. **Any DC load on ILM changes the current limit**: the pin voltage is what
   the limit comparator sees. A load R_L in parallel with R_ILM raises the
   limit by R_ILM / R_L. The ADC input must look like a high impedance.
3. **Recommended interface per channel:** 10 k (0603) right at the eFuse ILM
   pin, then the trace to the ADC, then 1 nF to GND at the ADC input. The pin
   then sees R_ILM in parallel with 10 k only for edges faster than about
   10 us, which lowers V_ILM by at most 6 % on fast steps (the limit is a
   little higher for a few microseconds). At DC it sees nothing but the ADC
   input impedance through 10 k. The 1 nF is far larger than the ADC's
   sampling capacitor (a few pF), so the switched-capacitor kickback is
   absorbed there and never reaches the eFuse.
4. **Same supply:** the ADC must be powered whenever the eFuses can be on.
   An unpowered ADC clamps its inputs to its VDD through the ESD diodes,
   which would pull current out of ILM and raise the limit. Powering it
   from the power board's own +3V3 (from VBUS, like the eFuses) does this.
   Do not power it from the shield.
5. Open ILM sets the limit near zero; ILM shorted to GND is detected as a
   fault. The 10 k series resistor keeps an ADC-side short from doing that.

### Options and cost

Prices and stock from JLCPCB's parts search on 2026-11-27 (1-9 / 100+
unit price). All parts are leaded, no exposed pad. "Extended" parts add
JLC's ~$3 loading fee per part type per order.

| Option | Parts (LCSC, stock) | Resolution at R_ILM = 665 R | Accuracy, idle 0.3-1 A / load 2-5 A | Area | Added cost per board |
|---|---|---|---|---|---|
| **A: 2 x ADS1115 on the ILM pins (recommended)** | 2 x TI ADS1115IDGSR, VSSOP-10, C37593 (72k), $1.22 / $0.82; 8 x 10 k C25804 + 8 x 1 nF C1588 (basic) | 16-bit, +-1.024 V range: 31 uV = **0.26 mA** per code | set by G_IMON: ~+-10-15 % / +-6 % raw; a few % after one-point calibration. The 10 k into the ADC's MOhm-class switched-capacitor input reads about 1 % low (a fixed gain error, calibrated out with the rest) | ~100 mm2 (2 x ~25 mm2 for the ICs with decoupling, 8 x ~6 mm2 for R and C) | **~$2.5 (1-9), ~$1.7 (100+)**, plus one extended fee |
| B: 1 x ADS7828 on the ILM pins | TI ADS7828E/2K5, TSSOP-16, C701649 (3.8k), $5.04 / $3.64; same R/C (C 10-100 nF for its larger SAR sampling capacitor) | 12-bit, internal 2.5 V: 0.61 mV = **5 mA** per code (60 codes at 0.3 A) | as A, plus +-1-2 codes (+-2-3 % at 0.3 A) | ~70 mm2 | ~$5.1 / ~$3.7, one extended fee |
| (C: ADS7830, 8-bit) | ADS7830IPWR C161747 (4.7k), $1.80 / $1.08 | 9.8 mV = **81 mA** per code (under 4 codes at 0.3 A) | too coarse at idle | ~70 mm2 | ~$1.9 / ~$1.2 |
| D: shunt + INA226 per rail | 8 x TI INA226AIDGSR, VSSOP-10, C49851 (37.7k), $0.67 / $0.41; 8 x 5 mOhm 1 % 2512 shunt RLM25FEER005 C185817 (31k), $0.053 / $0.042; 8 x 100 nF | 2.5 uV = **0.5 mA** per code; also reads each rail's voltage and power | offset <= 10 uV (2 mA): ~+-2 % at 0.3 A, ~+-1.1 % at load (shunt 1 % + gain 0.1 %), no calibration needed | ~500 mm2, and the shunts sit in each 5 A output path (output pours re-laid, Kelvin sense traces) | **~$5.9 / ~$3.7**, two extended fees; 125 mW and 25 mV lost per rail at 5 A |

INA219 (C138706, SOIC-8, $0.56 at 100+) costs more than the INA226 and is
less precise; INA3221 (3 channels) has an exposed pad (QFN-16-EP), so both
were left out. The 12-bit ADS1015 (C193969) costs more than the ADS1115.

**I2C:** ADS1115 addresses are 0x48-0x4B (ADDR to GND/VDD/SDA/SCL). 0x48 is
the TMP75, so use **0x49 (ADDR = VDD) and 0x4B (ADDR = SCL)**. Both are
clear of 0x20/0x22/0x24-0x27, 0x2E, 0x3F, 0x70. They could also go behind
the TCA9548A's spare channels 4-7. INA226s would take 0x40-0x47.

**Sampling:** each ADS1115 converts one of its four inputs at a time (8 to
860 samples/s). At 128 samples/s the host gets all 8 rails about 4 times
a second. That is plenty for idle / booting / busy / near-the-limit
decisions. For short spikes, the eFuse's own /FLT and limit already act.

**Recommendation:** option A. It costs about $2 per board, takes about
100 mm2 near the eFuses, puts nothing in the power path and uses a signal
the eFuses already produce. Its accuracy is set by the eFuse's monitor gain
(+-5-9 % raw, a few % after a one-point calibration per rail). That is
enough to tell an idle MEGA65 from a busy one or a fault. If per-DUT energy to
+-1-2 % is ever needed, option D (INA226 per rail) is the upgrade: about
$2-3.5 more per board, about 5 x the area, and a re-layout of the output
paths.

## Mechanical (one board, owner round 12)

* **One board, 230 x 138.5 mm**, lying flat at the **front of the KVM
  deck** (the 3RU unit is open-top). Origin = rear-left corner; the
  front edge is y = 138.5 mm.
  * Front strip (y 80-138.5): the input stage. Connectors on the front edge
    at the left (x 2-94, see "Inputs"), fuse holders behind them, then the
    TVS/divider chains, the input FET columns (y 81-103), the LTC4417 and
    soft start (x 64-92), the LED logic and master-switch passives (x 80-110).
  * Middle (y 24-80): VBUS pour, bulk caps, 3.3 V LDO, CTRL J3 / STATUS J4 /
    I2C J5 headers, the TCA9535 expander, the four 5 V buck input eFuses
    U65-U68 (round 16, x 111-135, y 43-51).
  * Rear edge (y 0-24): DUT0-7 screw terminals, MIMAS0/1 Mini-Fit, GS105
    barrel jack, then (0055 round 16) the four 5 V outputs J61-J64 (JST VH,
    x 170-223).
  * Right 60 mm, y 1-62.7 (round 16): the four 5 V buck columns (output
    eFuse, buck, inductor, caps per column); the input eFuses feed them over
    four B.Cu strips (y 52.6-62.4), which cut the B.Cu GND plane: stitch GND
    around them when routing.
  * Right 60 mm (x 170-230, y 64-130; moved forward for the 5 V outputs in
    0055 and rounds 15-16): the fan block (8 headers, 17 mm row pitch); fan
    controllers and mux at x 139-167, y 35-53.
* The DUT and always-on leads leave from the rear edge. The front edge
  should sit a few cm behind the front panel, with clear space above it for
  the PCIe/Molex plugs (vertical, ~35 mm with the cable bend) and the banana
  plugs; the case agent places it.
* The master rocker stays on the front panel, wired to J54 (JST XH 3-pin).
* No front-panel cut-outs for power any more; no 12 AWG link and no lugs.
* Mounting: eight M3 holes (H1-H8), corners plus the old 80 mm-board
  corners and a hole beside the rocker connector.
* The separate input board (v0.3, 126 x 64 mm, and the earlier 1RU
  197 x 34 mm strip) is legacy.

## Mechanical (superseded 1RU notes, kept for history)

* The input board stands vertically behind a panel. It is the rear panel per owner round
  4, but the case fit check (`hardware/mega-kvm-case/out/fit-report.md`) has no room on
  the rear beside the two DUT bays, so it may go on the right side wall. The F side
  faces out: banana pair (19 mm pitch), PCIe and Molex headers, three LEDs.
  The B side faces in: fuse holders (blade fuses replaceable with the lid
  off), TVS, FETs, LTC4417, lugs, master-switch connector.
* **Outline v0.2: 197 x 34 mm** (was 150 x 40, which hit the lid by 1.55 mm:
  the 1RU interior is 38.45 mm with a 3 mm floor and a 3 mm lid). Every part, connector
  bodies included, stays inside the 34 mm band. That leaves 4.45 mm for a
  slot or standoffs. Left to right: connectors (x 2-83) | fuse column |
  TVS + diode-OR | UV/OV dividers | FETs + LTC4417 | soft start | M4 lugs.
  The LM74700 fallback uses the same outline and connector positions; it
  has more small parts, but they fit the same 34 mm band.
* **Narrow variant (concept, not drawn):** if the inputs must sit on the
  rear next to the DUT bays (about 54 mm free), a **48 x 34 mm connector-only
  board** fits. It holds the banana pair stacked vertically (x 2-14), the PCIe
  header turned 90 degrees (about 12 x 19 mm) and the Molex header turned 90 degrees
  (about 9 x 22 mm): about 42 mm of connectors. The fuse holders, TVS, FETs
  and LTC4417 do not fit behind it. They would move onto the main board
  (about 60 x 34 mm of extra area), fed by three raw input pairs (V1/V2/V3 +
  GND, 12 AWG for the banana path) from the connector board. Say if you want
  it and I will draw it; the electrical design does not change.
* The main board lies flat near the rear. Its DUT terminals and the always-on connectors
  are on the rear edge, and the control/status/I2C headers and VBUS lugs on
  the front edge.
* (v0.2) Two M3 holes on the input board, four on the main board.

## Owner answers (round 5) and remaining questions

Answered: one control cable from the master shield; 1x11 order adopted;
screw terminals (+/-) per DUT; no hand-fitting (LTC4417 through JLC
sourcing, stocked fallback designed); soft start added; 5 A limits kept
(665 R; 750 R would keep UL 2367 recognition at 4.45 A); Mimas feed on Mini-Fit Jr
2-pin.

Still open:
0. (0055) See "5 V DUT outputs: open questions" (round 16: input budget,
   set point, reverse current, case label, heat).
1. Shield 12 V input: the shield must fit the Mini-Fit Jr 2-pin mating
   header (owner says it matches; record the part on the shield BOM).
2. Gate slew values RS/CS (R513/R523/R533, C511-C513 here; C12/C22/C32 on
   the fallback): set on the bench (see "Soft start and gate drive").
3. ~~LTC4417 pinout and UV/OV/HYS~~: checked in round 13 (see "LTC4417
   datasheet check").
4. (0052) BSP452 per fan header (default) or a 0.5 A PTC (saves ~$10 per
   board, but a shorted fan lead then resets the Mimas group).
5. (0052) Measure the master-on inrush of the always-on group with 8 fans
   at 100 % and both Mimas boards (see "Things to measure").
6. (round 12) Banana sockets: PCB-mount 24 A parts (24.243.1/.2,
   C7437321/C7437322) are the stocked choice. **Owner round 13: a 25 A
   fuse with the 24 A sockets is fine** (not a commercial product; 1 A is
   within tolerance), so F1 stays 25 A. Still check their pin pattern
   against the generic `Banana_Jack_1Pin` footprint before fab.

## Not yet done

* Routing (only placement and polygons). The TI RPW0010A land pattern and the Molex
  8981 footprint were drawn from datasheet text and catalogue dimensions, the
  RPA0010A (TPS56837, round 16) from TI's example board layout:
  **check all three against the drawings before fab**.
* Fallback (LM74700) input stage: legacy schematic only; it would have to be
  ported into the one board if the LTC4417 cannot be sourced.
* The CPL CSVs in `out/` come from unrouted boards: for review and costing
  only.
* The MSOP-10 land pattern for the EMC2302 uses 0.28 mm pads (KiCad's
  0.35 mm pads leave 0.15 mm gaps, below the 0.2 mm 2 oz clearance): check
  against the Microchip drawing before fab.
