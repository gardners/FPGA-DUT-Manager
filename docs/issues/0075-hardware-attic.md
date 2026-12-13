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
* Front-panel pre-order check done (sub-agent, branch
  `feature/front-panel-check`): all checks pass, no defects; details in
  0050's 2026-12-14 note. `out/fab/INSTRUCTIONS.md` added (source
  `tools/fab_instructions.md`), `hardware/ORDERING.md` has the front panel
  as optional line item 2b. Switch C136679 is the stock risk (363 at JLC).
