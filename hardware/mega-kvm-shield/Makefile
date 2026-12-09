# MEGA-KVM shield + keyboard sub-board: regenerate schematics/boards from
# scripts/design.py and scripts/geometry.py, run ERC/DRC, export into out/
# and kbd-sub/out/.
KICAD_CLI ?= flatpak run --command=kicad-cli org.kicad.KiCad
KICAD_PY  ?= flatpak run --command=python3 org.kicad.KiCad
PRJ = mega-kvm-shield
KBD = kbd-sub/mega-kvm-kbdsub

.PHONY: all sch pcb erc drc export clean route fab
# Freerouting (pinned in the top-level Makefile: `make -C ../.. tools/dl/...`)
FREEROUTING_JAR ?= $(abspath ../../tools/dl/freerouting/freerouting-2.5.0.jar)
ifeq ($(wildcard $(FREEROUTING_JAR)),)
FREEROUTING_JAR := $(abspath $(shell git rev-parse --git-common-dir 2>/dev/null)/../tools/dl/freerouting/freerouting-2.5.0.jar)
endif
FR_OPTS = --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true \
          --api_server.enabled=false -mp 60 -mt 0
all: sch pcb erc drc export

sch:
	cd scripts && python3 gen_fp.py && python3 gen_sch.py

pcb: sch
	cd scripts && $(KICAD_PY) gen_pcb.py && $(KICAD_PY) gen_kbd_pcb.py

erc:
	$(KICAD_CLI) sch erc --severity-all -o out/erc.rpt $(PRJ).kicad_sch | grep Found || true
	$(KICAD_CLI) sch erc --severity-all -o kbd-sub/out/erc.rpt $(KBD).kicad_sch | grep Found || true

drc:
	$(KICAD_CLI) pcb drc --severity-all -o out/drc.rpt $(PRJ).kicad_pcb | grep Found || true
	$(KICAD_CLI) pcb drc --severity-all -o kbd-sub/out/drc.rpt $(KBD).kicad_pcb | grep Found || true

export:
	$(KICAD_CLI) sch export pdf -o out/$(PRJ)-schematic.pdf $(PRJ).kicad_sch
	$(KICAD_CLI) sch export pdf -o kbd-sub/out/mega-kvm-kbdsub-schematic.pdf $(KBD).kicad_sch
	$(KICAD_CLI) pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet \
	  -l Edge.Cuts,F.SilkS,F.Fab,F.Cu,B.Fab,User.Drawings -o out/$(PRJ)-top.svg $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb render --side top --quality basic -w 1600 -h 2400 -o out/$(PRJ)-top.png $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb render --side bottom --quality basic -w 1600 -h 2400 -o out/$(PRJ)-bottom.png $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb render --side top --rotate '-50,0,-30' --quality basic -w 2400 -h 1600 -o out/$(PRJ)-3d.png $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb render --side top --quality basic -w 1200 -h 1600 -o kbd-sub/out/mega-kvm-kbdsub-top.png $(KBD).kicad_pcb
	$(KICAD_CLI) pcb render --side top --rotate '-50,0,-30' --quality basic -w 1600 -h 1200 -o kbd-sub/out/mega-kvm-kbdsub-3d.png $(KBD).kicad_pcb

# Autoroute both boards (scripts/route.py): boards without stored tracks ->
# DSN (unrouted parts' pins and the User.1 reserved areas taken out) ->
# Freerouting (-mt 0: no optimizer, its multi-threaded pass crashes on the
# shield) -> tracks-shield.json / kbd-sub/tracks-kbd.json -> boards again.
route: sch
	@test -f $(FREEROUTING_JAR) || { echo "no Freerouting jar at $(FREEROUTING_JAR)"; exit 2; }
	mkdir -p route
	cd scripts && NO_TRACKS=1 $(KICAD_PY) gen_pcb.py && NO_TRACKS=1 $(KICAD_PY) gen_kbd_pcb.py
	for b in shield kbd; do \
	  $(KICAD_PY) scripts/route.py export $$b 2>&1 | grep -v -i -E 'gtk|debug:' ; \
	  rm -f route/$$b.ses; \
	  java -jar $(FREEROUTING_JAR) $(FR_OPTS) -de route/$$b.dsn -do route/$$b.ses > route/$$b.log 2>&1; \
	  rm -f hs_err_pid*.log replay_pid*.log core; \
	  grep -A12 'could not be routed' route/$$b.log; \
	  test -s route/$$b.ses || { echo "Freerouting wrote no route/$$b.ses"; exit 1; }; \
	  $(KICAD_PY) scripts/route.py import $$b 2>&1 | grep -v -i -E 'gtk|debug:' ; \
	done
	$(MAKE) pcb erc drc

# JLCPCB fabrication + assembly package for both boards (fab/): Gerbers and
# drill files zipped, BOM and CPL in JLC's column format (scripts/fab.py).
# Nothing is uploaded or ordered.
FAB = fab
SHIELD_LAYERS = F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
KBD_LAYERS = F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
fab:
	rm -rf $(FAB) && mkdir -p $(FAB)/shield-gerber $(FAB)/kbdsub-gerber
	$(KICAD_CLI) pcb export gerbers --no-protel-ext -l $(SHIELD_LAYERS) -o $(FAB)/shield-gerber/ $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o $(FAB)/shield-gerber/ $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb export gerbers --no-protel-ext -l $(KBD_LAYERS) -o $(FAB)/kbdsub-gerber/ $(KBD).kicad_pcb
	$(KICAD_CLI) pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o $(FAB)/kbdsub-gerber/ $(KBD).kicad_pcb
	cd $(FAB)/shield-gerber && zip -q -r ../mega-kvm-shield-gerber.zip .
	cd $(FAB)/kbdsub-gerber && zip -q -r ../mega-kvm-kbdsub-gerber.zip .
	$(KICAD_CLI) pcb export pos --format csv --units mm --side both --exclude-dnp -o $(FAB)/shield-pos.csv $(PRJ).kicad_pcb
	$(KICAD_CLI) pcb export pos --format csv --units mm --side both --exclude-dnp -o $(FAB)/kbdsub-pos.csv $(KBD).kicad_pcb
	python3 scripts/fab.py $(FAB)/shield-pos.csv out/bom-jlcpcb.csv $(FAB) mega-kvm-shield
	python3 scripts/fab.py $(FAB)/kbdsub-pos.csv kbd-sub/out/bom-jlcpcb.csv $(FAB) mega-kvm-kbdsub
	rm -rf $(FAB)/shield-gerber $(FAB)/kbdsub-gerber $(FAB)/*-pos.csv
	cp scripts/fab_instructions.md $(FAB)/INSTRUCTIONS.md
	ls -l $(FAB)

clean:
	rm -f out/*.rpt out/*.pdf out/*.svg out/*.png kbd-sub/out/*.rpt kbd-sub/out/*.pdf kbd-sub/out/*.png
