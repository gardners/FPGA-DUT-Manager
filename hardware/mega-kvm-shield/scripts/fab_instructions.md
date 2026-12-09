# INSTRUCTIONS: ordering the MEGA-KVM shield and keyboard sub-board from JLCPCB

Overview of all three orders (JLC power, JLC shield, DigiKey):
[`hardware/ORDERING.md`](../../ORDERING.md). Background is in
`docs/hardware/shield.md` ("Stackup and impedance", "BOM / JLCPCB",
"Fab package").

Two designs, ordered as **two separate JLC orders/line items**:

| Board | Per KVM | Files |
|---|---|---|
| Shield, 4 layers, 120 x 189.6 mm | 1 | `mega-kvm-shield-gerber.zip`, `-bom-jlc.csv`, `-cpl-jlc.csv` |
| Keyboard sub-board, 2 layers, 34 x 47.8 mm | **2** | `mega-kvm-kbdsub-gerber.zip`, `-bom-jlc.csv`, `-cpl-jlc.csv` |

## 1. Shield PCB (upload `mega-kvm-shield-gerber.zip`)

| Setting | Choose |
|---|---|
| Layers | **4** |
| PCB qty | 5 |
| PCB thickness | 1.6 mm |
| Outer / inner copper | **1 oz / 0.5 oz** (JLC defaults; the HDMI impedance is computed for these) |
| **Impedance control** | **Yes** |
| **Specify stackup** | **JLC04161H-7628** |
| Surface finish | HASL lead-free or ENIG (ENIG is flatter for the 0.5 mm QFN U10) |
| Via covering | Tented |
| Colour / silkscreen | any / white |
| Castellated, gold fingers | No |

**Before paying:** open JLC's impedance calculator
(jlcpcb.com/pcb-impedance-calculator), choose JLC04161H-7628, layer L1,
differential pair, trace **0.20 mm**, spacing **0.15 mm**. It should give
100 ohm +- 10 % (my field solver says 99.5). If it is outside 90-110 ohm,
stop and tell me: the HDMI pairs get regenerated with new W/S.

## 2. Shield assembly

| Setting | Choose |
|---|---|
| PCBA type | Standard |
| Assembly side | **Top side** |
| PCBA qty | 2 (or as many as you need) |
| Confirm parts placement | **Yes** |

1. BOM: `mega-kvm-shield-bom-jlc.csv`; CPL: `mega-kvm-shield-cpl-jlc.csv`.
   This includes the top-side THT parts (HDMI receptacles, box headers,
   Mini-Fit J1, pin headers): JLC solders them, so tick "through-hole
   assembly" if asked.
2. Stock was low on 2026-12-06 for: **TCA6416APWR** (995), the 2x5 box
   header C19193820 (1580). Check the shortfall column.
3. **J11 is not fitted** (silk "DNF"): it is not in the BOM; leave it.
4. Placement preview: check U1-U12 pin 1, Q1-Q6, D1 (cathode to +12 V),
   and that the HDMI receptacles J2-J4 face off the board edge.

## 3. Shield underside sockets (not in the JLC assembly)

The two Mimas sockets and two sub-board sockets go on the **underside**,
so JLC does not place them (`mega-kvm-shield-hand.csv`). Buy them from
**LCSC** (same account as JLC, "Parts" order, ships with the boards) and
solder them yourself:

| Per shield | LCSC | Part |
|---|---|---|
| **4** | C5124634 | BOOMELE 2.54-2*20P, 2x20 female 8.5 mm: two butted end to end make each of P1, P2 |
| **2** | C2685105 | Liansheng FH-00285, 2x6 female, **11 mm** body: J9, J10 (only ~300 in stock: buy them now) |

Fit tip: plug the sockets onto a Mimas first, lay the shield over them and
solder, so the two 2x20 halves line up.

## 4. Keyboard sub-board (separate line item, upload `mega-kvm-kbdsub-gerber.zip`)

* PCB: **2 layers**, 1.6 mm, 1 oz, no impedance control, qty 5.
* Assembly: Economic or Standard, top side, qty 2 per shield (4 for two
  KVMs). BOM `mega-kvm-kbdsub-bom-jlc.csv`, CPL `mega-kvm-kbdsub-cpl-jlc.csv`
  (J1 2x6 header, J2/J3 2x5 box headers, R1-R8).
