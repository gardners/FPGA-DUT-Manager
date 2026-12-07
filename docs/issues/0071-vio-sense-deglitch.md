# 0071: Deglitch the DUT power sense that gates the DUT outputs (JTAG errors on the K325T)

Status: Open (implementing)
Opened: 2026-12-06 (lead; found with the hardweb session after the owner moved B0 and the K325T to the shelf panel)

## Symptom

After the move, every 9.4 MB K325T bitstream load over DUT1 XVC ends
DONE=0 (STAT 0x6000190c, no CRC error); loads were fine on 2026-12-05.
hardweb's TDI -> BYPASS -> TDO test (hardweb `scripts/jtag_bypass_test.py`):
isolated single-bit errors at a rate roughly constant **per unit time**
(2M bits: 196 @ 20.8 MHz, 267 @ 10.4, 658 @ 2.6), occasional total
misalignment; TDO majority vote (key jtag-tdo-vote 2) does not help.
Short single-request scans are clean (IR capture 0x11, IDCODE, BYPASS echo).

## Likely cause (supervisor)

`vio_sense` -> 2-flop sync -> `powered = vio_s or kb_s` -> `dut_out_gate`
-> `jtag_pow` -> `jtag_engine.jtag_oe <= powered`: no filtering. A
sub-microsecond dip on the JB1 VIO sense line tri-states TCK/TMS/TDI at
once; the K325T's pull-ups take TDI (and TMS) high for that moment. That
gives isolated errors at a constant rate per unit time, and the odd extra
TCK/TMS event. A noisier VIO sense wire/ground after the move would explain
the timing.

## Fix

* `dut_out_gate` filters the sense: outputs on as soon as the sense is
  high (unchanged), off only after it has been low **continuously** for
  OFF_CYCLES (2 ms). out-policy 2 and the power-off hold stay immediate.
* Heartbeat byte 141 (was reserved): `vio_dips`, the number of times the
  sense went low and came back within the window since configuration,
  saturating at 255. Diagnoses a bad sense wire from the host.

## 2026-12-07 on hardware (lead + hardweb)

Build 9964d693 (TIMING MET, WNS 0.100 / WHS 0.014; the previous known-good
9f4cebd2 met with only +0.006) in RAM on B0, hwcheck PASS (boot 7de2db04).
hardweb's bypass test is now **clean**: 0 errors in 4M bits at 1024- and
65536-bit shifts, 40M bits at 65536, and the whole 75.7 Mbit K325T bitstream
streamed through BYPASS (was ~1 error per 1500 bits). But `vio_dips`
stayed **0**, so the filter never fired: the cause is not proven (marginal
timing in the old build, or a noise source that has since gone). Kept
anyway: it costs nothing and the counter will catch a bad sense wire.
K325T loads still end DONE=0 (STAT 0x6000190c) with a clean JTAG path and
the same stack as 2026-12-05, so that is on the K325T side (hardweb, 0057).
Merged into feature/foundation (fast-forward). Next: full hwtest, then
promote to known-good and re-flash.
