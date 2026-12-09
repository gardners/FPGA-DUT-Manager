# Known-good bitstreams (Vivado, SRAM load over JTAG)

Kept outside `build/` so `make clean` does not remove them. The `.bit` files
are git-ignored; this index is tracked. Load with

    make jtagload-good                      # bits/known-good.bit
    make jtagload BIT=bits/supervisor-<id>.bit

Board must run from the DC jack (USB power alone browns out).

The bench supervisor (board B = 0) is FTDI serial **NL4IT7JQ**. With more
than one Mimas on USB, every load must name its board, e.g.
`make jtagload-good FTDI_SERIAL=NL4IT7JQ` (check-board refuses otherwise).

| Build id | Commit | Verified on hardware (2026-11-25) | Notes |
|---|---|---|---|
| 45033ec9 | 45033ec | 2026-12-10: SRAM load on B0; **hwtest 69/0** (2 SKIP: kvm remote video needs a second supervisor) | timing closure (0073): registered async_fifo full flag, DDR3 bridge ready, drop flags, net_rx/jtag_engine/mosaic/thumb_tx one-cycle stages; build.tcl AltSpreadLogic_high + AggressiveExplore; WNS +0.182 ns, WHS +0.004 ns. Normal build (no shield pin plan). **known-good** (SRAM only; flash still 78b9fc14) |
| 78b9fc14 | 78b9fc1 | 2026-12-08: hwcheck PASS (boot 7c02f928); **hwtest 69/0** (2 SKIP: DUT0 off, kvm remote video needs a second supervisor) | merge of the shield (0045), the manual (0072) and cross-board KVM (0044: ADR 0015, KVM heartbeat block, ANNOUNCE on VLAN 1650, remote keyboard and video; one-board behaviour proven, two-board test pending); phys_opt_design in the flow; WNS +0.150 ns. Still in B0's SPI flash |
| 9964d693 | 9964d69 | 2026-12-07: hwcheck PASS (boot 7de2db04); **hwtest 69/0** (HDMI IN reconnected after the shelf-panel move; DUT0 off -> uart dut0 SKIP); hardweb's K325T JTAG bypass test 0 errors over 40M bits + a 75.7 Mbit stream (was ~1/1500); heartbeat VIO-DIPS 5 on DUT1 (relay-2 back-feed toggles) | VIO-sense deglitch, 2 ms off-delay, heartbeat byte 141 vio_dips (0071); gigabit renegotiation + link speed in heartbeat (0070, the switch-forced 10/100 test still pending); WNS +0.100 ns. **known-good** (superseded 2026-12-08) |
| 9f4cebd2 | 9f4cebd | 2026-11-28: hwcheck PASS; **hwtest 69/0** (bob eno2 MTU 9000); neighbour link reports `standalone (no peer)`, tx ~10 HELLO/s; dutctl-keeper re-applied hdmi-owner 1 on the reload (boot 4cda5eb9 -> 4cdbd847) | neighbour UART on P12 row 23 G17/G18, HELLO/role, heartbeat bytes 208-235 (0069 phase 1); with 0066/0067/0068 merged; WNS +0.006 ns (same HDL built +0.226 in the agent worktree). **known-good** |
| 6f2fdc94 | 6f2fdc9 | 2026-11-28: hwcheck PASS (ping 20/20 both, mgmt ok); hwtest 68/1, same as 1fa1b802 (the FAIL is raster dut1, bob eno2 MTU 1500, 0064). The TX-low level itself is not measured yet (no pin readback; meter check listed for the owner) | UART TXD driven low instead of tri-stated while the DUT is known off: out-policy 2 or shield power-off hold (0067); WNS +0.137 ns. **known-good**. 2026-11-28 later, bob eno2 at MTU 9000: **hwtest 69/0** (raster capture PASS) |
| 1fa1b802 | 1fa1b80 | 2026-11-28: hwtest 68/1: the one FAIL (raster dut1) also fails on b413b496 since bob rebooted (eno2 MTU back to 1500; raster packets are larger); VLAN identity 10.231.50.16 answers ping 20/20 via eno2.1650 with the board MAC | fixed VLAN 1650 identity per board (.16 + B, key 0x0047 vlan-base), host traffic untagged (0063); WNS +0.039 ns. **known-good** |
| b413b496 | b413b49 | 2026-11-27: hwtest 67/0 untagged and 67/0 over VLAN 1650 (host-vlan 1650: DHCP leases 10.231.50.146/.162 from bob eno2.1650, ping, keyboard JTAG IDCODE) | host traffic VLAN key 0x0046 (default 0 = untagged), 802.1Q tag inserted in the MAC, untagged ARP/ICMP/MGMT kept for recovery (0062); WNS +0.115 ns. **known-good** |
| 77ee3d26 | 77ee3d2 | 2026-11-27: hwtest 66/0; relayed full view from the HewnWeb K325T at ~60 pictures/s, 0 frames lost (rx FIFO peak 1926/16384) | relay RX vs DDR3 contention fixed (buffers in separate banks, arbiter bursts, 16K-entry rx FIFO), live line-by-line view (key 0x0045), relay counters and rx-load block in the heartbeat (0060/0061); WNS +0.111 ns. **known-good** |
| e4f8df7d | e4f8df7 | 2026-11-27: hwtest 65/0 (incl. keys 0x0043/0x0044); relayed full-screen view not yet seen with a live source | VLAN 1650 for the thumbnail relay (key 0x0043), HWVS request extensions (targeted/priority/1:1), relayed video for local slots without HDMI (key 0x0044 hdmi-owner), full-screen relayed view (0060); WNS +0.143 ns. **known-good** |
| 3c536491 | 3c53649 | 2026-11-27: hwtest 63/0; K325T bitstream loaded over plain `dutctl xvc` (no proxy) at MTU 1500 (5792-bit requests, 1.5 s) and 2028 (7904-bit), DONE=1 | JTAG_REQ max 7904 bits (2 KiB MAC slots), oversize requests answered bad-format, dutctl splits shifts per MTU (0059); WNS +0.276 ns. **known-good** |
| cf8acc83 | cf8acc8 | 2026-11-27: hwtest 63/0; K325T on DUT1: IDCODE, out-policy 2 -> unpowered, power-off lets the sense drop (no back-feed), 1.6 s XVC bitstream load; kbd JTAG clean to 20.8 MHz | idle JTAG pins parked low, out-policy 2 covers JTAG, shield power-off output hold, dutctl relay hooks (0056); WNS +0.095 ns. **known-good** |
| 618e7266 | 618e726 | 2026-11-27: hwtest 63/0; `jtag-speed --kbd` clean at every step to half 3 (20.8 MHz) with default settings | keyboard scan paused during keyboard JTAG by default (key 0x0063 = 1), optional TDO voting (key 0x0064) (0054); WNS +0.191 ns. **known-good** |
| 7b9a7921 | 7b9a792 | 2026-11-27: hwtest 63/0; keyboard IDCODE 0x012ba043 | merges rack case, dutctl JTAG tools (0053/0054), shield I2C master + heartbeat shield block + power-ctl key 0x0062 (0049 step 2); WNS +0.204 ns. **known-good** |
| c73c7b23 | c73c7b2 | 2026-11-27: hwtest 63/0; keyboard IDCODE 0x012ba043 in kbd-jtag modes 0, 1 and 3 (JTAGEN low) | adds kbd-jtag mode 3 (pin-3 diagnostic); WNS +0.200 ns. |
| aba06812 | aba0681 | 2026-11-27: hwtest 63/0 (DHCP both DUTs, real DVI source, passthrough); keyboard IDCODE 0x012ba043 via remote JTAG | timing pipelining (net_tx DHCP, dhcp_client, thumb_rx_writer, mosaic), MGMT dup compare; normal WNS +0.200 ns, shield build +0.276 ns. |
| 88734375 | 8873437 | 2026-11-27: hwtest 63/0 (real DVI source on HDMI IN, passthrough); keyboard CPLD IDCODE 0x012ba043 over remote JTAG (`dutctl jtag-idcode IP --kbd`) | keyboard type 3 host + keyboard JTAG (0046), shield receivers off (SHIELD_RX=0), WNS +0.234 ns. |
| 6c2c91fd | 6c2c91f (main at cb5ca98, docs only on top) | hwtest 63/0 (caps 0x9F); select screen on the self-loop shows machine 1's live thumbnail (recursive picture), machine 0 colour bars, frowns for empty slots | **known-good**; thumbnails (0035) and Ethernet relay (0038) |
| 523dd029 | 523dd02 | hwtest 63/0; HDMI OUT now HDMI (SPD/AVI InfoFrames); self-loop measures 720x480 of 858x525 with HDMI+islands flags; raster 720x480 complete; DDR3 ok | HDMI OUT SPD/AVI (0037, monitor OSD not yet checked by owner), HDMI-aware receiver (0040) |
| c2b6d912 | c2b6d91 | hwtest 63/0; DDR3 calibrates, self-test 1 MiB 0 errors on both endpoints; select screen (console-screen 3) captured over the self-loop: 2x2 mosaic, colour bars for machines 0/1, frowns for empty slots | DDR3 frame store (0034), mosaic select screen (0036) |
| e7393132 | e739313 | hwtest 61/0; self-loop: passthrough attempts back off to 8 s, never latch; 600-frame capture 597 complete / 3 INCOMPLETE (no bogus sizes) | video passthrough (0032), stable geometry |
| c0fbba73 | c0fbba7 | hwtest.sh 61 PASS / 0 FAIL (EDID itself not readable on the loopback) | EDID "MEGA KVM" 480p60/576p50 on HDMI IN (0033) |
| d29ea748 | d29ea74 | **hwtest.sh 61 PASS / 0 FAIL incl. raster capture**; owner: one-handed hotkey works | no raster to broadcast; one-handed hotkey |
| 1bd43fca | 1bd43fc | hwcheck PASS; **HDMI loopback capture: complete 720x480 frames via dutctl video, pixel-exact colours** | raster capture (0023) |
| cf46426d | cf46426 | hwtest --quick PASS | select-mode double blink (0029) |
| 4e98bd9a | 4e98bd9 | **hwtest.sh 60 PASS / 0 FAIL** | mgmt bad-length codes, caps b3 |
| d3db353e | d3db353 | hwcheck PASS; HDMI loopback locked 720x480 of 858x525 27.000 MHz; console-screen 0-3 forced and reported | KVM hotkey + three console screens (0029) |
| e59d3351 | e59d335 | hwcheck PASS; `video none` with no source | HDMI IN receiver (dvi2rgb) + video block, untested with a source |
| b568335d | b568335 | hwcheck PASS; kbd-leds / kbd-led-rgb keys acked, bad value rejected | physical keyboard LED mode keys |
| 98e1fce8 | 98e1fce | hwcheck PASS both DUTs; MK-I keyboard detected; DNA read | keyboard power-LED status, device DNA |
| 41289d54 | 41289d5 | hwcheck PASS both DUTs | checksum pipelined, WNS +0.28 ns |
| a9a18703 | a9a1870 | hwcheck PASS both DUTs; hunter idle (phase 0, 0 bad) | RX phase hunter (0028); harness columns swapped (ADR 0008 am. 5) |
| 198c4519 | 198c451 | hwcheck PASS both DUTs | timing MET; keyboard pin 2 in column B (row 22 B sense / 15 B supply) |
| 681af897 | 681af89 | hwcheck PASS both DUTs | timing MET; keyboard blocks reversed (ADR 0008 am. 4) |
| 8efc02b0 | 8efc02b | hwcheck PASS both DUTs | timing MET; keyboard blocks mirror J5 (ADR 0008 am. 3) |
| e54a2e92 | e54a2e9 | hwcheck PASS both DUTs | all timing MET (RX constrained to measured eye); jumper-strip wiring (ADR 0008 am. 2); MEGA KVM boot screen |
| 83113773 | 8311377 | hwcheck PASS both DUTs; 200-ping burst 0% loss | timing MET (internal); RGMII RX MMCM at 123.75 deg |
| cd2f921d | cd2f921 | DHCP both DUTs (0 / 0x10), heartbeats, console position OK | keyboard pins on P12 rows 6-9; 480p60; WNS -0.42 |
| a4b00fb9 | a4b00fb | DHCP both DUTs, ping, seg7 `0-10` | console LEFT 18 (3 px too far right) |
| 6e7991b4 | 6e7991b | DHCP, heartbeats (DUT 0 only, old ID scheme) | 480p60, LEFT 0 (left edge cropped) |
| da7897a1 | da7897a | DHCP, heartbeats, ping, mgmt, text | 576p50, old ID scheme |
