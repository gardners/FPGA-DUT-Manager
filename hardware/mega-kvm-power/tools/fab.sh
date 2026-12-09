#!/bin/sh
# JLCPCB fabrication package for the power half-board (issue 0055): Gerbers + Excellon drill (zipped), the JLC
# SMD BOM and CPL (tools/jlc_export.py, written by build_all.sh), the hand-fitted THT BOM and a README with the
# order options, into out/fab/. Also copper-only PNG plots per layer for review (out/). Nothing is uploaded.
# Run after tools/build_all.sh (or tools/route.sh, which ends with it).
set -e
cd "$(dirname "$0")/.."
KICAD_CLI=${KICAD_CLI:-"flatpak run --command=kicad-cli org.kicad.KiCad"}
P=mega-kvm-power-half
PCB=$P/$P.kicad_pcb
FAB=out/fab
rm -rf $FAB && mkdir -p $FAB/gerber
$KICAD_CLI pcb export gerbers --no-protel-ext \
    -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts -o $FAB/gerber/ $PCB >/dev/null
$KICAD_CLI pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 \
    -o $FAB/gerber/ $PCB >/dev/null
(cd $FAB/gerber && zip -q -r ../$P-gerber.zip .)
cp $FAB/gerber/*.drl $FAB/
rm -rf $FAB/gerber
cp out/$P-jlc-bom.csv out/$P-jlc-cpl.csv out/$P-tht-bom.csv $FAB/
cp tools/fab_readme.md $FAB/README.md
cp tools/fab_instructions.md $FAB/INSTRUCTIONS.md
# review plots: copper per layer (with the outline), PNG
for l in F.Cu In1.Cu In2.Cu B.Cu; do
    n=$(echo $l | tr 'A-Z.' 'a-z-')
    $KICAD_CLI pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet --black-and-white \
        -l $l,Edge.Cuts -o out/$P-$n.svg $PCB >/dev/null
    convert -density 400 -background white -flatten out/$P-$n.svg out/$P-$n.png 2>/dev/null
    rm -f out/$P-$n.svg
done
ls -l $FAB out/$P-*-cu.png
