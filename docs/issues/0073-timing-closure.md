# 0073: Timing closure on the supervisor bitstream (normal and shield builds)

Status: Open (implementing, branch `feature/timing-closure`)
Opened: 2026-12-09 (lead, for the owner: the finished PCBs go to `main`, and
`main` only moves to a commit whose bitstream met timing and passed the
hardware test)

## Context

* **Normal build** (`make bitstream`, default generics) of
  feature/foundation 5194a56: **TIMING NOT MET, WNS -0.052 ns**, WHS
  +0.018 ns. The same HDL met timing at the known-good 78b9fc1; only
  `build_id` changed, so this is placement variance on a path with almost
  no margin.
  * Failing path (c0, 8 ns): `ddr/br/cmdq/rgray_w2_reg[4]` (synchronised
    gray read pointer of the DDR3 bridge's command FIFO) -> FIFO full ->
    bridge `ready` -> `marb` take/grant -> `fullv` request accept ->
    outstanding counter -> `fullv/drop_reg/D`. 12 logic levels (CARRY4 x3,
    LUT3 x2, LUT5 x4, LUT6 x3), data path 7.97 ns, 63 % route.
  * The next paths start at the same register and end in `mosaic`
    (+0.06 ns), then `core/trw` plines, `core/g_dut[1].ub` counters and
    the RGMII TX outputs at +0.07..+0.10 ns.
* **Shield build** (`VIVADO_GENERICS="SHIELD_RX=3"`, shield_v1.xdc, pin
  plan v2) of b1590cb: **WNS -0.389 ns**, WHS +0.013 ns. Failing paths:
  `core/ttap`, `core/krx`, `core/thtap` (rx_c0), `mosaic`, `core/trw`,
  `core/mtx`, `core/nrx` -> `je`, `core/ttx` (c0). The base 2db2624
  failed worse (-1.044 ns, `core/nrx`, `core/krx`).

## Goal

WNS >= +0.1 ns on both builds (so placement variance does not flip the
verdict again), WHS >= 0, behaviour unchanged (no FIFO overflow, no lost
frames; if a full/drop decision moves a cycle later, add the margin),
`make test` green (45 HDL tests, dutctl 1014 checks, relay 52). Fix logic
depth properly rather than relying on lucky placement.

Only the lead loads bitstreams and moves `main`.

## Progress
