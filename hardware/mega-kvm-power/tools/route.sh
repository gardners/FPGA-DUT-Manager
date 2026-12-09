#!/bin/sh
# Route the power half-board (issue 0055): board without stored tracks -> Specctra DSN (tools/route.py export:
# GND and the high-current pours taken out, keepouts over the pours) -> Freerouting -> SES ->
# mega-kvm-power-half/tracks-half.json; then a second, incremental Freerouting run on the routed board (its
# wiring fixed) for whatever the first left open; then tools/build_all.sh (board with the tracks, GND
# stitching, ERC/DRC, outputs, JLC package).
# Usage: tools/route.sh [passes] [incremental passes]   (FREEROUTING_JAR overrides the jar; Java 21+)
set -e
cd "$(dirname "$0")/.."
KICAD_PY=${KICAD_PY:-"flatpak run --command=python3 org.kicad.KiCad"}
PASSES=${1:-50}
PASSES2=${2:-30}
JAR=${FREEROUTING_JAR:-$(git rev-parse --git-common-dir)/../tools/dl/freerouting/freerouting-2.5.0.jar}
test -f "$JAR" || { echo "no Freerouting jar at $JAR (make -C ../.. tools/dl/freerouting/...)"; exit 2; }
FR="java -jar $JAR --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true --api_server.enabled=false -mt 0"
filt() { grep -v -i -E 'gtk|leak|debug:|swig' || true; }
mkdir -p route
python3 tools/gen_footprints.py >/dev/null
python3 tools/gen_half.py >/dev/null
rm -f mega-kvm-power-half/tracks-half.json
NO_TRACKS=1 $KICAD_PY tools/pcb_build.py half 2>&1 | filt
$KICAD_PY tools/route.py export half 2>&1 | filt
rm -f route/half.ses
$FR -mp "$PASSES" -de route/half.dsn -do route/half.ses > route/half.log 2>&1 || true
grep -E 'Auto-routing stage completed' route/half.log | cut -c60-220 || true
test -s route/half.ses || { echo "Freerouting wrote no route/half.ses"; exit 1; }
$KICAD_PY tools/route.py import half 2>&1 | filt
# incremental pass: the first routing fixed, only the open connections routed
$KICAD_PY tools/pcb_build.py half 2>&1 | filt
INCREMENTAL=1 ROUTE_TAG=inc KO_WINDOW=2.5 KO_INSET=1.0 $KICAD_PY tools/route.py export half 2>&1 | filt
rm -f route/halfinc.ses
$FR -mp "$PASSES2" -de route/halfinc.dsn -do route/halfinc.ses > route/halfinc.log 2>&1 || true
grep -E 'Auto-routing stage completed' route/halfinc.log | cut -c60-220 || true
if [ -s route/halfinc.ses ]; then
    NO_TRACKS=1 $KICAD_PY tools/pcb_build.py half 2>&1 | filt     # the import starts from the unrouted board
    ROUTE_TAG=inc $KICAD_PY tools/route.py import half 2>&1 | filt
fi
sh tools/build_all.sh
