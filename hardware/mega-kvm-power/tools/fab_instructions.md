# INSTRUCTIONS: ordering the MEGA-KVM power half-board from JLCPCB

Overview of all three orders (JLC power, JLC shield, DigiKey):
[`hardware/ORDERING.md`](../../../ORDERING.md). `README.md` in this folder
holds the background (stack-up reasoning, rules, the full rotation list).

One design. Order N identical boards: a KVM uses **two**. JLC's minimum is
5 PCBs, and assembly can be 2 or 5 of them.

## 1. PCB (jlcpcb.com, "Order now", upload `mega-kvm-power-half-gerber.zip`)

| Setting | Choose |
|---|---|
| Base material | FR-4 |
| Layers | **4** (should be detected from the zip) |
| Dimensions | 115 x 138.5 mm (detected) |
| PCB qty | 5 |
| Product type | Industrial/Consumer electronics |
| Different design | 1 |
| Delivery format | Single PCB |
| PCB thickness | 1.6 mm |
| PCB colour | any (green is cheapest) |
| Silkscreen | white |
| Material type | FR4-Standard TG 135-140 (TG155 if offered at no extra cost) |
| Surface finish | HASL lead-free, or **ENIG** for flatter pads on the 2 x 2 mm QFN eFuses (worth it if the difference is small) |
| **Outer copper weight** | **2 oz** |
| **Inner copper weight** | **1 oz**: JLC defaults to 0.5 oz, change it |
| Specify stackup | **No requirement** (leave it unset): this board has no controlled impedance. JLC's published stackup tables (jlcpcb.com/impedance), JLC04161H-7628 included, are all drawn with 0.5 oz inner copper, so don't tie the order to a named build; the inner-copper option above is what should set it. After all settings, **check the inner copper still reads 1 oz** before paying. *Changed 2026-12-19 from "JLC04161H-7628"; confirm when you pay.* |
| Via covering | Tented |
| Min via hole size / diameter | leave JLC's default (0.3 mm / 0.4-0.45 mm): the board's smallest via is 0.30 mm hole / 0.82 mm pad |
| Board outline tolerance | default |
| Confirm production file | optional (yes if you want a human check) |
| Mark on PCB / order number | "Remove mark" costs extra; otherwise JLC prints the number somewhere |
| Impedance control, castellated holes, gold fingers, edge plating | **No** |

## 2. Assembly (tick "PCB Assembly")

| Setting | Choose |
|---|---|
| PCBA type | **Standard** (QFN 2 x 2 mm parts: Economic may refuse) |
| Assembly side | **Top side** |
| PCBA qty | 2 (one KVM) or 5 |
| Tooling holes | Added by JLC |
| Confirm parts placement | **Yes** |

Then:

1. Upload BOM: **`mega-kvm-power-half-jlc-bom.csv`**; CPL: **`mega-kvm-power-half-jlc-cpl.csv`**.
2. Every BOM line has an LCSC number. Check the "shortfall" column:
   **LTC4417 (C688500)** had only 20 in stock on 2026-12-09 (one per board).
   If a part is short, JLC offers "pre-order": take it, or tell me and I'll
   find a substitute.
3. JLC will flag the THT parts as "not in BOM/CPL": that is intended; you
   fit them (step 4).
4. **Placement preview**: check pin 1 of every one of these (wrong rotation
   on the first group shorts power to ground):
   * **U1-U4, U9, U61, U62, U65, U66** (2 x 2 mm QFN eFuses) and **U71, U72**
     (3 x 3 mm QFN bucks);
   * Q501-Q508 (TDSON-8 FETs), U30-U33 (SOT-223), U10, U20, all SOT-23;
   * diode and LED cathode bands; C1/C2 polarity (electrolytics);
   * U11-U15, U18, U19, U50 (SOIC/TSSOP/MSOP/SSOP ICs).
   Rotate in the preview where JLC's library part is drawn differently.
5. Place the order.

## 3. Through-hole parts (you fit them; DigiKey)

They are all in the combined cart
[`hardware/digikey-cart.csv`](../../../digikey-cart.csv); per-board detail
is in `mega-kvm-power-half-tht-bom.csv` in this folder. Every THT part has
its function printed next to it on the silkscreen.

* **J53** (drive-power header, TE 350211-1, DigiKey A1212-ND) was **out of
  stock** at DigiKey on 2026-12-09, with 100 due 22 Jan 2027. Back-order it,
  or fit it later: the board works from J50 or J52 without it.
* Large-pad joints (J50, J52, J53, F1-F3, J10-J13, J20, J22, J61/J62)
  sit on 2 oz pours: use a big tip, a hot iron or preheat.
* JP3/JP4 set the board ID (silk "ID0 ID1"): fit both headers. Left half
  (half 0): no shunts. Right half (half 1): a shunt on JP3 only.
* Fuses F1/F2/F3: 25 A / 15 A / 10 A ATO blade (local).

## 4. Before you power it

* Continuity check: +12 V input to GND not shorted (J50, J52).
* First power from a current-limited bench supply (12 V, ~1 A) with no
  outputs connected.
