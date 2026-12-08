# 0072: MEGA KVM manual (LaTeX)

Status: open (owner request 2026-12-07)
Opened: 2026-12-07

Owner: "manuals: go. But start with the user guide and bench admin /
bring-up guide, and make it one larger manual that basically describes what
it is, explains how to bring up the (later potentially various) hardware
options, how to connect it all up, and how to interact with it via MEGA65
keyboard, and cover all the features."

Plan (lead):
* One manual, `docs/manuals/mega-kvm-manual.tex`. It reuses the layout of
  hewnweb-script's `docs/manuals` (XeLaTeX book, shared header,
  implemented/planned boxes, `make manuals`), with an **LGPL-2.1 notice**
  instead of HewnWeb's confidential/NDA wording, since this repo is LGPL.
* Contents: what it is; hardware options (bench Mimas A7 today, later the
  shield, power board, front panel and case) with bring-up for each;
  connecting DUTs, keyboard, HDMI, network and relays; using it from the
  MEGA65 keyboard (hotkeys, select screen) and from `dutctl`; every feature;
  troubleshooting.
* Generated tables (management keys and heartbeat fields from
  `tests/netproto.py` / ADR 0005, `dutctl` commands from its help text), so
  the manual does not drift from the code.
* Also refresh the README "Progress" section (frozen at 2026-11-25) and add
  a `docs/README.md` index.
* Architecture/protocol reference manual: later.
* Questions for the owner are collected, not asked (owner asleep):
  rendezvous TODO.

## 2026-12-07 progress (sub-agent, branch `feature/manual`)

* `docs/manuals/`: `mega-kvm-manual.tex` + `chapters/` (how to read;
  1 what it is; 2 hardware options; 3 bring-up; 4 cabling; 5 using it from
  the MEGA65 keyboard; 6 features and dutctl; 7 troubleshooting;
  appendices A management keys, B heartbeat fields, C dutctl reference,
  D ports / key names / relay commands / known-good builds, E glossary).
  60 A4 pages, XeLaTeX, no LaTeX errors or overfull boxes. Status boxes:
  proven on hardware / simulated only / planned / to be confirmed /
  warning / on the reference bench. TikZ: system diagram, P12/P13 row
  map, hotkey states; images from docs/images.
* Layout adapted from hewnweb-script docs/manuals (NOTICE keeps the
  provenance); LGPL-2.1-or-later notice page and footer instead of the
  NDA wording; fonts TeX Gyre Heros / DejaVu with fallbacks.
* `scripts/gen_manual_tables.py` (run by `make manual`) writes
  `docs/manuals/generated/` (git-ignored): keys and heartbeat fields and
  ports from ADR 0005 (cross-checked against dutproto.h and netproto.py;
  heartbeat offsets checked contiguous, 236 bytes), dutctl usage from
  side-effect-free help invocations, key names from dutproto.c, relay
  commands from ADR 0009, known-good history from bits/README.md.
* `make manual` -> `build/manuals/mega-kvm-manual.pdf`.
* Open questions (9) in `docs/manuals/QUESTIONS.md`, referenced from the
  manual's "To be confirmed" boxes.
* README Progress refreshed (2026-12-07, known-good 9964d693, hwtest
  69/0); `docs/README.md` documentation index added.
