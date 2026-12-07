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
