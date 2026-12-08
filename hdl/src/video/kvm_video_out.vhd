-- kvm_video_out: HDMI OUT following a remote machine's raster stream with
-- no frame buffer (issue 0044, ADR 0015 section 4; owner decision
-- 2026-11-26).
--
--   * Line FIFO: 8 slots x 1024 pixels RGB888 (slot = line mod 8), written
--     by kvm_rx_tap in clk_rx as the line's frame arrives, read here in the
--     console pixel clock. A committed line sets its slot's tag (frame low
--     3 bits, line number).
--   * Timing follows the stream: h_total, v_total, active width/height,
--     HSYNC position (first active pixel = 0) and the sync polarities come
--     from the line headers; VSYNC per CEA-861 (front porch/width 9/6 for
--     525-line frames, 5/5 for 625, 3/5 otherwise), its edges at the HSYNC
--     leading edge.
--   * Lock: a committed line 0 while unlocked (or with a re-sync pending)
--     loads the counters so that output line L starts LAG_LINES line
--     periods after line L was committed (the window centre: line L+8
--     overwrites slot L ~7.4 lines after L arrived). Loading while running
--     tears one frame (c_resyncs).
--   * Drift: per output frame, the mean of (commit time - L * h_total) over
--     lines 0..2**AVG_LOG2-1 (all present, else the first committed line
--     alone) gives the frame's ideal start; at the start of vertical
--     blanking e = actual start - lag - ideal (pixels) feeds a PI loop:
--     adj = I - e/2 (|adj| <= ADJ_MAX), I := I - e/8 (|I| <= TRIM_MAX). The
--     last four blanking lines of the same frame are lengthened by adj/4
--     each (the last one takes the remainder), moving the next frame's
--     start. |e| > 2 line periods or a geometry change: re-sync at the next
--     line 0. No line for NOSTREAM_FRAMES output frames, or want low:
--     unlocked (on = 0).
--   * A slot whose overwrite starts (kvm_rx_tap ls_stb) loses its tag at
--     once; if it was the line being shown, the rest is black (late).
--   * Per output line (at its first pixel): slot tag = (frame, line) shown;
--     otherwise the line is black and counted: missing (the slot holds an
--     older line: not arrived yet or lost) or late (a newer line already
--     overwrote it).
--   * Geometry accepted: h_total - hs_end >= 40 (back porch for the
--     adjustment), active width + 8 <= h_total, v_total >= v_active + 8.
--
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.kvm_pkg.all;

entity kvm_video_out is
  generic (
    LAG_LINES       : positive := 3;
    AVG_LOG2        : natural  := 6;     -- lines 0..63 averaged
    NOSTREAM_FRAMES : positive := 4;
    ADJ_MAX         : positive := 96;
    TRIM_MAX        : positive := 64
  );
  port (
    -- stream (clk_rx, from kvm_rx_tap)
    clk_rx   : in  std_logic;
    lw_we    : in  std_logic;
    lw_addr  : in  unsigned(12 downto 0);
    lw_data  : in  std_logic_vector(23 downto 0);
    ls_stb   : in  std_logic := '0';      -- slot lw_addr(12..10) starts being overwritten
    lc_stb   : in  std_logic;
    lc       : in  kvm_line_t;
    -- output (clk_pix)
    clk_pix  : in  std_logic;
    want     : in  std_logic;              -- any domain (synchronised)
    r, g, b  : out std_logic_vector(7 downto 0);
    de, hs, vs : out std_logic;
    lock_on  : out std_logic;              -- locked: show this instead of the console
    vic      : out std_logic_vector(6 downto 0);   -- AVI VIC of the followed geometry
    -- status (sclk)
    sclk     : in  std_logic;
    s_on     : out std_logic;
    c_missing, c_late, c_resyncs : out unsigned(15 downto 0);
    phase    : out std_logic_vector(7 downto 0);   -- signed, 8-pixel units
    trim     : out std_logic_vector(7 downto 0)    -- signed, pixels per frame
  );
end entity;

architecture rtl of kvm_video_out is
  constant AVG_N : natural := 2 ** AVG_LOG2;
  -- commit hold (clk_rx) and its crossing
  signal ch : kvm_line_t := KVM_LINE_NONE;
  signal ch_t : std_logic := '0';
  signal ch_s : std_logic_vector(2 downto 0) := "000";
  signal ls_slot : unsigned(2 downto 0) := "000";
  signal ls_t : std_logic := '0';
  signal ls_s : std_logic_vector(2 downto 0) := "000";
  signal want_s : std_logic_vector(1 downto 0) := "00";
  attribute ASYNC_REG : string;
  attribute ASYNC_REG of ch_s, want_s, ls_s : signal is "TRUE";

  -- pixel domain
  signal tim : unsigned(31 downto 0) := (others => '0');
  signal locked : std_logic := '0';
  signal ht, vt, va, hs0, hs1, vs0, vs1, ha : unsigned(11 downto 0) := (others => '0');
  signal hpol, vpol : std_logic := '0';
  signal d_px : unsigned(15 downto 0) := (others => '0');
  signal hc, vc : unsigned(11 downto 0) := (others => '0');
  signal line_len : unsigned(12 downto 0) := (others => '0');
  signal fd : unsigned(2 downto 0) := (others => '0');
  type tag_t is record
    v : std_logic;
    f : unsigned(2 downto 0);
    l : unsigned(10 downto 0);
  end record;
  type tags_t is array (0 to 7) of tag_t;
  signal tags : tags_t := (others => ('0', "000", (others => '0')));
  type u3a is array (0 to 1) of unsigned(2 downto 0);
  type u8a is array (0 to 1) of unsigned(7 downto 0);
  type u32a is array (0 to 1) of unsigned(31 downto 0);
  type s26a is array (0 to 1) of signed(25 downto 0);
  signal acc_f : u3a := (others => "000");
  signal acc_n : u8a := (others => (others => '0'));
  signal acc_base : u32a := (others => (others => '0'));
  signal acc_sum : s26a := (others => (others => '0'));
  signal t_start : unsigned(31 downto 0) := (others => '0');
  signal adj_q, adj_last : signed(9 downto 0) := (others => '0');
  signal integ : signed(9 downto 0) := (others => '0');
  signal resync_pend : std_logic := '0';
  signal nost : integer range 0 to NOSTREAM_FRAMES := 0;
  signal ph_r, tr_r : std_logic_vector(7 downto 0) := (others => '0');
  -- output pipeline
  signal raddr : unsigned(12 downto 0) := (others => '0');
  signal rdata : std_logic_vector(23 downto 0);
  signal de1, hs1o, vs1o, ok1 : std_logic := '0';
  signal vic_r : std_logic_vector(6 downto 0) := (others => '0');
  -- events to sclk
  signal miss_t, late_t, rs_t, ev_t : std_logic := '0';
  signal miss_s, late_s, rs_s, ev_s, on_s : std_logic_vector(2 downto 0) := "000";
  attribute ASYNC_REG of miss_s, late_s, rs_s, ev_s, on_s : signal is "TRUE";
  signal n_miss, n_late, n_rs : unsigned(15 downto 0) := (others => '0');
  signal ph_o, tr_o : std_logic_vector(7 downto 0) := (others => '0');
  signal son_r : std_logic := '0';

  function sat(v : signed; w : positive) return signed is
    variable mx : signed(v'length - 1 downto 0) := to_signed(2 ** (w - 1) - 1, v'length);
  begin
    if v > mx then return resize(mx, w);
    elsif v < -mx - 1 then return resize(-mx - 1, w);
    else return resize(v, w); end if;
  end function;
  function clampi(v : signed; lim : natural; w : positive) return signed is
  begin
    if v > lim then return to_signed(lim, w);
    elsif v < -lim then return to_signed(-lim, w);
    else return resize(v, w); end if;
  end function;
begin
  ---------------------------------------------------------------- clk_rx
  ram : entity work.dpram generic map (13, 24)
    port map (clk_a => clk_rx, we_a => lw_we, addr_a => lw_addr, din_a => lw_data,
              clk_b => clk_pix, addr_b => raddr, dout_b => rdata);
  process (clk_rx)
  begin
    if rising_edge(clk_rx) then
      if lc_stb = '1' then
        ch   <= lc;              -- held until the next commit (>= one frame later)
        ch_t <= not ch_t;
      end if;
      if ls_stb = '1' then
        ls_slot <= lw_addr(12 downto 10);
        ls_t    <= not ls_t;
      end if;
    end if;
  end process;

  ---------------------------------------------------------------- clk_pix
  process (clk_pix)
    variable c : kvm_line_t;
    variable cm : boolean;
    variable p, est : unsigned(31 downto 0);
    variable a : natural range 0 to 1;
    variable dsum : signed(31 downto 0);
    variable e32 : signed(31 downto 0);
    variable e : signed(15 downto 0);
    variable adjv : signed(9 downto 0);
    variable q : signed(9 downto 0);
    variable nvc : unsigned(11 downto 0);
    variable geo_ok, geo_same : boolean;
    variable tg : tag_t;
    variable df : signed(2 downto 0);
    variable vfp, vsw : unsigned(11 downto 0);
    variable hact, vact : boolean;
  begin
    if rising_edge(clk_pix) then
      tim <= tim + 1;
      ch_s <= ch_s(1 downto 0) & ch_t;
      ls_s <= ls_s(1 downto 0) & ls_t;
      want_s <= want_s(0) & want;
      cm := ch_s(2) /= ch_s(1);
      c := ch;

      ------------------------------------------------ timing counters
      if locked = '1' then
        if resize(hc, 13) = line_len - 1 then
          hc <= (others => '0');
          if vc = vt - 1 then
            nvc := (others => '0');
            fd <= fd + 1;
            t_start <= tim + 1;
          else
            nvc := vc + 1;
          end if;
          vc <= nvc;
          if nvc = vt - 1 then
            line_len <= unsigned(signed(resize(ht, 13)) + resize(adj_last, 13));
          elsif nvc >= vt - 4 then
            line_len <= unsigned(signed(resize(ht, 13)) + resize(adj_q, 13));
          else
            line_len <= resize(ht, 13);
          end if;
        else
          hc <= hc + 1;
        end if;

        -- start of vertical blanking: phase error of the frame just shown
        if vc = va and hc = 0 then
          ev_t <= not ev_t;
          a := to_integer(fd(0 downto 0));
          if acc_f(a) = fd and acc_n(a) /= 0 then
            nost <= 0;
            if acc_n(a) = AVG_N then
              est := acc_base(a) + unsigned(resize(shift_right(acc_sum(a), AVG_LOG2), 32));
            else
              est := acc_base(a);
            end if;
            e32 := signed(t_start - resize(d_px, 32) - est);
            e := sat(e32, 16);
            ph_r <= std_logic_vector(sat(shift_right(e, 3), 8));
            if abs(e32) > signed(resize(ht & '0', 32)) then
              resync_pend <= '1';
              adj_q <= (others => '0'); adj_last <= (others => '0');
            else
              adjv := clampi(resize(integ, 17) - resize(shift_right(e, 1), 17), ADJ_MAX, 10);
              integ <= clampi(resize(integ, 17) - resize(shift_right(e, 3), 17), TRIM_MAX, 10);
              q := shift_right(adjv, 2);
              adj_q <= q;
              adj_last <= adjv - q - q - q;
            end if;
          else
            adj_q <= (others => '0'); adj_last <= (others => '0');
            if nost = NOSTREAM_FRAMES - 1 then
              locked <= '0';
            else
              nost <= nost + 1;
            end if;
          end if;
        end if;
        tr_r <= std_logic_vector(resize(integ, 8));

        -- line FIFO check at the first pixel of each active line
        if hc = 0 and vc < va then
          tg := tags(to_integer(vc(2 downto 0)));
          df := signed(tg.f - fd);
          if tg.v = '1' and df = 0 and tg.l = vc(10 downto 0) then
            null;
          elsif tg.v = '0' or df < 0 or (df = 0 and tg.l < vc(10 downto 0)) then
            miss_t <= not miss_t;
          else
            late_t <= not late_t;
          end if;
        end if;
      end if;

      ------------------------------------------------ overwrites and commits
      -- a slot starts being overwritten: its old line is gone (blanked if
      -- it is being shown: FIFO overflow, counted late)
      if ls_s(2) /= ls_s(1) then
        tags(to_integer(ls_slot)).v <= '0';
        if locked = '1' and vc < va and vc(2 downto 0) = ls_slot and hc < ha and
           tags(to_integer(ls_slot)).v = '1' and tags(to_integer(ls_slot)).l = vc(10 downto 0) then
          late_t <= not late_t;
        end if;
      end if;
      if cm then
        tags(to_integer(c.line(2 downto 0))) <= ('1', c.frame3, c.line);
        -- phase accumulation over the first AVG_N lines of each frame
        if c.line < AVG_N then
          p := tim - resize(c.line(5 downto 0) * c.h_total, 32);
          a := to_integer(c.frame3(0 downto 0));
          if acc_f(a) /= c.frame3 or acc_n(a) = 0 then
            acc_f(a) <= c.frame3;
            acc_base(a) <= p;
            acc_sum(a) <= (others => '0');
            acc_n(a) <= to_unsigned(1, 8);
          else
            dsum := signed(p - acc_base(a));
            acc_sum(a) <= acc_sum(a) + sat(dsum, 20);
            acc_n(a) <= acc_n(a) + 1;
          end if;
        end if;
        geo_ok := c.h_total >= resize(c.count, 12) + 8 and c.hs_end < c.h_total and
                  c.h_total - c.hs_end >= 40 and c.hs_start < c.hs_end and
                  c.v_total >= c.v_active + 8 and c.v_active /= 0;
        geo_same := c.h_total = ht and c.v_total = vt and c.v_active = va and resize(c.count, 12) = ha and
                    c.hs_start = hs0 and c.hs_end = hs1 and c.flags(2) = hpol and c.flags(1) = vpol;
        if c.line = 0 and want_s(1) = '1' and geo_ok and
           (locked = '0' or resync_pend = '1' or not geo_same) then
          -- (re)lock: line 0 is shown LAG_LINES line periods from now
          ht <= c.h_total; vt <= c.v_total; va <= c.v_active; ha <= resize(c.count, 12);
          hs0 <= c.hs_start; hs1 <= c.hs_end; hpol <= c.flags(2); vpol <= c.flags(1);
          if c.v_total = 525 then vfp := to_unsigned(9, 12); vsw := to_unsigned(6, 12);
          elsif c.v_total = 625 then vfp := to_unsigned(5, 12); vsw := to_unsigned(5, 12);
          elsif c.v_total >= c.v_active + 12 then vfp := to_unsigned(3, 12); vsw := to_unsigned(5, 12);
          else vfp := to_unsigned(1, 12); vsw := to_unsigned(2, 12); end if;
          vs0 <= c.v_active + vfp;
          vs1 <= c.v_active + vfp + vsw;
          d_px <= resize(c.h_total * to_unsigned(LAG_LINES, 4), 16);
          hc <= (others => '0');
          vc <= c.v_total - LAG_LINES;
          line_len <= resize(c.h_total, 13);
          fd <= c.frame3 - 1;
          adj_q <= (others => '0'); adj_last <= (others => '0');
          locked <= '1';
          resync_pend <= '0';
          nost <= 0;
          rs_t <= not rs_t;
          if c.h_total = 858 and c.v_active = 480 and c.count = 720 then vic_r <= "0000011";
          elsif c.h_total = 864 and c.v_active = 576 and c.count = 720 then vic_r <= "0010010";
          else vic_r <= "0000000"; end if;
        elsif locked = '1' and not geo_same then
          resync_pend <= '1';     -- mode switch: re-lock at the next line 0
        end if;
      end if;
      if want_s(1) = '0' then
        locked <= '0';
        integ <= (others => '0');
      end if;

      ------------------------------------------------ output pipeline
      -- stage 1: syncs from the counters (the RAM reads raddr = the
      -- counters, its data arrives with stage 1)
      hact := hc < ha;
      vact := vc < va;
      if locked = '1' and hact and vact then de1 <= '1'; else de1 <= '0'; end if;
      if locked = '1' and hc >= hs0 and hc < hs1 then hs1o <= hpol; else hs1o <= not hpol; end if;
      if locked = '1' and (vc > vs0 or (vc = vs0 and hc >= hs0)) and (vc < vs1 or (vc = vs1 and hc < hs0)) then
        vs1o <= vpol;
      else
        vs1o <= not vpol;
      end if;
      tg := tags(to_integer(vc(2 downto 0)));
      if tg.v = '1' and tg.f = fd and tg.l = vc(10 downto 0) then ok1 <= '1'; else ok1 <= '0'; end if;
      -- stage 2: registered outputs (RAM data belongs to stage 1)
      de <= de1; hs <= hs1o; vs <= vs1o;
      if de1 = '1' and ok1 = '1' then
        r <= rdata(23 downto 16); g <= rdata(15 downto 8); b <= rdata(7 downto 0);
      else
        r <= (others => '0'); g <= (others => '0'); b <= (others => '0');
      end if;
    end if;
  end process;
  raddr <= vc(2 downto 0) & hc(9 downto 0);
  lock_on <= locked;
  vic <= vic_r;

  ---------------------------------------------------------------- sclk
  c_missing <= n_miss; c_late <= n_late; c_resyncs <= n_rs;
  phase <= ph_o; trim <= tr_o; s_on <= son_r;
  process (sclk)
  begin
    if rising_edge(sclk) then
      miss_s <= miss_s(1 downto 0) & miss_t;
      late_s <= late_s(1 downto 0) & late_t;
      rs_s   <= rs_s(1 downto 0) & rs_t;
      ev_s   <= ev_s(1 downto 0) & ev_t;
      on_s   <= on_s(1 downto 0) & locked;
      son_r  <= on_s(2);
      if miss_s(2) /= miss_s(1) then n_miss <= n_miss + 1; end if;
      if late_s(2) /= late_s(1) then n_late <= n_late + 1; end if;
      if rs_s(2) /= rs_s(1) then n_rs <= n_rs + 1; end if;
      if ev_s(2) /= ev_s(1) then      -- phase/trim are stable for a frame
        ph_o <= ph_r;
        tr_o <= tr_r;
      end if;
    end if;
  end process;
end architecture;
