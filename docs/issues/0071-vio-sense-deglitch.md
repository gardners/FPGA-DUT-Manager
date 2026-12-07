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

## 2026-12-07 20:10 hwtest on 9964d693 (lead)

`scripts/hwtest.sh`, with DUT1 handed over idle by hardweb: 66 passed, 3 failed, 1 skipped (DUT0 unpowered).
All 3 FAILs are HDMI IN with no signal: `video dut0` and `video dut1` report flags 0, 0x0, 0.000 MHz and 0 TMDS errors,
and `raster dut1` received 0 of 2 frames. There is no TMDS clock at all, and nothing on the video path changed
since 9f4cebd2 (main..9964d69 touches net/, top/, seg7 only). So the likely cause is the bench: no source or loop
cable on HDMI IN since the move to the shelf panel. To confirm before promoting.
The heartbeat now shows **VIO-DIPS 5** on DUT1: the filter has caught 5 sense dips shorter than 2 ms since the load
(boot 7de2db04). On the old build each one would have tri-stated JTAG/UART.
hardweb's account of DUT1 events today: the owner reseated the K325T (~07:20), relay 5 was cycled once (10:32), and
relay 2 was toggled around every K325T load or flash, about 10 times. Relay 2 powers the link Mimas, which back-feeds
the K325T through the link pins: K325T configuration failed whenever it was powered (hardweb issue 0202).
The relay-2 switching is the likely source of the 5 dips. If so, that would mean the old unfiltered gate was
tri-stating the JTAG lines exactly at those moments.

## 2026-12-07 20:40 promoted (lead)

After the owner reconnected HDMI IN: **hwtest 69/0** (1 SKIP, DUT0 off). Promoted to known-good (main = 9964d69,
bits/known-good.bit -> supervisor-9964d693.bit) and written to B0's SPI flash. B0 booted from flash (boot 7a779dea),
hwtest --quick 64/0. Remaining: keep watching vio_dips. Issue stays open until a few days without JTAG errors.
