# 0045: Small HDMI-capture PCB that plugs straight onto the header

Status: Open (design)
Opened: 2026-11-26 (owner request)

A small board for the second HDMI receiver (0043) that plugs straight onto
the Mimas header and carries everything the receiver needs. Ideally its
HDMI socket faces the **same way as the Mimas's own HDMI connectors**, so
all cables plug in from one side. If the geometry won't allow that, a short
panel-mount (bulkhead) HDMI extension cable from the PCB to the board edge
is acceptable.

## Header footprint

A 2x7 female socket on **P13 rows 8-14**:

| Row | A | B | Use |
|---|---|---|---|
| 8 | GND | GND | ground |
| 9 | VADJ 3.3 V | VADJ 3.3 V | termination and logic supply |
| 10 | F18 | E18 | TMDS D0 (IO_L15) |
| 11 | C18 | C19 | TMDS clock (IO_L13 MRCC) |
| 12 | D17 | C17 | TMDS D1 (IO_L12 MRCC) |
| 13 | B20 | A20 | TMDS D2 (IO_L16) |
| 14 | GND | GND | ground |

(Which P/N goes to which HDMI pin is chosen for routing; the FPGA can invert
lanes. Check the column A/B = P/N assignment against the vendor XDC; ADR 0008
amendment 5 puts odd cable pins on column B.)

Don't extend the socket over row 15 or 16+: row 15 is VADJ, and rows 16-22
carry the DUT1 keyboard harness. The PCB's outline must leave the row 4-7
JTAG/UART strip and the rows 16-20 keyboard strip pluggable.

## What's on the board

* An HDMI type-A receptacle (right-angle, or vertical, depending on the
  facing).
* **Termination:** 8 x 50 ohm to 3.3 V (row 9), placed close to the socket
  pins (TMDS_33 inputs have no internal termination).
* **ESD** on the TMDS lines, low capacitance (e.g. TPD4E05U06 or the IP4776
  family the Mimas uses, if it suits a sink).
* **DDC/EDID with no extra FPGA pins:** a 24C02 EEPROM on the HDMI DDC
  lines, powered from the source's +5 V (HDMI pin 18), with the EDID
  programmed once. It holds the same 256 bytes as `edid_pkg`; dutctl could
  generate the image. Option: also bring SCL/SDA to pads, so a later version
  can serve the EDID from the FPGA through spare pins (level shifter
  needed, since the source pulls DDC to 5 V).
* **HPD:** 1 k from HDMI pin 18 (+5 V) to HPD (pin 19), the standard trick
  for a sink that is always ready. Option: a jumper or FPGA-controlled FET
  for re-plugging later.
* **Layout:** 4 layers, 100 ohm differential pairs, lanes matched within the
  PCB, all as short as possible. Ground stitching around the pairs.
* Optional: an LED on +5 V from the source.

## To find out first

1. **Geometry:** measure the Mimas: where P13 rows 8-14 are relative to the
   HDMI IN/OUT sockets, what is underneath and next to them (the DDR3 and
   any parts on the top side), and the height. Decide the socket facing, or
   fall back to the bulkhead cable.
2. **Electrical:** do the P13 traces have series resistors or stubs? Check
   in the Mimas V3 schematic and layout.
3. **Before the PCB:** a bench prototype (HDMI breakout + resistors on a
   2x7 socket) to check that the FPGA side (0043) locks, then KiCad.

Deliverables: KiCad project under `hardware/hdmi-rx-header/`, a BOM, and an
assembly note in `docs/cabling/`.

## 2026-11-26 owner decision: FPGA serves the EDID, no EEPROM

The FPGA spoofs the EDID (a second `ddc_edid` instance, host-settable
later), for flexibility. The PCB therefore needs 4 more slow FPGA pins:
SCL, SDA, HPD control and +5V sense. The 2x7 on rows 8-14 has none spare,
so:

* **Second small socket: P13 rows 28-30 (2x3)**: 28 A/B and 29 A/B = SCL,
  SDA, HPD, 5V-sense; row 30 GND. These rows are spare (ADR 0008
  amendment 2). One rigid PCB spanning rows 8-30 (~58 mm) must clear the
  DUT1 keyboard jumpers on rows 16-22 (cut-out or enough standoff
  height); otherwise a short 4-wire lead from the PCB to rows 28-30.
* **DDC level shifting:** PCA9306 (or 2 x BSS138). The source side is pulled up
  to the source's +5 V, the FPGA side to 3.3 V (row 9).
* **HPD:** an FPGA-controlled FET pulls HDMI pin 19 up to +5 V through 1 k.
  The FPGA can then re-assert hot-plug after changing the EDID.
* **+5V sense:** divider (e.g. 10 k / 15 k) from HDMI pin 18 to an FPGA
  input: "source connected".
* Keep pads for an optional 24C02 footprint unpopulated (fallback only).

## 2026-11-27 owner: scope grows to a full "link board" (shield)

The PCB becomes a shield on the Mimas, covering more than the second
HDMI input:

* the second HDMI input (FPGA-served EDID);
* labelled MEGA65 keyboard (J5-style 2x5) and JTAG/UART (JB1-style 2x6)
  headers for **both** DUTs (P12 = DUT0, P13 = DUT1);
* the labelled physical keyboard header, coming out on the **opposite** side
  (the Ethernet side);
* the link to the neighbouring board (ADR 0007 to be rewritten);
* a 24-bit I2C IO expander, read by the FPGA:
  * 8 bits board/link revision;
  * 8 bits feature presence (b0 second HDMI capture, b1 power relays, ...);
  * 8 relay control outputs to a header (GND + 8 lines, with pull-downs);
* an I2C header on the same bus (for the LCD, the power board, ...);
* 3 mm mounting holes on the Mimas holes; cut-outs so that the RJ45, USB-B,
  power switch and DC jack stay reachable.
* All DUT-facing connectors (HDMI, JTAG, keyboard) flush with the Mimas's
  HDMI side, so a box can have one connector face.

Pin rule (owner): keep the current assignments and route the new
functions to the unused pins. Repack the pins when the PCB exists, using the
revision byte to tell the FPGA which layout it is on.
KiCad project with schematic and connector placement (lead plus agent).
Open questions: see the lead's message of 2026-11-27 (geometry, link
content, power through the header).

## 2026-11-27 Mimas A7 V3 facts (Numato drawing + V3.1 schematic)

Sources: https://numato.com/wp-content/uploads/2018/06/MimasA7V3.0-pd.png
(mechanical), https://numato.com/wp-content/uploads/2018/06/MimasA7_V3.1_Sch.pdf
(sheet 13 power), https://numato.com/docs/mimas-artix-7-fpga-development-board-with-ddr-sdram-and-gigabit-ethernet/

* Board **120 x 90 mm**, 4 x 3.2 mm holes about 5 mm in from the
  corners (exact offsets on the drawing: 9.14/5.14 mm on the P12/RJ45
  corner, 5.00/5.00 on the HDMI corners).
* **P12 runs along one 120 mm edge and P13 along the other**, row 1 (VIN) at
  the RJ45 end, row 40 at the HDMI end; 101.6 mm between rows 1 and 40.
* Short edge 1 (left): RJ45 (J5), USB-B (J3), power switch S12, P2 power-select
  header, DC jack J1. Short edge 2 (right): HDMI IN (P4), HDMI OUT (P6),
  mini-DP OUT (P11), mini-DP IN (P9).
* **Power path:** J1 -> D2 (SS24 Schottky) -> **VIN** = header rows 1-2 ->
  P2 (EXT) -> S12 switch -> L12 -> F2 polyfuse 1812L260 (2.6 A) -> VCC12V0 ->
  regulators (TPS53319 3.3 V, TPS54325 1.0 V and VADJ 3.3 V with a 3 A
  fuse). So feeding 12 V into header VIN is safe: it still passes P2, the
  power switch and the polyfuse, and D2 stops it back-feeding the DC jack.
  Numato specifies 5-12 V in. There is no overvoltage protection, so
  the feed must come from the regulated/eFused 12 V of 0047.

## 2026-11-27 owner answers

* **A third DUT per board:** a third HDMI IN, a TE0790/JB1 JTAG+UART header
  and a keyboard header on the shield. Pin budget (lead): 55 header
  signals free; second HDMI 8 + EDID 4, I2C 2, physical keyboard JTAG 5,
  neighbour UARTs 4, third DUT (HDMI 8 + EDID 4 + JTAG/UART 7 + keyboard 4)
  = 46, so about 9 spare. The third receiver's clock goes on the P12
  GPIO_7 SRCC pair (L19/L20), so the keyboard JTAG moves off it. **Gate
  before fab:** a Vivado build with all three receivers on the planned pins
  must place (one PLL each; 3 PLLs are free) and meet timing.
* **Relay header:** 1x11 single row with one pin removed for keying.
* **Shields:** the owner first proposed staggered shields (one straddling
  P13 of board n and P12 of board n+1), then preferred **non-staggered**
  (one shield per board, width stays ~90 mm per board), with bulk data and
  enumeration over Ethernet and only a **neighbour-to-neighbour UART**
  between adjacent shields. The Ethernet switch stays.
* Power the Mimas through header VIN from the power board (see above), so
  the DC jack isn't needed in the box.

## 2026-11-27 owner decisions (round 3)

* **Two Mimas boards per unit**, one non-staggered shield each. Aim for
  **4 DUTs per board** (8 per unit); 3 is acceptable.
* The DUT keyboard connectors carry no keyboard JTAG (KIO8/9/10, GND and
  3.3 V sense only), to save space and pins.
* Neighbour link: just a UART (TX/RX/GND), on a 3-pin Dupont header. Or, if
  the shield is wider than 90 mm anyway, a right-angle connector between
  adjacent shields that also passes 12 V through.
* The shield may be wider than 90 mm if the rear connectors need it.
* Lead plan for 4 DUTs (pins are tight): move slow signals to a second
  I2C expander: HDMI HPD out and +5V sense, DUT VIO sense and keyboard
  3.3 V sense (the tri-state gating then reacts within about 1 ms, which the
  series resistors make harmless). Budget: I2C 2 + keyboard JTAG 4-5 + UART
  2 + DUT1 HDMI/DDC 10 + DUT2 19 + DUT3 19 = 56-57 of 55 + 4 freed sense
  pins, so about 2-3 spare. Three header receivers need 3 clock-capable
  pairs (P13 C18/C19 and D17/C17, P12 L19/L20) and all 3 free PLLs, but only
  one CMT per bank: so the receivers must be BUFG-clocked (not
  BUFIO/BUFR), or move an MMCM. **The gate build (issue 0049) decides 3 vs
  4.**

## 2026-11-27 owner decisions (round 4)

* The physical keyboard connector now goes to the **rear** panel too (the
  front has only the LCD, LEDs, buttons and rocker, issue 0050). The shield's
  physical keyboard header can stay at the front edge if a short cable takes
  it to the rear, or move to the rear edge, whichever is cleaner.
* **Fabrication: JLCPCB PCB and assembly.** Prefer LCSC/JLC basic parts,
  then extended parts. Note the LCSC number per BOM line; flag anything JLC
  can't source.

## 2026-11-27 progress: KiCad shield rev A draft (branch feature/shield-pcb)

* `hardware/mega-kvm-shield/`: generated KiCad 10 project (scripts in
  `scripts/`, `make` regenerates and checks). Schematic complete for
  4 DUTs on the v1 pin plan (`shield-pinplan.md`): 3 header HDMI inputs
  (49.9 ohm terminations, TPD4E05U06, PCA9306 DDC, FET HPD, +5V sense),
  4 JB1 + 4 J5 DUT ports with 47 ohm series and VIO/keyboard sense,
  physical keyboard with JTAG, TCA6424A + TCA6416A, keyed 1x11 power
  header, I2C header, neighbour link (UART + 12 V pass-through), 12 V in
  to both headers' VIN. **ERC: 0 violations.**
* Board: outline, cut-out (RJ45/USB/S12/P2/DC jack), 8 holes, sockets on
  the measured Mimas grid, all rear connectors flush, parts clustered,
  GND/3V3 planes, 12 V tracks. Signals not routed. **DRC: 0 errors**
  (silk warnings, unrouted nets). Renders, SVG, schematic PDF and a
  JLCPCB BOM in `out/`. Write-up: `docs/hardware/shield.md`.
* Physical keyboard: stays at the shield's front edge, short ribbon to the
  rear panel (rear edge full).
* **Problem for the owner:** a single row of rear connectors for 4 DUTs
  needs ~280 mm of edge (board 120 x 280 mm); two shields do not fit a
  19-inch rack. Proposed: a vertical rear connector board (2-3 rows of
  connectors, ~110-125 mm per Mimas). See shield.md "Open choices".
* Before fab: verify Mimas dimensions, TCA6424A pin numbers, LCSC numbers.
* ADR 0007 rewritten (links between boards: Ethernet + neighbour UART).

## 2026-11-27 pin plan for the shield (issue 0049 step 1)

`docs/hardware/shield-pinplan.md` (branch `feature/shield-pinplan`) is
the pin plan for the KiCad shield: per-row tables with ball, bank, pair, CC
type, current use, shield use and net name, plus the two expander bit maps.
Changes against the plans above:

* The second receiver is **HDMI1** on P13 rows 10-13/18 (clock C18/C19 row
  11; D0 row 10, D1 row 13, D2 row 18), not rows 8-14 only: row 12
  (D17/C17, the other free MRCC pair) is HDMI2's clock. HDMI2 = P13 rows
  12/19/23/25, HDMI3 = P12 rows 12/13/18/19 (clock L19/L20 SRCC).
* DDC per receiver on FPGA pins (HDMI1 C13/B13, HDMI2 D14/D15, HDMI3
  H13/G13); HPD and +5V sense go to I2C expander B (TCA6416A, 0x20)
  instead of FPGA pins; so do VIO and keyboard 3V3 sense of all four DUTs
  and PK_JTAGEN. Expander A = TCA6424A at 0x22 (revision, features, 8
  power-control outputs).
* The rows 28-30 2x3 socket of the 2026-11-26 decision is superseded (those
  pins now carry DUT2/DUT3 JTAG and the DDC lines).

## 2026-11-27 owner answers (round 5) and lead decisions

* **DUT connectors stay native:** per DUT a JB1-style 2x6 and a J5-style 2x5
  box header with the same layout and pin-1 orientation as on the MEGA65
  board, so plain straight 12- and 10-way IDC cables can be bought.
* Width therefore has to be solved in height (lead decision): a **vertical
  DUT connector board** per Mimas on the panel side, joined to the shield
  by right-angle board-to-board connectors. Rows: JB1 x4, J5 x4, plus the
  header HDMI receptacles (on the vertical board, or on the shield edge if
  the stack-up allows). Target about 90-110 mm per Mimas and <= ~40 mm
  height (1RU).
* **Only the master shield drives the power board** (all 8 outputs, one
  1x11 cable). 1x11 order (shared with 0047): 1 GND, 2 key, 3-10 CTRL0-7
  active high, 11 PRESENT (power board pulls it to 3.3 V through 10 k when
  powered; the shield has a weak pull-down; high = present).
* Shield 12 V input: Molex Mini-Fit Jr 2-pin (matches the power board).

## 2026-11-27 owner (round 6): stacked per-DUT connectors

Each DUT's two connectors sit **one above the other**:
* **JTAG (JB1 2x6) on the shield**, at the panel edge, on the best signal
  paths (shortest routes from the FPGA header pins);
* **keyboard (J5 2x5) on a small sub-board below the shield's overhang**,
  beside the Mimas (the space next to the Mimas under the overhang is
  free), directly below its DUT's JB1. It connects to the shield by a
  vertical board-to-board header (slow signals: KIO8/9/10, GND, 3.3 V sense).
The header HDMI receptacles stay on the shield level; the Mimas's own HDMI
IN/OUT are at Mimas level.

## 2026-11-27 owner (round 7)

The three header HDMI receptacles sit on the shield over the Mimas (at the
panel edge above the Mimas's own HDMI IN/OUT); the per-DUT JTAG (shield
overhang) + keyboard (sub-board below) columns go on **both sides** of the
Mimas.

## 2026-11-27 progress: rounds 5-7 in the KiCad design (branch feature/shield-pcb)

* Arrangement per round 6/7: each DUT's JB1 on the shield at the panel
  edge in an overhang beside the Mimas (two columns per side, next to
  their header pins: DUT0/DUT3 on the P12 side, DUT1/DUT2 on the P13
  side), its J5 directly below on a **keyboard sub-board** at Mimas level
  (new project `hardware/mega-kvm-shield/kbd-sub/`, 34 x 47.8 mm, one
  design used twice, 2x6 header into a socket under the shield, pads
  checked to line up). The three header HDMIs sit on the shield above the
  Mimas, over its own HDMI IN/OUT.
* **Width:** shield 120 x 189.6 mm; two Mimas side by side ~380 mm, ~388 mm
  with walls, which fits 430-445 mm. A single row on the shield edge needs
  >= 245 mm per Mimas (>= 490 mm for two) and does not fit. The GS105 goes
  in front of or behind the boards, not beside them.
* Stack: Mimas and sub-boards at 3.0-4.6 mm, J5 to 13.5, shield 15.6-17.2,
  JB1 to ~26 mm: fits 1RU. The JB1 pin tails must be clipped above the J5
  bodies (or the sub-boards dropped 2.5 mm).
* Round 5 items: PRESENT active high (100 k pull-down, power board pulls
  up), 12 V in on Mini-Fit Jr, 3-pin neighbour UART only (no 12 V
  pass-through), AP63205 12->5 V buck for the 5 V pin of the 1x6
  front-panel I2C header. The physical keyboard stays at the front edge with
  a short ribbon to the rear panel.
* ERC 0 on both boards; DRC 0 errors on both (silk warnings, unrouted).
  Docs: `docs/hardware/shield.md` (width table, stack, pinouts, checklist).

## 2026-11-27 owner answers (round 8)

1. GS105 goes **behind** the boards.
2. JB1 pin tails vs J5 bodies: owner OK with either fix; lead picks
   **lowering the sub-boards** (longer stacking pins), so no hand-clipping.
3. **One keyboard sub-board per side, identical design** (same board both
   sides, no mirrored variant).
4. Physical keyboard stays at the front edge with a short ribbon.
5. LCD 5 V vs 3.3 V I2C: the front-panel board (0050) gets a PCA9306 level
   shifter, so either a 5 V or a 3.3 V LCD backpack works (jumper for the
   LCD supply).

## 2026-11-27 progress: round 8 in the design

* Stack: Mimas on 5.5 mm standoffs, keyboard sub-boards on 3 mm, so the
  sub-boards sit 2.5 mm lower. The sub-board link is a standard 2x6 male
  header into an **11 mm** 2x6 socket under the shield (13.54 mm gap). The
  JB1 tails (<= 3 mm) clear the J5 tops by 1.6 mm, with no clipping
  (`geometry.py` asserts it). JB1 tops at ~28.7 mm: fits 1RU.
* The sub-board is one identical design on both sides (translated, not
  mirrored). The J5 pin 1 orientation is the same on both sides, and both
  shield sockets match it pad-for-pad (checked: 0.000 mm).
* GS105 behind the boards; LCD level shifter on the front panel (0050).
  shield.md stack table updated. ERC 0/0, DRC 0 errors on both boards.

## 2026-11-27 Mimas A7 vendor STEP: corrections to apply (agent, feature/mimas-step-fix)

The owner supplied the Numato 3D model (`docs/datasheets/MimasA7_3D_1.step`,
git-ignored). The 0047 round-13 note lists differences between it and the
repo's Mimas numbers. This branch re-checks them against the STEP (assembly
transforms, B-rep vertex bounding boxes, board drill cylinders) and applies
them to the shield generator and the case's Mimas model:

* mounting holes at (5, 5), (5, 85), (115, 5), (115, 85), 3.2 mm;
* header grid: row 1 at x 10.465; P13 A/B at y 1.346/3.886, P12 A/B at
  86.106/88.646;
* **RJ45 magjack**: the body runs to x 21.8 and 14.1 mm above the Mimas
  (y 60.7-76.7 above x 18), while the shield underside is 11.04 mm up and
  the cut-out stops at x 18.0. The cut-out has to grow to x >= 22.5 over
  y 59-78;
* Mimas PCB 1.16 mm in the model, against 1.6 assumed: the stack is
  parametrised for both until the owner measures a board;
* the HDMI receptacles are flush with the board edge in the model, and the
  7-segment display (x 35.9-65.9, y 64.2-78.2) sits wider than the drawing
  showed.

## 2026-11-27 progress: STEP corrections applied (branch feature/mimas-step-fix)

* Re-checked against the STEP with my own scan (B-rep **vertex** bounding
  boxes, not all control points, which inflate curved parts): holes (5, 5),
  (5, 85), (115, 5), (115, 85) at 3.2 mm; header pins row 1 x 10.465 to row
  40 x 109.525, P13 y 1.346/3.886, P12 y 86.106/88.646; RJ45 body x 0-21.8,
  y 60.7-76.7 above x 18, top 14.11 mm (two 0.1 mm LED features reach
  15.2 at x 6.4, inside the old cut-out); 7-seg x 35.86-65.86, y
  64.24-78.25, 5.7 mm tall; HDMI shells x 110.8-119.96 (flush), 0-6.07 mm
  tall; mDP boxes are usable from vertices (x 107.3-119.94, y 9.6-21.0 /
  25.9-37.3, 4.2 mm). Board 1.16 mm thick in the model. Only the RJ45
  reaches the shield underside (11.04 mm) outside the cut-out.
* Shield: Mimas facts moved into `scripts/geometry.py` (`ROW1_X`,
  `P12_A_Y`/`P13_A_Y`, `MIMAS_HOLES`, `MIMAS_TALL`, `NOTCHES`). The cut-out
  is x 0-18 over y 12.4-78.0 plus a step to **x 23 over y 59-78** (RJ45
  margin 1.2 mm in x, 1.3 mm in y); `geometry.py` asserts that every part
  taller than the shield underside lies inside it. The P12 VIN track on
  B.Cu steps around it. `MIMAS_PCB` (1.6, STEP 1.16) picks a 5.5 or 6.0 mm
  Mimas standoff so the shield stays level with the sub-board stack either
  way (18.14 / 18.20 mm). User.Drawings outlines follow the STEP. Only H1,
  H3 (holes) and the two 2x40 sockets moved; no packed part sat in the new
  cut-out area. ERC 0/0, DRC 0 errors (106 silk warnings as before, 499
  unrouted), schematic parity 0; kbd-sub unchanged apart from regeneration.
* Case (0051): Mimas holes, `hdmi_cz` 3.0, RJ45 span; fit report clean.
* **For the owner to measure**: Mimas PCB thickness (1.6 vs 1.16), the RJ45
  depth and height (x 21.8 / 14.1 mm), whether the Mimas HDMIs are flush or
  1.5 mm proud, and the hole positions.

## 2026-12-06 owner: measurements, parts, pin check, routing

Measured on a real Mimas: **PCB 1.6 mm** (not the STEP's 1.16); **HDMI
receptacles flush** with the board edge; **RJ45 17 mm** from the PCB
underside to the body top, excluding the small fingers on top (15.4 mm above
the board; STEP 14.1). Mounting holes as modelled in hardweb's shelf panel
(`~/Projects/hardweb/hardware/shelf_panel/config.py`: 3.2 mm, 5 mm in from
each edge, 110 x 80 pattern) = ours. Owner: pick the open parts (HDMI
receptacle, 11 mm 2x6 socket) from JLC's parts list; check the TCA6424A pin
numbers; start routing what is safe to route.

Lead: `geometry.py` RJ45 height 15.4 (still inside the cut-out; asserts
pass), MIMAS_PCB 1.6 marked measured; case `config.py` likewise.

## 2026-12-06 parts and pin checks (branch feature/shield-parts)

Every IC pinout and land pattern checked against the vendor datasheets,
and every BOM line given a JLCPCB-orderable part (LCSC numbers verified
through the JLCPCB parts API today, with stock). Full tables in
`docs/hardware/shield.md` "BOM / JLCPCB" and "Datasheet checks".

Discrepancies found and fixed (in the generators, then regenerated):
* **TCA6424A RGJ symbol wrong on every pin except SCL 29 / SDA 30.** Real
  pinout (SCPS193D table 5-1): P0 1-8, P1 9-16, P2 17-24, GND 25, ADDR 26,
  VCCP 27, RESET 28, SCL 29, SDA 30, VCCI 31, INT 32, EP = secondary GND or
  open. Fixed in `gen_sch.py` (symbol) and `design.py` (pin map; ADDR low
  -> 0x22, EP on GND).
* TCA6424A footprint had a 3.45 mm exposed pad; RGJ's is 3.15 mm: now
  `VQFN-32-1EP_5x5mm_P0.5mm_EP3.15x3.15mm` (only U10's pads change).
* 200k resistor LCSC C25811 is an 0603 part: now C25764 (0402).
* J1 MPN "Molex 39-30-1020 class" is the right-angle 5569 header: the
  vertical 5566-02A without pegs (the footprint) is 39-28-1023 (C234186).
* TCA6416A, PCA9306, TPD4E05U06, AP63205, AO3401A, 2N7002: pins correct;
  KiCad land patterns within IPC of the vendor patterns (kept).

Parts chosen (open choices 1 and 2 resolved):
* HDMI: genuine **Amphenol 10029449-111RLF (C427307, 4641)**; the KiCad
  pattern matches its recommended layout exactly. Body 6.18 mm tall, opening
  centre ~3.1-3.25 above the shield top (case keeps 3.25); the front face
  stands **~1.0 mm** proud of the shield edge, not 1.5 (case `config.py`
  should use 1.0; not edited here).
* Sub-board link: **Liansheng FH-00285 (C2685105) 2x6 socket, 11 mm body**
  (only 301 in stock) + **CJT A2541WV-2x6P (C225521)**, 2.54 mm plastic:
  13.54 mm gap unchanged.
* Mimas sockets: **2 x BOOMELE 2.54-2*20P (C5124634, 8.5 mm)** butted per
  2x40 (no 2x40 8.5 mm socket stocked in quantity; single-part alternative
  C56435503, 35 in stock). HDR_STACK unchanged.
* Box headers **Lian Xin XDFH-0259-2*6P / 2*5P (C19193821 / C19193820)**,
  9.0 mm body: `geometry.J5_HEIGHT` 8.9 -> 9.0 (JB1 tail clearance 1.54 mm).
* Mini-Fit Jr 39-28-1023, SMBJ15A (MDD C113988), PTC nSMD050-33V (C70077),
  10 uF 50 V 1206 (C13585, basic), 22 uF 25 V 0805 (C45783, basic),
  FXL0530-4R7-M (C177246), TCA6424ARGJR C80692, TCA6416APWR C130203 (995),
  PCA9306DCUR C33196, AP63205WU-7 C2071056, pin headers.
* BOM CSVs gain an `Assembly` column: SMT / THT (JLC) / HAND (underside
  sockets: JLC hand-solder or fit by us).

No footprint pads moved on the 2x40 sockets, JB1/J5 headers, link sockets,
neighbour UART or power-control header. `make`: ERC 0/0 on both boards;
DRC 0 errors on both (silk warnings only: 106 shield / 14 kbd-sub, plus the
expected unrouted nets).

## 2026-12-06 progress: first routing, safe nets only (branch feature/shield-route)

Owner request "start routing the bits that are safe to route". Autorouted
with Freerouting 2.5.0 through a Specctra round trip (`scripts/route.py`,
`make route`, same approach as the front panel); the result lives in
`tracks-shield.json` / `kbd-sub/tracks-kbd.json` and the generators apply
it, so `make` keeps the boards routed. Merged feature/foundation
(feature/shield-parts: U10 pinout/footprint, J5 9.0 mm, LCSC numbers) and
rerouted on top of it; no placement changes.

* Keyboard sub-board: fully routed, 0 unconnected.
* Shield routed: DUT0-3 JTAG/UART to the JB1s, DUT keyboard lines to the
  link sockets J9/J10, physical keyboard J13, neighbour UART J14 (front
  lane), I2C header <-> P12, the 12 V input path, GND/+3V3 plane fan-out
  vias (generator).
* Not routed by design (parts may still change): the HDMI receptacles and
  clusters, the expanders and straps, the buck. 391 unconnected items, all
  involving those parts (`scripts/unrouted.py` checks it).
* Reserved for them: the Mimas interior x 30-120, y 5.3-84.7 (all layers)
  and the buck area, as router keepouts on User.1; the planned TMDS
  corridors on User.2. Details in `docs/hardware/shield.md` "Routing".
  Observation: the expander column (x 71-80, y 41-82) sits across the
  HDMI3 corridor; moving it towards the front would help the TMDS routing.
* `make`: ERC 0/0 on both boards; DRC 0 errors on both (silk warnings: 106
  shield, 14 kbd-sub; plus the 391 expected unrouted items on the shield).

## 2026-12-07 owner: next routing round (approved)

"Your recommended action of moving things around so that the HDMI routing
is cleaner makes sense." Goal: a complete, fab-ready shield (placement,
TMDS pairs, remaining nets, silkscreen, JLC fab package). No order or
upload.

## 2026-12-07 progress: routing round 2 (branch feature/shield-route2)

Done; details and how to re-run in `docs/hardware/shield.md` "Routing".

* **Placement.** Expander B (HPD / 5 V sense / DUT sense) between the
  HDMI2 and HDMI3 buses; expander A with its 32 strap footprints and the
  PWR_CTL pull-downs in the P13 overhang beside J11; HDMI low-speed parts
  between the buses next to their DDC/HPD pins; J1 (12 V in) next to P13
  rows 1-2 with D1/C1/C2 hand-routed; the 5 V buck in the P12 overhang by
  J12 with a datasheet-style hand layout. Fixed parts untouched (socket
  pads, JB1/J5, J9/J10, J11, J14, rear slots, holes): `placement.json`
  and the case are unaffected.
* **TMDS** (`scripts/tmds.py`, generated and protected for the router):
  JLC04161H-7628, W 0.20 / S 0.15 mm = 99.5 ohm (`scripts/zdiff.py`, 2D
  field solver with JLC's stackup numbers; IPC-2141 cross-check 102 ohm
  before mask). HDMI3 all F.Cu, no via. **HDMI1/HDMI2 cannot be routed on
  one layer**: P13 interleaves the ports and has their lanes in the
  reverse order of the receptacle pins. Each P13 pair is an L with a B.Cu
  vertical and an F.Cu horizontal; the 6 crossed pairs change layer once
  (via pair + 2 GND stitching vias; 6 is the minimum for this pin order).
  In2 gets a GND island under the B.Cu sections, so every pair segment
  has a solid GND reference and no plane split. In-pair skew 0.000 mm
  (accordion bumps after the escape); inter-pair spread within a port
  13-22 mm (not matched: ~0.15 ns vs HDMI's ~4.5 ns budget). Flow-through
  TPD4E05U06 (NC pins carry the line nets in `design.py`); the 49.9 ohm
  terminations moved to the header pins (the receiver end). No P/N swaps.
* **Remaining nets** by Freerouting (~35 min run). Router classes: TMDS
  0.14 mm, expander A's nets 0.13 mm (0.5 mm-pitch QFN); `route.py` import
  now de-duplicates protected wires with a tolerance and keeps the
  fine-pitch necks. Result: **0 unconnected**, `unrouted.py` 0.
* **Silkscreen**: labels placed by `scripts/silk.py` clear of pads,
  courtyards and edges: "J5 DUT0 JTAG/UART" etc. with a two-line JB1 pin
  legend at every JTAG port, "J2 HDMI1 (DUT1)" etc., J numbers, +12V/GND at
  J1, board name and revision. J12 uses a copy of the pin-header footprint
  without the silk past the board edge (`gen_fp.py`).
* **Checks**: ERC 0/0 on both boards; DRC **0 errors, 0 warnings** on both
  (silk warnings were 106 shield / 14 sub-board).
* **Fab**: `make fab` -> `hardware/mega-kvm-shield/fab/`: Gerber+drill
  zips, JLC BOM and CPL (rotation corrections, to be checked in JLC's
  preview) for both boards, plus the hand-fitted underside sockets.
  Stock: no part changed since the 2026-12-06 check; low-stock items
  flagged in shield.md (TCA6416APWR, FH-00285, 1x11 header).
* Open choices for the owner: shield.md "Open choices" 3-5 (In2 GND
  island, inter-pair length matching, a rev B pin plan without TMDS vias).

### 2026-12-09: owner: re-plan the HDMI pairs on the FPGA side for straight routing

Owner, verbatim: "So reorder the HDMI pairs on the FPGA side now, so that the routing is as simple and straight as possible. We are using FPGAs, it is one of the benefits :)" and "let me know when both boards are ready on main/master for me to look at and make any final requests for changes before I order them all."

Plan: assign the P13 header pins to HDMI1/HDMI2 lanes (true LVDS/TMDS-capable P/N pairs, same banks, INVERT for P/N swaps where that straightens a pair) so every TMDS pair runs on one layer without vias; change the XDC/HDL pin plan, rerun make test + Vivado build (timing), re-route the shield, DRC/ERC 0, refresh the fab package. Main moves only with a hwtest-proven bitstream built from the new pin plan.

## 2026-12-09 progress: pin plan v2, straight TMDS (branch feature/shield-pinplan)

Owner 2026-12-09: "reorder the HDMI pairs on the FPGA side now, so that the
routing is as simple and straight as possible"; also THT silk ("values by
their THT footprints") and J11 no longer used (0055 round 17).

* **Pin plan v2** (`boards/mimas_a7/shield_v1.xdc`,
  `docs/hardware/shield-pinplan.md` "v2 changes"). Receptacle pin order
  forces the clock east of its data on P13 and west of it on P12; with the
  clock on a clock-capable pair, P13 holds one such port and P12 two:
  HDMI1 P13 rows 11/12/13/16 (D2/D1/D0/CLK, clock B17/B18 SRCC), HDMI2 P12
  rows 4/5/6/7 (CLK J20/J21 SRCC, D0, D1, D2), HDMI3 unchanged. Moved in
  the shield build only: DUT0 JTAG/UART -> P12 rows 23/25/26, DUT1 KIO10/9
  -> P13 row 10, neighbour UART -> P13 A13/B15, shield I2C -> P13 row 23,
  PK TCK -> H14, DUT3 TDO -> H17, DUT3 keyboard -> P13 18A/18B/25B,
  dut0_vio_sense -> B22. Normal build unchanged. No P/N swaps (INVERT 000).
  IDELAYCTRL groups: HDMI1 own (bank 16), HDMI2+HDMI3 share bank 15.
  **Cost**: the shield bitstream on a board without a shield no longer
  reaches the bodge harness's DUT0 JTAG/UART or DUT1 keyboard (nothing on a
  harness is ever driven).
* `make test` green (45 HDL tests, 1014 dutctl, 52 relay_core). Vivado
  `SHIELD_RX=3` build of b1590cb: **TIMING NOT MET, WNS -0.389 ns**, WHS
  +0.013; failing paths are internal logic (mosaic in c0, core/ttap in
  rx_c0), not the shield I/O. The unchanged base 2db2624 built the same way
  fails worse (WNS -1.044 ns, core/nrx and core/krx paths): pre-existing on
  feature/foundation, not caused by the pin move.
  `build/vivado-shield/supervisor-b1590cbc.bit` (in the agent worktree).
* **Shield**: every TMDS pair on F.Cu, no via, no crossing (HDMI2 jogs east
  past the front cut-out); the In2 GND island is gone. Skew 0 in every pair.
  Re-routed: ERC 0/0, DRC 0 violations (silk included), 0 unconnected on
  both boards. `make fab` refreshed.
* **J11 DNF**: DNP in design.py (out of BOM/CPL), silk "J11 POWER CTRL DNF".
  Footprint kept, so PWR_CTL/PRESENT on expander A and HDL/dutctl stay.
* **THT silk**: reference + function + pin 1 for the 2x40 sockets ("P1 P12
  2x40 SOCKET (underside)"), J9/J10 ("2x6 11mm SOCKET (underside) to KBD
  SUB-BOARD" + "1"), sub-board J1 ("2x6 to shield" + "1"); JB1/J13/J1/J12/
  J14/HDMI already labelled; socket row/A/B texts now 1.0 mm. There are no
  THT resistors on either board.

### 2026-12-09: owner: no shield bitstream on B0 until the boards arrive

Owner, verbatim: "Note: Don't update the KVM bitstream on the board to require the new shield board, until I say it's arrived." B0 keeps running the normal build (default generics, mimas_a7.xdc); shield builds (SHIELD_RX=3, pin plan v2) are built and timing-checked only.
