-- kvm_rx_tap: cross-board KVM frames (EtherType 0x88B5 subtypes 4..7, ADR
-- 0005 section 11, issue 0044, ADR 0015) parsed at line rate in the clk_rx
-- domain beside the MAC (stream lines are 2234 bytes, longer than a MAC
-- slot), like thumb_rx_tap.
--
--   * VLAN as thumb_rx_tap: vlan /= 0 -> only frames tagged with that VID,
--     vlan = 0 -> only untagged ones; the 4 tag bytes are skipped (the parse
--     index is rewound), so every offset is the untagged one.
--   * ANNOUNCE (4, broadcast or to one of our MACs), KVM_CTRL (5) and
--     KVM_STATUS (7) (to one of our MACs): at a good FCS the source MAC,
--     subtype and body bytes 4..21 go to sclk (held bus + toggle; such
--     frames are >= 64 bytes apart, the sclk side takes them in 4 cycles).
--   * KVM_RASTER (6, to one of our MACs): taken when want_on, machine =
--     want_m, epoch = want_ep, raster version 1, RAW888, active_count <=
--     1024 and payload_bytes = 3 * active_count. Pixels are written as they
--     arrive (lw_*: slot = line mod 8, x) into kvm_video_out's line FIFO;
--     at a good FCS with every pixel present the line is committed (lc_stb,
--     lc). A bad frame leaves pixels behind but no commit: the slot keeps
--     its old tag and the line shows black. ls_stb marks the start of a
--     slot's overwrite (lw_addr holds the slot), so a line being shown from
--     it is blanked rather than mixed (FIFO overflow).
--   * enable = 0 (key 0x0048): nothing is taken.
-- Counters (sclk, wrapping): c_lines = lines committed; c_stale = good
-- KVM_RASTER frames for us that were not taken (another machine or epoch,
-- not wanted, unsupported encoding/size).
--
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.common_pkg.all;
use work.thumb_pkg.all;
use work.proto_pkg.all;
use work.kvm_pkg.all;

entity kvm_rx_tap is
  port (
    clk      : in  std_logic;                       -- clk_rx
    rx_dv    : in  std_logic;
    rxd      : in  std_logic_vector(7 downto 0);
    -- quasi-static (clk_sys domain), re-registered here
    mac0, mac1 : in std_logic_vector(47 downto 0);
    vlan     : in  unsigned(11 downto 0) := (others => '0');
    enable   : in  std_logic := '1';
    want_on  : in  std_logic := '0';
    want_m   : in  unsigned(4 downto 0) := (others => '0');
    want_ep  : in  std_logic_vector(7 downto 0) := (others => '0');
    -- stream line writes and commits (clk)
    lw_we    : out std_logic;
    lw_addr  : out unsigned(12 downto 0);           -- slot (2..0) & x (9..0)
    lw_data  : out std_logic_vector(23 downto 0);   -- R & G & B
    ls_stb   : out std_logic;                       -- a line starts overwriting slot lw_addr(12..10)
    lc_stb   : out std_logic;
    lc       : out kvm_line_t;
    -- small frames (sclk)
    sclk     : in  std_logic;
    sm_stb   : out std_logic;
    sm_sub   : out std_logic_vector(7 downto 0);
    sm_src   : out std_logic_vector(47 downto 0);
    sm_body  : out kvm_body_t;
    c_lines, c_stale : out unsigned(15 downto 0)
  );
end entity;

architecture rtl of kvm_rx_tap is
  type st_t is (S_IDLE, S_PRE, S_DATA);
  signal st : st_t := S_IDLE;
  signal idx : unsigned(12 downto 0) := (others => '0');
  signal crc : std_logic_vector(31 downto 0) := (others => '1');
  signal m0, m1 : std_logic_vector(47 downto 0) := (others => '0');
  -- the MACs, shifted one byte per destination byte (issue 0073: no
  -- idx-indexed byte mux in the rx_c0 compare path)
  signal ms0, ms1 : std_logic_vector(47 downto 0) := (others => '0');
  signal vl : unsigned(11 downto 0) := (others => '0');
  signal en, w_on : std_logic := '0';
  signal w_m : unsigned(4 downto 0) := (others => '0');
  signal w_ep : std_logic_vector(7 downto 0) := (others => '0');
  signal b12 : std_logic_vector(7 downto 0) := (others => '0');
  signal tagged, vok : std_logic := '0';
  signal skip : unsigned(1 downto 0) := "00";
  signal vid : unsigned(11 downto 0) := (others => '0');
  signal okd0, okd1, okb : std_logic := '0';
  signal hdr_ok : std_logic := '0';
  signal sub : std_logic_vector(7 downto 0) := (others => '0');
  signal src : std_logic_vector(47 downto 0) := (others => '0');
  signal fbody : kvm_body_t := (others => '0');
  -- raster header fields
  signal r_m : std_logic_vector(7 downto 0) := (others => '0');
  signal r_ep, r_ver, r_enc, r_flags : std_logic_vector(7 downto 0) := (others => '0');
  signal r_frame : unsigned(7 downto 0) := (others => '0');
  signal r_line, r_ht, r_vt, r_cnt, r_va, r_hs0, r_hs1, r_pl : unsigned(15 downto 0) := (others => '0');
  signal take : std_logic := '0';      -- this frame's pixels go to the line FIFO
  signal sane : std_logic := '0';
  signal bi : unsigned(1 downto 0) := "00";
  signal pix : std_logic_vector(15 downto 0) := (others => '0');
  signal x : unsigned(10 downto 0) := (others => '0');
  -- to sclk
  signal sm_t, ln_t, stale_t : std_logic := '0';
  signal h_sub : std_logic_vector(7 downto 0) := (others => '0');
  signal h_src : std_logic_vector(47 downto 0) := (others => '0');
  signal h_body : kvm_body_t := (others => '0');
  signal sm_s, ln_s, stale_s : std_logic_vector(2 downto 0) := "000";
  attribute ASYNC_REG : string;
  attribute ASYNC_REG of sm_s, ln_s, stale_s : signal is "TRUE";
  signal n_lines, n_stale : unsigned(15 downto 0) := (others => '0');

  function be16(hi : unsigned(15 downto 0); b : std_logic_vector(7 downto 0)) return unsigned is
  begin
    return hi(7 downto 0) & unsigned(b);
  end function;
begin
  process (clk)
    variable i : natural;
    variable b : std_logic_vector(7 downto 0);
  begin
    if rising_edge(clk) then
      m0 <= mac0; m1 <= mac1; vl <= vlan; en <= enable;
      w_on <= want_on; w_m <= want_m; w_ep <= want_ep;
      lw_we  <= '0';
      lc_stb <= '0';
      ls_stb <= '0';
      case st is
        when S_IDLE =>
          if rx_dv = '1' then
            if rxd = x"D5" then st <= S_DATA; else st <= S_PRE; end if;
            idx <= (others => '0');
            crc <= (others => '1');
            okd0 <= '1'; okd1 <= '1'; okb <= '1'; hdr_ok <= '1';
            ms0 <= m0; ms1 <= m1;
            tagged <= '0'; skip <= "00"; vok <= '0'; take <= '0'; sane <= '0';
          end if;

        when S_PRE =>
          if rx_dv = '0' then st <= S_IDLE;
          elsif rxd = x"D5" then st <= S_DATA;
          elsif rxd /= x"55" then st <= S_IDLE; end if;

        when S_DATA =>
          if rx_dv = '1' and skip /= 0 then
            crc <= crc32_byte(crc, rxd);
            skip <= skip - 1;
            if skip = 2 then vid(11 downto 8) <= unsigned(rxd(3 downto 0));
            else vid(7 downto 0) <= unsigned(rxd); end if;
          elsif rx_dv = '1' then
            b := rxd;
            crc <= crc32_byte(crc, b);
            if idx /= 8191 then idx <= idx + 1; end if;
            i := to_integer(idx);
            if i <= 5 then
              if b /= ms0(47 downto 40) then okd0 <= '0'; end if;
              if b /= ms1(47 downto 40) then okd1 <= '0'; end if;
              ms0 <= ms0(39 downto 0) & x"00";
              ms1 <= ms1(39 downto 0) & x"00";
              if b /= x"FF" then okb <= '0'; end if;
            elsif i <= 11 then
              src <= src(39 downto 0) & b;
            end if;
            if i >= 18 and i <= 35 then
              fbody <= fbody(fbody'high - 8 downto 0) & b;
            end if;
            case i is
              when 12 => b12 <= b;
              when 13 =>
                if tagged = '0' and b12 = TH_TPID(15 downto 8) and b = TH_TPID(7 downto 0) then
                  tagged <= '1';
                  skip   <= "10";
                  idx    <= to_unsigned(12, 13);
                elsif b12 /= TH_ETYPE(15 downto 8) or b /= TH_ETYPE(7 downto 0) then
                  hdr_ok <= '0';
                end if;
              when 14 =>
                if b /= TH_VERSION then hdr_ok <= '0'; end if;
                if (vl = 0 and tagged = '0') or (vl /= 0 and tagged = '1' and vid = vl) then
                  vok <= '1';
                else
                  vok <= '0';
                end if;
              when 15 => sub <= b;
              when 16 => if b /= TH_MAGIC(15 downto 8) then hdr_ok <= '0'; end if;
              when 17 => if b /= TH_MAGIC(7 downto 0) then hdr_ok <= '0'; end if;
              when 18 => r_m <= b;
              when 19 => r_ep <= b;
              when 22 => r_ver <= b;
              when 23 => r_enc <= b;
              when 24 => r_flags <= b;
              when 29 => r_frame <= unsigned(b);
              when 30 | 32 | 34 | 36 | 38 | 40 | 42 | 44 =>
                -- high bytes (registered per field below)
                case i is
                  when 30 => r_line(15 downto 8) <= unsigned(b);
                  when 32 => r_ht(15 downto 8) <= unsigned(b);
                  when 34 => r_vt(15 downto 8) <= unsigned(b);
                  when 36 => r_cnt(15 downto 8) <= unsigned(b);
                  when 38 => r_va(15 downto 8) <= unsigned(b);
                  when 40 => r_hs0(15 downto 8) <= unsigned(b);
                  when 42 => r_hs1(15 downto 8) <= unsigned(b);
                  when others => r_pl(15 downto 8) <= unsigned(b);
                end case;
              when 31 => r_line(7 downto 0) <= unsigned(b);
              when 33 => r_ht(7 downto 0) <= unsigned(b);
              when 35 => r_vt(7 downto 0) <= unsigned(b);
              when 37 => r_cnt(7 downto 0) <= unsigned(b);
              when 39 => r_va(7 downto 0) <= unsigned(b);
              when 41 => r_hs0(7 downto 0) <= unsigned(b);
              when 43 => r_hs1(7 downto 0) <= unsigned(b);
              when 45 =>
                r_pl(7 downto 0) <= unsigned(b);
                -- header sanity (registered; the pixels start at 66)
                sane <= '0';
                if r_ver = RASTER_VERSION and r_enc = x"00" and r_cnt /= 0 and r_cnt <= 1024 and
                   r_line < 2048 and r_ht <= 4095 and r_vt <= 4095 and r_va <= 4095 and
                   r_hs0 <= 4095 and r_hs1 <= 4095 then
                  sane <= '1';
                end if;
              when 46 =>
                -- payload length = 3 * active_count; our machine, epoch, wanted
                if sane = '1' and r_pl = resize(r_cnt & '0', 16) + r_cnt and
                   w_on = '1' and en = '1' and unsigned(r_m) = resize(w_m, 8) and r_ep = w_ep and
                   hdr_ok = '1' and vok = '1' and (okd0 = '1' or okd1 = '1') and sub = KVM_SUB_RASTER then
                  take <= '1';
                  ls_stb <= '1';
                  lw_addr <= r_line(2 downto 0) & "0000000000";
                end if;
                bi <= "00";
                x  <= (others => '0');
              when others => null;
            end case;
            -- pixels from byte 66
            if take = '1' and i >= 66 then
              pix <= pix(7 downto 0) & b;
              if bi = 2 then
                bi <= "00";
                if x < r_cnt then
                  lw_we   <= '1';
                  lw_addr <= r_line(2 downto 0) & x(9 downto 0);
                  lw_data <= pix & b;
                  x <= x + 1;
                end if;
              else
                bi <= bi + 1;
              end if;
            end if;
          else
            -- end of frame (FCS included in the CRC)
            st <= S_IDLE;
            if hdr_ok = '1' and vok = '1' and en = '1' and crc = CRC32_RESIDUE then
              if (sub = KVM_SUB_ANNOUNCE and (okb = '1' or okd0 = '1' or okd1 = '1') and idx >= 30) or
                 ((sub = KVM_SUB_CTRL or sub = KVM_SUB_STATUS) and (okd0 = '1' or okd1 = '1') and idx >= 36) then
                h_sub  <= sub;
                h_src  <= src;
                h_body <= fbody;
                sm_t   <= not sm_t;
              elsif sub = KVM_SUB_RASTER and (okd0 = '1' or okd1 = '1') then
                if take = '1' and x = r_cnt then
                  lc_stb <= '1';
                  ln_t   <= not ln_t;
                else
                  stale_t <= not stale_t;
                end if;
              end if;
            end if;
          end if;
      end case;
    end if;
  end process;

  lc.frame3   <= r_frame(2 downto 0);
  lc.line     <= r_line(10 downto 0);
  lc.count    <= r_cnt(10 downto 0);
  lc.h_total  <= r_ht(11 downto 0);
  lc.v_total  <= r_vt(11 downto 0);
  lc.v_active <= r_va(11 downto 0);
  lc.hs_start <= r_hs0(11 downto 0);
  lc.hs_end   <= r_hs1(11 downto 0);
  lc.flags    <= r_flags;

  -- to sclk: the held bus changes only at the next small frame's end
  c_lines <= n_lines;
  c_stale <= n_stale;
  process (sclk)
  begin
    if rising_edge(sclk) then
      sm_s    <= sm_s(1 downto 0) & sm_t;
      ln_s    <= ln_s(1 downto 0) & ln_t;
      stale_s <= stale_s(1 downto 0) & stale_t;
      sm_stb  <= sm_s(2) xor sm_s(1);
      if sm_s(2) /= sm_s(1) then
        sm_sub  <= h_sub;
        sm_src  <= h_src;
        sm_body <= h_body;
      end if;
      if ln_s(2) /= ln_s(1) then n_lines <= n_lines + 1; end if;
      if stale_s(2) /= stale_s(1) then n_stale <= n_stale + 1; end if;
    end if;
  end process;
end architecture;
