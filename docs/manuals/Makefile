# MEGA KVM manual (issue 0072). Normally run from the top level:
#   make manual        -> build/manuals/mega-kvm-manual.pdf
# This Makefile only typesets; the top-level target first builds dutctl and
# regenerates generated/*.tex with scripts/gen_manual_tables.py.
XELATEX ?= xelatex
OUT     ?= ../../build/manuals
GUIDES   = mega-kvm-manual
SOURCES  = $(wildcard *.tex chapters/*.tex figures/* generated/*.tex ../images/*.png)
COMMIT  ?= unknown
DATE    := $(shell date +%Y-%m-%d)
TEXARGS  = -no-shell-escape -interaction=nonstopmode -halt-on-error -output-directory=$(OUT)
PRE      = \def\kvmgitcommit{$(COMMIT)}\def\kvmbuilddate{$(DATE)}

.PHONY: all clean
all: $(addprefix $(OUT)/,$(addsuffix .pdf,$(GUIDES)))

# Three passes: table of contents, then longtable widths and page references.
$(OUT)/%.pdf: %.tex $(SOURCES)
	@test -f generated/mgmt-keys.tex || { echo "generated/ missing: run 'make manual' at the top level"; exit 1; }
	mkdir -p $(OUT)
	$(XELATEX) $(TEXARGS) -jobname=$* "$(PRE)\input{$<}" > $(OUT)/$*.build.log || { tail -40 $(OUT)/$*.log; exit 1; }
	$(XELATEX) $(TEXARGS) -jobname=$* "$(PRE)\input{$<}" >> $(OUT)/$*.build.log || { tail -40 $(OUT)/$*.log; exit 1; }
	$(XELATEX) $(TEXARGS) -jobname=$* "$(PRE)\input{$<}" >> $(OUT)/$*.build.log || { tail -40 $(OUT)/$*.log; exit 1; }
	@echo "$*: $$(grep -c '^Overfull' $(OUT)/$*.log) overfull box warning(s), $$(grep -c 'LaTeX Warning' $(OUT)/$*.log) LaTeX warning(s) (see $(OUT)/$*.log)"
	@echo "$(OUT)/$*.pdf"

clean:
	rm -rf $(OUT)
