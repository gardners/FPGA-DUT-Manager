# 0044: Keyboard and video for machines on another board

Status: Open (owner decided 2026-11-26: Ethernet, no frame buffer)
Opened: 2026-11-26 (from the owner's question "will chaining a 2nd board work now?")

## What works with two boards today

* Each board runs independently on the LAN: its own DIP-switch DUT IDs, DHCP,
  heartbeat, management, JTAG/XVC, UART, raster capture to the host and
  `dutctl` (discovery, video, screenshot, hwtest).
* Thumbnail relay (0038): the board whose select screen is up broadcasts a
  request; other boards unicast their thumbnails to it. So the select screen
  *should* show the other board's machines live. This has not been tried on
  two boards yet.

## What doesn't work

* Picking a machine on another board (hotkey digit, front-panel buttons, or a
  management target >= 2) does nothing. `supervisor_core` only accepts this
  board's two machines ("phase 1 has no chain").
* There's no path for the master's keyboard to reach a remote DUT, or for a
  remote DUT's picture to reach the master's HDMI OUT.
* The ribbon chain (ADR 0007, issue 0011) isn't implemented, and its pin plan
  no longer fits: the keyboard harnesses took rows 10-20 (ADR 0008
  amendment 4).

## Two ways to get there

**A. Over Ethernet (recommended).** Needs no new cables or pins.
* Keyboard: the master sends the keyboard snapshot (and the selection epoch)
  to the remote board in a small unicast raw frame about every 1 ms. The
  remote board feeds it to its kbd_mk1_device like a local keyboard. LED
  status comes back the same way.
* Video: the remote board streams the selected machine's full-rate rasters
  (the 0023 raster capture, RGB888 or RLE24, ~500 Mb/s raw for 720x480@60)
  unicast to the master. The master writes them into a DDR3 frame buffer
  (2 x 1.4 MB, double-buffered) and HDMI OUT scans out from DDR3. That adds
  up to one frame of latency, and the output is frame-locked to the
  master's clock (frame drop or repeat; GenLock 0039 later).
* Costs: one remote stream at a time fits a gigabit link (the switch must be
  gigabit and not shared with heavy traffic). This makes DDR3 part of the KVM
  path, which CLAUDE.md currently limits to thumbnails, so the owner needs to
  agree. Audio isn't carried, as with raster capture today.

**B. Ribbon chain (ADR 0007).** Lowest latency and no DDR3, but it needs 16
new header pins per direction, with clock-capable pins for the forwarded
clock. Only P13 rows 10-13 are free in the clock-capable region, and issue
0043 wants those for a second HDMI receiver. It also needs new cables.

## Plan (if A)

1. Two-board smoke test of what exists: thumbnails on the select screen,
   with no bulk frames on the switch's other ports (0038 step 4).
2. Make selection global: machine numbers beyond this board map to another
   board's (board, DUT); learn them from thumbnail and heartbeat traffic.
3. Remote keyboard frames, then remote video into a DDR3 frame buffer and
   HDMI OUT from DDR3. Add a hwtest with two boards.

## 2026-11-26 owner decision

Over **Ethernet**, with **no frame buffer**. The master starts streaming
the remote board's pixels to HDMI OUT using that board's relayed H and V
sync, so there is essentially no added delay. DDR3 stays thumbnail-only, as
CLAUDE.md says. Keyboard: snapshot every 1 ms, plus one immediately on any
key-state change.

Design notes (lead):
* **Video.** The remote board's raster capture sends one line per frame,
  unicast to the master: ~2.2 kB at 1 Gb/s = ~18 us on the wire, in a
  31.7 us line period at 480p. The master keeps a small line FIFO (2-4 lines
  of RGB888 = ~3 BRAM36) to absorb switch and queueing jitter (~0.1 ms total
  delay). HDMI OUT timing follows the stream: a frame starts when the remote
  frame's first line arrives; line and frame numbers in the raster header
  give the relayed sync.
* **Clock drift.** The remote source's pixel clock and the master's local
  27 MHz differ by up to ~100 ppm, or ~45 pixels per frame. Keep the FIFO
  centred by changing the last line of vertical blanking by a few pixels per
  frame (sinks tolerate this better than jitter on every line). Re-sync
  completely if the FIFO under- or overflows (one torn frame, logged in a
  counter). A source whose mode differs from the master's console mode
  switches HDMI OUT to that mode (same as passthrough 0032).
* **Bandwidth.** 720x480@60 RGB888 ~500 Mb/s (RLE24 often much less). One
  remote stream at a time: gigabit switch required. Keep it unicast (no
  raster bulk to broadcast, as with thumbnails).
* **Keyboard.** A raw frame (thumbnail-relay EtherType, new subtype) from
  the master to the remote board: selection epoch, target DUT, full key
  bitmap. Sent every 1 ms and at once on a change; stale epochs dropped. The
  remote board's kbd_arbiter treats it like a local physical keyboard. LED
  status comes back in the same frame type. With no frames for ~100 ms, the
  remote keyboard is released (all keys up).
* Audio could ride in the raster packets later.

## 2026-12-07 sub-agent (branch feature/cross-board-kvm): step 1, ADR 0015

Status: In progress. ADR 0015 (design), ADR 0005 section 3g (heartbeat KVM
block, bytes 236..263, payload 256) and section 11 (frames), keys
0x0030/0x0031 = 0x80 + machine, key 0x0048, capabilities b9; proto_pkg,
dutproto.h, netproto.py (codec + selftest), C vectors. The FPGA sends the
block as zeros until the implementation lands.

Changes to the lead's notes, and why:
* **No learned machine list**: the machine number (DIP switches, issue 0029)
  is already global and stable, so the order is the machine number. Boards
  learn *where* a machine lives from a 2 Hz broadcast ANNOUNCE on the
  inter-board VLAN, not from heartbeats (host VLAN, maybe unicast to the
  host) nor thumbnail traffic (only while someone selects).
* **KVM_CTRL is a complete state** per target machine (keyboard bit, video
  bit, epoch, bitmap): the video request rides in the same 1 ms frame, and
  "release" is just a frame with neither bit, instead of separate request
  and release messages.
* **Stream frames reuse the raster datagram** (ADR 0005 s8 bytes 8..51)
  behind an 8-byte relay prefix, so the remote board's existing raster
  capture and net_tx raster path produce them.
* **Line FIFO = 8 slots** (not 2-4): a remote may send an 8 KiB thumbnail
  frame between two lines (~2 line periods); 8 slots keep ~3 lines of margin
  each way around the target lag of 3 lines (6 BRAM36).
* **Drift correction spread over the last 4 vertical blanking lines** (at
  most ~35 pixels each, inside the 60/68-pixel back porch of 480p/576p):
  shortening a single line by the full ~45 pixels per frame at 100 ppm
  would cut into the HSYNC pulse.
* **Phase is measured from all lines 0..63** of a frame (mean arrival time),
  so switch jitter barely moves the lock; a PI loop tracks the drift.

Veto-able defaults (owner):
* Two masters selecting the same remote machine: the first owns it until it
  releases or goes silent for 100 ms (not "latest wins").
* Host raster capture (key 0x0040) of a board pauses while it streams to a
  master (one HDMI IN, one stream).
* Only ~27 MHz sources (480p60/576p50, the MEGA65 modes) can be followed,
  because HDMI OUT stays on the console's 27 MHz clock.

## 2026-12-07 sub-agent: steps 2-5 implemented (simulation)

* `hdl/src/net/kvm_rx_tap.vhd` (clk_rx, beside the MAC): ANNOUNCE /
  KVM_CTRL / KVM_STATUS to clk_sys; KVM_RASTER pixels straight into the
  line FIFO, committed at a good FCS; a slot whose overwrite starts loses
  its tag at once (an overflowing line is blanked, not mixed).
* `hdl/src/net/kvm_ctrl.vhd` (clk_sys): announce/table, master KVM_CTRL
  (1 ms + on change, releases), remote ownership/epochs/100 ms timeout,
  KVM_STATUS (change + 50 ms), stream ownership.
* `hdl/src/video/kvm_video_out.vhd` (console pixel clock): 8-line FIFO
  (6 BRAM36), timing from the stream, lock 3 lines behind, PI drift loop
  over the last 4 blanking lines, missing/late/re-sync counters.
* `supervisor_core`: global selection (0xE + machine; hotkey digits,
  buttons scan next/previous over local + known machines, keys
  0x0030/0x0031 = 0x80 + m), epoch, remote keyboard as the DUT's physical
  input, physical-keyboard LEDs from KVM_STATUS, raster capture diverted to
  the master as KVM_RASTER (net_tx K_KVM / relay raster), heartbeat KVM
  block, select-screen slots include known machines. `mimas_a7_top`: HDMI
  OUT = remote stream while locked (VIC 3/18 from its geometry).
* Tests: `tb_kvm_video` (rx tap + video out; +-3600 ppm on a 256x48 frame =
  45 px/frame, the same as +-100 ppm at 480p; jitter 0..2 us plus a 2-line
  delay every 7th frame): phase error <= 8 px at +3600, <= 72 px after a
  step to -3600 ppm, trim -43 / +46 px/frame, no missing/late lines, valid
  output timing and pixels; 3 lost lines = 3 missing; stall -> missing +
  re-sync; 6-line jump -> late + re-sync; mode switch -> one re-sync; stream
  stop -> unlocked. `tb_kvm_ctrl` (3 boards on a modelled switch):
  discovery/age, keyboard within 1 ms and on change (1.5 us), LED/powered
  return, stale epoch and busy master dropped, 100 ms timeout, takeover,
  video ownership move DUT0 -> DUT1, release on deselect, clash.
  `tb_supervisor_core` scenario: peer announce, key 0x0048 bad value,
  key 0x0030 = 0x85 -> KVM_CTRL to the peer every 1 ms (video only, no
  physical keyboard), the peer drives DUT0 (heartbeat kbd_eff = its keys,
  KVM_STATUS powered/kbd/stream/video), KVM_RASTER lines byte-exact,
  stale epoch counted, timeout release.
* Not simulated: the front-panel button scan with remote machines (8 ms
  debounce is too slow for tb_supervisor_core); the hotkey uses the same
  `pick` path as management.
* dutctl: heartbeat KVM block in `status`/`listen` (one-line summary
  `dp_kvm_summary`, all fields in `listen --kv`), `dutctl set IP kbd-target
  m5` / `video-target mN` / `kvm 0|1`. hwtest: KVM INFO line; "kvm remote
  video" selects the first machine another board announced as video target
  for 5 s and checks lock/missing/late/re-syncs; SKIPs without the
  capability, with key 0x0048 = 0, with only one board, or with --quick.
  HWTEST_DNA picks the board under test when several are on the segment.

Two-board hardware test plan (lead): see the sub-agent report / below.
1. Second Mimas with this image, DIP B different from B0 (e.g. 0x11 ->
   machines 2, 3), both on the gigabit switch with VLAN 1650 + jumbo.
2. `dutctl listen` on each: kvm_known shows the other's machines within
   1 s; no MACHINE-CLASH.
3. Video: MEGA65 (or any 480p/576p source) on board 2's HDMI IN; on B0
   `dutctl set B0IP video-target m2`: HDMI OUT shows it (byte 109 = 5),
   kvm LOCKED, missing/late ~0, resyncs 1, trim within +-50; board 2 shows
   "streaming DUT0". Switch the MEGA65 between PAL/NTSC: one re-sync each.
4. Keyboard: hotkey digit 3 (machine 2) on B0's keyboard, type: board 2's
   DUT0 kbd_eff follows (`dutctl status`), CAPS LOCK LED follows; unplug
   B0's Ethernet: board 2 releases within 100 ms (kbd_timeouts +1).
5. `scripts/hwtest.sh` with HWTEST_DNA=<B0 DNA>: "kvm remote video" PASS.

## 2026-12-07 sub-agent: bitstream

* First build unplaceable (34.5k LUTs): kvm_ctrl's 32 x 48-bit MAC table
  as flip-flops with five 32:1 read muxes. Now distributed RAM (one write,
  two reads): kvm_ctrl 5.2k -> 1.1k LUTs out of context.
* Build **d8f4f20** (Vivado 2023.2, worktree build/vivado/supervisor-d8f4f20.bit):
  **TIMING MET, WNS +0.012 ns, WHS +0.038 ns**; 24987 LUTs (76.7 %, was
  ~21.8k / 66.8 %), 28774 FFs (44 %), 59.5 BRAM tiles (79 %). Without
  phys_opt_design the same netlist missed by -0.248 ns on scattered,
  route-dominated paths in older modules (thumb_rx_writer, net_rx, net_tx,
  jtag_engine): vivado/build.tcl now runs phys_opt_design after placement
  (and again after routing if still failing). The margin is thin: the
  device is getting full (LUTs 77 %, BRAM 79 %).

## 2026-12-08 merged (lead)

Owner "merge all": merged into feature/foundation (78b9fc1) together with the shield (0045) and the manual (0072).
On the merged tree `make test` is green (45 HDL, 1014 dutctl, 52 relay).
Build **78b9fc14** from the merge commit: TIMING MET, WNS +0.150 ns, WHS +0.016 ns. That is more margin than the agent's
d8f4f203 (+0.012), because placement varies from build to build. Saved as build/bits/supervisor-78b9fc14.bit.
Not on hardware. Next: the two-board test (plan above), once Mimas #2 is set up as supervisor B1. Before that, the
build could be loaded on B0 alone: hwtest should stay 69/0, with the KVM check SKIPping because only one board is present.

## 2026-12-08 22:52 on hardware, one board (lead)

78b9fc14 on B0: hwcheck PASS, **hwtest 69/0**. The KVM INFO line shows flags 3 (enabled), kbd m1 video m1, no
known remote machines, ctrl tx/rx 0. "kvm remote video" SKIPs because only one board is present.
Promoted to known-good (main = 78b9fc1) and written to SPI flash (boot 7cb8e941).
Two-board test: waits for Mimas #2 as B1.
