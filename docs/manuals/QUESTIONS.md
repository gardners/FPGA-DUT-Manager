# MEGA KVM manual: open questions for the owner (issue 0072)

Collected while writing `mega-kvm-manual.tex` (2026-12-07, owner asleep).
The manual marks each uncertain fact with a red "To be confirmed" box that
names the question (Q1 ...). Reply with the quoted text; the agent then
updates the manual and closes the question here.

**Q1: DIP setting for more than one supervisor.** Machine number = 2 x
(DUT ID & 0xF) + half, and the board number B = DIP[7:4]. So board B only
gets machines 2B and 2B+1 if both nibbles are B (DIP = 0xBB).
* **Rec:** "Q1 rule": the manual states "set both DIP nibbles to the board
  number" as the rule. + simple, numbering and VLAN identity agree; −
  gives up independent DUT IDs per half.
* **Alt:** "Q1 free": keep the nibbles independent and only recommend
  0xBB. + flexible; − machine numbers can collide across boards and the
  manual has to explain it.

**Q2: Has a powered MEGA65 ever been a DUT (JTAG, UART, MK-I keyboard
emulation)?** The manual says JTAG/UART are proven on the K325T and the
keyboard emulation is simulated only, because the bench MEGA65 has been
off.
* **Rec:** "Q2 not yet": keep it as written and add a hwtest/bench test
  with the MEGA65 to the TODO. + honest; − the headline DUT looks unproven.
* **Alt:** "Q2 yes, <what you saw>": the manual marks those proven. + ;
  − none.

**Q3: MEGA65 R3/R4/R5 JB1 and J5 pinouts.** The cabling chapter uses R6
(issue 0006 still open).
* **Rec:** "Q3 same": state that R3-R6 share the pinout. + one table;
  − wrong cables if not true.
* **Alt:** "Q3 check R<n>": the agent compares the schematics in
  mega65-core/pcbs and adds per-revision notes. + certain; − more work.

**Q4: DIP switch legend and live changes.** Is switch "1" on the Mimas
legend DIP[0] (ADR 0011: "to verify"), and is it OK that the design reads
the switches continuously (a change re-addresses at once)?
* **Rec:** "Q4 1=DIP0, live OK": manual says so and keeps "set them with
  the board off". + ; − none.
* **Alt:** "Q4 latch at boot": open an issue to sample the DIP once after
  configuration. + no surprises mid-run; − HDL change.

**Q5: Which Mimas push buttons are previous / next?** The design uses
btn[0] (ball P20) = previous and btn[1] (P19) = next; the board silk
labels are not recorded.
* **Rec:** "Q5 SW<x>=prev SW<y>=next": tell the agent the labels; the
  manual names them. + ; − needs a look at the board.
* **Alt:** "Q5 leave": keep the ball names. + no work; − useless at the
  bench.

**Q6: The hotkey digit also types into the old machine.** No keys are
suppressed (owner decision 2026-11-25), so the digit reaches the machine
you are leaving. The manual warns about it.
* **Rec:** "Q6 fine": keep the warning. + no change; − a stray digit on
  the old machine.
* **Alt:** "Q6 suppress digit": open an issue to hold back the digit (only)
  while a selection is pending. + clean; − small HDL change.

**Q7: Bench-specific details in the manual.** IPs (203.28.176.86/.87),
FTDI serial NL4IT7JQ, the board DNA, relay channels and host `bob` appear
in "On the reference bench" boxes and examples.
* **Rec:** "Q7 keep": they make the examples real and are boxed. + concrete;
  − the PDF reveals lab addresses if published.
* **Alt:** "Q7 generic": replace them with documentation addresses
  (192.0.2.x) and placeholders. + publishable; − less copy-paste.

**Q8: Publishing the PDF.** `build/` is git-ignored, so the PDF is not
committed; the generated tables are also git-ignored (rebuilt by
`make manual`).
* **Rec:** "Q8 release": attach the PDF to GitHub releases / known-good
  tags, never commit it. + repo stays clean; − one more step.
* **Alt:** "Q8 commit": commit `docs/manuals/mega-kvm-manual.pdf` on main
  with each known-good. + readable on GitHub; − binary churn.

**Q9: Next manuals.** Issue 0072 defers the architecture/protocol
reference manual.
* **Rec:** "Q9 later": keep one book; ADR 0005 stays the protocol
  reference, with the generated appendices. + no duplication; −
  architecture only in ADRs.
* **Alt:** "Q9 now": start the architecture guide (HDL blocks, clock
  domains, protocol) as a second book. + complete set; − upkeep.
