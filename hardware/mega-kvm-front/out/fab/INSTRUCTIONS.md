# INSTRUCTIONS: ordering the MEGA-KVM front-panel board from JLCPCB

Overview of all orders (JLC power, JLC shield, JLC front panel, DigiKey):
[`hardware/ORDERING.md`](../../../ORDERING.md). `README.md` in this folder
holds the background (layers, holes, rotation rules, pour-refill note);
the design is described in `docs/hardware/front-panel.md` (issue 0050).

One design, 140 x 66 mm, 2 layers. A KVM uses **one**. It can go into the
same JLC cart as the shield as another line item. It is optional: the
KVM works without a front panel (the shield's J12 header is then unused).

Pre-order check (2026-12-14, issue 0075): DRC 0 / 0 unconnected / 0
schematic-parity issues, ERC 0; a fresh Gerber/drill export from the board
is identical to the zip (comment lines aside); BOM and CPL list the same 33
SMT refs, each with an LCSC number; the J1 pinout matches the shield's J12.

## 1. PCB (jlcpcb.com, "Order now", upload `mega-kvm-front-gerbers.zip`)

| Setting | Choose |
|---|---|
| Base material | FR-4 |
| Layers | **2** (detected) |
| Dimensions | 140 x 66 mm (detected; the 73 x 26 mm LCD window is an internal cut-out, that is intended) |
| PCB qty | 5 |
| Product type | Industrial/Consumer electronics |
| Different design | 1 |
| Delivery format | Single PCB |
| PCB thickness | 1.6 mm |
| PCB colour | any (green is cheapest; black looks best behind a clear panel) |
| Silkscreen | white |
| Surface finish | **HASL lead-free** (ENIG not needed: nothing finer than 0.5 mm pitch) |
| Outer copper weight | **1 oz** |
| Via covering | Tented |
| Min via hole size / diameter | leave the default (the board's vias are 0.30 / 0.60 mm) |
| Mark on PCB / order number | let JLC place it (the F side faces the panel, nothing shows), or pay for "Remove mark" |
| Impedance control, castellated holes, gold fingers, edge plating | **No** |

## 2. Assembly (tick "PCB Assembly")

| Setting | Choose |
|---|---|
| PCBA type | **Economic** (only 0603, TSSOP-24, VSSOP-8: no QFN/BGA) |
| Assembly side | **Top side** |
| PCBA qty | **2** (one KVM + a spare) or 5 |
| Tooling holes | Added by JLC |
| Confirm parts placement | **Yes** |

Then:

1. Upload BOM: **`mega-kvm-front-bom-jlc.csv`**; CPL:
   **`mega-kvm-front-cpl-jlc.csv`**. That is the 33 SMT parts, 8 lines:
   U1, U2 TCA9535PWR (C130204), U3 PCA9306DCUR (C33196), RN1-RN4, and the
   0603 Rs and Cs (all JLC basic parts).
   Do **not** use the `-with-tht` files unless you want JLC to fit the LEDs,
   switches and headers (Standard PCBA, two-sided THT, more cost, and the
   LED/switch height against the panel is then JLC's).
2. JLC will say the THT parts (D1-D8, D11-D18, SW1-SW5, J1, J2, JP1, J3)
   are "not in BOM/CPL": intended, you fit them (step 3).
3. Stock on 2026-12-14 (JLC parts API): TCA9535PWR 6721, PCA9306DCUR
   29628, all passives in the hundreds of thousands or more. Check the
   shortfall column anyway.
4. **Placement preview**, check before confirming (the CPL rotations come
   from a community database, not from JLC):
   * **U1, U2 (TSSOP-24): pin 1 dot** at the KiCad pin 1 mark (the
     silkscreen dot). U1 sits between the LEDs and the buttons, U2 in the
     top row right of the LCD window.
   * **U3 (VSSOP-8, next to J2/JP1): pin 1.** This is the least certain
     rotation (+180); fix it in the preview if the dot is on the wrong end.
   * RN1-RN4 (4 x 0603 arrays under U2): symmetric, any of the two
     180-degree orientations is electrically fine, but the body must lie
     along the pad row (not across it).
   * JLC places no LEDs or diodes in this order, so there is no polarity to
     check apart from the three ICs.
5. Place the order.

## 3. Hand-fit parts (you fit them)

Listed per reference in `mega-kvm-front-handfit.csv`. Buy them from
**LCSC** in the same cart ("Parts" order, ships with the boards). LCSC
numbers checked against JLC/LCSC on 2026-12-14 (manufacturer part number
and stock as shown that day). Quantities per board; buy for 2.

| Per board | LCSC | Part | Fits | Stock 2026-12-14 |
|---|---|---|---|---|
| 8 | **C84774** | Everlight 204-10SDRD/S530-A3-L, 3 mm red diffused LED | D1-D8 (top side) | 143208 |
| 8 | **C85161** | Everlight 204-10SYGD/S530-E3, 3 mm yellow-green diffused LED | D11-D18 (top side) | 127731 |
| 5 | **C136679** | HRO K2-1102DP-L4SW-04, 6x6 mm THT tactile, 9.5 mm round stem | SW1-SW5 (top side) | **363: low, buy them now** |
| 1 | C37208 | BOOMELE 2.54-1x6P straight male header | J1 (bottom side) | 157480 |
| 1 | C124378 | Ckmtw B-2100S04P-A110, 1x4 2.54 mm male header | J2 (bottom side) | 71471 |
| 1 | C49257 | BOOMELE 2.54-1*3P straight male header | JP1 (bottom side) | 347602 |
| 1 | C100114 | BOOMELE 2.54 mm closed jumper shunt | on JP1 pins 1-2 (5 V LCD) | 476565 |
| 0 | (C57369) | BOOMELE 2.54-1*10P header | J3 EXP: **do not fit** (DNP) | 24999 |

* LEDs: flat side / short lead = cathode = the square pad (silk outline
  flat). Seat them **flush** on the F side; the lenses go into the panel
  holes. Easiest: put the board on its spacers behind the drilled panel,
  drop the LEDs and switches in from the front, solder from the back.
* J1, J2 and JP1 go on the **back (B side)**, pins pointing into the case.
* If the switches run out: the same family in other heights (C136680
  8.5 mm, C136678 10 mm) changes how far the stems stand proud of the
  panel (9.5 mm = 3.5 mm proud with the 3 mm panel gap).

Not from LCSC (local / already on the bench):

* LCD: **Jaycar QP5521** 16x2 module + **Jaycar XC3706** I2C backpack
  (PCF8574, address 0x27, header GND VCC SDA SCL = J2's order). Not
  re-checked against Jaycar's site (it refuses automated reads).
* A 6-way F-F Dupont lead (shield J12 pin n to front-panel J1 pin n, no
  twist) and a 4-way F-F Dupont lead (J2 to the backpack, pin n to pin n).
* 4 x M2.5 screws + spacers (LCD), 4 x M3 x 3 mm spacers + screws (board
  to panel).

## 4. After assembly

* JP1 shunt on 1-2 (5 V LCD). 2-3 only for a 3.3 V LCD.
* I2C addresses on the shield bus: shield 0x20 (TCA6416A), 0x22
  (TCA6424A); front panel 0x25 (U1 LEDs), 0x26 (U2 buttons); LCD 0x27
  (or 0x3F for a PCF8574A backpack). Leave the backpack's A0-A2 open.
* A bus scan with everything connected should find exactly
  0x20, 0x22, 0x25, 0x26 and 0x27.
* Before plugging the 6-way lead in, check on the assembled board that J1
  pin 1 (GND) to pin 3 (+3V3) and pin 2 (+5V) are not shorted.
