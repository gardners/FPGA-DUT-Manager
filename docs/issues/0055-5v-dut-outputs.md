# 0055: Three 5 V DUT outputs on the power board

Status: open (owner request 2026-11-27). Related: 0047 (power board), 0049
(shield power control), 0051 (KVM deck).

## Request (owner, 2026-11-27)

Some FPGA boards want 5 V instead of 12 V, so the power board should have
**three outputs that can power 5 V DC barrels**. The owner dislikes
compatible, fryable plugs but accepts them for now; the leads will use
different barrel shank lengths (shorter shank = lower voltage). Feed the 5 V
through from the **Molex** (and the PC PSU connector) input. The banana input
has no 5 V, and that's accepted: banana is really only for bring-up testing
of the 12 V side.

## Lead notes / defaults (veto if wrong)

* Source: the Molex 8981 pin 4 (+5 V, until now unused), through its own
  fuse, independent of the LTC4417 12 V selector. The PCIe 6-pin carries no
  5 V, so in practice "PC PSU" means the Molex lead. No 12 V to 5 V converter
  (owner: no 5 V on banana, such is life).
* Each 5 V output gets its own eFuse (the TPS259470 family runs from 2.7 V,
  with its own OVLO set for 5 V) and its own current limit.
* Control: the shield's 8 CTRL lines are all used by the 12 V DUT outputs,
  so the three 5 V outputs share CTRL5-7. A per-channel selector (jumper)
  decides whether CTRLn enables the 12 V or the 5 V output of that channel,
  so only one of the two is ever live on a channel.
* The board-side connector for the 5 V outputs differs from the 12 V screw
  terminals (keyed, so a 5 V lead can't land on a 12 V terminal by mistake).
* A "5 V present" sense into the status path if a spare expander input
  exists, so the host can see that the Molex 5 V is absent (banana-only
  operation).

## 2026-11-27 Progress: designed on the power board (agent, feature/power-5v)

Done in the generator (`hardware/mega-kvm-power/tools/five_volt.py`, plus
`gen_main.py`, `input_stage.py`, `parts.py`, `placement.py`); details,
sizing and justifications in `docs/hardware/power-board.md`, section
"5 V DUT outputs (issue 0055)".

* **Input:** J53 pin 4 -> **F4 10 A ATO** (same holder as F3; 3 x 3 A
  limits = 9.1 A < 10 A; Molex contact ~11 A) -> **SMBJ5.0A** TVS
  (C2758500) -> +5V. Reverse polarity: TVS conducts and blows F4, the
  eFuses block down to -15 V meanwhile. Independent of the LTC4417.
* **Outputs:** 3 x **TPS259470L** (latch-off, same part as the 12 V DUT
  eFuses): ILIM **3.03 A** (1.1 k), shared OVLO **5.90 V** rising / 5.36 V
  falling (392 k / 100 k; >= 350 k on the supply side for reverse
  polarity), dV/dt 2.2 nF (~0.8 V/ms, 0.4 A into 470 uF), ITIMER 4.7 nF.
* **Selector:** JP5-JP7, a 1x3 2.54 mm header + shunt per channel:
  CTRLn -> 1 k -> pin 2; **1-2 = 12 V, 2-3 = 5 V, no shunt = both off**
  (fail-safe; each EN has its own 20 k pull-down; one shunt cannot select
  both, unlike a 3-pad solder jumper). Fit the shunts on 1-2 at box assembly
  to keep 12 V as the default.
* **Connectors:** **JST VH 2-pin** vertical (B2P-VH, C160315, 10 A,
  latching, polarised) J61-J63 on the rear edge at x 171-210, silk
  "DUTn 5V ONLY". No other VH on the board.
* **Status:** 5 V /FLT wire-ORed onto /FLTn (only one of a channel's pair
  can be on); **5V_PRESENT** (divider) on the optional TCA9535 U11 P1.1, and
  EN5V5-7 on P1.2-1.4 (selection readback). The shield has no spare
  expander input and the CTRL cable is full, so U11 (DNP by default) is the
  only host path. A green "5V" LED D601 sits by J53.
* **Board:** outline 230 x 138.5 mm and mounting holes unchanged; the fan
  block moved 39 mm forward (y 40-111) to free the rear edge. The case reads
  only the outline, holes, J10-J17 and J50-J54, so its fit is unchanged
  (rebuilt: "Conflicts / problems: none").
* **Results:** ERC 0, DRC 0 (unrouted only), schematic parity clean; BOM,
  CPL, PDF and renders regenerated.

Open for the owner (also in power-board.md): TPS259470L has no JLC stock
(shared with the 12 V outputs; TPS259470A / TPS259474L are stocked
alternatives); fit U11 by default; shunt default 1-2; 8 rear lead holes are
enough only for one lead per channel; 3 A per output and 0.2-0.4 V drop at
full load.

### 2026-11-27 owner (round 14) and lead

* **Auto-retry is fine.** All 12 eFuses (8 x 12 V DUT, 3 x 5 V, always-on)
  are now TPS259470ARPWR (C3662799, stocked); the latch-off L part showed 0
  stock. Same footprint, so latch-off stays a drop-in. ERC 0 / DRC 0
  (unrouted only) after the rebuild.
* **First 5 V board: a K325T board** that prefers **6 V** and probably needs
  at least 5 V. It claims 2 A; the owner expects ~3 A with gigabit
  Ethernet, SD card and GPIO loads. The owner will try it at about 4.5 V on
  the bench: if it only draws more current, the Molex 5 V path stays; if it
  misbehaves, add a 12 V -> 6 V step-down.
* Lead notes for that decision:
  * Through the Molex path the board sees about 4.6-4.8 V at 3 A (PSU
    regulation ±5 %, 18 AWG lead, fuse, eFuse), so 4.5 V is the right
    worst case to test. Watch for resets when the gigabit link comes up and
    under SD/GPIO load, not just at idle (that is when the Mimas browned
    out on USB power).
  * 3 A per output is too tight for a board that may draw 3 A: the ILIM
    would trip on peaks. If the 5 V path stays, raise ILIM to about 4 A
    (R_ILM about 820 R), but three of those can reach 12 A, beyond the
    Molex 5 V contact (~11 A) and the 10 A fuse.
  * A 12 V -> 6 V buck per output fixes all three at once: correct
    voltage, works from every input including banana, and moves the load
    onto the 12 V bus (3 x 18 W = 54 W, about 5 A at 12 V). Pad-free 3-4 A
    bucks with ≥ 17 V input exist in SOT-23-6 / TSOT-23-8 (TPS563201-,
    MP2315-class; to be checked for stock). The 5 V eFuse OVLO (5.9 V)
    would then move to about 6.9 V.

### 2026-11-27 owner (round 15): dedicated 6 V outlet

* Better to have an **on-board 12 V -> 6 V step-down for the K325T board**,
  as a **dedicated 6 V outlet** (a 9th output), still behind an eFuse so it
  can be switched off, controlled from the I2C IO expander if it has a GPIO
  for it. The owner will still report the K325T at 4.5 V.
* Lead: the power board's TCA9535 (U11, 0x24) has P1.5-P1.7 spare. P1.5
  drives the 6 V enable (the expander powers up with all pins as inputs, so
  a pull-down keeps the outlet off until the host turns it on); a spare pin
  reads back its /FLT or power-good. U11 becomes fitted by default. The 5 V
  outputs stay as they are. Host control needs a supervisor change (the
  shield I2C master must write U11; today it only runs the shield
  expanders): follow-up together with the fan control.

### 2026-11-27 Progress: 6 V outlet designed (agent, feature/power-6v)

Generator `hardware/mega-kvm-power/tools/six_volt.py` (+ `gen_main.py`,
`placement.py`, `pcb_build.py`); details, sizing, thermal and the host
register sequence in `docs/hardware/power-board.md`, section "6 V outlet".

* **Chain:** VBUS -> **U71 TPS259470A** (5 A, shared 14.8 V OVLO) -> VIN6 ->
  **U73 TPS565201DDCR** (C327676, 9.96k stock, $0.78; 5 A, 500 kHz,
  TSOT-23-6 without pad) -> L70 4.7 uH FXL1040 (C167230, 20 mOhm, Isat
  15 A) -> +6V (27.0 k / 3.92 k 0.1 %: 5.995 V, +-1.1 %) -> **U72
  TPS259470A** (ILIM 4.66 A = 715 R, OVLO 6.90 V, UVLO 5.38 V) -> J70.
* **Why a 17 V buck:** no leaded (pad-free) synchronous buck >= 24 V and
  >= 4 A is stocked (SY8205, TPS54540/531/560, LMR33640, AOZ1284 have
  exposed pads; LMR51440/50, JW5068, TPS56637 are QFN/WSON; the SOT-23
  parts >= 24 V stop at 3 A). U71 keeps VBUS spikes (TVS clamp up to
  24.4 V) off it, like every other VBUS load, isolates a failed buck from
  VBUS, and leaves the buck unpowered while the outlet is off.
* **Control:** U11 TCA9535 (0x24) **fitted by default** now (with R5-R7,
  C7). **P1.5** -> 1 k -> 6V_EN (20 k pull-down: off while P1.5 is an input,
  i.e. after every expander reset) -> U71 EN, and through a 1N4148WS holds
  U72 off; **P1.6** = /FLT of U71 and U72; **P1.7** = 6V_PG (OUT6V > ~4.6 V).
  Host: write 03h <- DFh before 07h <- DFh (the output latch defaults to 1),
  then 03h bit 5 = on/off. U11 runs from the board's own 3V3; JP1 not needed.
* **Connector:** **Molex Micro-Fit 3.0 2x2 right-angle 43045-0400**
  (C122413, 44.5k, $0.34; 8.5 A per contact, latching), pins 1-2 GND, 3-4
  +6 V, on the rear edge between J63 and H5 (x 211-222). Silk "DUT 6V ONLY
  (K325T)", green "6V" LED D741 beside it. Cannot mate with the 5 V VH, the
  Mimas Mini-Fit Jr or the 12 V screw terminals.
* **Budget / heat (4 A out):** ~2 W lost in the chain (~92 %), VBUS +2.2 A
  at 12 V (2.5 A at 10.5 V). U73 ~0.75 W, ~+40-45 K on the 2 oz pours; L70
  ~0.45 W; U72 0.45-0.72 W.
* **Board:** fan block moved another 20 mm forward (y 60-131) for the buck
  (x 171-229, y 40-58); U71 on the VBUS pour by the always-on cell, VIN6 on a
  B.Cu strip. Outline, holes, J10-J17, J50-J54 unchanged; case rebuilt:
  "Conflicts / problems: none".
* `pcb_build.py` now builds connectivity before filling zones: island
  removal had been nondeterministic and left the VBUS, AON12 and OUTn pours
  (and sometimes VS1-3, V2/V3) unfilled in earlier outputs.
* **Results:** ERC 0, DRC 0 (unrouted only), schematic parity clean; BOM,
  CPL, PDF and renders regenerated.

Open (power-board.md "6 V outlet: open questions"): a 9th rear lead hole
in the case; 6.0 V at the buck vs ~6.1 V to offset the eFuse/lead drop at
4 A; cable gauge/plug for the K325T; LCSC numbers for the 0.1 % feedback
resistors. Host control (supervisor I2C writes to 0x24) is a follow-up with
the fan control.

## 2026-12-08 owner round 16: every 5 V output gets its own 5 A supply (logged before implementation)

Context: the K325T (on relay 5 today, about 3 A) resets itself under load and at idle, with a power-on reset (hardweb).
The design's 4 A 6 V outlet (J70) and the 3 A PSU-passthrough 5 V outputs (J61-J63) were judged too weak.

Owner (2026-12-08): "making the K325T PSU be 5V instead of 6 is fine for consistency with 5V boards. But we should
have a separate supply for each, so that each one can have 5A, which should be plenty."

Lead interpretation (defaults, veto-able):
* The **K325T outlet becomes 5 V** (no 6 V anywhere). It stays a separate, I2C-switched outlet (TCA9535 P1.5,
  PG/FLT readback), so channels 5-7 stay free for other 5 V boards.
* **Each 5 V output (J61-J63 and the K325T outlet: 4 in all) gets its own 12 V -> 5 V buck**, rated for 5 A
  continuous with margin (buck rated >= 6 A), and its own output eFuse with its current limit set just above 5 A.
  The PSU 5 V passthrough from Molex pin 4 is dropped, so the 5 V outputs now also work on banana and PCIe input.
* Connector: the K325T outlet moves to the same JST VH 2-pin as J61-J63 ("5V ONLY"), so every 5 V lead is the same.
* Budget: 4 x 25 W = 100 W, about 9.3 A at 12 V on top of the DUT 12 V outputs. The input fuses and the LTC4417 path
  limit the sum, so check it against each input, especially the Molex 10 A input.

### 2026-12-08 Progress: four 5 V buck outputs designed (agent, feature/power-5v-bucks)

Generator `hardware/mega-kvm-power/tools/five_volt.py` (one `chain()` block
used four times; `six_volt.py` removed) + `gen_main.py`, `input_stage.py`,
`parts.py`, `placement.py`, `gen_footprints.py` (new RPA0010A land
pattern), `lib/` (TPS56837 and TPS25970 symbols). Details, budget and
thermal in `docs/hardware/power-board.md`, "5 V DUT outputs (issue 0055,
owner round 16)".

* **Chain per output** (J61-J63 = DUT5-7 via JP5-7 / CTRL5-7, J64 = K325T
  via U11 P1.5): VBUS -> **TPS259470A** input eFuse (5 A, 14.8 V OVLO) ->
  **TPS56837RPAR** buck (C22428366, 9,527 in stock, $2.49; 4.5-28 V, 8 A,
  500 kHz, valley limit 6.0 A min) with **FXL1040-3R3-M** (C167229; stock
  not shown by jlcsearch, Sunlord MWSA1004S-3R3MT C408483 as second source),
  5.10 V -> **TPS25970ARPWR** output eFuse (C5219036, 2,986, $0.97; same
  RPW package/pinout as the TPS259470; ILIM 6.03 A = 953 R, OVLO 5.90 V,
  EN from the buck's PG) -> JST VH 2-pin (C160315, 167k).
* **Ratings per output:** 5 A continuous, limit 5.5-6.4 A (below the
  buck's 6.9 A minimum, so the eFuse trips and reports), 1.0 V/ms inrush,
  ~5.0 V at the header at 5 A; ~1.75 W lost per chain (~93.5 %), 2.27 A
  from VBUS at 12 V (2.6 A at 10.5 V); buck ~+32-40 K.
* **Removed:** Molex pin 4 path (F4, SMBJ5.0A D600, C600/C601, 5V_PRESENT
  divider R601/R602, D601 + R603, +5V strips); J53 pin 4 now NC. 6 V outlet
  (U71-U73, L70, J70 Micro-Fit, D730, D740/D741). **U11 P1.1 now reads
  /VALID1** (banana selected) for host power budgeting.
* **Input budget (does not fit, reported):** 4 x 5 V at 5 A = 9.1 A at 12 V;
  with the always-on group 13.2 A. Banana: fits (~6.8 A left for 12 V DUTs).
  PCIe: 0.7 A over the 150 W spec (within the 15 A fuse). **Molex: 3.2 A
  over**; with every output at full load on Molex, F3 (10 A) or the PSU's
  OCP eventually opens and every output, the always-on group included,
  goes off. Options in power-board.md: A host budget from P1.1 (rec.),
  B banana for full racks, C second PCIe input, D lower ILIMs on DUT5-7.
* **Board:** four 14.4 mm columns in the rear-right corner (x 170-228,
  y 1-63), input eFuses on the VBUS pour with B.Cu strips to the columns;
  fan rows moved 4 mm forward (y 64 + 17 k). Outline, holes, J10-J17,
  J50-J54 unchanged; J61-J63 moved 1.6-2.2 mm left, J64 at x 216.5 (where
  J70 was). Case rebuilt: rack "Conflicts / problems: none".
* **Results:** ERC 0, DRC 0 (unconnected only), schematic parity clean;
  BOM, CPL, PDF, renders regenerated.

Defaults taken (veto-able): TPS56837 over TPS56637; input eFuse per buck;
ILIM 6.03 A; 5.10 V; OVLO 5.90 V; output EN from PG; P1.1 = /VALID1; J64
VH replaces J70; fan rows moved. Open (power-board.md "5 V DUT outputs:
open questions"): input budget option, 5.1 vs 5.0 V, no reverse blocking on
the TPS25970A, shunt default, case label `extra: ['6V']` -> `['K325T']`
(case agent), corner heat (~7 W), large DUT input capacitance, inductor
stock.

## 2026-12-09 owner round 17: split the power feed into two domains (logged before implementation)

Round 16 (branch `feature/power-5v-bucks`, 4773bb6) put all four 5 A bucks on one VBUS: with the always-on
group that is 13.2 A at 12 V, 0.7 A over the PCIe spec and 3.2 A over the Molex input.

Owner (2026-12-09): "Add a 2nd PCIe 8-pin connector and also a 2nd Molex connector, so that we can split the power
feed into two roughly equal domains. In fact, maybe it becomes two independent identical half-boards with I2C ID and
chain between them?" (This answers the round-16 budget question: more inputs, not a software budget.)
Also: number owner questions so they can be answered by number.

Lead proposal sent to the owner (numbered questions, defaults veto-able):
* Q1 Rec: two identical half-boards (~115 x 138.5 mm, side by side in today's 230 mm footprint), each with its own
  banana + PCIe 8-pin + Molex inputs and LTC4417, its own VBUS, 4 DUT channels, 2 x 5 V buck, 1 Mimas, 4 fans, its own
  always-on eFuse. ID jumper sets the I2C addresses (TCA9535 0x24/0x25, TCA9548A 0x70/0x71, TMP75).
  Chain: the control header in/out pass shifted CTRL lines (board 0 uses CTRL0-3 and forwards CTRL4-7 as the next
  board's CTRL0-3), plus I2C/INT through and master-on. Alt: one board with two VBUS domains.
* Q2 Rec: per half, CH3 switchable 12/5 V plus one dedicated I2C-switched "5V ONLY" outlet (2 bucks per half, 4 in all;
  the K325T takes a dedicated outlet). Alt: CH2-3 switchable, no dedicated outlet.
* Q3 Rec: no power cross-link between halves (each LTC4417 owns its VBUS); run both halves from one PC PSU with two of
  its PCIe leads. Alt: a VBUS bridge.
* Per half at full 5 V load: 2 x 2.27 A + ~2.5 A always-on = ~7 A, leaving ~5.5 A (PCIe) / ~3 A (Molex) for the four
  12 V channels.

### 2026-12-09 owner answers (round 17)

* Q1 "Q1 rec": two identical half-boards. Owner's reasons: redundancy in the face of failure, and the cost of having
  several identical boards assembled.
* Q2: each half has **4 fixed 12 V channels + 2 fixed 5 V channels**. "NO CHANNEL CAN SWITCH VOLTAGE SO THAT WE CANT
  FRY THINGS VIA SOFTWARE." So the JP5-7 12/5 V selectors and the CSEL wiring go; every connector's voltage is fixed by
  hardware (VH for 5 V, screw terminals for 12 V). The K325T just uses one of the four 5 V outlets.
* Q3: "The two halves can be fed from separate power sources. That's the whole point of this." No VBUS link between
  halves.

Lead defaults for the implementation (veto-able): the 12 V channels are on the control header's CTRL lines (board 0
uses CTRL0-3 and forwards CTRL4-7 shifted to the next board's CTRL0-3); the 5 V outlets are switched by each half's
TCA9535 over I2C (as the K325T outlet is in round 16), with PG/FLT readback. An ID jumper sets the I2C addresses.
Work goes to branch `feature/power-halves` (from `feature/power-5v-bucks`).

### 2026-12-09 owner: every output switched over I2C (round 17 change)

Owner: "I think actually all loads get switched via I2C io expander. That simplifies the wiring loom from Arduino
(or FPGA board) to the chain of power boards."

So the CTRL lines and the 11-pin control header (J3) go: each half's I2C expander switches all six outputs (4 x 12 V,
2 x 5 V), default off at power-up, with PG/FLT readback. The chain between halves (and from the controller: shield,
Arduino or another board) is I2C (+ /INT, GND, and the logic supply/PRESENT as the agent works out). The ID jumper
gives each half distinct addresses. The shield's PWR_CTL0-7 (expander A P2.0-7) are no longer needed for the power
board; follow-up for the shield pin plan. Agent on feature/power-halves told.
* Owner refinement (same day): the chain is **I2C + GND only, no interrupt**; the host polls /FLT and PG. Each
  output has an LED by its connector, driven from the output, lit while it is live (round 16 already had them:
  4.7 k LED + bleed on each 12 V output, green LED on each 5 V output; the agent keeps them on every output).
  Each half powers its own I2C logic and pull-ups; an unpowered half must not hold the bus low.

### 2026-12-09 Progress: two identical half-boards designed (agent, feature/power-halves)

Generator `tools/gen_half.py` + `tools/placement_half.py` (board
`mega-kvm-power-half`, 115 x 138.5 mm); `five_volt.py` gained `half=True`,
`input_stage.py` a master link (`link=True`); `build_all.sh` builds the half
by default, the round-16 one board with `LEGACY=1` (the case still reads it).
Details: `docs/hardware/power-board.md` "Two half-boards (round 17)".

* **Per half:** own banana/PCIe/Molex inputs + LTC4417 + VBUS (no power link),
  4 fixed 12 V channels CH0-3 (screw terminals), 2 fixed 5 V outlets 5VA/5VB
  (JST VH, own buck + eFuses, 5 A), always-on eFuse with 1 Mimas outlet, the
  GS105 jack, 4 fans (2 x EMC2302 behind a TCA9548A), TMP75. JP5-7/CSEL gone:
  no output can change voltage. Every output has an output-fed live LED by its
  connector (CH0-3 D101-D131, 5VA/B D602/D642, always-on D181).
* **All outputs switched over I2C** (owner change, same day): U11 **TCA9539**
  (0x74 + ID; not the TCA9535, whose 0x24-0x27 range collides with the front
  panel's 0x25/0x26/0x27) drives the six enables, reads /FLT x 7, both 5 V PG
  and /VALID1. Every EN has a 1 k + 20 k pull-down: off at power-up, in reset,
  unpowered or while the pins are inputs. CTRL lines, J3, PRESENT gone.
* **Chain = I2C + GND only** (owner refinement): J5 IN / J6 OUT, JST PH 3-pin
  (GND, SDA, SCL), wired 1:1; no /INT, no supply. Each half pulls up from its
  own 3.3 V through a Schottky; a TCA4307 (C880333) isolates the local
  devices, so an unpowered half neither clamps nor back-feeds the bus. 3.3 V
  bus: a 5 V Arduino needs a level shifter at its end.
* **ID** JP3/JP4 (2 bits, up to 4 halves): TCA9539 0x74-0x77, TCA9548A
  0x70-0x73, TMP75 0x48-0x4B, EMC2302 0x2E behind each switch.
* **Master:** J54 rocker per half + optional J55 MASTER LINK (signal only:
  one rocker switches both linked halves).
* **Budget per half:** always-on ~2-2.5 A + 2 x 5 V full 4.54 A = ~7 A at
  12 V; left for the four 12 V channels: PCIe ~5.5 A, Molex ~3 A, banana
  ~13 A.
* **Results:** ERC 0, DRC 0 (unrouted, parity clean), 302 parts; BOM, CPL,
  PDF, renders in `hardware/mega-kvm-power/out/`.

Open questions (numbered, rec + alt, in power-board.md "Round 17: open
questions"): 1 one rocker + link vs rocker per half; 2 level shifter at a
5 V controller vs on each half; 3 TCA9539 vs TCA9535; 4 STATUS header
unfitted; 5 fan assignment spread over both halves. Case and shield changes
listed in power-board.md "Changes needed elsewhere" (not done here).

### 2026-12-09 owner answers on the half-board questions (logged before implementation)

Owner: "Q1. Rocker on each half. Q2: level shifter on each half-board. Or just use 5V I2C expanders? They don't need
to be fast... Q3: Whatever is available, 5V tolerant, and ideally THT? Q4: Faults read over I2C. Q5: half and half,
so that the boards are identical. There is no shield in the end, just a 5V I2C lead to the Arduino? Or do we just
specify a 3.3V arduino. That's probably easier, right? Then it also makes direct FPGA control easier. Or better, if
we use 5V tolerant I2C, and make the I2C connector have I2C power and GND?"

Lead decisions (veto-able):
* Q1: a rocker on each half; the J55 master link goes.
* Q2/Q3: chain connector becomes **4-pin GND, VIO, SDA, SCL**. VIO is the controller's logic supply (1.8-5.5 V), used
  only as the level reference and for the controller-side pull-ups (microamps). Each half has a **PCA9306** (C123752,
  58.8k in stock) between the VIO bus and its own 3.3 V bus; its EN follows the local 3.3 V, so an unpowered half is
  isolated from the bus (replaces the TCA4307). So a 5 V Arduino, a 3.3 V Arduino and an FPGA board all plug in
  directly; nothing has to be specified for the controller.
* Expander: **MCP23017** (16 I/O, 1.8-5.5 V, all pins inputs at power-up, so the 20 k pull-downs keep outputs off).
  THT **MCP23017-E/SP, SPDIP-28** (C647352, only 97 in stock on 2026-12-09) in a socket, with the SOIC-28
  MCP23017-E/SO (C47023, 2,836) as the same-chip fallback footprint choice. Address 0x20-0x23 by the 2-bit ID. GPA7
  and GPB7 used as outputs only (current silicon: output-only). PCF8574 rejected: its pins come up high with a weak
  pull-up, which can switch an eFuse EN on at power-up.
* The power chain is its own I2C bus, driven by the controller (Arduino or an FPGA board), not the shield's bus, so
  address clashes with the shield/front panel no longer matter.
* Q4: faults read over I2C only; the STATUS header J4 is removed.
* Q5: each half drives 4 of the 8 fans (the boards stay identical); which fans plug into which half is cabling:
  spread each area across both halves.

### 2026-12-09 Progress: round 17b applied (agent, feature/power-halves)

Implemented the owner answers / lead decisions above (details in
power-board.md "Two half-boards (round 17)", rewritten):

* Rocker on each half (J54); the J55 master link and its parts are gone.
* Chain: JST PH 4-pin **GND, VIO, SDA, SCL** (B4B-PH-K-S C131334), IN = OUT
  1:1. **Translator: TCA9517ADGKR** (C201698, 15k) instead of the PCA9306:
  the PCA9306 datasheet requires VREF1 <= VREF2 - 0.6 V (VREF1 <= 3.3 V), so
  with the local 3.3 V on VREF2/EN (needed to isolate an unpowered half) a
  5 V controller fails, and with VIO on VREF2/EN 1.8/3.3 V controllers fail
  and a dead half stays connected. The TCA9517A takes 0.9-5.5 V on the A side
  and 2.7-5.5 V on the B side in either order, is high-Z when unpowered, and
  puts its non-offset A side on the shared bus (halves in parallel), the
  static-offset B side on the half's local 3.3 V bus. 10 k VIO pull-ups per
  half (4 halves = 2.5 k, 2 mA at 5 V), 4.7 k local. 5 V Arduino, 3.3 V
  Arduino and FPGA boards all connect directly (VIO from their I/O rail).
  TCA4307 and the Schottky pull-ups removed.
* **MCP23017-E/SP** (SPDIP-28, socket; C647352, only 97 in stock; SOIC
  MCP23017-E/SO C47023, 2,836, as the same-chip fallback), local 3.3 V,
  0x20 + ID, /RESET 10 k + 100 n. GPA0-5 = 6 enables, GPA7 (output-only) =
  LOCATE LED, GPB7 unused; inputs /FLT0-3, /FLT_AON, /VALID1 and one OK line
  per 5 V outlet (live and not faulted: /FLT on the PG divider, now
  10 k / 15 k so it stays under VDD + 0.6 V at the 5.9 V OVLO).
* STATUS header J4 removed. Fans: 4 per half; cabling spreads each area
  over both halves (documented).
* Address map (own bus): MCP23017 0x20-0x23, TCA9548A 0x70-0x73, TMP75
  0x48-0x4B, EMC2302 0x2E behind each switch.
* ERC 0, DRC 0 (unrouted), 298 parts. Case change list: two rocker holes,
  new mounting holes, two halves, 5 V leads. Shield: no power-board
  connection at all.

Open (power-board.md "Round 17b: open questions"): 1 TCA9517A vs PCA9306,
2 SPDIP socket vs SOIC, 3 combined 5 V OK line vs separate /FLT + PG,
4 chain pull-ups on every half vs half 0 only.

### 2026-12-09 owner answers on round 17b (logged before implementation)

Owner: "Q1: SOmething that works at 3.3V, so we dont have level converters on the I2C bus. If you need a level
shifting buffer on its outputs to the relay input things, then do that. Q2. We only need to make 1 - 5 of these, so
low stock for DIP is fine. Q3: "Q3 rec". Q4: Q4 rec -- each half has to work alone."

Lead decisions:
* The chain is a plain **3.3 V I2C bus**: no level translator (TCA9517A removed); the controller must be 3.3 V
  (3.3 V Arduino-class board or an FPGA board). Chain connector back to JST PH 3-pin GND/SDA/SCL (no VIO).
* Because each half must work alone and the halves can be powered from separate sources, an unpowered half must
  still not clamp or back-power the bus: the agent verifies in datasheets whether the bus-facing chips are
  high-impedance when unpowered, and otherwise keeps a same-voltage (3.3 V to 3.3 V) isolation buffer plus
  Schottky-isolated pull-ups (as in round 17a). That is isolation, not level conversion.
* The expander outputs drive the eFuse EN pins at 3.3 V; EN thresholds are about 1.2 V, so no output buffer is
  needed (agent confirms against the TPS259470/TPS25970 datasheets).
* MCP23017 DIP-28 in a socket stays (1-5 boards, so low stock is fine). Q3: one OK line per 5 V outlet. Q4: 10 k
  chain pull-ups on every half.

### 2026-12-09 Progress: round 17c applied (agent, feature/power-halves)

* Chain = plain 3.3 V I2C: TCA9517A and VIO removed; J5/J6 JST PH 3-pin
  GND/SDA/SCL (C131339), 1:1. 3.3 V controllers only; a 5 V Arduino needs its
  own shifter at its end (documented, not on the board).
* Datasheet check (quotes in power-board.md "Unpowered half"): **MCP23017
  clamps** (DS20001952D abs max "-0.6V to (VDD + 0.6V)" on all pins, IIK for
  VI > VDD); TCA9548A (SCPS207H: VI max 7 V, 5 V tolerant, hot insertion) and
  TMP75 (SBOS288M: SDA/SCL abs max 6.5 V, not V+ + 0.3) do not. So each half
  keeps a **TCA4307** (C880333; 3.3 V both sides; SCPS270B 7.3.5 high-Z below
  UVLO) between the chain and its local devices, and the chain pull-ups (10 k
  per half) are fed from the local 3.3 V through a BAT54WS. TI's common-node
  caveat (8.2.1.2) concerns a controller that is itself behind a buffer; ours
  sits on the shared node, one buffer per path (8.2.1.1 allows two).
* EN drive: MCP23017 VOH >= VDD - 0.7 V -> EN >= 2.35 V worst case through
  1 k / 20 k vs VUVLO(R) max 1.223 V (TPS25947) and VEN_ON max 1.26 V
  (TPS56837); VOL 0.6 V -> EN <= 0.57 V vs falling minimum 1.0 V. No output
  buffer needed.
* Kept: MCP23017-E/SP in a DIP socket, one OK line per 5 V outlet, 10 k
  chain pull-ups on every half. ERC 0, DRC 0 (unrouted), 298 parts.
* Open: 1 TCA4307 per half (rec) vs MCP23017 behind a mux channel without a
  buffer (alt).

* Owner (same day): "So is it possible to have dual I2C headers, one for 5V arduino and one for 3.3V? For arduino it
  would go in to that one on the first board, then chain via 3.3V out to 3.3V in I2C on the 2nd board."
  Lead: yes. Each half gets three I2C headers: **3V3 IN** and **3V3 OUT** (the plain 3.3 V chain, PH 3-pin) and
  **5V IN** (for a 5 V Arduino: GND, +5V from the Arduino, SDA, SCL; a different PH pin count so it can't be swapped
  with the 3.3 V ones). Behind 5V IN, a TCA9517A powered on its B side (VCCB) by the Arduino's 5 V and on its A side
  (VCCA, no static offset) by the half's 3.3 V; the A side joins the 3.3 V chain bus. Datasheet: any supply order,
  I2C pins high-impedance and 5.5 V tolerant when unpowered, so an unused 5V IN (no Arduino) and an unpowered half
  both stay off the bus. The B side's ~0.5 V buffered low is well below the ATmega's 0.3 x 5 V input low. Only one
  5V IN in a chain may be used (one controller).

### 2026-12-09 Progress: round 17d applied (agent, feature/power-halves)

* Each half has three I2C headers: J7 **5V IN** (JST PH 4-pin: GND, +5V from
  the Arduino, SDA, SCL; C131334), J5 **3V3 IN** and J6 **3V3 OUT** (PH 3-pin,
  plain 3.3 V chain, 1:1). TCA4307 isolation kept.
* Behind 5V IN: **TCA9517ADGKR** U19 (C201698). B side (VCCB = Arduino 5 V,
  ~0.5 V buffered low) to the Arduino; A side (VCCA = local 3.3 V, reference
  only, hard low) on the shared chain beside the TCA4307 IN sides; EN tied to
  VCCB; 10 k pull-ups to the Arduino 5 V. Checked in SCPS245E: any supply
  order (9); I/Os 5.5 V tolerant and drivers off while VCCB < 2.5 V or
  VCCA < 0.8 V (7.1, 9), so an unused 5V IN or an unpowered half stays off
  the bus; "the A-side can be connected directly to any other buffer", only
  the B side must not see rise-time accelerators (7.1); "VCCA is only used to
  provide the 0.3 x VCCA reference" (the Arduino powers U19).
* One controller per chain (one 5V IN or one 3.3 V controller). Limitation:
  the Arduino reaches the chain through the half it plugs into, so that half
  (half 0) must be powered.
* ERC 0, DRC 0 (unrouted), 304 parts. Case list: three I2C headers per half.

### 2026-12-09 owner: JLC assembles; SMD except where THT makes sense mechanically

Owner: "ok, make it all SMD except where THT makes sense mechanically, and we get JLC to assemble. I'm not going to SMD
something like this without practice and a decent oven, neither of which is on my radar soon."

So: the MCP23017 goes back to SMD (MCP23017-E/SO, SOIC-28W, C47023; the DIP-28 socket is dropped, reversing the
earlier THT preference). Connectors, fuse holders, banana sockets, fan headers and the ID jumper headers stay THT
(mechanical). Every fitted part gets a real LCSC number (no "TBD") and the BOM/CPL are made JLC-assembly ready,
THT parts included where JLC can fit them.
* Owner (same day): "Q1. Keep the buffer. Q2. If the arduino is plugged in, it's 5V is supply is used to derive the
  3.3V. There's no separate 3.3V supply. so add the regulator." So the TCA4307 stays, and each half gets a small
  3.3 V LDO fed from the 5V IN header's +5V that supplies the TCA9517A's VCCA (reference only), so a 5 V Arduino
  reaches every live half whichever half it is plugged into.

### 2026-12-09 Progress: round 17e applied (agent, feature/power-halves)

* MCP23017-E/SO (SOIC-28W, C47023, 2,836) replaces the DIP-28 + socket. Every
  other part was already SMD except the mechanically justified THT ones
  (banana sockets, ATO fuse holders, power/signal connectors, fan headers,
  screw terminals, barrel jack, ID headers).
* Every fitted part has an LCSC number except F1-F3: no ATO PCB fuse holder is
  in the JLC catalogue, so they are consigned (or hand-soldered). New picks:
  UNI-ROYAL/Samsung basic passives, 470 uF 25 V polymer 10x10 SMD (C5246547),
  BCIHP1040SC-3R3M inductor (C2921228, 236), KT-0603G / 19-217 LEDs, L78L33
  C14170, KF128 terminals C474952, Mini-Fit 2-pin C234186, PJ-102AH C3096093
  (129; PJ-102A C20518877 second source), Mini-Fit 2x4 C293503 (PCIe keying
  to check), TE 350211-1 C305826 for the Molex 8981 header.
* 5V IN: U19's VCCA now comes from an XC6206P332MR-G LDO (U20, C5446, basic)
  on the Arduino's 5 V, with A-side pull-ups via BAT54WS + 10 k, so a 5 V
  Arduino plugged into any half reaches every live half even if its own half
  is off; the dead half's TCA4307 is high-Z.
* `tools/jlc_export.py` writes `out/mega-kvm-power-half-jlc-bom.csv` (79
  lines) and `-jlc-cpl.csv` (302 placements). Rotations to check in JLC's
  preview listed in power-board.md "Assembly at JLC". LTC4417 stock is 20.
* Estimated parts cost per board: ~$156 for 2 boards, ~$105 for 5 (incl. $3
  per extended line per order; excl. PCB/assembly fees).
* ERC 0, DRC 0 (unrouted).

### 2026-12-09 merged; owner: all THT parts hand-fitted (logged before implementation)

`feature/power-halves` merged into `feature/foundation` (5bca59b) on the owner's word ("mer power halves").

Owner: "Any THT parts I can deal with myself. Prices in USD or AUD? If its cheaper for me to fit all the THT parts
after buying them via digikey, that's what I want to do. q2: er, which PCIe header? Oh, the power connectors? Sounds
like more THT parts for me to put on here. Q3: See above. But, yes, using more common resistor values is smart."

Lead plan (round 17f, branch feature/power-halves):
* JLC assembles the SMD parts only; **every THT part is left off the JLC BOM/CPL** and bought by the owner (DigiKey)
  and hand-fitted: banana sockets, fuse holders, PCIe/Molex/Mini-Fit/VH/PH/XH connectors, screw terminals, fan
  headers, barrel jack, ID headers. A separate THT BOM with DigiKey part numbers and prices.
* PCIe input: the PCIe-keyed Molex 45558-0002 (bought by the owner) replaces the JLC-stocked 39-28-1083.
* Resistors moved to JLC basic values where the circuit allows (re-check every divider and limit).
* Prices were USD (jlcsearch); the report gives USD with an AUD estimate.

### 2026-12-09 Progress: round 17f applied (agent, feature/power-halves)

* JLC files are SMD only (54 BOM lines, 277 placements, every line with an
  LCSC number). The 25 THT parts per board are hand-fitted:
  `out/mega-kvm-power-half-tht-bom.csv` (board side with Molex/JST/Littelfuse/
  Phoenix/CUI MPNs, DigiKey numbers and prices from digikey.com, then the
  cable-side housings and crimps). Data in `tools/tht_parts.py`.
* PCIe: Molex 45558-0002 is a 6-pin right-angle part (obsolete); the
  PCIe-keyed 8-pin Molex header is right-angle 0455860005. No vertical
  PCIe-keyed 8-pin found: owner question (power-board.md "Round 17f: open
  questions"). Molex 15-24-4048 is a free-hanging housing (obsolete); TE
  350211-1 is the PCB header (check vs footprint). Banana sockets: not at
  DigiKey.
* Resistors moved to JLC basic values with set points re-checked: eFuse
  ILIM 665 -> 680 (4.90 A), 5 V output ILIM 953 -> 1 k (5.75 A), 5 V OVLO
  470 k / 120 k (5.90 V), AON UVLO 15 k (9.2 V), shared OVLO 56 k / 4.99 k
  (14.67 V), R502 100 R, feed-forward 100 pF. LTC4417 dividers (1M27, 33k2)
  kept. Extended JLC lines: 21 of 54.
* Cost per board (parts; excl. PCB/assembly fees): ~$146 USD / ~A$222 for 2
  boards, ~$116 / ~A$177 for 5 (1 USD = 1.521 AUD, 2026-12-09).
* ERC 0, DRC 0 (unrouted).

### 2026-12-09 owner answers on round 17f (logged before implementation)

Owner: "Q1. right angle is fine. q2. I'll buy them from jaycar or somewhere local if I need them. q4. the one used on
5.25" floppy drives, so that it can mate with the matching ones on PC power supplies. Are they 10A limited or more?
They look pretty chonky."

* PCIe input J52: right-angle PCIe-keyed Molex 0455860005, plugged from the front (new footprint, case cut-out).
* Banana: owner buys locally (Jaycar or similar); keep a generic 4 mm footprint and document the hole/pad sizes
  and the panel-mount alternative.
* Drive-power input J53 (owner's "q4" = Q3): the standard 5.25-inch drive power header (AMP/TE Mate-n-Lok
  350211-1, mates the Molex 8981 plug on PC PSUs). Rating: the 8981-series contacts are about 11 A per contact
  (18 AWG), and there is only one +12 V pin, so the 10 A fuse F3 stays the input limit.

### 2026-12-09 Progress: round 17g applied (agent, feature/power-halves)

* IN1: the PCB banana sockets J50/J51 are replaced by one Phoenix MKDS 5/2-9,5
  screw terminal J50 (1714971, 277-1271-ND, 30 A UL, AWG 24-10, wire entry at
  the front edge; +12V / GND on silk); the owner's panel-mount 4 mm sockets
  (bought locally) are wired to it. IN1_RAW F.Cu polygon from J50 to F1. New
  project footprint; Phoenix's drawing returned 403, so drill/outline are
  assumed and flagged.
* IN2: J52 = right-angle PCIe-keyed Molex 0455860005 (0455860005-ND), mating
  face on the front edge (x 81.7-100.8), latch up; pins 1-3 +12 V, 4-8 GND.
  Footprint = KiCad Mini-Fit Jr 5569-08A2 R/A with pegs (Molex drawing not
  retrievable here: check). Rocker J54, JP2, H4 and the master passives moved.
* IN3: J53 = TE 350211-1; new footprint from TE drawing 350211 rev U6 (5.08 mm,
  holes 1.78 mm, no pegs, 23.24 x 8.26 mm). Pin 1 +12 V (yellow), 2-3 GND, 4
  +5 V n.c.; rated 12 A (DigiKey) vs the 10 A fuse F3. DigiKey stock 0 today.
* THT BOM and cable side updated (panel banana sockets, ferrules/ring lugs,
  ATO fuses: local, owner). Case list: four panel banana holes, PCIe opening
  ~22 x 14 mm per half at x 81.7-100.8 (or plug inside the case).
* Cost per board: ~$138 / A$210 (2 boards), ~$108 / A$164 (5 boards).
* ERC 0, DRC 0 (unrouted).

* Owner (same day): "just put some big fat screw terminal block on the board for the banana leads to connect to."
  So the PCB banana sockets go: a 2-pole high-current screw terminal (>= 30 A, takes 10-12 AWG) replaces them; the
  panel-mount banana sockets (bought locally) are wired to it.

### 2026-12-09 owner: drawings supplied; input connectors to the rear edge

Owner saved the Phoenix 1714971 (MKDS 5/2-9,5) and Molex 455860005 drawings for the footprint checks, and: "Put
these connectors at the rear, not the front, I think. IT's going to be bare, not in a box to begin with."
So the three inputs (screw terminal, right-angle PCIe, drive-power header) move to the board's rear edge; outputs move
as needed. The first boards run bare on the bench; the case follows later.

### 2026-12-09 Progress: round 17h applied (agent, feature/power-halves)

* Footprints from the owner's drawings: J50 = Phoenix MKDS 5/2-9,52 (drawing
  00866522 rev 02, 03.03.2025: pitch 9.52, body 19.04 x 12.52 x 21.5 mm, pins
  0.9 mm square, pin row 7.92 mm behind the wire-entry face; drill 1.4 mm vs
  Phoenix's 1.3 mm "for information only"). J52 = Molex 455860005 (drawing
  455860000-SD rev A4, 2024-05-24: pins 1.80 mm on a 4.20 x 4.20 mm grid,
  circuits 1-4 in the row nearer the face, pegs 3.00 mm at 12.60 mm, 7.30 mm
  from the circuit-1 row, mating face 13.9 mm from that row). KiCad's 5569
  footprint (5.5 mm rows) was wrong for this part.
* Owner: inputs at the rear (bare bench board first). The layout is turned
  180 degrees: J50 / J52 / J53 / rocker J54 with the fuses, input FETs and
  LTC4417 on the rear edge; CH0-3, 5VA/5VB, Mimas, GS105 on the front edge;
  3V3 IN + 5V IN on the right edge, 3V3 OUT on the left (half 0 = right-hand
  half). Mounting holes moved accordingly. Case list updated (positions
  flipped; boards run bare first).
* ERC 0, DRC 0 (unrouted); JLC CPL, THT BOM, renders regenerated.

* Owner (same day): "Q1. Tin is fine." The PCIe input J52 becomes the tin-plated Molex 455860105 (PCIe-CEM version,
  same drawing 455860000-SD and footprint as 455860005).

### 2026-12-09 Progress: J52 = tin 455860105 (agent)

J52 changed to Molex 455860105 (matte tin, PCIe-CEM compliant); drawing 455860000-SD rev A4 lists it with 455860005 as plating options of one part (same housing, pins, hole layout), so the footprint is unchanged. Not listed at DigiKey or LCSC (2026-12-09); Mouser could not be reached from here. Fallback: 455860005 (gold), 0455860005-ND, 3,406 in stock, $4.94 / $4.198. ERC 0, DRC 0.
* Owner (same day): "we'll live with goldflahs. merge the stuff in." J52 back to Molex 455860005 (gold flash,
  0455860005-ND, stocked); merged.

### 2026-12-09 Progress: half-board routed for JLC (agent, feature/power-half-route)

Owner request: route the power half-board for a JLC order tonight (2 layers,
1.6 mm, 2 oz outer). Details in `docs/hardware/power-board.md`, "Routing
(round 18)".

* **Rules** from JLC's capabilities page (2026-12-09), 2-layer 2 oz outer:
  track/space 0.16 mm, PTH ring >= 0.254 mm, mask bridge >= 0.20 mm pad
  spacing, legend >= 1.0 mm. Board rules: 0.2 / 0.2 mm, rings >= 0.25 (all
  vias 0.26-0.275), 0.3 mm to the edge, 1.0 mm legend. The 0.45 mm-pitch
  eFuse pads (0.20 mm gaps) meet them: no 1 oz / 4-layer change needed.
* **High current on polygons** sized with IPC-2221 (2 oz external): IN1
  F+B 8.3 mm (~4 K at 25 A), IN2 6.4 mm band (~10 K at 15 A), IN3 B.Cu
  5.3 mm, V1-V3 ~14 mm, VBUS 11.7 / 28 / 13 mm (<= ~15 K at 25 A), outputs
  12.8-14 mm. GND: B.Cu plane + F.Cu fill, a via per GND pad, stitching grid.
* **Changes to make it routable and correct**: fuse holders turned 180 deg;
  input LEDs regrouped; all nine RPW0010A eFuse cells rebuilt so their
  passives no longer sit in the IN current path (the bars can only be fed
  from their ends); 5 V bucks' hot loop tightened (HF cap over VIN/PGND,
  BST cap at the pins, small SW pour, PGND pour + via farm, FB cap by the
  divider); VIN5VB strip moved off buck A's PGND; VBUS strip behind the
  logic pocket widened (it was 4.7 mm for 25 A); PH headers with 0.26 mm
  rings.
* **Flow**: `tools/route.sh` (Freerouting with keepouts over the pours, then
  an incremental pass), tracks stored in `tracks-half.json` and re-applied
  by the generator; `tools/fab.sh` -> `out/fab/` (Gerber zip, drill,
  JLC BOM/CPL, THT BOM, README with the order options).
* **Result: not orderable on 2 layers.** With F.Cu given to the power pours,
  all signals cross on B.Cu and cut the B.Cu GND plane into 55 pieces
  (38 GND disconnections in DRC; the 25 A return path runs through slotted
  copper); 9 signal connections stay open. Recommendation to the owner:
  **4 layers** (F pours at 2 oz, In1/In2 GND, B signals), ~1.5-2 h more; or
  a 2-layer rework of the pours (several hours, uncertain). `out/fab/` is
  not committed.

* Owner (2026-12-09, after the 2-layer report): "Q1: 4-layer probably makes sense. Q2: You do it." (Q2: the
  footprint checks against the drawings; the lead does them.) Lead's check: the TI RPW0010A land pattern did not
  match TI 4225183/A: bars now 0.30 x 2.40 mm, corner pins 1/4/7/10 L-shaped (pad + 0.25 mm arm to y +-1.2);
  RPA0010A, J50 and J52 match; J53 still being checked.

### 2026-12-09 Progress: 4-layer route (agent, feature/power-half-route)

* 4 layers set up (JLC04161H-7628, 2 oz outer / 1 oz inner, In1/In2 solid GND); RPW0010A land pattern corrected to TI 4225183/A; LTC4417 turned 180 deg. GND fully connected (no islands; B.Cu GND fill 30 pieces, all via-stitched to the planes). 21 signal connections still open after Freerouting, being closed by hand; not orderable yet.

### 2026-12-09 18:35 Progress: 4-layer route clean (agent, feature/power-half-route)

* In2.Cu became a signal layer with a stitched GND fill (kept out from under the buck SW nodes/inductors); In1.Cu
  stays one unbroken GND plane. Freerouting (run 12) plus hand-finished tracks (`tools/hand_route.py`,
  `manual-tracks.json`, `tools/drc_fix.py`): **DRC 0 violations, 0 unconnected, 0 footprint errors, ERC 0, schematic
  parity**; a clean `tools/build_all.sh` reproduces it from `tracks-half.json` + `manual-tracks.json`.
* GND: island removal "always" on every GND zone; fill pieces F.Cu 127, In1 1, In2 21, B.Cu 16; KiCad flags 0
  islands; no In2/B.Cu piece without a GND via/pad/track.
* Pour widths measured (`tools/pour_widths.py`) against the round-18 board: none narrower; B5V improved from 0.4 to
  1.7 mm by a B.Cu bridge under the output caps; VIN5V strips 1.8/2.3 mm. V2 has a 2.2 mm neck beside the input
  TVS's GND pad (unchanged since round 18; a wider path runs beside it). Details in power-board.md.
* `out/fab/` (4-layer Gerbers, drill, JLC BOM/CPL, THT BOM, README) committed; **NOT ORDERABLE until the lead
  verifies**.

### 2026-12-09 18:50 Progress: thermal reliefs for hand soldering (agent)

* Lead: the owner hand-solders the THT parts with an ordinary iron. All GND zones now use reliefs on through-hole
  pads (0.5 mm gap, 0.8 mm spokes; SMD solid). High-current GND pins (J50.2, J52, J53, J10-J13, J20, J22, J61/J62)
  solid on F.Cu + B.Cu, relieved on In1/In2, via a `(layer outer)` zone_connection rule in `.kicad_dru` (KiCad 10
  has no per-layer pad override). `build_all.sh` refills zones with kicad-cli so the rule is honoured. Found and
  fixed: the `.kicad_dru` values had no units and were silently ineffective; now `mm`. DRC 0 / unconnected 0 /
  ERC 0 with parity; GND pieces F 124 / In1 1 / In2 23 / B 16, 0 islands; pour widths unchanged.

### 2026-12-09 evening: owner on Q1-Q3 after the 4-layer route (b1122e1)

Owner, verbatim: "Q1. So how much effort to rework it to avoid this problem? If we need to defer ordering a day or so, that's okay, compared with things bursting into flames. Q2. Merge away, all the way up to main if the power half-boards are ready for ordering. Q3. Put silkscreen to mark the 5v and 12v sides. Then if it's a problem, it will be obvious. I'm thinking we don't get JLC to fit that part, then there's no risk."

* Q1: widen the three power-pour necks (V2 2.2 mm beside D502, VBUS 4.2 mm, V1/V3 5.9 mm) so that no point of a power path is below its IPC-2221 width for a modest rise at the fuse current; ordering may slip a day.
* Q2: b1122e1 merged into feature/foundation (fast-forward); main once both boards are ready and the known-good rule is met (see 0045 note on the HDMI pin plan).
* Q3: J53 silkscreen "+12V" / "+5V" at the two ends (plus "chamfers this side"); J53 is already hand-fitted by the owner (THT BOM), not JLC.

### 2026-12-09 late: round 19, power necks widened + THT silkscreen (agent, feature/power-half-widen)

* Owner: "So how much effort to rework it to avoid this problem? If we need to defer ordering a day or so, that's
  okay, compared with things bursting into flames." / "Put silkscreen to mark the 5v and 12v sides." / "In general,
  when we have THT parts I like to have silkscreen to make it unambiguous what goes where."
* New measure `tools/pour_cut.py` (minimum cut over F.Cu + B.Cu, vias 1 A each). B.Cu copies of V1, V2 and VBUS
  stitched at both ends (238 vias), B.Cu signals moved off them (mostly to In2), IN2 second path over J52's peg and
  a wider band, VIN5V/B5V stitching and corners fixed. Before -> after (mm of 2 oz, 10 K need): V1 6.8 -> 18.9
  (12.7), V2 4.1 -> 11.3 (6.3), VBUS 7.9 -> 20.1 (12.7), IN2 4.8 -> 6.3 (6.3), VIN5VA/B 1.1/0.9 -> 1.6/1.5 (1.4),
  B5V 0.9 -> 2.0 (1.4); IN1 15.7, IN3 5.0, V3 6.4 unchanged. Only the U66 VBUS lane end (1.3 mm at the IN bar) is
  below its 10 K width (above 20 K). Table in power-board.md.
* Silkscreen: "REF function" for every THT part, J53 +12V/+5V and "chamfers this side", + at the outlets, pin
  legends at the JST PH headers.
* DRC 0 / unconnected 0 / ERC 0 with parity from a clean build_all.sh; thermal reliefs unchanged; In1 one piece,
  GND islands 0. Still NOT ORDERABLE until the lead verifies.

### 2026-12-09 late: silk fix, fab README status (agent, feature/power-half-silk)

* Lead verified round 19 (merged fa96d38). J53's labels no longer run together: +12V / +5V alone above pins 1 / 4,
  "J53 DRIVE PWR" on its own line under "chamfers this side". Also spaced: J22's vertical label (was touching
  "J61 5VA 5V ONLY"), J6's two lines. Fab README status: verified by the lead 2026-12-09; owner orders.
  DRC 0 / unconnected 0 / ERC 0 with parity from a clean build_all.sh.

### 2026-12-10: owner: DigiKey shopping list + INSTRUCTIONS.md for the JLC order
Owner, verbatim: "So you've got a digikey shopping list of part numbers for me? And you've dropped an INSTRUCTIONS.md in the directory with the JLC gerbers and other build files? i.e., is everything ready for me to feed into JLC and make my parts order?"
* `hardware/ORDERING.md`: the three orders (JLC power, JLC shield + kbdsub + LCSC sockets, DigiKey).
* `hardware/digikey-cart.csv`: DigiKey upload file for one KVM (two half-boards and their leads). The remaining "to look up" DigiKey numbers in `tools/tht_parts.py` were filled in (VH/PH/XH housings and crimps, Mini-Fit WM3700-ND / WM2501-ND, header S1011EC-02-ND, shunt S9337-ND).
* `INSTRUCTIONS.md` in `hardware/mega-kvm-power/out/fab/` and `hardware/mega-kvm-shield/fab/`: JLC settings field by field, assembly, preview checks. Sources `tools/fab_instructions.md` / `scripts/fab_instructions.md`, copied by `fab.sh` / `make fab`, so a regenerated fab folder keeps them.

### 2026-12-13: pre-order re-verification (lead)
Owner: "Your focus needs to be on the PCB for the KVM. ... I want to order PCBs tonight."
* DRC with schematic parity, all three boards: 0 violations, 0 unconnected. Power: 0 parity issues. Shield/kbdsub parity "errors" checked one by one: 185 sheet-path prefix only, 56 unused pins, BOM-exclusion flags on H1-H8/J11/DNP straps (correctly absent from the JLC BOM/CPL). No real net mismatch.
* Gerber zips re-exported fresh and diffed: identical apart from creation dates (all three). Drill files identical.
* BOM vs CPL: every designator in both, no duplicates, every line has an LCSC number, all top side (power 277, shield 188, kbdsub 11).
* LCSC codes for the 20 riskiest parts map to the intended MPNs (stock not readable without the API; JLC's BOM upload shows it).
* DigiKey cart: all 23 lines map to the intended part; S1011EC-02-ND -> 35-PRPC002SAAN-RC-ND and 455-1183-ND -> 455-VHR-2N-ND (DigiKey's new numbers); MPN column added.

## 2026-12-19 power board stackup choice (lead, from the PM session's question)

* jlcpcb.com/impedance (read 2026-12-19, no login): every 4-layer 1.6 mm
  stackup table, "No requirement" and JLC04161H-7628 included, is drawn
  with 0.0152 mm (0.5 oz) inner copper; the names don't encode copper
  weight. The capabilities page: inner copper 0.5/1/2 oz, 0.5 oz by default.
  How a named stackup interacts with the 1 oz inner option is not stated.
* Power INSTRUCTIONS.md / README.md now say **Specify stackup: No
  requirement** (the board has no controlled impedance), and to check the
  inner copper still reads 1 oz before paying. Marked as changed, owner to
  confirm when paying. Outer copper left at 2 oz in the docs: the owner
  said not to change it yet (1 oz recommended 2026-12-14, no answer).
* Shield unchanged: it wants 1 oz / 0.5 oz on JLC04161H-7628 for the HDMI
  impedance, which matches JLC's tables.
