# ADR 0015: Cross-board KVM over Ethernet (keyboard snapshots, relayed raster, no frame buffer)

Status: Proposed (2026-12-07, issue 0044). Owner decision 2026-11-26
(binding): over **Ethernet**, **no frame buffer**: HDMI OUT follows the
remote stream with the remote's relayed sync through a small line FIFO,
DDR3 stays thumbnail-only; keyboard snapshots every 1 ms and at once on a
change. Wire formats: ADR 0005 section 11 (frames), section 3g (heartbeat
KVM block), keys 0x0030/0x0031/0x0048.

## Context

* Each supervisor board serves two machines (DUT0/DUT1); a unit has two
  boards (ADR 0007), a rack more. The console (physical keyboard, HDMI OUT)
  of one board must reach a machine on another board.
* Machine numbers are already global: m = DUT-ID nibble * 2 + half (issue
  0029), i.e. DUT0 = 2 * DIP[3:0], DUT1 = 2 * DIP[7:4] + 1, so 0..31, set
  by the DIP switches. The hotkey digits and the select screen use them.
* Boards talk to each other on the inter-board VLAN (key 0x0043, default
  1650) with raw frames on EtherType 0x88B5 (thumbnail relay, ADR 0005
  section 10). Host traffic is on the host VLAN (untagged on the bench).
* The remote board already captures full-rate raster lines of its HDMI IN
  (issue 0023, `raster_capture`) and sends them as UDP to a host.

## Decision

### 1. Global machine numbering and discovery

* **Machine number = global identity** (no learned ordering): the order is
  the machine number, which is fixed by the DIP switches, so it is stable
  across reboots, cable moves and boards appearing late. Nothing has to be
  negotiated or agreed.
* **ANNOUNCE** (subtype 4): every board broadcasts one every **500 ms** on
  the inter-board VLAN, from its DUT0 MAC: its DIP switches, its two machine
  numbers, power/video flags and build id. Every board keeps a table
  indexed by machine number: the announcing board's MAC and the powered
  flag. A remote machine is **known** (selectable) while its board's
  announce arrived in the last **1.5 s** (three announces).
* Why not heartbeats: they are UDP to the host on the host VLAN (untagged on
  the bench, possibly unicast to the host's telemetry address), so other
  boards may never see them, and parsing third-party UDP would need the whole
  IP path. Why not thumbnail traffic: it flows only while some console is on
  the select screen. The host sees the table in the heartbeat KVM block
  (`kvm_known`), so `dutctl` needs no separate discovery.
* **Clashes**: an announce that names one of this board's own machine
  numbers is ignored for that machine and raises `kvm_flags` clash (b5 of
  byte 239) for 1.5 s; two other boards claiming the same number: the latest
  announce wins (boards must have distinct DIP nibbles per half, as for the
  MACs, ADR 0011).
* **Limits**: 32 machine numbers (16 boards x 2). Hotkey digits and the
  select screen reach machines 0..9 (10 slots, issue 0029); the front-panel
  buttons and management reach all 32. Discovery needs a working VLAN path
  between the boards (the switch must pass VLAN 1650 and jumbo frames, as for
  the thumbnail relay).

### 2. Selection (master side)

* `sel_kbd` / `sel_vid` keep their meaning for this board's DUTs (0, 1); a
  remote machine is selected as **0xE** plus its machine number (heartbeat
  bytes 237/238). This board's machines behave exactly as before.
* Sources of a selection: the hotkey digit k (local if k is one of our
  machines, else remote if known), the front-panel buttons (next/previous in
  machine-number order over our machines and the known remote ones), and
  management keys 0x0030/0x0031 with value **0x80 + m** (any machine, local
  or remote; a remote one that is not known is selected but stays
  "unreachable" until it is announced). Values 0/1 keep selecting DUT0/DUT1.
* **Epoch**: a 16-bit counter on the master, +1 on every change of the
  keyboard or video target. It tags keyboard frames, status replies and
  stream lines, so late frames for an old selection are dropped.

### 3. Keyboard (KVM_CTRL subtype 5, KVM_STATUS subtype 7)

* The master sends **KVM_CTRL** (22 bytes) to the board hosting its keyboard
  target **every 1 ms** and **at once on a change** of the physical key
  bitmap. It is a complete state for that machine: flag b0 keyboard (bitmap
  valid: the master's physical keyboard is present), b1 video (stream this
  machine to me), the 16-bit epoch, the 80-bit key bitmap (KBD_SET order).
  A video target on another remote machine gets its own KVM_CTRL (b1 only)
  every 1 ms. When a machine stops being a target the master sends one
  KVM_CTRL with b0 = b1 = 0 (release).
* The remote board treats an accepted bitmap **like a local physical
  keyboard** on that DUT (`kbd_arbiter` physical input: ownership by key-down
  as for the master's own keyboard; UDP KBD_SET still wins on change). Its
  own physical keyboard is not routed to a DUT a remote master drives.
* **Ownership / epochs** per DUT: the first master to send b0 owns the DUT's
  keyboard. Frames from the owner are accepted when their epoch is not older
  than the last accepted one (serial arithmetic, (e - last) mod 2^16 <
  2^15); older ones are dropped (**stale**), as are frames from another
  master while the owner is active (**busy**, same counter). A frame from
  the owner without b0 releases at once (all keys up).
* **100 ms release timeout**: with no accepted frame for 100 ms the remote
  releases the keyboard (all keys up, owner cleared, counted). A rebooted
  master (epoch back near 0) is accepted after this timeout.
* **LED return**: the remote sends **KVM_STATUS** (22 bytes) to the owner on
  every change of the DUT's MK-I LED vector or flags (powered, keyboard
  owned, streaming, video decoded) and every 50 ms. The master accepts only
  status for its keyboard target, from that board, with its current epoch;
  it drives the physical keyboard's LEDs from it exactly as for a local DUT
  (key 0x0033: status colour of the remote machine number, or the remote
  DUT's own LED vector), "powered" from the status flag.

### 4. Remote video (KVM_RASTER subtype 6), no frame buffer

* **Who requests**: the master whose video target is a remote machine, with
  KVM_CTRL flag b1 (1 ms period, 100 ms timeout, ownership and epochs as for
  the keyboard; one stream per remote board because it has one HDMI IN).
* **What is sent**: the remote board's raster capture (issue 0023) of its
  HDMI IN, enabled while it carries that machine's video (key 0x0044 owner,
  video decoded), each active line as one **unicast** KVM_RASTER frame to
  the master's MAC on the inter-board VLAN: 8 bytes (version, subtype,
  magic, machine, epoch low 8 bits) followed by exactly the raster datagram
  bytes 8..51 of ADR 0005 section 8 (frame, line, h_total, v_total,
  active_count, v_active, hs_start, hs_end, sync polarities, payload length)
  and the pixels as RAW888. 720-pixel lines are 2234 bytes on the wire
  (jumbo, as the 1/1 relay), ~555 Mb/s at 480p60: one stream per gigabit
  link. Host raster capture (key 0x0040) is suspended while streaming.
* **Master receive**: `kvm_rx_tap` (clk_rx, beside the MAC like
  `thumb_rx_tap`) writes each line's pixels straight into a **line FIFO of
  8 lines x 1024 pixels** (RGB888, 6 BRAM36, slot = line mod 8) and commits
  the line (its tag: frame low 3 bits, line number, timing fields) when the
  FCS is good. Only lines for the video target with the current epoch are
  taken (others count as stale).
* **HDMI OUT timing follows the stream** (`kvm_video_out`, local 27 MHz
  console pixel clock): h_total, v_total, active width/height, HSYNC
  position and polarities come from the line headers; VSYNC is placed as in
  CEA-861 (front porch/width 9/6 lines for 525-line frames, 5/5 for 625,
  3/5 otherwise; the raster format does not carry the VSYNC position).
  **Lock**: the first committed line 0 starts the output frame so that line
  L is shown D = 3 line periods after line L arrived; this window centre
  leaves ~3 lines of margin both ways (a line arrives about 1 line after the
  remote captured it; line L+8 overwrites slot L about 7.4 lines after line
  L arrived; one 8 KiB relay frame the remote may send between two lines
  costs ~2 lines).
* **Drift** (local 27 MHz vs the remote pixel clock, up to ~100 ppm = ~45
  pixels per 480p frame): per frame the master averages the arrival time of
  lines 0..63 (all present; otherwise the first line of the frame alone)
  against when it showed them; the error e (pixels) drives a PI loop
  (adj = I - e/2, I -= e/8 per frame, |adj| <= 96, |I| <= 64) whose
  correction lengthens or shortens the **last four lines of vertical
  blanking** by adj/4 each (at most ~35 pixels per line, inside the back
  porch of 480p/576p). Sinks tolerate a slightly uneven blanking line far
  better than jitter on every line; the active area is never touched.
* **Re-sync**: |e| beyond 2 line periods, a geometry change (mode switch:
  e.g. the remote MEGA65 going from 480p60 to 576p50) or the start of the
  stream re-loads the output counters at the next line 0 (one **torn
  frame**, counted in `kvm_resyncs`). No stream lines for 4 frame periods:
  unlocked, HDMI OUT returns to the console ("no video").
* **Per output line**: slot tag = (expected frame, line) -> pixels; a slot
  still holding an older line (not arrived yet or lost) is shown black and
  counted **missing** (underflow); a slot already holding a newer line is
  shown black and counted **late** (overflow).
* **Mode limits**: only sources whose pixel clock is ~27 MHz (480p60,
  576p50: the MEGA65 modes) can be followed, since the output stays on the
  console's 27 MHz clock; anything else never locks (repeated re-syncs);
  h_total <= 2047, active width <= 1024, v_total <= 2047. The SPD/AVI
  InfoFrames name the remote machine and its VIC (3 for 720x480, 18 for
  720x576).

### 5. VLAN, heartbeat, keys

* All KVM frames use the inter-board VLAN (key 0x0043, default 1650):
  announces broadcast, everything else unicast between the boards' DUT0
  MACs. Never to the host VLAN.
* Heartbeat **KVM block** (ADR 0005 section 3g, bytes 236..263): selection
  machine numbers, remote/reachable flags, known machines, epoch, keyboard
  and stream counters, the video lock's phase error and drift trim.
* Keys: 0x0030/0x0031 accept 0x80 + m; **0x0048** cross-board KVM enable
  (1 default; 0 = no announces, KVM_CTRL ignored, no frames sent).
  Capabilities bit b9.

## Consequences

* Latency: keyboard <= ~1 ms + switch; video ~5 lines (~0.16 ms) behind the
  remote's HDMI IN, no frame buffer, no DDR3.
* One remote stream per board and per gigabit link; thumbnails of the select
  screen (31 Mb/s per source at 1/2) fit beside it.
* The local console text/select screens still work while a remote machine is
  selected; the remote picture replaces them only while locked.
* Audio is not carried (as raster capture today).
* Two masters on one remote machine: the first owns it until it lets go or
  times out; the other sees `kvm_rx_stale`/busy at the remote and no LED
  status (veto-able default; the alternative "latest wins" makes two
  consoles fight).
