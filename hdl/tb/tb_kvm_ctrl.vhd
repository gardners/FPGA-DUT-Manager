-- tb_kvm_ctrl: kvm_ctrl (issue 0044, ADR 0015 sections 1-3) with three
-- boards on a modelled switch (frames delivered body-wise, as kvm_rx_tap
-- presents them). "ms" ticks are 4 us here.
--   A: master, DIP 0x00 -> machines 0, 1
--   B: remote, DIP 0x11 -> machines 2, 3
--   C: second master, DIP 0x22 -> machines 4, 5 (and later a clash)
-- Checks: discovery (known, unknown after the age), keyboard to a remote
-- DUT within 1 "ms" and at once on a change, LED/powered return, stale
-- epochs and a busy second master dropped, release on deselect, the 100
-- "ms" timeout when the master falls silent, takeover after it, video
-- stream ownership, machine-number clash.
-- Copyright (C) 2026 FPGA-DUT-Manager contributors. LGPL-2.1-or-later.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.proto_pkg.all;
use work.kvm_pkg.all;

entity tb_kvm_ctrl is
end entity;

architecture tb of tb_kvm_ctrl is
  constant N : natural := 3;
  type mac_arr is array (0 to N - 1) of std_logic_vector(47 downto 0);
  constant MACS : mac_arr := (x"024D36350000", x"024D36350001", x"024D36350002");
  type dip_arr is array (0 to N - 1) of std_logic_vector(7 downto 0);
  signal dips : dip_arr := (x"00", x"11", x"22");
  type sl_arr is array (0 to N - 1) of std_logic;
  type u5_arr is array (0 to N - 1) of unsigned(4 downto 0);
  type u16_arr is array (0 to N - 1) of unsigned(15 downto 0);
  type k_arr is array (0 to N - 1) of std_logic_vector(79 downto 0);
  type l_arr is array (0 to N - 1) of std_logic_vector(95 downto 0);
  type v32_arr is array (0 to N - 1) of std_logic_vector(31 downto 0);
  type v2_arr is array (0 to N - 1) of std_logic_vector(1 downto 0);
  type v8_arr is array (0 to N - 1) of std_logic_vector(7 downto 0);
  type body_arr is array (0 to N - 1) of std_logic_vector(175 downto 0);
  type sb_arr is array (0 to N - 1) of kvm_body_t;

  signal clk, tick : std_logic := '0';
  signal done : boolean := false;
  signal kr, vr, kv, kstb, en, clash, rsf, rsp, st_on, st_dut, tv, tt, sm_stb, kre, vre : sl_arr := (others => '0');
  signal km, vm, m0, m1, stm : u5_arr := (others => (others => '0'));
  signal ep, ctx, crx, cst, cto : u16_arr := (others => (others => '0'));
  signal keys, rk0, rk1 : k_arr := (others => (others => '0'));
  signal leds0, leds1, rsl : l_arr := (others => (others => '0'));
  signal known : v32_arr;
  signal pw, vd, rka : v2_arr := (others => "00");
  signal st8, smsub : v8_arr;
  signal stmac, tdst, smsrc : mac_arr;
  signal tbody : body_arr;
  signal smbody : sb_arr;
  signal link_up : sl_arr := (others => '1');    -- frames from board i delivered
  -- injected frame (from the stimulus, as if from board inj_src)
  signal inj_req, inj_served : natural := 0;
  signal inj_src : natural := 0;
  signal inj_body : std_logic_vector(175 downto 0) := (others => '0');
  signal inj_dst : std_logic_vector(47 downto 0) := (others => '0');
  signal sent_ctrl : natural := 0;                -- KVM_CTRL frames A -> B
  signal last_ctrl_t : time := 0 ns;

  function ctrl_body(m : natural; fl : std_logic_vector(7 downto 0); e : natural;
                     k : std_logic_vector(79 downto 0)) return std_logic_vector is
    variable v : std_logic_vector(175 downto 0) := (others => '0');
  begin
    v(175 downto 144) := x"01" & KVM_SUB_CTRL & x"4D36";
    v(143 downto 136) := std_logic_vector(to_unsigned(m, 8));
    v(135 downto 128) := fl;
    v(127 downto 112) := std_logic_vector(to_unsigned(e, 16));
    for i in 0 to 9 loop v(111 - 8 * i downto 104 - 8 * i) := k(8 * i + 7 downto 8 * i); end loop;
    return v;
  end function;
begin
  clk <= not clk after 4 ns when not done;
  process (clk)
    variable n : natural := 0;
  begin
    if rising_edge(clk) then
      tick <= '0';
      if n = 499 then n := 0; tick <= '1'; else n := n + 1; end if;
    end if;
  end process;

  g : for i in 0 to N - 1 generate
    m0(i) <= unsigned(dips(i)(3 downto 0) & '0');
    m1(i) <= unsigned(dips(i)(7 downto 4) & '1');
    u : entity work.kvm_ctrl
      generic map (ANNOUNCE_MS => 5, AGE_MS => 2, KNOWN_TICKS => 15, TIMEOUT_MS => 10,
                   STATUS_MS => 5, FRESH_MS => 20)
      port map (clk => clk, tick_1ms => tick, enable => en(i), dip => dips(i), build_id => x"C0DE0044",
                m0 => m0(i), m1 => m1(i), powered => pw(i), vid_dec => vd(i),
                dut_leds0 => leds0(i), dut_leds1 => leds1(i),
                kbd_remote => kr(i), kbd_m => km(i), vid_remote => vr(i), vid_m => vm(i),
                epoch => ep(i), keys => keys(i), keys_valid => kv(i), keys_stb => kstb(i),
                sm_stb => sm_stb(i), sm_sub => smsub(i), sm_src => smsrc(i), sm_body => smbody(i),
                known => known(i), kbd_reach => kre(i), vid_reach => vre(i), clash => clash(i),
                rs_fresh => rsf(i), rs_powered => rsp(i), rs_leds => rsl(i),
                rk_act => rka(i), rk_keys0 => rk0(i), rk_keys1 => rk1(i),
                st_on => st_on(i), st_dut => st_dut(i), st_mac => stmac(i), st_ep8 => st8(i), st_m => stm(i),
                tx_valid => tv(i), tx_dst => tdst(i), tx_body => tbody(i), tx_taken => tt(i),
                c_tx_ctrl => ctx(i), c_rx_ctrl => crx(i), c_stale => cst(i), c_timeouts => cto(i));
  end generate;

  -- the switch: one frame per board every 20 cycles, delivered after 30
  -- cycles to every board it is addressed to (or all, for broadcast)
  switch : process
    variable turn : natural := 0;
    variable src : natural;
    variable fb : std_logic_vector(175 downto 0);
    variable dst : std_logic_vector(47 downto 0);
    variable have : boolean;
    variable injecting : boolean := false;
  begin
    wait until rising_edge(clk);
    have := false;
    if inj_served /= inj_req then
      src := inj_src; fb := inj_body; dst := inj_dst; have := true;
      injecting := true;
    else
      for k in 0 to N - 1 loop
        src := (turn + k) mod N;
        if tv(src) = '1' then
          have := true;
          fb := tbody(src); dst := tdst(src);
          tt(src) <= '1';
          exit;
        end if;
      end loop;
      turn := (turn + 1) mod N;
    end if;
    if have then
      wait until rising_edge(clk);
      tt <= (others => '0');
      for k in 1 to 30 loop wait until rising_edge(clk); end loop;
      if src = 0 and fb(167 downto 160) = KVM_SUB_CTRL and dst = MACS(1) and not injecting then
        sent_ctrl <= sent_ctrl + 1;
        last_ctrl_t <= now;
      end if;
      for k in 0 to N - 1 loop
        if k /= src and (dst = MACS(k) or dst = x"FFFFFFFFFFFF") and link_up(src) = '1' then
          sm_stb(k) <= '1'; smsub(k) <= fb(167 downto 160); smsrc(k) <= MACS(src);
          smbody(k) <= fb(143 downto 0);
        end if;
      end loop;
      wait until rising_edge(clk);
      sm_stb <= (others => '0');
      if injecting then inj_served <= inj_req; injecting := false; end if;
      for k in 1 to 18 loop wait until rising_edge(clk); end loop;
    end if;
  end process;

  stim : process
    variable t0 : time;
    variable n0 : natural;
    procedure ms(k : natural) is
    begin
      for i in 1 to k loop wait until tick = '1'; wait until rising_edge(clk); end loop;
    end procedure;
    procedure inject(src : natural; dst : std_logic_vector(47 downto 0); b : std_logic_vector(175 downto 0)) is
      variable tgt : natural;
    begin
      wait until rising_edge(clk);
      tgt := inj_req + 1;
      inj_src <= src; inj_dst <= dst; inj_body <= b; inj_req <= tgt;
      wait until inj_served = tgt;
      for k in 1 to 4 loop wait until rising_edge(clk); end loop;
    end procedure;
  begin
    en <= (others => '1');
    pw(1) <= "10"; vd(1) <= "01";
    leds1(1) <= x"0102030405060708090A0B0C";
    -- 1: discovery
    ms(12);
    assert known(0)(2) = '1' and known(0)(3) = '1' and known(0)(4) = '1' and known(0)(0) = '0'
      report "A: known " & to_hstring(known(0)) severity failure;
    assert known(1)(0) = '1' and known(1)(1) = '1' and known(1)(2) = '0' report "B: known" severity failure;
    -- 2: A's keyboard to machine 3 (B's DUT1)
    keys(0)(10) <= '1'; kv(0) <= '1';
    km(0) <= to_unsigned(3, 5); kr(0) <= '1'; ep(0) <= to_unsigned(1, 16);
    ms(2);
    assert kre(0) = '1' and rka(1) = "10" and rk1(1)(10) = '1' and rk1(1)(11) = '0'
      report "B DUT1 keyboard not driven by A" severity failure;
    -- KVM_CTRL every 1 ms
    n0 := sent_ctrl; ms(5);
    assert sent_ctrl - n0 >= 4 and sent_ctrl - n0 <= 6
      report "KVM_CTRL rate " & integer'image(sent_ctrl - n0) & " per 5 ms" severity failure;
    -- a key change goes out at once (well before the next tick)
    wait until tick = '1'; wait for 400 ns;
    t0 := now;
    keys(0)(11) <= '1'; kstb(0) <= '1';
    wait until rising_edge(clk); kstb(0) <= '0';
    wait until rk1(1)(11) = '1' for 2500 ns;
    assert rk1(1)(11) = '1' report "key change not sent at once" severity failure;
    report "key change at the remote after " & time'image(now - t0);
    -- 3: LED / powered return
    ms(3);
    assert rsf(0) = '1' and rsp(0) = '1' and rsl(0) = x"0102030405060708090A0B0C"
      report "A: status from B " & std_logic'image(rsf(0)) & std_logic'image(rsp(0)) & " " & to_hstring(rsl(0)) &
        " B rx " & integer'image(to_integer(crx(1))) severity failure;
    leds1(1) <= x"FF02030405060708090A0B0C";
    wait for 2 us;      -- next status within 1 ms of the last one, then the switch
    assert rsl(0) = x"FF02030405060708090A0B0C" report "LED change not returned at once" severity failure;
    -- 4: stale epoch (older than the last accepted) from A: dropped
    n0 := to_integer(cst(1));
    inject(0, MACS(1), ctrl_body(3, x"01", 0, (others => '0')));
    assert to_integer(cst(1)) = n0 + 1 and rk1(1)(10) = '1' report "stale epoch accepted" severity failure;
    -- 5: C (another master) on the same machine: busy, dropped
    inject(2, MACS(1), ctrl_body(3, x"01", 9, (others => '0')));
    assert to_integer(cst(1)) = n0 + 2 and rk1(1)(10) = '1' report "busy master accepted" severity failure;
    -- 6: A's link to B fails: B releases after the timeout (10 "ms")
    link_up(0) <= '0';
    ms(5);
    assert rka(1) = "10" report "released before the timeout" severity failure;
    ms(7);
    assert rka(1) = "00" and rk1(1) = (79 downto 0 => '0') and to_integer(cto(1)) = 1
      report "no timeout release" severity failure;
    -- C takes over now
    inject(2, MACS(1), ctrl_body(3, x"01", 9, (78 => '1', others => '0')));
    assert rka(1) = "10" and rk1(1)(78) = '1' report "takeover after timeout" severity failure;
    -- C lets go (b0 = b1 = 0), A's link back: A owns it again
    inject(2, MACS(1), ctrl_body(3, x"00", 9, (others => '0')));
    assert rka(1) = "00" report "release from C" severity failure;
    link_up(0) <= '1';
    ms(2);
    assert rka(1) = "10" and rk1(1)(10) = '1' report "A not back" severity failure;
    -- 7: video: A's video target machine 2 (B's DUT0) -> stream to A
    vm(0) <= to_unsigned(2, 5); vr(0) <= '1'; ep(0) <= to_unsigned(2, 16);
    ms(2);
    assert st_on(1) = '1' and st_dut(1) = '0' and stmac(1) = MACS(0) and st8(1) = x"02" and stm(1) = 2
      report "B not streaming DUT0 to A" severity failure;
    -- video moves to machine 3 (same machine as the keyboard): DUT1, epoch 3
    vm(0) <= to_unsigned(3, 5); ep(0) <= to_unsigned(3, 16);
    ms(2);
    assert st_on(1) = '1' and st_dut(1) = '1' and st8(1) = x"03" report "stream not moved to DUT1" severity failure;
    -- 8: deselect: keyboard and video back to A's own DUT0 -> release at once
    kr(0) <= '0'; vr(0) <= '0'; ep(0) <= to_unsigned(4, 16);
    wait for 2 us;
    assert rka(1) = "00" and st_on(1) = '0' report "no release on deselect" severity failure;
    -- 9: unknown after the age (B disabled: no announces) and clash
    en(1) <= '0';
    ms(35);
    assert known(0)(2) = '0' and known(0)(3) = '0' report "B still known" severity failure;
    dips(2) <= x"20";      -- C now claims machine 0 (A's DUT0)
    ms(8);
    assert clash(0) = '1' report "clash not flagged" severity failure;
    report "tb_kvm_ctrl PASSED: A sent " & integer'image(to_integer(ctx(0))) & " KVM_CTRL, B accepted " &
      integer'image(to_integer(crx(1))) & ", stale " & integer'image(to_integer(cst(1))) & ", timeouts " &
      integer'image(to_integer(cto(1)));
    done <= true;
    wait;
  end process;
end architecture;
