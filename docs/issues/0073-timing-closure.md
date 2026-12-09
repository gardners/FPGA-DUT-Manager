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

### 2026-12-09: logic-depth fixes (branch feature/timing-closure)

Each change keeps behaviour; where a decision moved a cycle later the
argument is given.

* **DDR3 bridge ready from registers** (`async_fifo`, `mem_app_bridge`):
  `wfull` is a register computed from the write pointer after this
  cycle's write (rises right after the filling write, never late; falls a
  cycle later than before). The bridge's read-credit check is registered
  from the post-update count (exact). `ready` = AND of three flops, so the
  arbiter accept and every client's request logic no longer start at the
  gray-pointer compare (the normal build's failing path). New
  `tb_async_fifo` (order, no loss/duplication, occupancy <= depth against
  a true model, wfull never late, not stuck); `rdq`'s wfull is unused
  (credits).
* **full_display / mosaic_display drop flag** from `req_v`/`outst` only
  (not after the accept and the outstanding adder). It may clear one cycle
  after the last response, or be set one cycle with nothing outstanding;
  neither can drop or keep a response, because a new fetch starts only at
  outst = 0 and its first response is many cycles away.
* **mosaic line setup** in two registered stages (row, then tiles); the
  fetch starts one clk_sys cycle later per line (thousands of cycles of
  slack per line).
* **rx taps** (text/thumb/kvm, rx_c0): destination MAC compared with a byte
  shift register loaded at frame start instead of an idx-indexed byte mux.
* **thumb_rx_writer**: registered `rcnt /= 0` and `w + 1 = nw`; the run
  length/pixel mux no longer depends on `take_e` (only the enable does).
  Still one RUN entry per cycle.
* **uart_bridge**: free space kept as a counter; snapshot spacing flag and
  RX-history limit kept as registers. Simulation asserts each equals the
  expression it replaces.
* **jtag_engine**: request registered with its sequence/format checks;
  `dec_valid` one cycle later (the dispatcher waits for it).
* **net_rx** S_MGMT: key (all keys < 0x80) and value-length compares
  registered in the existing arm cycle.
* **eth_mac_tx**: output byte source decided a cycle ahead.
* **thumb_tx**: packet budget compare registered, `S_FIT` state before
  `S_DECIDE` (one cycle per line).

`make test` green with these: 46 HDL tests (+tb_async_fifo), dutctl 1014,
relay 52.

### 2026-12-10: directives, remaining paths, results

* **Implementation directives** (`vivado/build.tcl`): `place_design
  -directive AltSpreadLogic_high`, `phys_opt_design` and `route_design
  -directive AggressiveExplore`. On the same shield netlist (post-synth
  checkpoint of d93a43c) default directives gave -0.641 ns, these +0.027
  ns (ExtraTimingOpt placement failed to place; an Explore run was
  stopped unfinished). Costs a few minutes (normal) to ~20 min (shield)
  more per build.
* Further paths fixed as they surfaced (same behaviour): net_rx JTAG
  length check a cycle after the registered byte count (`f_jlen`, still
  before S_JTAG_ADM); net_tx JRESP/raster payload lengths registered
  (`jr_plen`, `rast_plen`); keyboard LED vector into the physical keyboard
  host registered; `video_pt_ctrl` hold = 0 flag; `uart_bridge`
  RX-since-clear counter (asserted in sim); `thumb_rx_writer`
  rframe(pm) + 1 taken with END; `video_meas` present registered; net_rx
  header byte registered once after the RX slot RAM before it fans out
  into `h` (one more cycle per frame).
* Also: net_tx payload length for S_PREP registered (`plen_r`, asserted
  equal to the per-kind length in sim); thumb_rx_writer `rrows`/`rframe`
  with one write port each, mapped to LUT RAM.
* The shield build sits near congestion: each build moved the worst path
  to another 5-8 level path with long routes (b49a27b +0.034, f50a947
  -0.361 on trw rrows). Builds of intermediate commits: normal d93a43c
  +0.229 (default directives), b49a27b +0.166, f50a947 +0.101; shield
  0d222af +0.129, b49a27b +0.034, f50a947 -0.361.

### 2026-12-10: result (6e2e29c, timing met on both builds)

* `make test` green at 6e2e29c: 46 HDL tests, dutctl 1014, relay 52.
* **Shield build** (`VIVADO_GENERICS="SHIELD_RX=3"`) of 6e2e29c: TIMING
  MET, **WNS +0.175 ns, WHS +0.014 ns** (worst: net_tx state -> pf,
  1 level, fanout routing).
* **Normal build** of 6e2e29c: TIMING MET, WNS +0.276 ns (RGMII TX
  outputs; internal paths >= +0.35), WHS +0.014 ns. The normal bitstream
  for the lead is rebuilt from the commit that adds these notes (HDL
  identical).
* Not yet done, kept as candidates if a later shield build fails again
  (seen at -0.2/-0.14 in f50a947): dhcp_client `t1_left <= 1` as a kept
  flag; mem_arbiter writing the read tag a cycle after the accept.
