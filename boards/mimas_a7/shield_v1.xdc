# Shield v1 (issues 0045/0049): header HDMI receivers HDMI1..HDMI3 for
# DUT1..DUT3. Read by vivado/build.tcl only when SHIELD_RX > 0 (generic of
# mimas_a7_top). Pin plan, net names and the rest of the shield pins:
# docs/hardware/shield-pinplan.md. Port index i = HDMI(i+1); data lane k of
# receiver i = shd_d_*[3*i+k]. P balls are on header column A (vendor XDC:
# GPIO_n_P). TMDS_33 needs VCCO 3.3 V (banks 15/16 are fixed at 3.3 V) and
# has no internal termination: the shield has 50 ohm to 3.3 V per line.
# The neighbour UART (issue 0069) is constrained in mimas_a7.xdc (G17/G18,
# P12 row 23) and moved below for this build (pin plan v2).

## Pin plan v2 (issue 0045, owner 2026-12-09: "reorder the HDMI pairs on
## the FPGA side now, so that the routing is as simple and straight as
## possible"). Every TMDS pair now runs on one PCB layer with no via and no
## crossing: lane order matches the receptacle pins (pin 1 = D2+ highest),
## HDMI1 alone on P13 (clock east of its data), HDMI2 + HDMI3 on P12 (clock
## west of their data). That needs two more clock-capable pairs than the
## shield-only pins had, so in THIS build (not the normal/bodge build) some
## ports move off pins the bodge harnesses use; done first, so their old
## balls are free before the HDMI ports take them:
##   DUT0 JTAG/UART P12 rows 4-7 -> P12 rows 23/25/26 (G17 G18 G15 G16 J15 H15)
##   DUT1 KIO10/KIO9 P13 row 16 (B17/B18) -> P13 row 10 (F18/E18)
##   neighbour UART P12 row 23 -> P13 A13 (TX) / B15 (RX)
##   physical keyboard TCK P12 H19 -> P12 H14
##   dut0_vio_sense (bodge fallback input only) G20 -> P13 B22 (spare)
## So with no shield fitted, the shield bitstream no longer reaches a
## bodge harness's DUT0 JTAG/UART or DUT1 keyboard (all moved pins are
## inputs or harness-free balls, so nothing on a harness is driven).
set_property PACKAGE_PIN A13 [get_ports nb_uart_tx]
set_property PACKAGE_PIN B15 [get_ports nb_uart_rx]
set_property PACKAGE_PIN G17 [get_ports dut0_tck]
set_property PACKAGE_PIN G18 [get_ports dut0_uart_from]
set_property PACKAGE_PIN G15 [get_ports dut0_tdo]
set_property PACKAGE_PIN G16 [get_ports dut0_uart_to]
set_property PACKAGE_PIN J15 [get_ports dut0_tdi]
set_property PACKAGE_PIN H15 [get_ports dut0_tms]
set_property PACKAGE_PIN B22 [get_ports dut0_vio_sense]
set_property PACKAGE_PIN F18 [get_ports dut1_kio10]
set_property PACKAGE_PIN E18 [get_ports dut1_kio9]

## HDMI1 (DUT1): P13 (bank 16), rows 11/12/13 = D2/D1/D0, clock on
## IO_L11 SRCC (row 16).
set_property -dict {PACKAGE_PIN B17 IOSTANDARD TMDS_33} [get_ports {shd_clk_p[0]}]
set_property -dict {PACKAGE_PIN B18 IOSTANDARD TMDS_33} [get_ports {shd_clk_n[0]}]
set_property -dict {PACKAGE_PIN B20 IOSTANDARD TMDS_33} [get_ports {shd_d_p[0]}]
set_property -dict {PACKAGE_PIN A20 IOSTANDARD TMDS_33} [get_ports {shd_d_n[0]}]
set_property -dict {PACKAGE_PIN D17 IOSTANDARD TMDS_33} [get_ports {shd_d_p[1]}]
set_property -dict {PACKAGE_PIN C17 IOSTANDARD TMDS_33} [get_ports {shd_d_n[1]}]
set_property -dict {PACKAGE_PIN C18 IOSTANDARD TMDS_33} [get_ports {shd_d_p[2]}]
set_property -dict {PACKAGE_PIN C19 IOSTANDARD TMDS_33} [get_ports {shd_d_n[2]}]

## HDMI2 (DUT2): P12 (bank 15), clock on IO_L11 SRCC (row 4), rows 5/6/7 =
## D0/D1/D2.
set_property -dict {PACKAGE_PIN J20 IOSTANDARD TMDS_33} [get_ports {shd_clk_p[1]}]
set_property -dict {PACKAGE_PIN J21 IOSTANDARD TMDS_33} [get_ports {shd_clk_n[1]}]
set_property -dict {PACKAGE_PIN K21 IOSTANDARD TMDS_33} [get_ports {shd_d_p[3]}]
set_property -dict {PACKAGE_PIN K22 IOSTANDARD TMDS_33} [get_ports {shd_d_n[3]}]
set_property -dict {PACKAGE_PIN H20 IOSTANDARD TMDS_33} [get_ports {shd_d_p[4]}]
set_property -dict {PACKAGE_PIN G20 IOSTANDARD TMDS_33} [get_ports {shd_d_n[4]}]
set_property -dict {PACKAGE_PIN J19 IOSTANDARD TMDS_33} [get_ports {shd_d_p[5]}]
set_property -dict {PACKAGE_PIN H19 IOSTANDARD TMDS_33} [get_ports {shd_d_n[5]}]

## HDMI3 (DUT3): P12 (bank 15), unchanged. Clock on IO_L14 SRCC (row 12).
set_property -dict {PACKAGE_PIN L19 IOSTANDARD TMDS_33} [get_ports {shd_clk_p[2]}]
set_property -dict {PACKAGE_PIN L20 IOSTANDARD TMDS_33} [get_ports {shd_clk_n[2]}]
set_property -dict {PACKAGE_PIN M21 IOSTANDARD TMDS_33} [get_ports {shd_d_p[6]}]
set_property -dict {PACKAGE_PIN L21 IOSTANDARD TMDS_33} [get_ports {shd_d_n[6]}]
set_property -dict {PACKAGE_PIN M18 IOSTANDARD TMDS_33} [get_ports {shd_d_p[7]}]
set_property -dict {PACKAGE_PIN L18 IOSTANDARD TMDS_33} [get_ports {shd_d_n[7]}]
set_property -dict {PACKAGE_PIN N18 IOSTANDARD TMDS_33} [get_ports {shd_d_p[8]}]
set_property -dict {PACKAGE_PIN N19 IOSTANDARD TMDS_33} [get_ports {shd_d_n[8]}]

## DDC (EDID served by ddc_edid; PCA9306 level shifter on the shield
## provides the 3.3 V-side pull-ups; weak PULLUPs only stop floating)
set_property -dict {PACKAGE_PIN C13 IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {shd_scl[0]}]
set_property -dict {PACKAGE_PIN B13 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE} [get_ports {shd_sda[0]}]
set_property -dict {PACKAGE_PIN D14 IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {shd_scl[1]}]
set_property -dict {PACKAGE_PIN D15 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE} [get_ports {shd_sda[1]}]
set_property -dict {PACKAGE_PIN H13 IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {shd_scl[2]}]
set_property -dict {PACKAGE_PIN G13 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE} [get_ports {shd_sda[2]}]

## Timing (Vivado only). 27 MHz TMDS clocks (MEGA65 modes), each async to
## everything else; the PLL-derived pixel/serial clocks follow their input.
create_clock -period 37.037 -name shd_rx_clk0 [get_ports {shd_clk_p[0]}]
create_clock -period 37.037 -name shd_rx_clk1 [get_ports {shd_clk_p[1]}]
create_clock -period 37.037 -name shd_rx_clk2 [get_ports {shd_clk_p[2]}]
set_clock_groups -asynchronous \
  -group [get_clocks -include_generated_clocks shd_rx_clk0] \
  -group [get_clocks -include_generated_clocks shd_rx_clk1] \
  -group [get_clocks -include_generated_clocks shd_rx_clk2] \
  -group [get_clocks -include_generated_clocks {clk100 rgmii_rxc hdmi_rx_clk}]
set_false_path -to   [get_ports {shd_sda[*]}]
set_false_path -from [get_ports {shd_scl[*] shd_sda[*]}]

## Shield I2C bus (issue 0049 step 2; pin plan v2: P13 row 23):
## expander A (TCA6424A 0x22), expander B (TCA6416A 0x20), external I2C
## header. Open drain from shield_io (400 kHz); 2.2 k pull-ups on the
## shield, the weak PULLUPs only stop the lines floating without one.
## Not the per-receiver DDC pins shd_scl/shd_sda above.
set_property -dict {PACKAGE_PIN C14 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE} [get_ports {shd_i2c_scl[0]}]
set_property -dict {PACKAGE_PIN C15 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE} [get_ports {shd_i2c_sda[0]}]
set_false_path -to   [get_ports {shd_i2c_scl[0] shd_i2c_sda[0]}]
set_false_path -from [get_ports {shd_i2c_scl[0] shd_i2c_sda[0]}]

## Physical keyboard CPLD JTAG on the shield (issue 0046, ADR 0014;
## docs/hardware/shield-pinplan.md): HDMI3 above takes the bodge pins
## L19/L20/M21/L21; pin plan v2: TCK H14 (H19 is HDMI2 D2-). PK_JTAGEN is on I2C expander B (TCA6416A @0x20, P0.3),
## driven from supervisor_core's pk_jtag_oe by shield_io (issue 0049 step 2);
## there is no pk_jtagen port in this build.
set_property -dict {PACKAGE_PIN H14 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLDOWN TRUE} [get_ports pk_tck]
set_property -dict {PACKAGE_PIN M20 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE}   [get_ports pk_tms]
set_property -dict {PACKAGE_PIN H18 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW PULLUP TRUE}   [get_ports pk_tdi]
set_property -dict {PACKAGE_PIN K19 IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports pk_tdo]
set_false_path -to   [get_ports {pk_tck pk_tms pk_tdi}]
set_false_path -from [get_ports pk_tdo]
