#!/bin/sh
# Regenerate the power HALF-BOARD (two identical halves per KVM since 0055
# owner round 17, 2026-12-09) and its outputs: schematic (Python generator) -> ERC -> board (pcbnew Python) -> DRC
# (with schematic parity) -> schematic PDF, BOM and CPL CSVs, 3D renders (PNG), and for the half-board the
# JLC fabrication package (tools/fab.sh -> out/fab/) and per-layer copper plots.
#
# Routing (round 18, 2026-12-09): the half-board's tracks live in mega-kvm-power-half/tracks-half.json
# (written by tools/route.sh, which runs Freerouting and then this script); pcb_build.py adds them to the
# generated board, so regenerating keeps the routing. After a placement or netlist change, run
# tools/route.sh again (DRC below reports what no longer fits).
#
# Legacy, not built by default, kept in attic/ (0075): the round-16 one board
# (attic/mega-kvm-power-main; the case generator still reads its outline until
# the case follows round 17) and the separate input boards (attic/-inputs,
# attic/-inputs-lm74700). LEGACY=1 rebuilds them too; do not order them.
# KiCad 10 runs as a flatpak; override KICAD_CLI / KICAD_PY if it is native.
set -e
cd "$(dirname "$0")/.."
KICAD_CLI=${KICAD_CLI:-"flatpak run --command=kicad-cli org.kicad.KiCad"}
KICAD_PY=${KICAD_PY:-"flatpak run --command=python3 org.kicad.KiCad"}
mkdir -p out

BOARDS=half
python3 tools/gen_footprints.py
$KICAD_PY tools/ring_footprints.py 2>&1 | grep -v -i -E 'gtk|leak' || true
python3 tools/gen_half.py
if [ -n "$LEGACY" ]; then
    python3 tools/gen_main.py
    python3 tools/gen_inputs.py
    python3 tools/gen_inputs_lm74700.py
    BOARDS="half main inputs"
fi
$KICAD_PY tools/pcb_build.py $BOARDS 2>&1 | grep -v -i 'gtk-warning' || true

for b in $BOARDS; do
    p=mega-kvm-power-$b
    d=$p; o=out
    [ "$b" = half ] || { d=attic/$p; o=attic/out; mkdir -p $o; }
    $KICAD_CLI sch erc --severity-all -o $o/$b-erc.rpt $d/$p.kicad_sch >/dev/null
    # --refill-zones --save-board: the fill must see the .kicad_dru rules (per-layer zone_connection of the
    # high-current GND pins), which pcbnew's Python zone filler does not load
    $KICAD_CLI pcb drc --schematic-parity --severity-all --refill-zones --save-board -o $o/$b-drc.rpt $d/$p.kicad_pcb >/dev/null || true
    $KICAD_CLI sch export pdf -o $o/$p-schematic.pdf $d/$p.kicad_sch >/dev/null
    $KICAD_CLI sch export bom -o $o/$p-bom.csv \
        --fields 'Reference,Value,Footprint,LCSC,MPN,${QUANTITY},${DNP}' \
        --labels 'Refs,Value,Footprint,LCSC,MPN,Qty,DNP' \
        --group-by 'Value,Footprint,LCSC,${DNP}' --ref-range-delimiter '' $d/$p.kicad_sch >/dev/null
    # CPL (pick and place): board coordinates in mm, DNP excluded (JLC's own format: jlc_export.py below)
    $KICAD_CLI pcb export pos --format csv --units mm --side both --exclude-dnp \
        -o $o/$p-cpl.csv $d/$p.kicad_pcb >/dev/null
    # JLC assembly BOM / CPL (0055 round 17e)
    if [ "$b" = half ]; then python3 tools/jlc_export.py $b; fi
    $KICAD_CLI pcb render --side top --width 1600 --height 1000 -o $o/$p-top.png $d/$p.kicad_pcb >/dev/null 2>&1 || true
    $KICAD_CLI pcb render --side bottom --width 1600 --height 1000 -o $o/$p-bottom.png $d/$p.kicad_pcb >/dev/null 2>&1 || true
    echo "$b: $(grep 'ERC messages' $o/$b-erc.rpt)"
    grep -E '^\*\* Found' $o/$b-drc.rpt | sed "s/^/$b: /"
done

sh tools/fab.sh >/dev/null

if [ -n "$LEGACY" ]; then
    p=mega-kvm-power-inputs-lm74700
    d=attic/$p
    $KICAD_CLI sch erc --severity-all -o attic/out/inputs-lm74700-erc.rpt $d/$p.kicad_sch >/dev/null
    $KICAD_CLI sch export pdf -o attic/out/$p-schematic.pdf $d/$p.kicad_sch >/dev/null
    echo "inputs-lm74700: $(grep 'ERC messages' attic/out/inputs-lm74700-erc.rpt)"
fi
