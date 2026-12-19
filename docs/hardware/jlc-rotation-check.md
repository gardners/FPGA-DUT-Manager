# JLC placement preview: what correct looks like (issue 0075)

Generated 2026-12-19 from the KiCad boards (pcbnew: pin 1 pad position
relative to the part centre, in the normal top view, and the nearest other
part to that pin). Use it with
`hardware/mega-kvm-power/out/fab/mega-kvm-power-half-jlc-cpl-rotfix.csv`
as the CPL for the power half-board.

How to use it: JLC's preview draws the board from the top, as KiCad does.
For each part, rotate it in the preview (if needed) until its pin 1 / +
end / cathode sits where this table says. Our silkscreen shows the same
thing: the pin-1 dot or the cathode/+ mark next to each part.

Not settled automatically: JLC's own drawings (EasyEDA footprints) could
not be read from here (the request was blocked), so the corrections in the
-rotfix file come from the kicad-jlcpcb-tools table and are not
independently confirmed. No part on any of the four boards is on the
bottom side, so no bottom-side rule is involved.

Conventions in KiCad's footprints: pin 1 of an electrolytic (CP_Elec) is
**+**; pin 1 of a diode or LED is the **cathode** (the band / line).

## Power half-board

### Corrected by the table (19 parts): confirm

| Parts | Correct in the preview |
|---|---|
| C1, C2 (470 uF, polarised) | **+ end on the right** of each can (C1: towards JP3; C2: towards C11) |
| U10 (SOT-89) | pin 1 bottom-right (near C4) |
| U11 (SOIC-28W) | pin 1 bottom-right (near U19) |
| U12 (TSSOP-24) | pin 1 bottom-right (near C182) |
| U13 (SOIC-8) | pin 1 top-right (near C405) |
| U50 (SSOP-24, LTC4417) | pin 1 top-left (near R503) |
| U20 (SOT-23-3) | pin 1 bottom-right (near C412) |
| U30-U33 (SOT-223) | pin 1 bottom-right; the wide tab on the left |
| Q30-Q33, Q509-Q511 (SOT-23) | pin 1 bottom-right; the single pin (3) alone on the left |

### Not in the table: look at these

| Parts | Correct in the preview |
|---|---|
| **U1, U2, U3, U4, U9, U61, U62, U65, U66** (2 x 2 mm eFuses) | pin 1 **top-left** (nearest R101 / R111 / R121 / R131 / R181 / R613 / R653 / C642 / R642). Wrong here shorts power: check every one |
| **U71, U72** (3 x 3 mm 5 V bucks) | pin 1 **top-left** (near R605 / R645) |
| Q501, Q502, Q505, Q507 (TDSON-8 FETs) | the row of 4 small pins along the **bottom** edge, pin 1 at its left end; the big drain pad towards the top |
| Q503, Q504, Q506, Q508 (TDSON-8 FETs) | the row of 4 small pins along the **top** edge, pin 1 at its right end; the big drain pad towards the bottom |
| U14, U15 (MSOP-10) | pin 1 bottom-right |
| U18, U19 (MSOP-8) | pin 1 top-right (near C408 / C409) |
| D100, D110, D120, D130, D180, D601, D641 (SMA) | cathode band on the **right** |
| D501, D502, D503 (SMC TVS) | cathode band on the **right** |
| D504, D505, D506 (SOD-123) | cathode at the **top** |
| D14, D16 (SOD-323) | cathode on the right |
| D510, D511, D512 (SOD-323) | cathode at the top |
| D1, D15, D507, D508, D509, D602, D642 (0603 LEDs) | cathode on the right |
| D101, D111, D121, D131, D181 (0603 LEDs) | cathode at the top |
| L61, L62 (inductors) | not polarised: only check they sit square on both pads |

Resistors and ceramic capacitors: only check they sit on both pads.

## Shield: Q1-Q6 (SOT-23)

The shield's own exporter adds 180 deg to SOT-23; the kicad-jlcpcb-tools
table says -90. In KiCad all six sit at 0 deg: **pin 1 top-left, pins 1
and 2 on the left, the single pin 3 alone on the right** (Q1 near R12, Q2
near R18, Q3 near U5, Q4 near R28, Q5 near U8, Q6 near R47). Whichever
angle the preview shows, rotate until it looks like that.
