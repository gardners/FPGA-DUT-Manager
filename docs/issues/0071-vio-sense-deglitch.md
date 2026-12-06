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
