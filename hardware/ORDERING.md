# Ordering the MEGA-KVM boards and parts

Three orders (plus an optional fourth JLC line item for the front panel).
The quantities below are for **one KVM** (two power half-boards, one
shield, two keyboard sub-boards, optionally one front panel); multiply for
more.

| # | Where | What | Step-by-step |
|---|---|---|---|
| 1 | JLCPCB | Power half-board: 4 layers, **2 oz outer / 1 oz inner**, top-side SMD assembly, qty 5 PCB / 2 assembled | [`mega-kvm-power/out/fab/INSTRUCTIONS.md`](mega-kvm-power/out/fab/INSTRUCTIONS.md) |
| 2 | JLCPCB (+ LCSC parts in the same cart) | Shield: 4 layers, **impedance control, JLC04161H-7628**, top-side SMD + THT assembly; keyboard sub-board: 2 layers, assembled x2; plus the shield's underside sockets from LCSC | [`mega-kvm-shield/fab/INSTRUCTIONS.md`](mega-kvm-shield/fab/INSTRUCTIONS.md) |
| 2b (optional) | JLCPCB (same cart as #2, another line item; + LCSC parts) | Front panel: 2 layers, 1.6 mm, 1 oz, HASL, qty 5 PCB / 2 assembled, **Economic** top-side SMT assembly; LEDs, switches and headers hand-fitted from LCSC | [`mega-kvm-front/out/fab/INSTRUCTIONS.md`](mega-kvm-front/out/fab/INSTRUCTIONS.md) |
| 3 | DigiKey | Through-hole parts for the power boards, and the cable-side housings/crimps | [`digikey-cart.csv`](digikey-cart.csv) |

## DigiKey: how to use the cart file

DigiKey "BOM Manager" or "Cart > Upload a file": upload
`digikey-cart.csv` (columns Quantity, Digi-Key Part Number, Manufacturer
Part Number, Customer Reference; if a DigiKey number doesn't resolve,
map the manufacturer number instead). Quantities are for two power half-boards and their leads, with
a few spare crimps.

* **J53 drive-power header (A1212-ND)** was out of stock on 2026-12-09,
  100 due 22 Jan 2027: back-order it, or drop it; the board runs from
  J50/J52 without it.
* Bought locally, not in the cart: ATO blade fuses 25 A / 15 A / 10 A (one
  each per board), red + black 4 mm panel banana sockets, 4-6 mm2 ferrules
  and ring lugs, a 5.5/2.1 mm barrel lead for the GS105.
* Crimp tools are not in the cart (JST PH/XH/VH and Mini-Fit Jr).
* Every line was checked against digikey.com on 2026-12-13: each number maps
  to the intended part, none obsolete. Stock was not visible for every line:
  check the "available" column after uploading.

## Front panel (optional, issue 0050)

One board per KVM, on the shield's J12 "I2C (front panel)" header via a
6-way F-F Dupont lead (pin n to pin n). Pre-order check 2026-12-14 (issue
0075): DRC/parity/ERC clean, Gerbers identical to a fresh export, J1
matches the current shield pin for pin, I2C addresses 0x25/0x26 clear of
the shield's 0x20/0x22. The hand-fit parts (LEDs, switches, headers, a
jumper shunt) are LCSC numbers in its INSTRUCTIONS.md, so they go in the
same JLC/LCSC cart, not in the DigiKey cart. The LCD (Jaycar QP5521 +
XC3706) is bought locally.

## Things that can't be undone once you click "order"

1. Power board: inner copper **1 oz** (JLC defaults to 0.5 oz).
2. Shield: **impedance control on JLC04161H-7628**, and the impedance
   calculator gives ~100 ohm for W 0.20 / S 0.15 (see the shield
   instructions).
3. Rotations in JLC's placement preview, on every board.
4. Low stock at the time of writing: LTC4417 (power board, ~20),
   TCA6416APWR (995), FH-00285 11 mm socket (301), 2x5 box header (1580);
   front panel: the 6x6 9.5 mm switch C136679 (363 on 2026-12-14, 5 per
   board).

Nothing is uploaded or ordered by the agents. The files were generated
from `main`; the bitstream for the shield's pin plan is kept off the
bench supervisor until the shield boards arrive.
