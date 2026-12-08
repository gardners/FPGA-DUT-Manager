-- tb_kvm_video: kvm_rx_tap + kvm_video_out (issue 0044, ADR 0015 section 4).
-- A "remote board" model sends KVM_RASTER line frames (VLAN 1650, RAW888)
-- into the GMII receive path at its own pixel clock, with random queueing
-- jitter and occasional 2-line delays (an 8 KiB relay frame in between),
-- while the output runs on the local 27 MHz pixel clock.
--
-- Geometry is reduced to keep the run short (256 x 48 total, 160 x 36
-- active, HSYNC 168..192): one frame is 12288 pixels, so +-3600 ppm here
-- drifts +-45 pixels per frame, as +-100 ppm does at 480p (450450 pixels).
-- Phases:
--   1  +3600 ppm with jitter: locks once, the phase error stays within half
--      a line after settling, no missing/late lines, output timing valid
--      (DE width = active width, active lines per frame, one VSYNC per
--      frame, line lengths within +-40 pixels of h_total), pixels right.
--   2  -3600 ppm (a step in drift): re-converges without a re-sync.
--   3  3 lines lost (bad FCS): exactly 3 output lines missing (black).
--   4  the source stalls for 8 lines (underflow): missing lines counted,
--      a re-sync, then clean again.
--   5  the source jumps 6 lines ahead (overflow): late lines counted and a
--      re-sync.
--   6  mode switch (52 x 40 lines): one more re-sync, clean afterwards.
--   7  stream stops: unlocked after 4 frames.
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;
use work.common_pkg.all;
use work.kvm_pkg.all;

entity tb_kvm_video is
end entity;

architecture tb of tb_kvm_video is
  constant T_PIX : real := 37.037;          -- ns, local 27 MHz
  constant HT : natural := 256;
  constant HA : natural := 160;
  constant HS0 : natural := 168;
  constant HS1 : natural := 192;
  constant MAC_ME   : std_logic_vector(47 downto 0) := x"024D36350000";
  constant MAC_PEER : std_logic_vector(47 downto 0) := x"024D36350002";
  constant MACHINE : natural := 5;
  constant EPOCH : natural := 16#A7#;

  signal clk_rx, sclk, clk_pix : std_logic := '0';
  signal done : boolean := false;
  signal rx_dv : std_logic := '0';
  signal rxd : std_logic_vector(7 downto 0) := (others => '0');
  signal lw_we, lc_stb, ls_stb : std_logic;
  signal lw_addr : unsigned(12 downto 0);
  signal lw_data : std_logic_vector(23 downto 0);
  signal lc : kvm_line_t;
  signal r, g, b : std_logic_vector(7 downto 0);
  signal de, hs, vs, lon, s_on : std_logic;
  signal vic : std_logic_vector(6 downto 0);
  signal c_miss, c_late, c_rs, c_lines, c_stale : unsigned(15 downto 0);
  signal phase, trim : std_logic_vector(7 downto 0);
  signal want : std_logic := '1';

  -- sender control (set by the stimulus process)
  signal ppm : real := 3600.0;
  signal vt_s : natural := 48;
  signal va_s : natural := 36;
  -- requests (cumulative; the sender keeps its own count of those done)
  signal bad_total : natural := 0;       -- lines to send with a bad FCS
  signal stall_seq, skip_seq : natural := 0;
  signal stall_amt, skip_amt : natural := 0;
  signal sending : boolean := true;
  signal frames_sent : natural := 0;
  -- monitor
  signal mon_on : boolean := false;
  signal mon_err : natural := 0;
  signal mon_frames : natural := 0;
  signal ph_max : integer := 0;
  signal ph_reset : boolean := false;
begin
  clk_rx  <= not clk_rx after 4 ns when not done;
  sclk    <= not sclk after 4.1 ns when not done;
  clk_pix <= not clk_pix after (T_PIX / 2.0) * 1 ns when not done;

  tap : entity work.kvm_rx_tap
    port map (clk => clk_rx, rx_dv => rx_dv, rxd => rxd, mac0 => MAC_ME, mac1 => x"024D36350011",
              vlan => to_unsigned(1650, 12), enable => '1', want_on => want,
              want_m => to_unsigned(MACHINE, 5), want_ep => std_logic_vector(to_unsigned(EPOCH, 8)),
              lw_we => lw_we, lw_addr => lw_addr, lw_data => lw_data, ls_stb => ls_stb,
              lc_stb => lc_stb, lc => lc, sclk => sclk, sm_stb => open, sm_sub => open, sm_src => open, sm_body => open,
              c_lines => c_lines, c_stale => c_stale);
  dut : entity work.kvm_video_out
    generic map (AVG_LOG2 => 4)
    port map (clk_rx => clk_rx, lw_we => lw_we, lw_addr => lw_addr, lw_data => lw_data,
              ls_stb => ls_stb, lc_stb => lc_stb, lc => lc, clk_pix => clk_pix, want => want,
              r => r, g => g, b => b, de => de, hs => hs, vs => vs, lock_on => lon, vic => vic,
              sclk => sclk, s_on => s_on, c_missing => c_miss, c_late => c_late, c_resyncs => c_rs,
              phase => phase, trim => trim);

  ---------------------------------------------------------------- remote board
  sender : process
    type bytes_t is array (0 to 4095) of std_logic_vector(7 downto 0);
    variable fr : bytes_t;
    variable n : natural;
    variable crc : std_logic_vector(31 downto 0);
    variable t_line, t_send : real;          -- ns
    variable tr : real;                      -- remote pixel period, ns
    variable frame, line : natural := 0;
    variable s1, s2 : positive := 7;
    variable rnd : real;
    variable fcs : std_logic_vector(31 downto 0);
    variable bad_done, stall_done, skip_done : natural := 0;
    procedure put(v : natural; w : natural) is
    begin
      for k in w - 1 downto 0 loop
        fr(n) := std_logic_vector(to_unsigned((v / (256 ** k)) mod 256, 8));
        n := n + 1;
      end loop;
    end procedure;
  begin
    wait for 1 us;
    t_line := real(now / 1 ps) / 1000.0;
    loop
      exit when not sending;
      tr := T_PIX / (1.0 + ppm * 1.0e-6);
      -- the line's active pixels end at t_line + HA * tr; capture, build
      -- and queueing take ~3 us plus 0..2 us of jitter
      uniform(s1, s2, rnd);
      t_send := t_line + real(HA) * tr + 3000.0 + 2000.0 * rnd;
      if stall_done /= stall_seq then
        stall_done := stall_seq;
        t_send := t_send + real(stall_amt * HT) * tr;
      end if;
      -- every 7th frame, line 20 is held back ~2 line periods (an 8 KiB
      -- relay frame sent between two lines)
      if frame mod 7 = 3 and line = 20 then
        t_send := t_send + 2.0 * real(HT) * tr;
      end if;
      if t_send * 1.0e3 > real(now / 1 ps) then
        wait for (t_send * 1.0e3 - real(now / 1 ps)) * 1 ps;
      end if;
      -- frame: dst, src, 802.1Q 1650, 88B5, KVM_RASTER
      n := 0;
      for k in 5 downto 0 loop fr(n) := MAC_ME(8 * k + 7 downto 8 * k); n := n + 1; end loop;
      for k in 5 downto 0 loop fr(n) := MAC_PEER(8 * k + 7 downto 8 * k); n := n + 1; end loop;
      put(16#8100#, 2); put(1650, 2); put(16#88B5#, 2);
      put(1, 1); put(6, 1); put(16#4D36#, 2); put(MACHINE, 1); put(EPOCH, 1); put(0, 2);
      -- raster header (ADR 0005 s8 bytes 8..51): version, enc, flags
      -- (b2 HSYNC pol 0, b1 VSYNC pol 1, b6 locked), frame, line, ...
      put(1, 1); put(0, 1); put(16#42#, 1); put(0, 1); put(frame, 4); put(line, 2);
      put(HT, 2); put(vt_s, 2); put(HA, 2); put(va_s, 2); put(HS0, 2); put(HS1, 2); put(3 * HA, 2);
      put(0, 4); for k in 0 to 15 loop put(0, 1); end loop;
      for x in 0 to HA - 1 loop
        put(x mod 256, 1); put(line mod 256, 1); put(frame mod 256, 1);
      end loop;
      crc := (others => '1');
      for k in 0 to n - 1 loop crc := crc32_byte(crc, fr(k)); end loop;
      fcs := not crc;
      if bad_done < bad_total then
        fcs := fcs xor x"00000001";
        bad_done := bad_done + 1;
      end if;
      for k in 0 to 3 loop fr(n) := fcs(8 * k + 7 downto 8 * k); n := n + 1; end loop;
      wait until rising_edge(clk_rx);
      for k in 0 to 7 loop
        rx_dv <= '1';
        if k = 7 then rxd <= x"D5"; else rxd <= x"55"; end if;
        wait until rising_edge(clk_rx);
      end loop;
      for k in 0 to n - 1 loop
        rxd <= fr(k);
        wait until rising_edge(clk_rx);
      end loop;
      rx_dv <= '0'; rxd <= x"00";
      -- next line (only active lines are sent; blanking lines take time)
      t_line := t_line + real(HT) * tr;
      line := line + 1;
      if skip_done /= skip_seq then
        skip_done := skip_seq;
        line := line + skip_amt;
      end if;
      if line >= va_s then
        t_line := t_line + real((vt_s - line) * HT) * tr;
        line := 0;
        frame := frame + 1;
        frames_sent <= frame;
      end if;
    end loop;
    wait;
  end process;

  ---------------------------------------------------------------- output monitor
  monitor : process (clk_pix)
    variable hc : natural := 0;           -- pixels since the last HSYNC leading edge
    variable de_run : natural := 0;
    variable act_lines : natural := 0;
    variable hs_d, vs_d, de_d : std_logic := '0';
    variable vline : natural := 0;        -- active line within the frame
    variable rs_seen : natural := 0;
    variable quiet : natural := 0;        -- frames not checked after a (re)lock (torn)
    variable err : boolean;
  begin
    if rising_edge(clk_pix) then
      if to_integer(c_rs) /= rs_seen then
        rs_seen := to_integer(c_rs);
        quiet := 2;
      end if;
      if mon_on and lon = '1' then
        hc := hc + 1;
        if hs = '0' and hs_d = '1' then   -- HSYNC active low: leading edge
          if hc < HT - 40 or hc > HT + 40 then
            if quiet = 0 then
              report "line length " & integer'image(hc) severity warning;
              mon_err <= mon_err + 1;
            end if;
          end if;
          hc := 0;
        end if;
        if de = '1' then
          de_run := de_run + 1;
          if de_d = '0' then act_lines := act_lines + 1; end if;
          -- pixel content: R = x, G = line (black lines are counted elsewhere)
          if (r /= x"00" or g /= x"00" or b /= x"00") and
             (to_integer(unsigned(r)) /= de_run - 1 or to_integer(unsigned(g)) /= vline) then
            if quiet = 0 then
              report "pixel x " & integer'image(de_run - 1) & " line " & integer'image(vline) &
                " got " & to_hstring(r & g & b) severity warning;
              mon_err <= mon_err + 1;
            end if;
          end if;
        elsif de_d = '1' then
          if de_run /= HA and quiet = 0 then
            report "DE run " & integer'image(de_run) severity warning;
            mon_err <= mon_err + 1;
          end if;
          de_run := 0;
          vline := vline + 1;
        end if;
        if vs = '1' and vs_d = '0' then   -- VSYNC active high: one per frame
          if act_lines /= va_s and quiet = 0 then
            report "active lines " & integer'image(act_lines) severity warning;
            mon_err <= mon_err + 1;
          end if;
          if quiet /= 0 then quiet := quiet - 1; end if;
          act_lines := 0;
          vline := 0;
          mon_frames <= mon_frames + 1;
        end if;
      else
        hc := 0; de_run := 0; act_lines := 0; vline := 0;
      end if;
      hs_d := hs; vs_d := vs; de_d := de;
    end if;
  end process;

  -- largest |phase| (8-pixel units) since the last reset
  process (sclk)
    variable p : integer;
  begin
    if rising_edge(sclk) then
      p := abs(to_integer(signed(phase)));
      if ph_reset then ph_max <= 0;
      elsif p > ph_max then ph_max <= p; end if;
    end if;
  end process;

  ---------------------------------------------------------------- stimulus / checks
  stim : process
    variable m0, l0, r0 : natural;
    procedure wait_frames(k : natural) is
      variable f : natural;
    begin
      f := frames_sent;
      wait until frames_sent >= f + k;
    end procedure;
    procedure settle_and_check(name : string; k : natural) is
      variable m, l, rs, e : natural;
    begin
      wait_frames(8);                         -- settle
      ph_reset <= true; wait until rising_edge(sclk); ph_reset <= false;
      m := to_integer(c_miss); l := to_integer(c_late); rs := to_integer(c_rs); e := mon_err;
      wait_frames(k);
      report name & ": phase max " & integer'image(ph_max * 8) & " px, trim " &
        integer'image(to_integer(signed(trim))) & " px/frame, missing +" &
        integer'image(to_integer(c_miss) - m) & ", late +" & integer'image(to_integer(c_late) - l) &
        ", resyncs " & integer'image(to_integer(c_rs));
      assert lon = '1' and s_on = '1' report name & ": not locked" severity failure;
      assert ph_max * 8 <= HT / 2 report name & ": FIFO not centred" severity failure;
      assert to_integer(c_miss) = m and to_integer(c_late) = l report name & ": lines missing/late" severity failure;
      assert to_integer(c_rs) = rs report name & ": unexpected re-sync" severity failure;
      assert mon_err = e report name & ": output timing/pixels wrong" severity failure;
    end procedure;
  begin
    wait for 2 us;
    mon_on <= true;
    -- 1: lock, +3600 ppm (~ +100 ppm at 480p)
    wait_frames(2);
    assert lon = '1' report "no lock" severity failure;
    settle_and_check("+3600 ppm", 16);
    assert to_integer(c_rs) = 1 report "more than one lock" severity failure;
    assert signed(trim) < -20 report "trim did not follow +ppm drift" severity failure;
    -- 2: -3600 ppm
    ppm <= -3600.0;
    settle_and_check("-3600 ppm", 16);
    assert signed(trim) > 20 report "trim did not follow -ppm drift" severity failure;
    -- 3: three lines lost (bad FCS) -> exactly three black lines
    m0 := to_integer(c_miss); r0 := to_integer(c_rs);
    wait until rising_edge(clk_rx);
    bad_total <= bad_total + 3;
    wait_frames(3);
    report "lost: missing " & integer'image(to_integer(c_miss) - m0);
    assert to_integer(c_miss) - m0 = 3 and to_integer(c_late) = 0 and to_integer(c_rs) = r0
      report "lost lines not counted as 3 missing" severity failure;
    -- 4: stall (underflow)
    m0 := to_integer(c_miss);
    stall_amt <= 8; stall_seq <= stall_seq + 1;
    wait_frames(3);
    report "stall: missing +" & integer'image(to_integer(c_miss) - m0) & " resyncs " &
      integer'image(to_integer(c_rs));
    assert to_integer(c_miss) > m0 report "underflow not counted" severity failure;
    settle_and_check("after stall", 8);
    -- 5: jump ahead (overflow)
    l0 := to_integer(c_late); r0 := to_integer(c_rs);
    skip_amt <= 6; skip_seq <= skip_seq + 1;
    wait_frames(3);
    report "jump: late +" & integer'image(to_integer(c_late) - l0) & " resyncs +" &
      integer'image(to_integer(c_rs) - r0);
    assert to_integer(c_late) > l0 and to_integer(c_rs) > r0 report "overflow not counted / no re-sync"
      severity failure;
    settle_and_check("after jump", 8);
    -- 6: mode switch
    r0 := to_integer(c_rs);
    vt_s <= 52; va_s <= 40;
    wait_frames(3);
    assert to_integer(c_rs) = r0 + 1 report "mode switch: re-syncs " & integer'image(to_integer(c_rs) - r0)
      severity failure;
    settle_and_check("52x40 mode", 8);
    -- 7: stream stops -> unlocked
    sending <= false;
    wait for 4 ms;
    assert lon = '0' and s_on = '0' report "still locked without a stream" severity failure;
    assert to_integer(c_lines) > 0 and to_integer(c_stale) = 0 report "line counters" severity failure;
    report "tb_kvm_video PASSED: lines " & integer'image(to_integer(c_lines)) & ", missing " &
      integer'image(to_integer(c_miss)) & ", late " & integer'image(to_integer(c_late)) & ", resyncs " &
      integer'image(to_integer(c_rs));
    done <= true;
    wait;
  end process;
end architecture;
