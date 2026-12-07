# Documentation index

Start with the **manual** if you want to use or set up a MEGA KVM; start
with the design brief, the ADR index and the handover if you want to work
on it.

## Manual

| Document | What |
|---|---|
| [`manuals/mega-kvm-manual.tex`](manuals/mega-kvm-manual.tex) | **MEGA KVM User and Bring-up Manual** (XeLaTeX). `make manual` at the top level builds `build/manuals/mega-kvm-manual.pdf`; the reference appendices are regenerated from ADR 0005, the dutctl sources and its help text by `scripts/gen_manual_tables.py` |
| [`manuals/QUESTIONS.md`](manuals/QUESTIONS.md) | open questions about facts the manual marks "To be confirmed" |
| [`manuals/NOTICE`](manuals/NOTICE) | typesetting provenance |

## Requirements, decisions and state

| Document | What |
|---|---|
| [`design-brief-v0.5.md`](design-brief-v0.5.md) | original requirements and architecture (draft 0.5) |
| [`adrs/0000-index.md`](adrs/0000-index.md) | Architecture Decision Records |
| [`HANDOVER.md`](HANDOVER.md) | current state of work, bench facts, gotchas (lead session) |
| [`handover-2026-11-25.md`](handover-2026-11-25.md) | the earlier handover |
| [`OWNER-TODO.md`](OWNER-TODO.md) | historical; the owner TODO/STATUS now lives in the private rendezvous repo (issue 0065) |
| [`issues/`](issues/) | work items `NNNN-*.md` with dated progress notes |
| [`../bits/README.md`](../bits/README.md) | hardware-verified (known-good) bitstreams |

## ADRs

| ADR | Topic |
|---|---|
| [0001](adrs/0001-toolchain-and-build.md) | toolchain in `tools/`, Vivado-portable VHDL |
| [0002](adrs/0002-hw-sw-boundary-and-phasing.md) | FPGA as signal router and UDP frame processor; phasing |
| [0003](adrs/0003-board-baseline-mimas-a7-pre-v4.md) | pre-V4 Mimas A7 board facts |
| [0004](adrs/0004-clocking-and-ethernet.md) | clocking and RGMII Ethernet |
| [0005](adrs/0005-wire-protocol-v1.md) | **wire protocol** (ports, heartbeat, management keys, UART, JTAG, raster, thumbnail relay) |
| [0006](adrs/0006-keyboard-mk1-presentation.md) | keyboard: present MK-I to DUTs, host MK-I and MK-II |
| [0007](adrs/0007-chain-link.md) | links between supervisor boards |
| [0008](adrs/0008-connector-allocation.md) | P12/P13 header allocation and cable families |
| [0009](adrs/0009-power-relay-controller.md) | relay controller protocol |
| [0010](adrs/0010-jtag-over-udp.md) | JTAG engine and host XVC proxy |
| [0011](adrs/0011-dut-identity-dip-and-dhcp.md) | DUT identity from DIP switches, MACs, DHCP |
| [0012](adrs/0012-text-fallback-display.md) | text console |
| [0013](adrs/0013-ddr3-frame-store.md) | DDR3 frame store |
| [0014](adrs/0014-keyboard-type3-async.md) | keyboard type 3 and keyboard CPLD JTAG |

## Hardware and cabling

| Document | What |
|---|---|
| [`cabling/dut-cable.md`](cabling/dut-cable.md) | bench jumper-strip harnesses (JTAG/UART, DUT keyboard, physical keyboard, K325T) |
| [`cabling/chain-cable.md`](cabling/chain-cable.md) | chain cable between supervisors (superseded plan, ADR 0007) |
| [`hardware/shield.md`](hardware/shield.md) | MEGA KVM shield and keyboard sub-boards (planned) |
| [`hardware/shield-pinplan.md`](hardware/shield-pinplan.md) | shield v1 pin plan |
| [`hardware/power-board.md`](hardware/power-board.md) | power board (planned) |
| [`hardware/front-panel.md`](hardware/front-panel.md) | front-panel board (planned) |
| [`hardware/case.md`](hardware/case.md) | rack case and shelves (planned) |
| [`hardware/qmtech-k325t.md`](hardware/qmtech-k325t.md) | QMTECH XC7K325T board used as DUT1 |
| [`handover/m65-mimas-a7-jtag.patch`](handover/m65-mimas-a7-jtag.patch) | m65 patch for the Mimas JTAG |
| [`images/`](images/) | screenshots used by the manual |

## Elsewhere in the repository

| Path | What |
|---|---|
| [`../README.md`](../README.md) | project overview, progress, quick start, dutctl summary |
| [`../CLAUDE.md`](../CLAUDE.md) | working notes and conventions for agents |
| [`../tests/netproto.py`](../tests/netproto.py) | reference encoder/decoder of the wire protocol |
| [`../third_party/`](../third_party/) | imported code with provenance |
