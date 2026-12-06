# MEGA-KVM link-board shield and keyboard sub-board (rev A draft)

Issue 0045 (owner rounds 1-7), ADR 0007 (links between boards), pin plan
`docs/hardware/shield-pinplan.md` v1 (issue 0049). KiCad projects:
`hardware/mega-kvm-shield/` (shield) and `hardware/mega-kvm-shield/kbd-sub/`
(keyboard sub-board, two per Mimas).

Status: **schematics complete (ERC 0 on both), parts placed, keyboard
sub-board routed, shield partly routed** (2026-12-06: everything whose
footprints are settled; the header HDMI inputs, the expanders and the 5 V
buck are not routed yet, see "Routing"). DRC: 0 errors on both boards;
what remains is silkscreen warnings and, on the shield, the deliberately
unrouted nets. Not ready for fab: see "Before fab" and "Open choices".

## How the projects are built

The KiCad files are **generated**. Edit the scripts, not the schematic.

| File | What |
|---|---|
| `scripts/design.py` | the circuit as data (both boards): header pin plan, every part (symbol, footprint, LCSC number, pin -> net), `board` = shield or kbd |
| `scripts/geometry.py` | the mechanical numbers both boards share: rear-edge slots, sub-board position, stack heights |
| `scripts/gen_sch.py` | both schematics, `lib/shield.kicad_sym`, netlists and JLCPCB BOMs (`out/`, `kbd-sub/out/`) |
| `scripts/gen_fp.py` | `lib/shield.pretty/Mimas_Header_Socket_2x40` (pads `A1..A40`, `B1..B40`) |
| `scripts/gen_pcb.py`, `gen_kbd_pcb.py` | the two boards (run inside the KiCad flatpak, they use pcbnew) |
| `scripts/route.py` | autorouting round trip (Specctra DSN -> Freerouting -> tracks file), see "Routing" |
| `scripts/unrouted.py` | DRC report -> unconnected items by net group; lists any that do not involve a deliberately unrouted part |
| `tracks-shield.json`, `kbd-sub/tracks-kbd.json` | the stored routing (tracks and vias, board mm), applied by the generators |
| `Makefile` | `make` = schematics + boards + ERC + DRC + exports; `make route` = reroute both boards |

Outputs:
* `out/`: `mega-kvm-shield-schematic.pdf`, `-top.png`, `-bottom.png`, `-3d.png`,
  `-top.svg` (outline, silkscreen and the Mimas outline on User.Drawings),
  `bom-jlcpcb.csv`, `erc.rpt`, `drc.rpt`.
* `kbd-sub/out/`: `mega-kvm-kbdsub-schematic.pdf`, `-top.png`, `-3d.png`, BOM and reports.

The routing is stored in the tracks files and re-applied by the generators,
so `make` keeps the boards routed. If a board is ever routed or edited by
hand in KiCad, stop regenerating that board (`make sch erc` is still safe,
but `gen_pcb.py` would overwrite the hand work).

## Routing (2026-12-06, issue 0045)

**How to re-run.** `make route` in `hardware/mega-kvm-shield`: regenerates
both boards without stored tracks (`NO_TRACKS=1`), exports
`route/<board>.dsn` (`scripts/route.py export`), runs Freerouting 2.5.0
headless (the jar pinned by the top-level Makefile in
`tools/dl/freerouting/`; `FREEROUTING_JAR=` overrides), imports the
session into `tracks-shield.json` / `kbd-sub/tracks-kbd.json`
(`route.py import`) and runs `make pcb erc drc`. Then `make export`, and
check `python3 scripts/unrouted.py out/drc.rpt out/netlist.json` (it must
report 0 items "not involving an excluded part"). The optimizer is off
(`-mt 0`): its multi-threaded pass crashed the JVM on the shield. Delete a
tracks file to get that board unrouted. After a placement change, rerun
`make route` (stale tracks show up as DRC errors). A run takes about a
minute.

What the export does to the DSN: the inner layers become power planes (no
signals on In1/In2); pins of parts that are not routed yet
(`route.EXCLUDED_CLUSTERS`: the HDMI1-3 receptacles and clusters, EXP,
BUCK) are taken out of their nets, so a net left with fewer than two pins
is not routed and the others are routed only between the settled parts;
the User.1 areas become keepouts for tracks and vias; the generator's 12 V
tracks are protected; router clearance 0.2 mm (board rule 0.127), +12V 1.0
mm wide. `gen_pcb.py` itself adds a stub + via to the plane for every
GND/+3V3 SMD pad of a routed part (Freerouting does not connect SMD pads to
planes), and connects the JB1 GND pins solidly to In1 (the escape vias
around them left a single thermal spoke).

**Keyboard sub-board**: fully routed (2 layers, GND as tracks plus the
B.Cu pour), 0 unconnected.

**Shield, routed**: DUT0-3 JTAG/UART (Mimas socket -> 47 ohm -> JB1, VIO
pull-down), the DUT keyboard lines to the sub-board link sockets J9/J10 and
their KB-sense pull-downs, the physical keyboard J13 (33 ohm, polyfuse,
JTAGEN pull-down), the neighbour UART J14 (from P12 row 23 down the front
lane x < 30 to the P13 overhang), I2C header J12 <-> P12 row 25, the 12 V
input (J1, D1, C1, C2, rows 1-2 of both sockets) and the plane fan-out.
JTAG runs straight along the overhangs from the socket pins to the JB1s
(the DUT0/DUT1 TAP pins are rows 4-7 at the front end of the sockets, so
those runs are about 90 mm whatever the routing).

**Shield, not routed (by design)**: 391 unconnected items (2026-12-06), all
involving a deliberately unrouted part: HDMI1/2/3 nets 153 (TMDS, DDC, HPD,
5 V, terminations, ESD), GND 91 and +3V3 66 (pins of the HDMI, expander and
buck parts), expander straps / PWR_CTL / PRESENT / INT / RESET 55, DUT VIO
and KB sense to expander B 8, I2C to the expanders and pull-ups 6, +12V and
+5V at the buck 8, BUCK_SW/BST 3, PK_JTAGEN to expander B 1. J11 (power
control) carries only expander nets, so only its GND pin is connected; J12
pin 2 (+5 V) waits for the buck.

**Reserved areas** (drawn by `gen_pcb.py`; User.1 = keepout for the router,
User.2 = planned corridors, information only):

| Layer | Area (Mimas mm) | For |
|---|---|---|
| User.1 | x 30-120, y 5.3-84.7 (the Mimas interior behind the front lane) | header HDMI receptacles + clusters, TMDS fan-out from P13 rows 8-28 and P12 rows 12-19, DDC/HPD, expanders A/B and their straps |
| User.1 | x 69-84, y 113.5-139.8 | AP63205 buck and passives |
| User.2 | P13 rows 10-25 (x 31-74 at y 5.3) -> x 100, y 12-61 | TMDS DUT1/DUT2 to HDMI1/HDMI2 |
| User.2 | P12 rows 12-19 (x 36-58 at y 84.7) -> x 100, y 62-83 | TMDS DUT3 to HDMI3 |

So no routed track or via sits between the header TMDS pins and the
receptacles on any layer, and the TMDS pairs can run on F.Cu over unbroken
In1 GND. Notes for whoever routes them:
* the expander column (x 71-80, y 41-82) sits across the HDMI3 corridor and
  beside the HDMI2 one; moving it towards the front (x 30-60) would free
  both;
* P13's A row is the outer edge: A-row TMDS pins leave between the B-row
  pads (0.84 mm gap) towards the receptacles, not downwards (the routed
  DUT1/DUT2 keyboard lines leave rows 16, 17 and 22 downwards);
* P12 rows 12-19 escape towards the Mimas interior (-y): the routed P12
  nets leave towards +y, or (neighbour UART, 12 V) into the front lane x < 30.

## Arrangement (owner rounds 5-7)

Seen from the rear panel (right = towards P12), per Mimas:

```
 shield level   | JB1 DUT2 | JB1 DUT1 | HDMI1  HDMI2  HDMI3 | JB1 DUT0 | JB1 DUT3 |
 Mimas level    | J5  DUT2 | J5  DUT1 | (mDP)  OUT     IN   | J5  DUT0 | J5  DUT3 |
                |<- P13-side overhang ->|<---- Mimas 90 ---->|<- P12-side overhang ->|
```

* Each DUT is one column: its JB1 (JTAG + UART) on the shield at the panel
  edge, its J5 (keyboard) directly below on a keyboard sub-board. The JB1s
  sit beside the Mimas, next to the header pins that carry their signals
  (DUT0/DUT3 on P12, DUT1/DUT2 on P13), so the JTAG routes are short.
* The three header HDMI inputs sit on the shield above the Mimas, between
  its two rear mounting holes, above the Mimas's own HDMI OUT/IN and mDP.
  DUT0's video is the Mimas HDMI IN, below its column neighbour.
* Both J5 and JB1 are box headers with the MEGA65 pin numbering, so
  ordinary straight 12-way and 10-way IDC cables go to the MEGA65's JB1
  and J5.

### Width (owner question: two Mimas per unit)

| Layout | Per Mimas | Two Mimas |
|---|---|---|
| Single row on the shield edge: 4 x JB1 (24) + 4 x J5 (21.5) + 3 x HDMI (21), with no gaps and not counting the Mimas hole keep-outs | >= 245 mm | >= 490 mm: **does not fit** 430-445 mm, even with the GS105 in front of or behind the boards |
| Single row with the physical keyboard J5 on the rear edge too | >= 267 mm | >= 534 mm |
| **Chosen: two levels (JB1 on the shield, J5 on sub-boards), HDMIs above the Mimas** | **189.6 mm** (shield y -49.8 .. 139.8) | **~380 mm** + ~2 mm between the shields + walls (2 x 3 mm) = **~388 mm** |

So the two shields fit a 19-inch case (430-445 mm inside) with 40-55 mm to
spare. The GS105 sits **behind** the boards (owner round 8).

### Stack (z above the case floor, `geometry.py`, round 8)

| z (mm) | What |
|---|---|
| 0 | case floor |
| 3.0-4.6 | keyboard sub-boards (3 mm standoffs) |
| 4.6-13.6 | J5 headers (right-angle box header, 9.0 mm: Lian Xin XDFH-0259) |
| 5.5-7.1 | Mimas PCB (5.5 mm standoffs; 6.0-7.16 if the board is 1.16 mm thick as in the vendor STEP, see below) |
| 7.1-~13.2 | Mimas HDMI IN/OUT (6.1 mm), mDP (4.2 mm), 7-segment display (5.7 mm) |
| 7.1-21.2 | Mimas RJ45 magjack (14.1 mm): taller than the shield underside, so it sits in the cut-out |
| ~15.1-18.1 | JB1 pin tails under the shield (<= 3 mm): **1.5 mm clear of the J5 tops, no clipping** |
| 18.1-19.7 | shield: 8.5 mm sockets on the Mimas male headers; 11 mm 2x6 sockets on the sub-boards' standard 2x6 male headers (2.54 + 11 = 13.54 mm board gap) |
| 19.7-25.9 | header HDMI receptacles (Amphenol 10029449-111RLF, 6.18 mm; opening centre ~3.1-3.25 above the shield top) |
| 19.7-~28.7 | JB1 headers |

The connectors top out at about 29 mm, so 1RU (about 38.5 mm inside with
3 mm panels) has about 9 mm left for plugs and cable bends. `geometry.py`
asserts the sub-board stack height and the tail clearance.

The keyboard sub-board is **one identical design on both sides**: the
P13-side board is the P12-side board moved by -139.4 mm in y, with no
mirroring and no rotation. The J5 pin 1 orientation is therefore the same
on both sides. The generator checks that the shield's two underside
sockets line up pad-for-pad with the same board on each side (0.000 mm).

## Mechanics

Mimas coordinates: origin at the Mimas board's corner between the RJ45 edge
and the P13 edge, x towards the HDMI edge, y towards P12 (Numato V3
drawing). The numbers below were checked on 2026-11-27 against the
vendor 3D model (`docs/datasheets/MimasA7_3D_1.step`, git-ignored: board
drills and B-rep vertex bounding boxes; they live in
`scripts/geometry.py`). **Check them with calipers on a real board before fab**.

| Item | Position |
|---|---|
| Mimas board | 120 x 90 mm |
| Mimas PCB thickness | 1.6 assumed; **the STEP models 1.16** (measure). `geometry.MIMAS_PCB` switches the Mimas standoff between 5.5 and 6.0 mm so the shield stays level with the sub-board stack |
| Header row 1 centre | x = 10.465; row n at 10.465 + (n-1) x 2.54 (row 40 at 109.525) |
| P12 | column A y = 86.106, column B y = 88.646 (B on the outer edge) |
| P13 | column A y = 1.346, column B y = 3.886 (A on the outer edge) |
| Mimas holes (3.2 mm) | (5.0, 85.0), (115.0, 85.0), (5.0, 5.0), (115.0, 5.0) |
| Rear (HDMI) edge | x = 120: HDMI IN centre y 71.3 (63.2-79.4 with tabs), HDMI OUT 49.9 (41.8-58.0), both from x 110.8 and **flush with the edge** in the STEP (not 1.5 mm proud: check a board); mDP y 25.9-37.3 / 9.6-21.0, from x 107.3 |
| Front (RJ45) edge | x = 0: RJ45 magjack body x 0-21.8, y 60.7-76.7, 14.1 mm tall; USB-B x 0-16.6, y 39.6-53.9, 11.0 tall; S12 x 0-12.8, y 30.4-37.3, 13.5 tall; P2 y 24.8-28.1; DC jack x 0-14.5, y 13.4-22.4, 11.0 tall |
| 7-segment display | x 35.9-65.9, y 64.2-78.2, 5.7 mm tall (under the shield, 5.3 mm clear) |

**Shield** (120 x 189.6 mm, 4 layers: signals / GND / 3V3 / signals + 12 V):

* Rear-edge slots (`geometry.SLOTS`, Mimas y):

  | Slot | y |
  |---|---|
  | DUT3 JB1 | 114.8 .. 138.8 |
  | DUT0 JB1 | 90.6 .. 114.6 |
  | HDMI3 | 60.2 .. 81.2 |
  | HDMI2 | 38.6 .. 59.6 |
  | HDMI1 | 17.0 .. 38.0 |
  | DUT1 JB1 | -24.6 .. -0.6 |
  | DUT2 JB1 | -48.8 .. -24.8 |

  The header HDMI receptacle fronts stand about **1.0 mm** proud of the
  shield edge (Amphenol drawing: board edge 7.5 mm from the front shell
  legs, front face 3.52 mm ahead of the rear legs = 0.92-0.97 mm past the
  edge; the courtyard is what sits 1.54 mm proud); the box headers are
  about flush (front face ~0.3 mm past the KiCad outline).
* Cut-out x 0-18, y 12.4-78.0 so the RJ45, USB-B, power switch S12, P2
  jumper and DC jack stay reachable, **stepping out to x 23 over y
  59-78** for the RJ45 magjack body (x 21.8, 14.1 mm tall, above the
  11.04 mm shield underside). `geometry.py` asserts that every Mimas part
  taller than the shield underside lies inside the cut-out with >= 1 mm
  margin; the P12 VIN track on B.Cu steps around it.
* 8 x 3.2 mm holes: the 4 Mimas holes (11 mm standoffs between Mimas and shield) and 4 in the
  overhang corners (standoffs to the floor).
* Bottom side: only the two 2x40 Mimas sockets and the two 2x6 sub-board
  sockets.

**Keyboard sub-board** (34 x 47.8 mm, 2 layers, one design used twice):
x 86-120, y 90.8-138.6 for the P12-side board (`kbd-sub` coordinates); the
P13-side board is the same board moved by -139.4 mm in y. It sits on 3 mm
standoffs (3 holes) beside the Mimas, 2.5 mm lower than the Mimas,, under the shield overhang. Its two J5
headers are centred under the JB1 above them. A 2x6 male header goes up
into a 2x6 11 mm socket on the shield's underside. The generator checks
that the pads line up (0.000 mm error).

| Sub-board | Slot A (lower y) | Slot B |
|---|---|---|
| P12 side | DUT0 | DUT3 |
| P13 side | DUT2 | DUT1 |

## Connectors and pinouts

### DUT JTAG/UART (MEGA65 JB1 / TE0790 pinout), 2x6 right-angle box header, on the shield, x4

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | GND |
| 3 | UART from DUT (MEGA65 TX) | 4 | TCK |
| 5 | n.c. (3.3 V on a TE0790) | 6 | VIO (10 k to expander B, 100 k pull-down) |
| 7 | UART to DUT (MEGA65 RX) | 8 | TDO |
| 9 | n.c. | 10 | TDI |
| 11 | n.c. | 12 | TMS |

All six signals have 47 ohm series resistors right behind the header.

### DUT keyboard (MEGA65 J5 pinout), 2x5 right-angle box header, on the sub-boards, x4

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | 3.3 V from the DUT (sense: 10 k on the sub-board, 100 k pull-down on the shield) |
| 3-7 | n.c. (no keyboard JTAG on DUT ports) | 8 | KIO8 (clock from DUT) |
| 9 | KIO9 (LED data from DUT) | 10 | KIO10 (key data to DUT) |

47 ohm series resistors on the sub-board.

### Sub-board link (2x6, 2.54 mm)

1, 2, 11, 12 GND. 3-6: slot A KIO8, KIO9, KIO10, KB sense. 7-10: slot B
KIO8, KIO9, KIO10, KB sense.

### Physical keyboard (master), 2x5 right-angle box header, shield front edge

J5 pinout with keyboard JTAG:

| Pin | Signal |
|---|---|
| 1 | GND |
| 2 | 3.3 V supply (VADJ through a 0.5 A polyfuse) |
| 3 | JTAGEN (expander B P0.3, 100 k pull-down) |
| 4 | TMS |
| 5 | TCK |
| 6 | TDI |
| 7 | TDO |
| 8 | KIO8 |
| 9 | KIO9 |
| 10 | KIO10 |

All signals have 33 ohm series resistors.

The owner moved the physical keyboard connector to the rear panel (round 4).
It stays at the shield's front edge, and a short straight 10-way ribbon runs
to a rear-panel IDC feed-through. Putting it on the rear edge would add
another 22 mm column on every shield (see the width table), and only the
master board needs it.

### HDMI inputs (DUT1..DUT3), type-A right angle, on the shield above the Mimas

Per input:
* 8 x 49.9 ohm to +3V3 at the receptacle;
* 2 x TPD4E05U06 (flow-through ESD);
* a PCA9306 DDC level shifter: FPGA side 4.7 k to 3.3 V, source side 47 k
  to the source's +5 V, VREF2/EN from +5 V through 200 k;
* HPD: expander B output -> 2N7002 -> AO3401A from the source's +5 V ->
  1 k -> pin 19 (100 k pull-down);
* +5V sense: 10 k / 15 k divider to expander B;
* CEC and the utility pin are unconnected.

The lane-to-pair mapping follows the pin plan. Any P/N swaps made while
routing must be reported for the `INVERT` generic.

### 12 V in, Molex Mini-Fit Jr 2-pin (5566-02A vertical), shield front

1 = +12 V, 2 = GND, from the power board (0047). It feeds rows 1-2 (both
columns) of **both** headers, the Mimas VIN: that point is after the DC
jack diode and before P2/S12/polyfuse (power-path note in issue 0045).
Also on this input: an SMBJ15A TVS, 2 x 10 uF, and the 5 V buck.

### Power control, 1x11 pin header, pin 2 removed (key): master shield only

| Pin | Signal |
|---|---|
| 1 | GND |
| 2 | key (pin pulled) |
| 3-10 | PWR_CTL0..7: expander A P2.0-7, active high, 20 k pull-downs (off at reset) |
| 11 | PRESENT: the power board pulls it to 3.3 V through 10 k when powered; 100 k pull-down here; **high = present**; read on expander B P0.7 |

### I2C (front panel, issue 0050), 1x6 right-angle header

1 GND, 2 +5 V (AP63205 12 -> 5 V buck, 2 A), 3 +3V3, 4 SDA, 5 SCL, 6 INT
(expander B INT, open drain, 10 k pull-up). The bus has 2.2 k pull-ups to
3.3 V on the shield. The front-panel board (0050) carries its own PCA9306 level
shifter (owner round 8), so a 5 V or a 3.3 V LCD backpack works.

### Neighbour UART, 1x3 Dupont header (ADR 0007)

1 GND, 2 TX, 3 RX, with 100 ohm series resistors. No 12 V pass-through
(owner round 5): each Mimas gets its own 12 V lead from the power board.

## I2C expanders (as in the pin plan)

* **A: TCA6424A @0x22.**
  * P0 = revision straps (rev A = 0x01).
  * P1 = feature straps: b0 HDMI1, b1 power header, b2 HDMI2, b3 HDMI3,
    b4 DUT2 ports, b5 DUT3 ports, b6 neighbour UART, b7 reserved.
  * P2 = PWR_CTL0..7.
  * Each strap bit has a pull-up and a pull-down footprint, and only one is
    fitted (the other is DNP in the schematic and BOM).
* **B: TCA6416A @0x20** (drawn with the pin-compatible PCAL6416A symbol).
  * P0.0-2 HDMIn_HPD_EN, P0.3 PK_JTAGEN, P0.4-6 HDMIn_5V_SENSE, P0.7 PWRB_PRESENT.
  * P1.0-3 DUTn_VIO_SENSE, P1.4-7 DUTn_KB_SENSE.

## BOM / JLCPCB

`out/bom-jlcpcb.csv` and `kbd-sub/out/bom-jlcpcb.csv` (columns: Comment,
Designator, Footprint, LCSC Part #, MPN, Qty, Assembly; DNP straps left
out). No line is TBD. **Every LCSC number was checked against the JLCPCB
parts API on 2026-12-06** (part type and stock below; stock changes daily,
re-check before ordering). The LCSC numbers, MPNs and assembly class live in
`scripts/design.py`.

Assembly column: `SMT` = JLC SMT; `THT` = JLC through-hole (top side);
`HAND` = through-hole parts on the shield **underside** (the two Mimas
sockets and the two sub-board sockets): JLC hand-solders them or we fit
them. The power-control 1x11 header is fitted complete; pull pin 2 for
the key afterwards.

| Ref (shield) | Part | LCSC | MPN | JLC type | Stock 2026-12-06 | Assy |
|---|---|---|---|---|---|---|
| R (0402 1 %) | all values | C25105 33R, C25076 100R, C25120 49.9R, C11702 1k, C25879 2.2k, C25900 4.7k, C25744 10k, C25756 15k, C25765 20k, C25792 47k, C25741 100k, C25764 200k | UNI-ROYAL 0402WGF* | Basic | 1.1 M - 26 M | SMT |
| R 47R | 0402 1 % | C25118 | UNI-ROYAL 0402WGF470JTCE | Preferred ext. (no basic 47R) | 1.0 M | SMT |
| C 100n | 0402 16 V X7R | C1525 | Samsung CL05B104KO5NNNC | Basic | 34.9 M | SMT |
| C3 | 10 uF 0805 25 V | C15850 | Samsung CL21A106KAYNNNE | Basic | 9.2 M | SMT |
| C1, C2, C18 | 10 uF 1206 **50 V** (12 V rail) | C13585 | Samsung CL31A106KBHNNNE | Basic | 4.05 M | SMT |
| C21, C22 | 22 uF 0805 25 V | C45783 | Samsung CL21A226MAQNNNE | Basic | 4.38 M | SMT |
| Q1/3/5 | AO3401A | C15127 | AOS AO3401A | Basic | 1.32 M | SMT |
| Q2/4/6 | 2N7002 | C8545 | CJ 2N7002 | Basic | 5.29 M | SMT |
| D1 | SMBJ15A | C113988 | MDD SMBJ15A | Extended | 75 k | SMT |
| F1 | 0.5 A PTC 1206 | C70077 | TECHFUSE nSMD050-33V | Extended | 106 k | SMT |
| L1 | 4.7 uH, 4.5 A, 5.4x5.2 | C177246 | cjiang FXL0530-4R7-M | Extended | 539 k | SMT |
| U1/2/4/5/7/8 | TPD4E05U06DQAR | C138714 | TI | Extended | 32.7 k | SMT |
| U3/6/9 | PCA9306DCUR | C33196 | TI | Extended | 16.8 k | SMT |
| U10 | TCA6424ARGJR | C80692 | TI | Extended | 11.4 k | SMT |
| U11 | TCA6416APWR | C130203 | TI | Extended | **995** | SMT |
| U12 | AP63205WU-7 | C2071056 | Diodes | Extended | 26.4 k | SMT |
| J2-J4 | HDMI A receptacle, R/A | C427307 | Amphenol 10029449-111RLF | Extended | 4641 | SMT (pin-in-paste shell legs) |
| J5-J8 | 2x6 box header, R/A | C19193821 | Lian Xin XDFH-0259-2*6P | Extended | 4029 | THT |
| J13 | 2x5 box header, R/A (physical keyboard) | C19193820 | Lian Xin XDFH-0259-2*5P | Extended | 1580 | THT |
| J1 | Mini-Fit Jr 2-pin vertical | C234186 | Molex 39-28-1023 (5566-02A, no pegs) | Extended | 17.5 k | THT |
| J11 | 1x11 pin header | C42372503 | hanxia HX PZ2.54-1x11P ZZ | Extended | 959 | THT |
| J12 | 1x6 pin header R/A | C32713265 | hanxia HX PZ2.54-1x6P WZ | Extended | 7663 | THT |
| J14 | 1x3 pin header | C49257 | BOOMELE 2.54-1*3P | Extended | 393 k | THT |
| P1, P2 | 2x40 socket 8.5 mm = **2 x 2x20** butted | C5124634 (x2 each) | BOOMELE 2.54-2*20P | Extended | 5413 | HAND |
| J9, J10 | 2x6 socket, **11 mm** body | C2685105 | Liansheng FH-00285 | Extended | **301** | HAND |

| Ref (sub-board) | Part | LCSC | MPN | JLC type | Stock | Assy |
|---|---|---|---|---|---|---|
| J1 | 2x6 male header, 2.54 mm plastic | C225521 | CJT A2541WV-2x6P | Extended | 3963 | THT |
| J2, J3 | 2x5 box header, R/A | C19193820 | Lian Xin XDFH-0259-2*5P | Extended | 1580 | THT |
| R | 47R / 10k 0402 | C25118 / C25744 | as above | Pref. ext. / Basic | | SMT |

Notes:
* No 2x40 2.54 mm 8.5 mm through-hole socket is stocked in quantity; two
  2x20 sockets end to end continue the 2.54 mm grid (each is 50.8 mm long).
  Single-part alternative: YIXINYING YXY-PM2.54-2X40PIN-DIP-H8.5Y (C56435503,
  35 in stock). The BOM line keeps one designator; order 2 x C5124634 per
  socket.
* Low stock to watch: TCA6416APWR (995), FH-00285 11 mm socket (301),
  1x11 header (959). Alternative 11 mm stacking: hanxia "HX PM2.54-2xNP ZC
  H11" has 2x5 and 2x7 but no 2x6 in stock.
* The old MPN note "Molex 39-30-1020 class" for J1 was wrong: 39-30-1020 is
  the right-angle (5569) header. The vertical 5566-02A without pegs is
  39-28-1023, which the KiCad footprint (no peg holes) matches.
* The 200k line was C25811, which is an **0603** part: now C25764 (0402).

### Datasheet checks (2026-12-06)

Pin numbers and land patterns were checked against the vendor datasheets
(TI SCPS193D TCA6424A, SCPS194F TCA6416A, SCPS113O PCA9306, SLVSBO7O
TPD4E05U06, Diodes DS41326 AP63205, Amphenol 10029449 rev V, Lian Xin
XDFH-0259, BOOMELE A2540):

* **TCA6424A (RGJ): the symbol was wrong on every pin.** It had INT 1,
  VCCI 2, RESET 3, P0 4-11, P1 12-19, P2 20-27, ADDR 28, VCCP 31, GND 32;
  the RGJ package is P00-P07 = 1-8, P10-P17 = 9-16, P20-P27 = 17-24, GND 25,
  ADDR 26, VCCP 27, RESET 28, SCL 29, SDA 30, VCCI 31, INT 32 (only SCL 29
  and SDA 30 were right). Exposed pad: "secondary ground or open" (kept on
  GND). Fixed in `gen_sch.py` (symbol) and `design.py` (pin map).
* **TCA6424A footprint**: RGJ is a UQFN-32 5x5 with a **3.15 mm** exposed
  pad (TI land pattern 3.15 x 3.15, pads 0.6 x 0.25 at 0.5 mm); the board
  used `QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm`. Now
  `VQFN-32-1EP_5x5mm_P0.5mm_EP3.15x3.15mm` (TI-derived, EP 3.15, pads
  0.875 x 0.25: longer outward, fine).
* TCA6416A PW (via the PCAL6416APW symbol): pins match (INT 1, VCCI 2,
  RESET 3, P0 4-11, GND 12, P1 13-20, ADDR 21, SCL 22, SDA 23, VCCP 24).
  TSSOP-24 land pattern matches TI (1.5 x 0.45 at 5.8 mm centres vs KiCad
  1.475 x 0.4 at 5.725).
* PCA9306 DCU: pins match (GND 1, VREF1 2, SCL1 3, SDA1 4, SDA2 5, SCL2 6,
  VREF2 7, EN 8). KiCad VSSOP-8 pads are 1.25 x 0.35 vs TI 0.85 x 0.3 at
  3.1 mm centres: they cover TI's land, gap 0.15 mm (JLC-capable); kept.
* TPD4E05U06 DQA: pins match (D1+ 1, D1- 2, GND 3/8, D2+ 4, D2- 5, NC
  6/7/9/10). KiCad USON-10 pads 0.55 x 0.3 vs TI 0.565 x 0.2 (0.4 on the
  GND pins 3/8); kept.
* AP63205 TSOT-26: pins match (FB 1, EN 2, VIN 3, GND 4, SW 5, BST 6);
  FB to VOUT is right for the fixed 5 V part; KiCad TSOT-23-6 pads
  (1.325 x 0.6) cover the Diodes layout (1.0 x 0.7 at 2.2 mm centres).
* AO3401A / 2N7002 SOT-23: G 1, S 2, D 3 as drawn.
* HDMI (Amphenol 10029449-111RLF): KiCad pattern = datasheet recommended
  layout (19 x 0.3 x 1.9 mm pads at 0.5 mm, pin 1 at +4.75; shell holes
  4 x 1.3 mm at 14.5 / 15.7 mm spacing, 4.95 mm apart; board edge line
  7.5 mm from the pads). No change.
* Box headers (Lian Xin XDFH-0259): 2.54 grid, 1.02 mm holes, 8.9 x 9.0 mm
  body: KiCad IDC horizontal pattern matches. Body height 9.0 mm:
  `geometry.J5_HEIGHT` 8.9 -> 9.0 (stack asserts still pass: the JB1
  tails now clear the J5 tops by 1.54 mm instead of 1.64).
* SMBJ15A is unidirectional but drawn with the bidirectional `D_TVS`
  symbol; pad 1 of `D_SMB` (cathode band) is on +12V, which is the right
  way round. Cosmetic only.

## Before fab (checklist)

1. Measure the Mimas on a real board: pin grid, holes, part heights under
   the shield, HDMI lip position (flush in the STEP), **PCB thickness (1.6
   or the STEP's 1.16: set `geometry.MIMAS_PCB`)** and the RJ45 depth
   (x 21.8 in the STEP, 13.6 on the drawing). Check the stack: the JB1 tail length
   (<= 3 mm) against the J5 tops, and the 11 mm socket height.
2. ~~Check the TCA6424A pin numbers~~ **Done 2026-12-06**: the symbol was
   wrong (every pin) and is fixed against SCPS193D; see "Datasheet checks"
   under the BOM.
3. Route the boards (**partly done 2026-12-06**, see "Routing"; what is
   left):
   * TMDS as 100 ohm differential pairs on F.Cu over the In1 GND plane,
     with the terminations and ESD at the receptacle;
   * JB1 signals short and direct;
   * DDC, HPD and the keyboard lines are slow;
   * SMD power pins need vias to the planes.
4. ~~Pick the LCSC parts~~ (done 2026-12-06); rerun `make`, and
   get ERC/DRC clean (silk warnings acceptable).

## Owner decisions taken into the design

Round 8: the GS105 sits behind the boards; one identical keyboard sub-board
per side; the sub-boards sit lower instead of clipping the JB1 tails; the
physical keyboard stays at the front edge with a short ribbon; LCD level
shifting goes on the front-panel board.

## Open choices for the owner

1. ~~The HDMI receptacle part~~ **Resolved 2026-12-06**: the genuine
   Amphenol 10029449-111RLF is stocked at LCSC (C427307); the KiCad
   `HDMI_A_Amphenol_10029449-x01xLF_Horizontal` pattern matches its
   recommended layout exactly. Front face ~1.0 mm proud (not 1.5): the case
   (`hardware/mega-kvm-case/config.py`) should use 1.0.
2. ~~The exact 11 mm socket part~~ **Resolved 2026-12-06**: Liansheng
   FH-00285 (C2685105, 2x6, 11 mm body, 3 mm tails) with a CJT A2541WV-2x6P
   (C225521, 2.54 mm plastic) on the sub-board: 13.54 mm board gap as in
   `geometry.py`. Only ~300 in stock: buy them with the first order.
