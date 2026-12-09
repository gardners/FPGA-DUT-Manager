#!/bin/sh
# Route the power half-board (issue 0055): board without stored tracks -> Specctra DSN (tools/route.py export:
# GND and the high-current pours taken out, keepouts over the pours) -> Freerouting -> SES ->
# mega-kvm-power-half/tracks-half.json -> tools/build_all.sh (board with the tracks, stitching, DRC, outputs).
# Usage: tools/route.sh [passes]   (FREEROUTING_JAR overrides the jar; Java 21+)
set -e
cd "$(dirname "$0")/.."
KICAD_PY=${KICAD_PY:-"flatpak run --command=python3 org.kicad.KiCad"}
PASSES=${1:-100}
JAR=${FREEROUTING_JAR:-$(git rev-parse --git-common-dir)/../tools/dl/freerouting/freerouting-2.5.0.jar}
test -f "$JAR" || { echo "no Freerouting jar at $JAR (make -C ../.. tools/dl/freerouting/...)"; exit 2; }
mkdir -p route
python3 tools/gen_footprints.py >/dev/null
python3 tools/gen_half.py >/dev/null
NO_TRACKS=1 $KICAD_PY tools/pcb_build.py half 2>&1 | grep -v -i -E 'gtk|leak' || true
$KICAD_PY tools/route.py export half 2>&1 | grep -v -i -E 'gtk|leak|debug:' || true
rm -f route/half.ses
java -jar "$JAR" --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true \
    --api_server.enabled=false -mp "$PASSES" -mt "${MT:-0}" -de route/half.dsn -do route/half.ses > route/half.log 2>&1 || true
rm -f hs_err_pid*.log replay_pid*.log
grep -E 'Auto-routing stage completed|Optimization stage completed|could not be routed' route/half.log | cut -c1-200 || true
test -s route/half.ses || { echo "Freerouting wrote no route/half.ses"; exit 1; }
$KICAD_PY tools/route.py import half 2>&1 | grep -v -i -E 'gtk|leak|debug:' || true
sh tools/build_all.sh
