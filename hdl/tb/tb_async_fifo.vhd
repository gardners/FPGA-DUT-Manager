-- tb_async_fifo: the dual-clock FIFO under the DDR3 bridge (issue 0073:
-- registered wfull).
--
-- Two unrelated clocks (8 ns write, 10.3 ns read), pseudo-random write and
-- read enables, two phases: a fast writer against a slow reader (the FIFO
-- spends most of the time full) and the reverse (mostly empty). Checks:
--   * every word written while wfull = '0' comes out once, in order, and
--     nothing is lost or duplicated (a counter sequence);
--   * the FIFO never holds more than its depth (writer-side model of the
--     occupancy, using the read count seen so far: the model is exact on
--     the write side's view, so an overflow would show);
--   * wfull rises in the clock after the write that fills the FIFO (the
--     write side never sees a full FIFO as not full);
--   * wfull falls again once the reader drains (no stuck full).
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_async_fifo is
end entity;

architecture tb of tb_async_fifo is
  constant AW    : natural := 4;
  constant DEPTH : natural := 2 ** AW;
  constant N1    : natural := 3000;      -- words in phase 1 (writer fast)
  constant N2    : natural := 1500;      -- words in phase 2 (reader fast)
  signal wclk, rclk : std_logic := '0';
  signal done   : boolean := false;
  signal wen, ren : std_logic := '0';
  signal wdata, rdata : std_logic_vector(15 downto 0);
  signal wfull, rempty : std_logic;
  signal wcount : natural := 0;           -- words accepted
  signal rcount : natural := 0;           -- words read
  signal phase2 : boolean := false;
  signal saw_full : natural := 0;
begin
  wclk <= not wclk after 4 ns when not done;
  rclk <= not rclk after 5.15 ns when not done;

  dut : entity work.async_fifo
    generic map (DATA_W => 16, ADDR_W => AW)
    port map (wclk => wclk, wen => wen, wdata => wdata, wfull => wfull,
              rclk => rclk, ren => ren, rdata => rdata, rempty => rempty);

  wdata <= std_logic_vector(to_unsigned(wcount mod 65536, 16));

  -- writer
  process (wclk)
    variable lfsr : unsigned(15 downto 0) := x"ACE1";
    variable occ  : integer;
  begin
    if rising_edge(wclk) then
      lfsr := lfsr(14 downto 0) & (lfsr(15) xor lfsr(13) xor lfsr(12) xor lfsr(10));
      -- occupancy as far as the writer can know: rcount is a testbench
      -- signal (no synchroniser), so this is the true occupancy
      occ := wcount - rcount;
      assert occ >= 0 and occ <= DEPTH
        report "occupancy out of range: " & integer'image(occ) severity failure;
      if occ = DEPTH then
        assert wfull = '1' report "FIFO holds DEPTH words but wfull = '0'" severity failure;
      end if;
      if wfull = '1' then saw_full <= saw_full + 1; end if;
      if wen = '1' and wfull = '0' then
        wcount <= wcount + 1;
      end if;
      if wcount + 1 >= N1 + N2 and wen = '1' and wfull = '0' then
        wen <= '0';
      elsif wcount >= N1 + N2 then
        wen <= '0';
      elsif not phase2 then
        wen <= lfsr(0) or lfsr(1);            -- 75 %
      else
        wen <= lfsr(0) and lfsr(2) and lfsr(4); -- 12.5 %
      end if;
    end if;
  end process;
  phase2 <= wcount >= N1;

  -- reader
  process (rclk)
    variable lfsr : unsigned(15 downto 0) := x"1D0F";
  begin
    if rising_edge(rclk) then
      lfsr := lfsr(14 downto 0) & (lfsr(15) xor lfsr(13) xor lfsr(12) xor lfsr(10));
      if ren = '1' and rempty = '0' then
        assert unsigned(rdata) = to_unsigned(rcount mod 65536, 16)
          report "word " & integer'image(rcount) & " read as " &
                 integer'image(to_integer(unsigned(rdata))) severity failure;
        rcount <= rcount + 1;
      end if;
      if not phase2 then
        ren <= lfsr(0) and lfsr(3);              -- 25 %
      else
        ren <= lfsr(0) or lfsr(5) or lfsr(7);    -- 87.5 %
      end if;
    end if;
  end process;

  process
  begin
    wait until rcount = N1 + N2 for 1 ms;
    assert rcount = N1 + N2
      report "only " & integer'image(rcount) & " words read" severity failure;
    assert saw_full > 100 report "FIFO hardly ever full in phase 1" severity failure;
    wait for 200 ns;
    assert wfull = '0' report "wfull stuck after draining" severity failure;
    assert rempty = '1' report "not empty at the end" severity failure;
    report "tb_async_fifo: " & integer'image(rcount) & " words, full for " &
           integer'image(saw_full) & " write cycles: PASS";
    done <= true;
    wait;
  end process;
end architecture;
