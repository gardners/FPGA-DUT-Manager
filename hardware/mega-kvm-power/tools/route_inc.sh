#!/bin/sh
# Incremental Freerouting pass on the stored routing (mega-kvm-power-half/tracks-half.json): the existing wiring
# is fixed, only open connections are routed; then tools/build_all.sh. Usage: tools/route_inc.sh [passes]
set -e
cd "$(dirname "$0")/.."
KICAD_PY=${KICAD_PY:-"flatpak run --command=python3 org.kicad.KiCad"}
PASSES=${1:-30}
JAR=${FREEROUTING_JAR:-$(git rev-parse --git-common-dir)/../tools/dl/freerouting/freerouting-2.5.0.jar}
FR="java -jar $JAR --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true --api_server.enabled=false -mt 0"
filt() { grep -v -i -E 'gtk|leak|debug:|swig' || true; }
test -s route/half-base.json || { echo "run tools/route.sh first (route/half-base.json)"; exit 1; }
$KICAD_PY tools/pcb_build.py half 2>&1 | filt
INCREMENTAL=1 ROUTE_TAG=inc KO_WINDOW=${KO_WINDOW:-2.5} KO_INSET=${KO_INSET:-1.0} $KICAD_PY tools/route.py export half 2>&1 | filt
rm -f route/halfinc.ses
$FR -mp "$PASSES" -de route/halfinc.dsn -do route/halfinc.ses > route/halfinc.log 2>&1 || true
grep -E 'Auto-routing stage completed' route/halfinc.log | cut -c60-220 || true
test -s route/halfinc.ses || { echo "no route/halfinc.ses"; exit 1; }
NO_TRACKS=1 $KICAD_PY tools/pcb_build.py half 2>&1 | filt
ROUTE_TAG=inc $KICAD_PY tools/route.py import half 2>&1 | filt
sh tools/build_all.sh
