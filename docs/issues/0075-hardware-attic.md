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

## 2026-12-19 draft rotation-corrected CPL for the power half-board (lead)

Owner (2026-12-14) saw "lots of things 90 degrees out" in JLC's placement
preview for the power half-board. Cause: `tools/jlc_export.py` passes
KiCad's rotations through (`ROT_OFFSET` empty), unlike the shield/kbdsub
(`scripts/fab.py` ROT) and front panel (`tools/jlc_fab.py` ROTATION_FIX),
which already correct.

* `hardware/tools/jlc_rotfix.py`: applies the default correction table of
  the kicad-jlcpcb-tools plugin (matthewlai/JLCKicadTools
  `cpl_rotations_db.csv`, fetched 2026-12-19), added to KiCad's rotation mod
  360 as the plugin does.
* Draft output, beside the unchanged original:
  `mega-kvm-power/out/fab/mega-kvm-power-half-jlc-cpl-rotfix.csv`.
  Corrected: C1/C2 +180, U11 U13 U12 U50 +270, U30-U33 +180, U10 +180,
  SOT-23 Q30-Q33 Q509-Q511 and U20 -90.
  Not in the table (look at them in the preview): the VQFN-HR eFuses/bucks
  U1-U4 U9 U61 U62 U65 U66 U71 U72, TDSON-8 Q501-Q508, MSOP U14 U15 U18 U19,
  diodes/LEDs, L61/L62.
* Not adopted into `jlc_export.py` (and `fab.sh` regenerates `out/fab/`
  without it) until the owner has compared it in JLC's preview.
* Seen on the way: the shield's table has SOT-23 +180, the plugin's table
  -90; one of them is wrong for the shield's Q1-Q6. Check in the preview.

## 2026-12-19 rotation check sheet (lead)

* Correction: the -rotfix CPL changes **19** parts, not 25 as first
  reported (2+1+1+4+7+1+1+1+1; a counting slip, no part was meant to get 0).
* Tried to settle each remaining part against JLC's own drawings (EasyEDA
  footprints by LCSC number): blocked (CloudFront 403 from here; a second
  route refused by the session's permission classifier). Not pursued.
* Instead `docs/hardware/jlc-rotation-check.md`: for every polarised or
  pin-1 part on the power board (and shield Q1-Q6), where pin 1 / + /
  cathode must sit in JLC's top view, from pcbnew, with the nearest part.
