-- kvm_ctrl: cross-board KVM control (issue 0044, ADR 0015, ADR 0005
-- section 11), clk_sys.
--
-- Discovery: an ANNOUNCE (broadcast) every ANNOUNCE_MS; received announces
-- fill a table indexed by machine number (MAC of the announcing board,
-- powered flag). A machine is known for KNOWN_TICKS ticks of AGE_MS after
-- its last announce. Announces naming one of our machine numbers are
-- ignored for it and raise `clash` for the same time.
--
-- Master: while the keyboard (video) target is a known remote machine, a
-- KVM_CTRL goes to its board every 1 ms and at once on keys_stb: flags b0
-- keyboard (= keys_valid; bitmap), b1 video (the video target is the same
-- machine). A remote video target on another machine gets its own KVM_CTRL
-- (b1 only) every 1 ms. A machine that stops being a target gets one
-- release (b0 = b1 = 0). KVM_STATUS from the keyboard target's board, for
-- that machine, with the current epoch, gives rs_leds / rs_powered
-- (rs_fresh for FRESH_MS).
--
-- Remote: KVM_CTRL for one of our machines. Keyboard per DUT, stream per
-- board: the first sender with b0 (b1) owns it; the owner's frames count
-- when their epoch is not older ((e - last) mod 2^16 < 2^15), others are
-- dropped (c_stale: older epoch or busy). An owner's frame without the bit
-- releases at once; TIMEOUT_MS without an accepted frame releases (keys up,
-- c_timeouts for keyboards). KVM_STATUS to the keyboard owner (else the
-- stream owner) on a change of flags/LEDs and every STATUS_MS.
--
-- TX: one frame at a time to net_tx (tx_valid until tx_taken), priority:
-- releases, keyboard-target KVM_CTRL, video-target KVM_CTRL, KVM_STATUS,
-- ANNOUNCE. Bodies are 22 bytes (byte 0 = version in bits 175..168).
-- enable = 0 (key 0x0048): nothing sent, nothing accepted, everything
-- released.
--
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.proto_pkg.all;
use work.thumb_pkg.all;
use work.kvm_pkg.all;

entity kvm_ctrl is
  generic (
    ANNOUNCE_MS : positive := 500;
    AGE_MS      : positive := 100;     -- table age tick
    KNOWN_TICKS : positive := 15;      -- known for 15 x 100 ms after an announce
    TIMEOUT_MS  : positive := 100;
    STATUS_MS   : positive := 50;
    FRESH_MS    : positive := 200
  );
  port (
    clk, tick_1ms : in std_logic;
    enable     : in  std_logic;
    dip        : in  std_logic_vector(7 downto 0);
    build_id   : in  std_logic_vector(31 downto 0);
    m0, m1     : in  unsigned(4 downto 0);
    powered    : in  std_logic_vector(1 downto 0);
    vid_dec    : in  std_logic_vector(1 downto 0);   -- HDMI IN decoded for DUT i
    dut_leds0, dut_leds1 : in std_logic_vector(95 downto 0);
    -- master selection
    kbd_remote : in  std_logic;
    kbd_m      : in  unsigned(4 downto 0);
    vid_remote : in  std_logic;
    vid_m      : in  unsigned(4 downto 0);
    epoch      : in  unsigned(15 downto 0);
    keys       : in  std_logic_vector(79 downto 0);
    keys_valid : in  std_logic;
    keys_stb   : in  std_logic;                      -- the bitmap changed
    -- received small frames (kvm_rx_tap)
    sm_stb     : in  std_logic;
    sm_sub     : in  std_logic_vector(7 downto 0);
    sm_src     : in  std_logic_vector(47 downto 0);
    sm_body    : in  kvm_body_t;
    -- discovery
    known      : out std_logic_vector(31 downto 0);
    kbd_reach, vid_reach : out std_logic;
    clash      : out std_logic;
    -- status of the remote keyboard target
    rs_fresh, rs_powered : out std_logic;
    rs_leds    : out std_logic_vector(95 downto 0);
    -- remote side
    rk_act     : out std_logic_vector(1 downto 0);
    rk_keys0, rk_keys1 : out std_logic_vector(79 downto 0);
    st_on      : out std_logic;
    st_dut     : out std_logic;
    st_mac     : out std_logic_vector(47 downto 0);
    st_ep8     : out std_logic_vector(7 downto 0);
    st_m       : out unsigned(4 downto 0);
    -- to net_tx
    tx_valid   : out std_logic;
    tx_dst     : out std_logic_vector(47 downto 0);
    tx_body    : out std_logic_vector(22 * 8 - 1 downto 0);
    tx_taken   : in  std_logic;
    -- counters (wrapping)
    c_tx_ctrl, c_rx_ctrl, c_stale, c_timeouts : out unsigned(15 downto 0)
  );
end entity;

architecture rtl of kvm_ctrl is
  type mac_tab_t is array (0 to 31) of std_logic_vector(47 downto 0);
  type age_t is array (0 to 31) of unsigned(3 downto 0);
  signal mac_tab : mac_tab_t := (others => (others => '0'));
  signal age : age_t := (others => to_unsigned(15, 4));
  signal kn : std_logic_vector(31 downto 0) := (others => '0');
  signal clash_age : unsigned(3 downto 0) := to_unsigned(15, 4);
  signal age_cnt : integer range 0 to AGE_MS - 1 := 0;
  signal ann_ms : integer range 0 to ANNOUNCE_MS - 1 := 0;

  -- master
  signal pk, pv, prk, prv, pa : std_logic := '0';     -- pending frames
  signal rel_k, rel_v : unsigned(4 downto 0) := (others => '0');
  signal o_kr, o_vr : std_logic := '0';
  signal o_km, o_vm : unsigned(4 downto 0) := (others => '0');
  signal seq_c, seq_s : unsigned(15 downto 0) := (others => '0');
  signal rs_age : integer range 0 to FRESH_MS := FRESH_MS;
  signal rs_pw : std_logic := '0';
  signal rs_l : std_logic_vector(95 downto 0) := (others => '0');

  -- remote
  type mac2_t is array (0 to 1) of std_logic_vector(47 downto 0);
  type u16x2 is array (0 to 1) of unsigned(15 downto 0);
  type keys2_t is array (0 to 1) of std_logic_vector(79 downto 0);
  type age2_t is array (0 to 1) of integer range 0 to TIMEOUT_MS;
  signal kown : std_logic_vector(1 downto 0) := "00";
  signal kmac : mac2_t := (others => (others => '0'));
  signal kep : u16x2 := (others => (others => '0'));
  signal kkeys : keys2_t := (others => (others => '0'));
  signal kage : age2_t := (others => 0);
  signal son : std_logic := '0';
  signal smac : std_logic_vector(47 downto 0) := (others => '0');
  signal sep : unsigned(15 downto 0) := (others => '0');
  signal sdut : integer range 0 to 1 := 0;
  signal sage : integer range 0 to TIMEOUT_MS := 0;
  -- status frames per DUT
  type flags2_t is array (0 to 1) of std_logic_vector(7 downto 0);
  type leds2_t is array (0 to 1) of std_logic_vector(95 downto 0);
  type sms2_t is array (0 to 1) of integer range 0 to STATUS_MS;
  signal ps : std_logic_vector(1 downto 0) := "00";
  signal s_last_f : flags2_t := (others => (others => '0'));
  signal s_last_l : leds2_t := (others => (others => '0'));
  signal s_ms : sms2_t := (others => 0);
  signal s_gap : std_logic_vector(1 downto 0) := "00";   -- >= 1 ms since the last status

  signal txv : std_logic := '0';
  -- MAC table in distributed RAM (one write port; reads: the keyboard
  -- target's MAC, and the frame being built one cycle before it is offered)
  signal mt_we : std_logic := '0';
  signal mt_wa : unsigned(4 downto 0) := (others => '0');
  signal an2 : std_logic := '0';                 -- second machine of an announce
  signal an2_m : unsigned(4 downto 0) := (others => '0');
  signal kmac_r : std_logic_vector(47 downto 0) := (others => '0');
  signal txs, tx_lu : std_logic := '0';
  signal tx_m : unsigned(4 downto 0) := (others => '0');
  signal n_tx, n_rx, n_stale, n_to : unsigned(15 downto 0) := (others => '0');

  type bytes22_t is array (0 to 21) of std_logic_vector(7 downto 0);
  function pack(x : bytes22_t) return std_logic_vector is
    variable v : std_logic_vector(175 downto 0);
  begin
    for i in 0 to 21 loop v(175 - 8 * i downto 168 - 8 * i) := x(i); end loop;
    return v;
  end function;
  function newer(e, last : unsigned(15 downto 0)) return boolean is
  begin
    return (e - last) < x"8000";
  end function;
  function mach(i : natural; a, b : unsigned(4 downto 0)) return unsigned is
  begin
    if i = 0 then return a; else return b; end if;
  end function;
begin
  known <= kn;
  kbd_reach <= kn(to_integer(kbd_m)) and kbd_remote;
  vid_reach <= kn(to_integer(vid_m)) and vid_remote;
  clash <= '1' when clash_age /= 15 else '0';
  rs_fresh <= '1' when rs_age < FRESH_MS else '0';
  rs_powered <= rs_pw;
  rs_leds <= rs_l;
  rk_act <= kown;
  rk_keys0 <= kkeys(0); rk_keys1 <= kkeys(1);
  st_on <= son;
  st_dut <= '1' when sdut = 1 else '0';
  st_mac <= smac;
  st_ep8 <= std_logic_vector(sep(7 downto 0));
  st_m <= m1 when sdut = 1 else m0;
  tx_valid <= txv;
  process (clk)
  begin
    if rising_edge(clk) then
      if mt_we = '1' then
        mac_tab(to_integer(mt_wa)) <= sm_src;    -- held until the next small frame
      end if;
    end if;
  end process;
  c_tx_ctrl <= n_tx; c_rx_ctrl <= n_rx; c_stale <= n_stale; c_timeouts <= n_to;

  process (clk)
    variable tm : unsigned(4 downto 0);
    variable fl : std_logic_vector(7 downto 0);
    variable ep : unsigned(15 downto 0);
    variable bm : std_logic_vector(79 downto 0);
    variable acc, stale : boolean;
    variable x : bytes22_t;
    variable mi : unsigned(4 downto 0);
    variable sf : std_logic_vector(7 downto 0);
    variable ld : std_logic_vector(95 downto 0);
    variable tgt : std_logic_vector(47 downto 0);
    variable tick_age : boolean;
  begin
    if rising_edge(clk) then
      ------------------------------------------------ timers
      tick_age := false;
      if tick_1ms = '1' then
        if age_cnt = AGE_MS - 1 then age_cnt <= 0; tick_age := true; else age_cnt <= age_cnt + 1; end if;
        if ann_ms = ANNOUNCE_MS - 1 then
          ann_ms <= 0;
          if enable = '1' then pa <= '1'; end if;
        else
          ann_ms <= ann_ms + 1;
        end if;
        if rs_age /= FRESH_MS then rs_age <= rs_age + 1; end if;
      end if;
      for m in 0 to 31 loop
        if tick_age and age(m) /= 15 then age(m) <= age(m) + 1; end if;
        if age(m) < KNOWN_TICKS and enable = '1' then kn(m) <= '1'; else kn(m) <= '0'; end if;
      end loop;
      if tick_age and clash_age /= 15 then clash_age <= clash_age + 1; end if;

      ------------------------------------------------ master: selection changes
      o_kr <= kbd_remote; o_km <= kbd_m; o_vr <= vid_remote; o_vm <= vid_m;
      if enable = '1' then
        if o_kr = '1' and (o_km /= kbd_m or kbd_remote = '0') and
           not (vid_remote = '1' and vid_m = o_km) and not (kbd_remote = '1' and kbd_m = o_km) and
           kn(to_integer(o_km)) = '1' then
          prk <= '1'; rel_k <= o_km;
        end if;
        if o_vr = '1' and (o_vm /= vid_m or vid_remote = '0') and o_vm /= o_km and
           not (vid_remote = '1' and vid_m = o_vm) and not (kbd_remote = '1' and kbd_m = o_vm) and
           kn(to_integer(o_vm)) = '1' then
          prv <= '1'; rel_v <= o_vm;
        end if;
        if kbd_remote = '1' and kn(to_integer(kbd_m)) = '1' and (tick_1ms = '1' or keys_stb = '1') then
          pk <= '1';
        end if;
        if vid_remote = '1' and kn(to_integer(vid_m)) = '1' and tick_1ms = '1' and
           not (kbd_remote = '1' and kbd_m = vid_m) then
          pv <= '1';
        end if;
      end if;
      if o_kr /= kbd_remote or o_km /= kbd_m then
        rs_age <= FRESH_MS;
      end if;

      ------------------------------------------------ received frames
      kmac_r <= mac_tab(to_integer(kbd_m));
      mt_we <= '0';
      an2 <= '0';
      if an2 = '1' then
        mt_we <= '1'; mt_wa <= an2_m;
      end if;
      if sm_stb = '1' and enable = '1' then
        if sm_sub = KVM_SUB_ANNOUNCE then
          for k in 0 to 1 loop
            fl := kb(sm_body, 6 + k);
            if fl(7 downto 5) = "000" then
              tm := unsigned(fl(4 downto 0));
              if tm = m0 or tm = m1 then
                clash_age <= (others => '0');
              else
                -- table writes one per clock: DUT0's now, DUT1's next
                if k = 0 then mt_we <= '1'; mt_wa <= tm; else an2 <= '1'; an2_m <= tm; end if;
                age(to_integer(tm)) <= (others => '0');
              end if;
            end if;
          end loop;
        elsif sm_sub = KVM_SUB_STATUS then
          if kbd_remote = '1' and kb(sm_body, 4) = "000" & std_logic_vector(kbd_m) and
             sm_src = kmac_r and
             unsigned(kb(sm_body, 6)) & unsigned(kb(sm_body, 7)) = epoch then
            rs_pw  <= kb(sm_body, 5)(KSF_POWERED);
            rs_l   <= sm_body(111 downto 16);         -- bytes 8..19
            rs_age <= 0;
          end if;
        elsif sm_sub = KVM_SUB_CTRL then
          fl := kb(sm_body, 5);
          ep := unsigned(kb(sm_body, 6)) & unsigned(kb(sm_body, 7));
          for k in 0 to 9 loop bm(8 * k + 7 downto 8 * k) := kb(sm_body, 8 + k); end loop;
          acc := false; stale := false;
          for i in 0 to 1 loop
            mi := mach(i, m0, m1);
            if kb(sm_body, 4) = "000" & std_logic_vector(mi) then
              -- keyboard
              if fl(KCF_KBD) = '1' then
                if kown(i) = '0' or (sm_src = kmac(i) and newer(ep, kep(i))) then
                  kown(i) <= '1'; kmac(i) <= sm_src; kep(i) <= ep; kkeys(i) <= bm; kage(i) <= 0;
                  acc := true;
                else
                  stale := true;
                end if;
              elsif kown(i) = '1' and sm_src = kmac(i) and newer(ep, kep(i)) then
                kown(i) <= '0'; kkeys(i) <= (others => '0');
                acc := true;
              end if;
              -- video (one stream per board)
              if fl(KCF_VIDEO) = '1' then
                if son = '0' or (sm_src = smac and newer(ep, sep)) then
                  son <= '1'; smac <= sm_src; sep <= ep; sdut <= i; sage <= 0;
                  acc := true;
                else
                  stale := true;
                end if;
              elsif son = '1' and sm_src = smac and sdut = i and newer(ep, sep) then
                son <= '0';
                acc := true;
              end if;
            end if;
          end loop;
          if acc then n_rx <= n_rx + 1; elsif stale then n_stale <= n_stale + 1; end if;
        end if;
      end if;

      ------------------------------------------------ remote timeouts and status
      for i in 0 to 1 loop
        if tick_1ms = '1' then
          if kown(i) = '1' then
            if kage(i) = TIMEOUT_MS - 1 then
              kown(i) <= '0'; kkeys(i) <= (others => '0'); n_to <= n_to + 1;
            else
              kage(i) <= kage(i) + 1;
            end if;
          end if;
          if s_ms(i) /= STATUS_MS then s_ms(i) <= s_ms(i) + 1; end if;
          s_gap(i) <= '1';
        end if;
        if i = 0 then ld := dut_leds0; else ld := dut_leds1; end if;
        sf := "0000" & vid_dec(i) & '0' & kown(i) & powered(i);
        if son = '1' and sdut = i and (kown(i) = '0' or smac = kmac(i)) then sf(KSF_STREAM) := '1'; end if;
        if (kown(i) = '1' or (son = '1' and sdut = i)) and enable = '1' then
          if (sf /= s_last_f(i) or ld /= s_last_l(i)) and s_gap(i) = '1' then ps(i) <= '1'; end if;
          if s_ms(i) = STATUS_MS then ps(i) <= '1'; end if;
        end if;
      end loop;
      if tick_1ms = '1' and son = '1' then
        if sage = TIMEOUT_MS - 1 then son <= '0'; else sage <= sage + 1; end if;
      end if;
      if enable = '0' then
        kown <= "00"; kkeys <= (others => (others => '0')); son <= '0';
        pk <= '0'; pv <= '0'; prk <= '0'; prv <= '0'; pa <= '0'; ps <= "00";
      end if;

      ------------------------------------------------ TX
      if tx_taken = '1' then txv <= '0'; end if;
      -- stage 2: destination from the table, offer the frame
      if txs = '1' then
        txs <= '0';
        txv <= '1';
        if tx_lu = '1' then tx_dst <= mac_tab(to_integer(tx_m)); end if;
      end if;
      if txv = '0' and txs = '0' and tx_taken = '0' then
        x := (others => x"00");
        x(0) := TH_VERSION; x(2) := TH_MAGIC(15 downto 8); x(3) := TH_MAGIC(7 downto 0);
        x(18) := dip;
        if prk = '1' or prv = '1' or pk = '1' or pv = '1' then
          x(1) := KVM_SUB_CTRL;
          x(6) := std_logic_vector(epoch(15 downto 8)); x(7) := std_logic_vector(epoch(7 downto 0));
          x(20) := std_logic_vector(seq_c(15 downto 8)); x(21) := std_logic_vector(seq_c(7 downto 0));
          seq_c <= seq_c + 1;
          n_tx <= n_tx + 1;
          txs <= '1'; tx_lu <= '1';
          if prk = '1' then
            prk <= '0';
            x(4) := "000" & std_logic_vector(rel_k);
            tx_m <= rel_k;
          elsif prv = '1' then
            prv <= '0';
            x(4) := "000" & std_logic_vector(rel_v);
            tx_m <= rel_v;
          elsif pk = '1' then
            pk <= '0';
            x(4) := "000" & std_logic_vector(kbd_m);
            x(5)(KCF_KBD) := keys_valid;
            if vid_remote = '1' and vid_m = kbd_m then x(5)(KCF_VIDEO) := '1'; end if;
            if keys_valid = '1' then
              for k in 0 to 9 loop x(8 + k) := keys(8 * k + 7 downto 8 * k); end loop;
            end if;
            tx_m <= kbd_m;
          else
            pv <= '0';
            x(4) := "000" & std_logic_vector(vid_m);
            x(5)(KCF_VIDEO) := '1';
            tx_m <= vid_m;
          end if;
          tx_body <= pack(x);
        elsif ps /= "00" then
          if ps(0) = '1' then mi := m0; ld := dut_leds0; else mi := m1; ld := dut_leds1; end if;
          for i in 0 to 1 loop
            if (i = 0 and ps(0) = '1') or (i = 1 and ps(0) = '0') then
              ps(i) <= '0';
              s_ms(i) <= 0;
              s_gap(i) <= '0';
              sf := "0000" & vid_dec(i) & '0' & kown(i) & powered(i);
              if son = '1' and sdut = i and (kown(i) = '0' or smac = kmac(i)) then sf(KSF_STREAM) := '1'; end if;
              s_last_f(i) <= sf;
              s_last_l(i) <= ld;
              x(5) := sf;
              if kown(i) = '1' then
                tgt := kmac(i);
                x(6) := std_logic_vector(kep(i)(15 downto 8)); x(7) := std_logic_vector(kep(i)(7 downto 0));
              else
                tgt := smac;
                x(6) := std_logic_vector(sep(15 downto 8)); x(7) := std_logic_vector(sep(7 downto 0));
              end if;
              tx_dst <= tgt;
            end if;
          end loop;
          x(1) := KVM_SUB_STATUS;
          x(4) := "000" & std_logic_vector(mi);
          for k in 0 to 11 loop x(8 + k) := ld(95 - 8 * k downto 88 - 8 * k); end loop;
          x(20) := std_logic_vector(seq_s(15 downto 8)); x(21) := std_logic_vector(seq_s(7 downto 0));
          seq_s <= seq_s + 1;
          tx_body <= pack(x);
          txs <= '1'; tx_lu <= '0';
        elsif pa = '1' then
          pa <= '0';
          x(1) := KVM_SUB_ANNOUNCE;
          x(4) := dip;
          x(5) := "0000" & enable & (vid_dec(0) or vid_dec(1)) & powered(1) & powered(0);
          x(6) := "000" & std_logic_vector(m0);
          x(7) := "000" & std_logic_vector(m1);
          for k in 0 to 3 loop x(8 + k) := build_id(31 - 8 * k downto 24 - 8 * k); end loop;
          x(18) := x"00";
          tx_dst <= (others => '1');
          tx_body <= pack(x);
          txs <= '1'; tx_lu <= '0';
        end if;
      end if;
    end if;
  end process;
end architecture;
