# 0075: legacy boards to an attic; front-panel board pre-order check

Owner, 2026-12-14: "ok, so the boards we don't need should go into an attic/
folder somewhere so that they don't confuse us. Or simply excluded from what
gets merged onto master. Please do a check on the front-panel board via a
minion."

Scope:

* Move the superseded power-board projects out of `hardware/mega-kvm-power/`
  into `hardware/attic/`: `mega-kvm-power-main` (round-16 one board, replaced
  by the two half-boards in round 17), `mega-kvm-power-inputs` (round 12) and
  `mega-kvm-power-inputs-lm74700` (schematic-only fallback). Point the legacy
  generators (`LEGACY=1`) and the case generator's outline reads at the new
  location so nothing breaks.
* Front-panel board (`hardware/mega-kvm-front/`, issue 0050): the same
  pre-order checks as the power board and shield (DRC + schematic parity,
  Gerbers vs a fresh export, BOM/CPL), plus the J1 cable against the current
  shield, and an INSTRUCTIONS.md for JLC. Done by a sub-agent.

## 2026-12-14 progress

* Logged; front-panel check handed to a sub-agent; attic move by the lead.

## 2026-12-14 attic move done (lead)

* `git mv` of `mega-kvm-power-main/`, `mega-kvm-power-inputs/`,
  `mega-kvm-power-inputs-lm74700/` to `hardware/mega-kvm-power/attic/`, and
  the round-16 board's outputs (`out/main-*`, `out/mega-kvm-power-main-*`)
  to `attic/out/`. The attic sits inside the power folder because the
  projects share its `lib/` (their lib tables now point at `../../lib`).
* Generators: `gen_main.py`, `gen_inputs.py`, `gen_inputs_lm74700.py` write
  to `attic/` (`kigen.write_project` gained a `libdir` argument);
  `placement.BOARDS` has a `dir` for the legacy boards, used by
  `pcb_build.py`; `build_all.sh` (`LEGACY=1`) and `check_board.sh` read and
  write the legacy boards under `attic/` and skip the JLC export for them.
* Case generator (`config.py`, and the committed `out/parameters.json`):
  outline paths point at the attic. Check: a case build gives byte-identical
  outputs (52 non-PNG files) before and after the move, except the path in
  `parameters.json`.
* Legacy board DRC with schematic parity: identical before and after
  (17 lib_footprint_mismatch, 499 unconnected, as before), so the
  libraries still resolve. The half-board, its fab package and the shield
  are untouched.
* What gets merged to main: everything stays on `feature/foundation` until
  the next hardware-proven bitstream, as usual; the attic just keeps the
  dead boards out of the way.
* Front-panel pre-order check done (sub-agent, branch
  `feature/front-panel-check`): all checks pass, no defects; details in
  0050's 2026-12-14 note. `out/fab/INSTRUCTIONS.md` added (source
  `tools/fab_instructions.md`), `hardware/ORDERING.md` has the front panel
  as optional line item 2b. Switch C136679 is the stock risk (363 at JLC).
