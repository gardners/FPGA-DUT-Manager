-- Cross-board KVM (issue 0044, ADR 0015, ADR 0005 section 11): types shared
-- by kvm_rx_tap (receive), kvm_ctrl (keyboard/discovery), kvm_video_out
-- (HDMI OUT following a remote stream) and net_tx (send).
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package kvm_pkg is
  -- one committed stream line (kvm_rx_tap -> kvm_video_out, clk_rx domain)
  type kvm_line_t is record
    frame3   : unsigned(2 downto 0);    -- raster frame number, low 3 bits
    line     : unsigned(10 downto 0);   -- 0 = first active line
    count    : unsigned(10 downto 0);   -- active pixels (<= 1024)
    h_total  : unsigned(11 downto 0);
    v_total  : unsigned(11 downto 0);
    v_active : unsigned(11 downto 0);
    hs_start : unsigned(11 downto 0);
    hs_end   : unsigned(11 downto 0);
    flags    : std_logic_vector(7 downto 0);   -- raster flags (b1 VSYNC pol, b2 HSYNC pol)
  end record;
  constant KVM_LINE_NONE : kvm_line_t := (flags => x"00", others => (others => '0'));

  -- KVM_CTRL / KVM_STATUS / ANNOUNCE bodies: bytes 4..21 (after version,
  -- subtype, magic), byte 4 in bits 143..136
  subtype kvm_body_t is std_logic_vector(18 * 8 - 1 downto 0);
  function kb(v : kvm_body_t; i : natural) return std_logic_vector;   -- body byte i (4..21)
end package;

package body kvm_pkg is
  function kb(v : kvm_body_t; i : natural) return std_logic_vector is
    variable r : std_logic_vector(7 downto 0);
  begin
    r := v(143 - 8 * (i - 4) downto 136 - 8 * (i - 4));
    return r;
  end function;
end package body;
