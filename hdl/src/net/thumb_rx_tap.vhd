-- thumb_rx_tap: thumbnail relay frames (EtherType 0x88B5, ADR 0005 s10,
-- issue 0038) parsed at line rate in the clk_rx domain, beside the RX slots
-- (relay frames are up to ~8 KiB, larger than a slot).
--
--   * VLAN (issue 0060): with vlan /= 0 only frames carrying an 802.1Q tag
--     with that VID are taken, with vlan = 0 only untagged ones. The 4 tag
--     bytes are skipped (the parse index is rewound), so every offset below
--     is the untagged one.
--   * request (subtype 1, broadcast or to one of our MACs): at a good FCS
--     the requester's MAC, scale, rate divisor, flags and target machine
--     (bytes 4..7, issue 0060) are published to clk_sys (held bus + toggle;
--     requests are >= 64 bytes apart).
--   * lines (subtype 2, to one of our MACs): every line becomes a LINE tag
--     (scale code, machine, row, frame number low 7 bits, height) followed
--     by RUN entries (count, RGB888): one per pixel for RAW888, one per
--     tuple for RLE24. Scales 1 (320 wide), 2 (160 wide) and 3 (1/1, width
--     1..1024, height <= 1023; issue 0060).
--     An END tag closes the frame: good = FCS ok, header sane, every line
--     complete (runs never cross a line end) and no FIFO overflow; it also
--     carries the frame's width. Pixels
--     of a bad frame may already be in the FIFO; thumb_rx_writer only
--     counts the rows of good frames, so they never complete a picture.
--   * present, no source (subtype 3, to one of our MACs): a SEEN tag at a
--     good FCS.
-- Counters (issue 0061, clk_sys, wrapping; heartbeat relay block, ADR 0005
-- s3d), each event a toggle across to sclk. "For us" = to one of our MACs,
-- or broadcast for requests; "relay frame" = EtherType, version and magic
-- right. Lengths count the whole frame (tag and FCS included) as eth_mac_rx
-- does: relay frames are taken here at line rate however long they are
-- (up to 16383 bytes), not from the MAC's 2 KiB slots.
--   c_req    requests taken (as req_stb)
--   c_lines  lines frames for us, good (END good)
--   c_bad    lines frames for us, not good (FCS, header, incomplete, FIFO)
--   c_ovf    ... of which the FIFO was full (the writer fell behind)
--   c_nosrc  "present, no source" frames taken
--   c_vlan   relay frames for us dropped for the VLAN (wrong VID / untagged
--            / tagged while the key is 0)
--   c_long   relay frames for us longer than 2047 bytes (any FCS)
--   last_*   machine (byte 4) and scale (byte 6) of the last good lines /
--            no-source frame for us (held; last_t toggles at each update)
--   hwm      highest FIFO fill (entries) in the window that ended at the
--            last win pulse (sclk; supervisor: every second). Issue 0060
--            relay-rx-speed: shows whether the writer falls behind.
-- FIFO depth (relay-rx-speed): the writer drains at its own pace; with
-- FIFO_AW = 14 (16384 entries, 16 BRAM36) about 7.5 back-to-back 1/1
-- RAW888 frames of 3 lines (2160 entries + 4 tags each) fit, i.e. ~400 us
-- of line rate with the writer stopped. Entries already carry the frame
-- boundaries and the END good/bad verdict (FCS, header, overflow), so the
-- writer only counts rows of good frames, as with a byte FIFO that marks
-- frame ends.
-- FIFO entries (36 bits): tag(35:34) & data(33:0):
--   LINE "00": sc(33:32) (00 1/2, 01 1/4, 10 1/1) machine(31:27) row(26:17)
--              frame(16:10) height(9:0)
--   RUN  "01": 00 count(31:24) RGB(23:0)
--   END  "10": width(11:1) good(0)
--   SEEN "11": machine(4:0)
--
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.common_pkg.all;
use work.thumb_pkg.all;

entity thumb_rx_tap is
  generic (FIFO_AW : positive := 11);
  port (
    clk      : in  std_logic;                       -- clk_rx
    rx_dv    : in  std_logic;
    rxd      : in  std_logic_vector(7 downto 0);
    mac0, mac1 : in std_logic_vector(47 downto 0);  -- quasi-static (sys domain)
    vlan     : in  unsigned(11 downto 0) := (others => '0');   -- quasi-static; 0 = untagged
    -- clk_sys side
    sclk     : in  std_logic;
    f_valid  : out std_logic;
    f_dout   : out std_logic_vector(35 downto 0);
    f_pop    : in  std_logic;
    req_stb  : out std_logic;                       -- one sclk cycle per request
    req_mac  : out std_logic_vector(47 downto 0);
    req_scale: out std_logic_vector(7 downto 0);
    req_div  : out std_logic_vector(7 downto 0);
    req_flags  : out std_logic_vector(7 downto 0);  -- b0 targeted, b1 priority (issue 0060)
    req_target : out std_logic_vector(7 downto 0);
    frames   : out unsigned(15 downto 0);           -- good relay frames (clk_rx)
    -- counters (clk_sys, issue 0061)
    c_req, c_lines, c_bad, c_ovf, c_nosrc, c_vlan, c_long : out unsigned(15 downto 0);
    last_valid : out std_logic;
    last_nosrc : out std_logic;
    last_m     : out unsigned(4 downto 0);
    last_scale : out std_logic_vector(7 downto 0);
    win        : in  std_logic := '0';               -- sclk pulse: end of a hwm window
    hwm        : out unsigned(15 downto 0)           -- FIFO peak fill in the last window
  );
end entity;

architecture rtl of thumb_rx_tap is
  constant DEPTH : natural := 2 ** FIFO_AW;
  constant G_LINE : std_logic_vector(1 downto 0) := "00";
  constant G_RUN  : std_logic_vector(1 downto 0) := "01";
  constant G_END  : std_logic_vector(1 downto 0) := "10";
  constant G_SEEN : std_logic_vector(1 downto 0) := "11";

  type st_t is (S_IDLE, S_PRE, S_DATA);
  signal st : st_t := S_IDLE;
  signal idx : unsigned(13 downto 0) := (others => '0');
  signal crc : std_logic_vector(31 downto 0) := (others => '1');
  attribute ASYNC_REG : string;
  signal m0, m1 : std_logic_vector(47 downto 0) := (others => '0');
  -- the MACs, shifted one byte per destination byte (issue 0073: no
  -- idx-indexed byte mux in the rx_c0 compare path)
  signal ms0, ms1 : std_logic_vector(47 downto 0) := (others => '0');
  signal vl : unsigned(11 downto 0) := (others => '0');
  signal b12 : std_logic_vector(7 downto 0) := (others => '0');
  signal tagged, vok : std_logic := '0';
  signal skip : unsigned(1 downto 0) := "00";       -- tag bytes (TCI) still to skip
  signal vid : unsigned(11 downto 0) := (others => '0');
  signal okd0, okd1, okb : std_logic := '0';       -- destination matches so far
  signal hdr_ok : std_logic := '0';                -- EtherType/version/magic so far
  signal sub : std_logic_vector(7 downto 0) := (others => '0');
  signal src : std_logic_vector(47 downto 0) := (others => '0');
  signal machine : unsigned(4 downto 0) := (others => '0');
  signal mbad : std_logic := '0';
  signal scale, enc, rdiv, b18 : std_logic_vector(7 downto 0) := (others => '0');
  signal frame8 : std_logic_vector(7 downto 0) := (others => '0');
  signal row : unsigned(15 downto 0) := (others => '0');
  signal nlines, width, height, plen : unsigned(15 downto 0) := (others => '0');
  signal left : unsigned(15 downto 0) := (others => '0');   -- payload bytes left
  signal in_pl : std_logic := '0';
  signal bad : std_logic := '0';
  signal sane : std_logic := '0';
  signal enc_raw, chk, room_r : std_logic := '0';
  signal chk_cnt : unsigned(7 downto 0) := (others => '0');
  signal bi : unsigned(1 downto 0) := (others => '0');      -- byte in tuple/pixel
  signal tup : std_logic_vector(31 downto 0) := (others => '0');
  signal pix : unsigned(15 downto 0) := (others => '0');    -- pixels in this line
  signal ldone : unsigned(15 downto 0) := (others => '0');  -- lines complete
  signal line_pend : std_logic := '0';
  signal f_we : std_logic := '0';
  signal f_din : std_logic_vector(35 downto 0) := (others => '0');
  signal f_used : unsigned(FIFO_AW downto 0);
  signal nfr : unsigned(15 downto 0) := (others => '0');
  signal ovf : std_logic := '0';                   -- FIFO full in this frame
  -- counter events (clk_rx toggles, issue 0061): 0 req, 1 lines, 2 bad,
  -- 3 ovf, 4 nosrc, 5 vlan, 6 long, 7 last_* updated
  constant NEV : natural := 8;
  signal ev_t : std_logic_vector(NEV - 1 downto 0) := (others => '0');
  type ev_sync_t is array (0 to NEV - 1) of std_logic_vector(2 downto 0);
  signal ev_s : ev_sync_t := (others => "000");
  attribute ASYNC_REG of ev_s : signal is "TRUE";
  signal cnt : std_logic_vector(7 * 16 - 1 downto 0) := (others => '0');
  signal ls_m : unsigned(4 downto 0) := (others => '0');
  signal ls_sc : std_logic_vector(7 downto 0) := (others => '0');
  signal ls_ns : std_logic := '0';
  signal lo_v, lo_ns : std_logic := '0';
  signal lo_m : unsigned(4 downto 0) := (others => '0');
  signal lo_sc : std_logic_vector(7 downto 0) := (others => '0');
  -- request to clk_sys
  signal rq_mac : std_logic_vector(47 downto 0) := (others => '0');
  signal rq_sc, rq_dv, rq_fl, rq_tg : std_logic_vector(7 downto 0) := (others => '0');
  signal rq_t : std_logic := '0';
  -- FIFO high-water mark (relay-rx-speed): window toggle sclk -> clk_rx,
  -- peak held in clk_rx, toggle back
  signal win_t, hw_t : std_logic := '0';
  signal win_s, hw_s : std_logic_vector(2 downto 0) := "000";
  attribute ASYNC_REG of win_s, hw_s : signal is "TRUE";
  signal peak, hw_hold : unsigned(FIFO_AW downto 0) := (others => '0');
  signal hw_o : unsigned(15 downto 0) := (others => '0');
  signal rq_s : std_logic_vector(3 downto 0) := (others => '0');
  attribute ASYNC_REG of rq_s : signal is "TRUE";

  function line_tag(m : unsigned(4 downto 0); r : unsigned(15 downto 0); f : std_logic_vector(7 downto 0);
                    sc : std_logic_vector(7 downto 0); h : unsigned(15 downto 0)) return std_logic_vector is
    variable q : std_logic_vector(1 downto 0);
  begin
    if sc = x"02" then q := "01"; elsif sc = x"03" then q := "10"; else q := "00"; end if;
    return G_LINE & q & std_logic_vector(m) & std_logic_vector(r(9 downto 0)) & f(6 downto 0) &
           std_logic_vector(h(9 downto 0));
  end function;
begin
  fifo : entity work.async_fifo_bram generic map (FIFO_AW, 36)
    port map (wclk => clk, we => f_we, din => f_din, wused => f_used,
              rclk => sclk, rvalid => f_valid, dout => f_dout, pop => f_pop);
  frames <= nfr;

  process (clk)
    variable i : natural;
    variable b : std_logic_vector(7 downto 0);
    variable room : boolean;
    variable np : unsigned(15 downto 0);
    variable pushed : boolean;
  begin
    if rising_edge(clk) then
      m0 <= mac0; m1 <= mac1; vl <= vlan;
      f_we <= '0';
      win_s <= win_s(1 downto 0) & win_t;
      if win_s(2) /= win_s(1) then
        hw_hold <= peak;
        peak <= f_used;
        hw_t <= not hw_t;
      elsif f_used > peak then
        peak <= f_used;
      end if;
      room := room_r = '1';                  -- always leave room for END
      if f_used < DEPTH - 5 then room_r <= '1'; else room_r <= '0'; end if;
      pushed := false;
      case st is
        when S_IDLE =>
          if rx_dv = '1' then
            if rxd = x"D5" then st <= S_DATA; else st <= S_PRE; end if;
            idx <= (others => '0');
            crc <= (others => '1');
            okd0 <= '1'; okd1 <= '1'; okb <= '1'; hdr_ok <= '1';
            ms0 <= m0; ms1 <= m1;
            tagged <= '0'; skip <= "00"; vok <= '0';
            in_pl <= '0'; bad <= '0'; line_pend <= '0'; mbad <= '0'; chk <= '0'; ovf <= '0';
          end if;

        when S_PRE =>
          if rx_dv = '0' then st <= S_IDLE;
          elsif rxd = x"D5" then st <= S_DATA;
          elsif rxd /= x"55" then st <= S_IDLE; end if;

        when S_DATA =>
          if rx_dv = '1' and skip /= 0 then
            -- 802.1Q TCI (PCP, DEI, VID): not parsed further, idx stays at 12
            crc <= crc32_byte(crc, rxd);
            skip <= skip - 1;
            if skip = 2 then vid(11 downto 8) <= unsigned(rxd(3 downto 0));
            else vid(7 downto 0) <= unsigned(rxd); end if;
          elsif rx_dv = '1' then
            b := rxd;
            crc <= crc32_byte(crc, b);
            if idx /= 16383 then idx <= idx + 1; end if;
            i := to_integer(idx);
            -- header
            if i <= 5 then
              if b /= ms0(47 downto 40) then okd0 <= '0'; end if;
              if b /= ms1(47 downto 40) then okd1 <= '0'; end if;
              ms0 <= ms0(39 downto 0) & x"00";
              ms1 <= ms1(39 downto 0) & x"00";
              if b /= x"FF" then okb <= '0'; end if;
            elsif i <= 11 then
              src <= src(39 downto 0) & b;
            end if;
            case i is
              when 12 => b12 <= b;
              when 13 =>
                if tagged = '0' and b12 = TH_TPID(15 downto 8) and b = TH_TPID(7 downto 0) then
                  -- 802.1Q tag: skip the TCI, then parse the EtherType at 12 again
                  tagged <= '1';
                  skip   <= "10";
                  idx    <= to_unsigned(12, 14);
                elsif b12 /= TH_ETYPE(15 downto 8) or b /= TH_ETYPE(7 downto 0) then
                  hdr_ok <= '0';
                end if;
              when 14 =>
                if b /= TH_VERSION then hdr_ok <= '0'; end if;
                -- VLAN known from here on (registered: timing)
                if (vl = 0 and tagged = '0') or (vl /= 0 and tagged = '1' and vid = vl) then
                  vok <= '1';
                else
                  vok <= '0';
                end if;
              when 15 => sub <= b;
              when 16 => if b /= TH_MAGIC(15 downto 8) then hdr_ok <= '0'; end if;
              when 17 => if b /= TH_MAGIC(7 downto 0) then hdr_ok <= '0'; end if;
              when 18 => machine <= unsigned(b(4 downto 0)); b18 <= b;     -- request: scale
                         if b(7 downto 5) /= "000" then mbad <= '1'; end if;
              when 19 => rdiv <= b;                                          -- request: divisor
              when 20 => scale <= b;                                         -- request: flags
              when 21 => enc <= b;                                           -- request: target
                         if b = TH_ENC_RAW then enc_raw <= '1'; else enc_raw <= '0'; end if;
              when 25 => frame8 <= b;
              when 26 => row(15 downto 8) <= unsigned(b);
              when 27 => row(7 downto 0) <= unsigned(b);
              when 28 => nlines(15 downto 8) <= unsigned(b);
              when 29 => nlines(7 downto 0) <= unsigned(b);
              when 30 => width(15 downto 8) <= unsigned(b);
              when 31 => width(7 downto 0) <= unsigned(b);
              when 32 => height(15 downto 8) <= unsigned(b);
              when 33 => height(7 downto 0) <= unsigned(b);
              when 34 =>
                plen(15 downto 8) <= unsigned(b);
                -- header sanity, registered a byte early (timing)
                sane <= '0';
                if mbad = '0' and (enc = TH_ENC_RAW or enc = TH_ENC_RLE) and
                   ((((scale = x"01" and width = 320) or (scale = x"02" and width = 160)) and height <= 200) or
                    (scale = x"03" and width /= 0 and width <= 1024 and height <= 1023)) and
                   nlines /= 0 and height /= 0 and row + nlines <= height then
                  sane <= '1';
                end if;
              when 35 =>
                plen(7 downto 0) <= unsigned(b);
                left <= unsigned(plen(15 downto 8) & unsigned(b));
                pix <= (others => '0');
                ldone <= (others => '0');
                bi <= (others => '0');
                -- a lines frame for us with a sane header: first LINE tag
                if hdr_ok = '1' and vok = '1' and (okd0 = '1' or okd1 = '1') and sub = TH_SUB_LINES then
                  if sane = '1' and (plen(15 downto 8) /= 0 or b /= x"00") then
                    in_pl <= '1';
                    if room then
                      f_we  <= '1';
                      f_din <= line_tag(machine, row, frame8, scale, height);
                    else
                      bad <= '1'; ovf <= '1';
                    end if;
                  else
                    bad <= '1';
                  end if;
                end if;
              when others => null;
            end case;
            -- payload: pixels (RAW888, 3 bytes) or tuples (RLE24, 4 bytes).
            -- The run is pushed at its last byte; its checks (count, line
            -- end, line count) follow a cycle later (chk; timing): a bad
            -- run only marks the frame bad, whose rows are never counted.
            if in_pl = '1' and i >= 36 then
              if left = 1 then in_pl <= '0'; end if;
              left <= left - 1;
              tup <= tup(23 downto 0) & b;
              if (enc_raw = '1' and bi = 2) or bi = 3 then
                bi <= (others => '0');
                chk <= '1';
                if enc_raw = '1' then chk_cnt <= x"01"; else chk_cnt <= unsigned(tup(23 downto 16)); end if;
                if bad = '0' then
                  if room then
                    f_we  <= '1';
                    pushed := true;
                    if enc_raw = '1' then
                      f_din <= G_RUN & "00" & x"01" & tup(15 downto 0) & b;
                    else
                      f_din <= G_RUN & "00" & tup(23 downto 0) & b;
                    end if;
                  else
                    bad <= '1'; ovf <= '1';
                  end if;
                end if;
              else
                bi <= bi + 1;
              end if;
            end if;
            if chk = '1' then
              chk <= '0';
              np := pix + chk_cnt;
              if chk_cnt = 0 or np > width or ldone >= nlines then
                bad <= '1';
              end if;
              if np = width then
                pix   <= (others => '0');
                ldone <= ldone + 1;
                if ldone + 1 < nlines then line_pend <= '1'; end if;
              else
                pix <= np;
              end if;
            end if;
            -- next line's LINE tag in a cycle without a RUN push
            if line_pend = '1' and not pushed and i /= 35 then
              line_pend <= '0';
              if bad = '0' then
                if room then
                  f_we  <= '1';
                  f_din <= line_tag(machine, row + ldone, frame8, scale, height);
                else
                  bad <= '1'; ovf <= '1';
                end if;
              end if;
            end if;
          else
            -- end of frame (FCS included in the CRC)
            st <= S_IDLE;
            if hdr_ok = '1' and vok = '1' and crc = CRC32_RESIDUE then
              if sub = TH_SUB_REQ and (okb = '1' or okd0 = '1' or okd1 = '1') then
                rq_mac <= src;
                rq_sc  <= b18;
                rq_dv  <= rdiv;
                rq_fl  <= scale;
                rq_tg  <= enc;
                rq_t   <= not rq_t;
                nfr    <= nfr + 1;
                ev_t(0) <= not ev_t(0);
              elsif sub = TH_SUB_NOSRC and (okd0 = '1' or okd1 = '1') and mbad = '0' then
                f_we  <= '1';
                f_din <= G_SEEN & (33 downto 5 => '0') & std_logic_vector(machine);
                nfr   <= nfr + 1;
                ev_t(4) <= not ev_t(4);
                ls_m <= machine; ls_sc <= x"00"; ls_ns <= '1';
                ev_t(7) <= not ev_t(7);
              end if;
            end if;
            -- counters (issue 0061): relay frames for us (any subtype) whose
            -- VLAN did not match / that are longer than a MAC slot
            if hdr_ok = '1' and idx > 17 and (okb = '1' or okd0 = '1' or okd1 = '1') then
              if vok = '0' then
                ev_t(5) <= not ev_t(5);
              elsif idx(13 downto 11) /= "000" or (tagged = '1' and idx >= 2044) then
                ev_t(6) <= not ev_t(6);
              end if;
            end if;
            if sub = TH_SUB_LINES and hdr_ok = '1' and vok = '1' and (okd0 = '1' or okd1 = '1') and idx > 35 then
              f_we <= '1';
              if crc = CRC32_RESIDUE and bad = '0' and ldone = nlines and line_pend = '0' then
                f_din <= G_END & (33 downto 12 => '0') & std_logic_vector(width(10 downto 0)) & '1';
                nfr   <= nfr + 1;
                ev_t(1) <= not ev_t(1);
                ls_m <= machine; ls_sc <= scale; ls_ns <= '0';
                ev_t(7) <= not ev_t(7);
              else
                f_din <= G_END & (33 downto 12 => '0') & std_logic_vector(width(10 downto 0)) & '0';
                ev_t(2) <= not ev_t(2);
                if ovf = '1' then ev_t(3) <= not ev_t(3); end if;
              end if;
            end if;
          end if;
      end case;
    end if;
  end process;

  -- counters (issue 0061): events are >= 64 bytes apart, so a 3-FF toggle
  -- crossing never merges two; last_* is held for a frame at least
  c_req   <= unsigned(cnt(15 downto 0));   c_lines <= unsigned(cnt(31 downto 16));
  c_bad   <= unsigned(cnt(47 downto 32));  c_ovf   <= unsigned(cnt(63 downto 48));
  c_nosrc <= unsigned(cnt(79 downto 64));  c_vlan  <= unsigned(cnt(95 downto 80));
  c_long  <= unsigned(cnt(111 downto 96));
  last_valid <= lo_v; last_nosrc <= lo_ns; last_m <= lo_m; last_scale <= lo_sc;
  process (sclk)
  begin
    if rising_edge(sclk) then
      for k in 0 to NEV - 1 loop
        ev_s(k) <= ev_s(k)(1 downto 0) & ev_t(k);
      end loop;
      for k in 0 to 6 loop
        if ev_s(k)(2) /= ev_s(k)(1) then
          cnt(16 * k + 15 downto 16 * k) <= std_logic_vector(unsigned(cnt(16 * k + 15 downto 16 * k)) + 1);
        end if;
      end loop;
      if ev_s(7)(2) /= ev_s(7)(1) then
        lo_v <= '1'; lo_ns <= ls_ns; lo_m <= ls_m; lo_sc <= ls_sc;
      end if;
    end if;
  end process;

  hwm <= hw_o;
  process (sclk)
  begin
    if rising_edge(sclk) then
      if win = '1' then win_t <= not win_t; end if;
      hw_s <= hw_s(1 downto 0) & hw_t;
      if hw_s(2) /= hw_s(1) then hw_o <= resize(hw_hold, 16); end if;   -- held ~1 s
    end if;
  end process;

  -- request to clk_sys: the bus is held until the next request frame ends
  process (sclk)
  begin
    if rising_edge(sclk) then
      rq_s <= rq_s(2 downto 0) & rq_t;
      req_stb <= rq_s(3) xor rq_s(2);
      if rq_s(3) /= rq_s(2) then
        req_mac   <= rq_mac;
        req_scale <= rq_sc;
        req_div   <= rq_dv;
        req_flags <= rq_fl;
        req_target <= rq_tg;
      end if;
    end if;
  end process;
end architecture;
