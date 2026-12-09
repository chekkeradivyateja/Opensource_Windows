# =============================================================================
#  DESIGN PROJECT flow for Windows (OSS Flow): Verilog or SystemVerilog
#  compile / sim (Icarus for Verilog, Verilator for SystemVerilog) -> waves (Surfer)
#  -> lint (Verilator) -> synth (Yosys)
#  -> schematic (Yosys + Graphviz) -> FSM diagram (Yosys + Graphviz) -> one report
#  Start here:  make help
# =============================================================================
#  Layout:  <project>/rtl/  design files     <project>/tb/  testbench files
#           <project>/simdir/Makefile (this file); all outputs are written here.
#  Every .v and .sv file in rtl/ and tb/ and their subfolders is read (any file
#  names; .vh/.svh are include files). Files with a package are compiled first.
#  Memory files (.hex .mem .dat .bin) found there are copied here for $readmemh.
#  The OSS Flow launcher finds the modules and their hierarchy and writes TOP and
#  TB_TOP below when you choose the top modules.
#  Waveform: dump.vcd. If no testbench file calls $dumpfile, the Makefile adds
#  a small module (oss_dump.v / oss_dump.sv) that dumps every signal of TB_TOP.
# =============================================================================

# ============================== EDIT HERE ====================================
# 1. Top design module and top testbench module (the launcher sets them)
TOP     ?=
TB_TOP  ?=
# 2. Language of the project: verilog (simulated with Icarus) or systemverilog
#    (simulated with Verilator: packages, structs, classes, randomize, SVA)
HDL     ?= verilog
# 3. Source folders (relative to this simdir/ folder)
RTL_DIR ?= ../rtl
TB_DIR  ?= ../tb
# 4. Simulation passes when the simulator ends without errors. To also require a
#    line from your testbench, write it here, e.g. PASS_TEXT = PASS: all checks passed
PASS_TEXT ?=
#    Simulation time limit in seconds (stops a testbench that never calls $finish)
SIM_TIMEOUT ?= 120
# 5. FSM diagram: encodings of the state(s) where the Moore output is 1, drawn as
#    double circles (names as shown in the diagram, e.g. 100). May stay empty.
DETECT  ?=
# 6. Windows programs (give the full path if one is not on PATH)
SURFER  ?= surfer.exe
DOT     ?= dot.exe
# =============================================================================

SHELL       := /bin/bash
.SHELLFLAGS := -o pipefail -c
OPEN       = cmd //c start "" "$$(cygpath -w $(1))"
# source files: rtl/ and tb/ with their subfolders (not build folders); files with a package first
FIND_SRC   = find $(1) \( -name obj_dir -o -name '.*' -o -name 'svrun_*' \) -prune -o -type f \( $(2) \) -print 2>/dev/null | sort
RTL_ALL   := $(shell $(call FIND_SRC,$(RTL_DIR),-name '*.v' -o -name '*.sv'))
TB_ALL    := $(shell $(call FIND_SRC,$(TB_DIR),-name '*.v' -o -name '*.sv'))
INC_FILES := $(shell $(call FIND_SRC,$(RTL_DIR) $(TB_DIR),-name '*.vh' -o -name '*.svh'))
PKG_FILES := $(if $(RTL_ALL)$(TB_ALL),$(shell grep -lE '^[[:space:]]*package[[:space:]]+[A-Za-z_]' $(RTL_ALL) $(TB_ALL) 2>/dev/null))
RTL_FILES := $(filter $(PKG_FILES),$(RTL_ALL)) $(filter-out $(PKG_FILES),$(RTL_ALL))
TB_FILES  := $(filter $(PKG_FILES),$(TB_ALL)) $(filter-out $(PKG_FILES),$(TB_ALL))
SIM_FILES := $(filter $(PKG_FILES),$(RTL_ALL) $(TB_ALL)) $(filter-out $(PKG_FILES),$(RTL_ALL)) $(filter-out $(PKG_FILES),$(TB_ALL))
RTL_INC    = $(addprefix -I,$(sort $(RTL_DIR) $(patsubst %/,%,$(dir $(RTL_ALL) $(filter $(RTL_DIR)/%,$(INC_FILES))))))
INC_DIRS   = $(addprefix -I,$(sort $(RTL_DIR) $(TB_DIR) $(patsubst %/,%,$(dir $(RTL_ALL) $(TB_ALL) $(INC_FILES)))))
# memory files for $readmemh / $readmemb: copied next to the simulation, which runs in this folder
DATA_FILES := $(shell $(call FIND_SRC,$(RTL_DIR) $(TB_DIR),-name '*.hex' -o -name '*.mem' -o -name '*.dat' -o -name '*.bin'))
IS_SV     := $(filter systemverilog sv SystemVerilog,$(HDL))
YS_SV     := $(if $(IS_SV),-sv,)
# SystemVerilog RTL: sv2v turns it into Verilog first (packages, enums, structs, '{...}), then Yosys reads that
SV2V      := $(shell command -v sv2v 2>/dev/null)
USE_SV2V  := $(and $(IS_SV),$(SV2V))
YS_PREP    = $(if $(USE_SV2V),sv2v $(RTL_INC) $(RTL_FILES) > rtl_sv2v.v || { echo "sv2v could not convert the RTL (messages above)"; exit 1; };)
YS_READ    = read_verilog $(if $(USE_SV2V),rtl_sv2v.v,$(YS_SV) $(RTL_INC) $(RTL_FILES)); hierarchy -check -top $(TOP)
YS_HINT    = $(if $(IS_SV),$(if $(USE_SV2V),echo "Note: the RTL was converted by sv2v into rtl_sv2v.v; Yosys messages give line numbers in that file.";,echo "Note: Yosys reads only part of SystemVerilog (no import in the module header, no '{...} patterns, no classes).";))
# no $dumpfile in the testbench: add oss_dump (dumps every signal of TB_TOP into dump.vcd)
DUMP_MOD  := $(if $(shell grep -l '\$$dumpfile' $(TB_FILES) $(RTL_FILES) /dev/null 2>/dev/null),,oss_dump)
# SystemVerilog: Verilator (--timing: delays and events; z3 for randomize); Verilog: Icarus
VLT_BUILD  = verilator --binary --timing --trace --x-initial-edge --timescale 1ns/1ps -Wno-fatal -Wno-lint -Wno-style \
             -Wno-MULTITOP --top-module $(TB_TOP) -Mdir obj_dir -o sim_vlt $(INC_DIRS) \
             -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O1 OPT_GLOBAL=-O1" $(SIM_FILES) $(if $(DUMP_MOD),oss_dump.sv)
# gate-level simulation: the synthesized netlist (synth_out.v) instead of the RTL, with the same testbench
GLS_FILES := $(filter $(PKG_FILES),$(RTL_ALL) $(TB_ALL)) synth_out.v $(filter-out $(PKG_FILES),$(TB_ALL))
# code coverage (line, toggle, branch; covergroups too): a Verilator build with --coverage, for Verilog and SV
COV_BUILD  = verilator --binary --timing --coverage --x-initial-edge --timescale 1ns/1ps -Wno-fatal -Wno-lint -Wno-style \
             -Wno-MULTITOP --top-module $(TB_TOP) -Mdir obj_cov -o sim_cov $(INC_DIRS) \
             -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O1 OPT_GLOBAL=-O1" $(SIM_FILES)
NEED_TOP   = @test -n "$(TOP)" || { echo "TOP is not set: choose the design top module in the launcher (or write TOP = name in this Makefile)"; exit 1; }
NEED_TB    = @test -n "$(TB_TOP)" || { echo "TB_TOP is not set: choose the testbench top module in the launcher (or write TB_TOP = name in this Makefile)"; exit 1; }

.PHONY: help check files compile all sim waves surfer lint synth schematic fsm report gls cov \
        open_schematic open_synth_schematic open_fsm open_lint open_report clean

help:
	@echo "make files                - list the design and testbench files that are read"
	@echo "make compile              - compile design + testbench (no run): Icarus (Verilog) or Verilator (SystemVerilog)"
	@echo "make sim                  - compile and simulate -> sim_report.txt, dump.vcd"
	@echo "make waves                - run sim, then open dump.vcd in Surfer"
	@echo "make lint                 - Verilator -Wall lint of the design -> lint_report.txt"
	@echo "make synth                - Yosys synthesis -> synth_report.txt, synth_stat.txt, synth_out.v"
	@echo "make schematic            - SVG schematics: TOP_rtl.svg and TOP_synth.svg"
	@echo "make fsm                  - FSM state diagram: TOP_fsm.svg (needs an FSM in TOP)"
	@echo "make gls                  - gate-level simulation: synth_out.v + testbench -> gls_report.txt, gls/dump.vcd"
	@echo "make cov                  - code coverage (Verilator) -> cov_report.txt, cov_annot/ (annotated sources)"
	@echo "make all                  - sim + lint + synth + schematic"
	@echo "make report               - run everything, write ONE report: flow_report.txt"
	@echo "make clean                - delete only the files this Makefile creates"
	@echo "Settings: TOP=$(TOP) TB_TOP=$(TB_TOP) HDL=$(HDL) SIM_TIMEOUT=$(SIM_TIMEOUT) DETECT=\"$(DETECT)\""

check:
	@verilator --version
	@iverilog -V 2>&1 | head -1
	@yosys -V
	@"$(DOT)" -V 2>&1 | head -1

files:
	@echo "Design files    ($(RTL_DIR)):"; for f in $(RTL_FILES); do echo "  $$f"; done
	@echo "Testbench files ($(TB_DIR)):"; for f in $(TB_FILES); do echo "  $$f"; done
	@echo "Compile order (packages first):"; for f in $(SIM_FILES); do echo "  $$f"; done
	@test -z "$(DATA_FILES)" || { echo "Memory files (copied here for \$$readmem):"; for f in $(DATA_FILES); do echo "  $$f"; done; }
	@echo "TOP=$(TOP)  TB_TOP=$(TB_TOP)  HDL=$(HDL)"

all: sim lint synth schematic

# Verilog: Icarus (-g2012; -s: the simulation tops, testbench and oss_dump if needed)
# SystemVerilog: Verilator; oss_dump.sv is bound into TB_TOP
compile:
	$(NEED_TB)
	@test -n "$(strip $(SIM_FILES))" || { echo "No .v / .sv files in $(RTL_DIR) or $(TB_DIR)"; exit 1; }
	$(if $(DATA_FILES),@cp -f $(DATA_FILES) . && echo "Copied memory files for \$$readmem: $(notdir $(DATA_FILES))")
ifeq ($(IS_SV),)
	$(if $(DUMP_MOD),@printf '%s\n' '// made by the Makefile: dumps every signal of $(TB_TOP) into dump.vcd' \
	  'module oss_dump;' '  initial begin' '    $$dumpfile("dump.vcd");' '    $$dumpvars(0, $(TB_TOP));' '  end' 'endmodule' > oss_dump.v)
	iverilog -g2012 $(INC_DIRS) -s $(TB_TOP) $(if $(DUMP_MOD),-s oss_dump) -o sim.out $(SIM_FILES) $(if $(DUMP_MOD),oss_dump.v)
	@echo "Compiled: sim.out (design + testbench, no errors)"
else
	$(if $(DUMP_MOD),@printf '%s\n' '// made by the Makefile: dumps every signal of $(TB_TOP) into dump.vcd' \
	  'module oss_dump;' '  initial begin' '    $$dumpfile("dump.vcd");' '    $$dumpvars;' '  end' 'endmodule' \
	  'bind $(TB_TOP) oss_dump oss_dump_i();' > oss_dump.sv)
	$(VLT_BUILD) > compile.log 2>&1 || { grep -E '%(Error|Warning)' compile.log | head -40; echo "COMPILE FAILED: see compile.log"; exit 1; }
	@grep -E '%Warning' compile.log | head -20 || true
	@echo "Compiled: obj_dir/sim_vlt.exe with Verilator (design + testbench, no errors)"
endif

SIM_RUN = $(if $(IS_SV),./obj_dir/sim_vlt,vvp -n sim.out)
sim: compile
	@echo "$(SIM_RUN)   (time limit $(SIM_TIMEOUT) s)"
	@timeout $(SIM_TIMEOUT) $(SIM_RUN) 2>&1 | tee sim_report.txt; rc=$${PIPESTATUS[0]}; \
	if [ $$rc -eq 124 ]; then echo "SIMULATION STOPPED after $(SIM_TIMEOUT) s: does the testbench call \$$finish? (time limit: SIM_TIMEOUT in the Makefile)"; exit 1; fi; \
	if [ $$rc -ne 0 ]; then echo "SIMULATION FAILED: the simulator exited with $$rc (see sim_report.txt)"; exit 1; fi
	@! grep -qE '^(ERROR|FATAL|%Error|%Fatal)' sim_report.txt || { echo "SIMULATION FAILED: errors in sim_report.txt"; exit 1; }
	@test -z "$(PASS_TEXT)" || grep -qF "$(PASS_TEXT)" sim_report.txt || { echo "SIMULATION FAILED: \"$(PASS_TEXT)\" not printed"; exit 1; }
	@echo "Simulation finished without errors (waveform: dump.vcd)"

# Gate-level simulation: Synthesize first, then the netlist runs with the testbench (in gls/, so the RTL
# waveform dump.vcd stays). Same simulator as 'sim'. Delays in the netlist: none (zero-delay gates).
gls: synth
	$(NEED_TB)
	@mkdir -p gls
	$(if $(DATA_FILES),@cp -f $(DATA_FILES) gls/)
ifeq ($(IS_SV),)
	$(if $(DUMP_MOD),@printf '%s\n' 'module oss_dump;' '  initial begin' '    $$dumpfile("dump.vcd");' '    $$dumpvars(0, $(TB_TOP));' '  end' 'endmodule' > oss_dump.v)
	iverilog -g2012 $(INC_DIRS) -s $(TB_TOP) $(if $(DUMP_MOD),-s oss_dump) -o gls.out $(GLS_FILES) $(if $(DUMP_MOD),oss_dump.v)
	@echo "Compiled: gls.out (netlist synth_out.v + testbench)"
	@cd gls && timeout $(SIM_TIMEOUT) vvp -n ../gls.out 2>&1 | tee ../gls_report.txt; rc=$${PIPESTATUS[0]}; \
	if [ $$rc -eq 124 ]; then echo "GATE-LEVEL SIMULATION STOPPED after $(SIM_TIMEOUT) s"; exit 1; fi; \
	if [ $$rc -ne 0 ]; then echo "GATE-LEVEL SIMULATION FAILED (exit $$rc)"; exit 1; fi
else
	$(if $(DUMP_MOD),@printf '%s\n' 'module oss_dump;' '  initial begin' '    $$dumpfile("dump.vcd");' '    $$dumpvars;' '  end' 'endmodule' \
	  'bind $(TB_TOP) oss_dump oss_dump_i();' > oss_dump.sv)
	verilator --binary --timing --trace --x-initial-edge --timescale 1ns/1ps -Wno-fatal -Wno-lint -Wno-style -Wno-MULTITOP \
	  --top-module $(TB_TOP) -Mdir obj_gls -o sim_gls $(INC_DIRS) -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O1 OPT_GLOBAL=-O1" \
	  $(GLS_FILES) $(if $(DUMP_MOD),oss_dump.sv) > gls_compile.log 2>&1 \
	  || { grep -E '%(Error|Warning)' gls_compile.log | head -40; echo "GATE-LEVEL COMPILE FAILED: see gls_compile.log"; exit 1; }
	@echo "Compiled: obj_gls/sim_gls.exe (netlist synth_out.v + testbench)"
	@cd gls && timeout $(SIM_TIMEOUT) ../obj_gls/sim_gls 2>&1 | tee ../gls_report.txt; rc=$${PIPESTATUS[0]}; \
	if [ $$rc -eq 124 ]; then echo "GATE-LEVEL SIMULATION STOPPED after $(SIM_TIMEOUT) s"; exit 1; fi; \
	if [ $$rc -ne 0 ]; then echo "GATE-LEVEL SIMULATION FAILED (exit $$rc)"; exit 1; fi
endif
	@! grep -qE '^(ERROR|FATAL|%Error|%Fatal)' gls_report.txt || { echo "GATE-LEVEL SIMULATION FAILED: errors in gls_report.txt"; exit 1; }
	@test -z "$(PASS_TEXT)" || grep -qF "$(PASS_TEXT)" gls_report.txt || { echo "GATE-LEVEL SIMULATION FAILED: \"$(PASS_TEXT)\" not printed"; exit 1; }
	@echo "Gate-level simulation finished without errors (waveform: gls/dump.vcd). Compare it with the RTL run (sim_report.txt)."

# Code coverage: Verilator builds with --coverage and runs the testbench once. Coverage is saved only when
# the simulation ends normally ($$finish), not after $$fatal or a failed assertion.
cov:
	$(NEED_TB)
	@test -n "$(strip $(SIM_FILES))" || { echo "No .v / .sv files in $(RTL_DIR) or $(TB_DIR)"; exit 1; }
	$(if $(DATA_FILES),@cp -f $(DATA_FILES) .)
	@rm -f coverage_all.dat coverage.dat
	$(COV_BUILD) > cov_compile.log 2>&1 || { grep -E '%(Error|Warning)' cov_compile.log | head -40; echo "COVERAGE BUILD FAILED: see cov_compile.log"; exit 1; }
	@timeout $(SIM_TIMEOUT) ./obj_cov/sim_cov +verilator+coverage+file+coverage_all.dat > cov_sim.txt 2>&1; rc=$$?; \
	tail -3 cov_sim.txt; \
	if [ ! -s coverage_all.dat ]; then \
	  if [ $$rc -eq 124 ]; then echo "No coverage: the simulation was stopped after $(SIM_TIMEOUT) s (does the testbench call \$$finish?)"; \
	  else echo "No coverage was saved: the simulation did not end normally (\$$fatal, a failed assertion, or an error; see cov_sim.txt)."; fi; exit 1; fi
	@grep -v verilated_std.sv coverage_all.dat > coverage.dat
	@verilator_coverage --report summary,hier coverage.dat > cov_report.txt
	@sed -n '1,/^Hierarchy/p' cov_report.txt | head -n -1
	@rm -rf cov_annot; verilator_coverage --annotate cov_annot coverage.dat > /dev/null
	@echo "Per-module details: cov_report.txt | annotated sources (lines marked %000000 were never run): cov_annot/"

waves surfer: sim
	"$(SURFER)" dump.vcd

# Keeps Verilator's real exit code: make stops when lint finds warnings or errors
lint:
	$(NEED_TOP)
	@verilator --lint-only -Wall -Wno-DECLFILENAME --top-module $(TOP) $(RTL_INC) $(RTL_FILES) > lint_report.txt 2>&1; rc=$$?; \
	if [ $$rc -eq 0 ]; then echo "Lint passed: no warnings or errors" >> lint_report.txt; \
	else echo "Lint FAILED: warnings/errors found (verilator exit $$rc)" >> lint_report.txt; fi; \
	cat lint_report.txt; exit $$rc

synth:
	$(NEED_TOP)
	@$(YS_PREP) yosys -q -l synth_report.txt -p "$(YS_READ); synth -top $(TOP); tee -o synth_stat.txt stat; write_verilog -noattr synth_out.v" \
	  || { $(YS_HINT) exit 1; }
	@cat synth_stat.txt

$(TOP)_rtl.svg: $(RTL_FILES)
	$(NEED_TOP)
	@$(YS_PREP) yosys -q -p "$(YS_READ); prep -top $(TOP); show -format dot -prefix $(TOP)_rtl $(TOP)" \
	  || { echo "No schematic: Yosys found nothing to draw in $(TOP) (a module without logic yet?), or see the messages above"; exit 1; }
	"$(DOT)" -Tsvg $(TOP)_rtl.dot -o $@

$(TOP)_synth.svg: $(RTL_FILES)
	$(NEED_TOP)
	@$(YS_PREP) yosys -q -p "$(YS_READ); synth -top $(TOP); show -format dot -prefix $(TOP)_synth $(TOP)" \
	  || { echo "No schematic: Yosys found nothing to draw in $(TOP) (a module without logic yet?), or see the messages above"; exit 1; }
	"$(DOT)" -Tsvg $(TOP)_synth.dot -o $@

schematic: $(TOP)_rtl.svg $(TOP)_synth.svg
	@echo "Created $(TOP)_rtl.svg and $(TOP)_synth.svg"

# State diagram: Yosys extracts the FSM, awk turns the transition table into a graph,
# Graphviz draws it. Arrows show the inputs; DETECT states are double circles.
fsm:
	$(NEED_TOP)
	@if [ -f $(TOP).kiss2 ]; then mv -f $(TOP).kiss2 $(TOP).kiss2.old; fi
	@$(YS_PREP) yosys -q -l fsm_report.txt -p "$(YS_READ); proc; opt_expr; opt_clean; fsm_detect; fsm_extract; fsm_opt; fsm_info; fsm_export -origenc -o $(TOP).kiss2" \
	  || { $(YS_HINT) exit 1; }
	@test -s $(TOP).kiss2 || { echo "No FSM found in $(TOP) (see fsm_report.txt)"; exit 1; }
	@( echo "digraph fsm {"; echo "  rankdir=LR;"; \
	  awk -v det="$(DETECT)" 'BEGIN{n=split(det,d," ");for(i=1;i<=n;i++)D[d[i]]=1} /^\./{next} NF==4{print "  \"" $$2 "\" -> \"" $$3 "\" [label=\"" $$1 "\"];"; S[$$2]; S[$$3]} END{for(k in S) print "  \"" k "\" [shape=" ((k in D)?"doublecircle":"circle") "];"}' $(TOP).kiss2; \
	  echo "}" ) > $(TOP)_fsm.dot
	"$(DOT)" -Tsvg $(TOP)_fsm.dot -o $(TOP)_fsm.svg
	@echo "Created $(TOP)_fsm.svg ($$(grep -c '^[01-]' $(TOP).kiss2) transitions; details in fsm_report.txt)"

# Runs every step (also after a failure), then writes ONE report; exits 1 if any step FAILED
report:
	$(NEED_TOP)
	$(NEED_TB)
	-@$(MAKE) --no-print-directory -k all fsm > flow_run.txt 2>&1
	@{ \
	echo "=================================================="; \
	echo " DESIGN FLOW REPORT  -  design: $(TOP)   testbench: $(TB_TOP)"; \
	echo " Generated: $$(date)"; \
	echo "=================================================="; \
	echo; echo "SUMMARY"; echo "-------"; \
	if grep -q "Simulation finished without errors" flow_run.txt 2>/dev/null; then echo "Simulation  : PASSED"; else echo "Simulation  : FAILED - see sim_report.txt / flow_run.txt"; fi; \
	if grep -q "Lint passed" lint_report.txt 2>/dev/null; then echo "Lint        : PASSED (no warnings or errors)"; else echo "Lint        : FAILED - see lint_report.txt"; fi; \
	if grep -q "End of script" synth_report.txt 2>/dev/null; then echo "Synthesis   : completed"; else echo "Synthesis   : FAILED - see synth_report.txt"; fi; \
	if [ -s $(TOP)_rtl.svg ] && [ -s $(TOP)_synth.svg ]; then echo "Schematic   : created"; else echo "Schematic   : FAILED - see flow_run.txt"; fi; \
	if [ -s $(TOP)_fsm.svg ]; then echo "FSM diagram : created"; else echo "FSM diagram : none (no FSM found in $(TOP))"; fi; \
	echo; echo "1. TOOL VERSIONS"; echo "----------------"; \
	echo "Verilator      : $$(verilator --version 2>&1 | head -1)"; \
	echo "Icarus Verilog : $$(iverilog -V 2>&1 | head -1)"; \
	echo "Simulator      : $(if $(IS_SV),Verilator (SystemVerilog project),Icarus Verilog (Verilog project))"; \
	echo "Yosys          : $$(yosys -V 2>&1 | head -1)"; \
	echo "Graphviz (dot) : $$("$(DOT)" -V 2>&1 | head -1)"; \
	echo; echo "2. FILES"; echo "--------"; \
	for f in $(SIM_FILES); do echo "  $$f"; done; \
	echo; echo "3. LINT REPORT (Verilator)"; echo "--------------------------"; cat lint_report.txt 2>/dev/null; \
	echo; echo "4. SIMULATION ($(if $(IS_SV),Verilator,Icarus Verilog), last lines)"; echo "------------------------------------------"; tail -5 sim_report.txt 2>/dev/null; \
	echo "Waveform file: dump.vcd (open with: make waves)"; \
	echo; echo "5. SYNTHESIS STATISTICS (Yosys)"; echo "-------------------------------"; cat synth_stat.txt 2>/dev/null; \
	echo "Full synthesis log: synth_report.txt"; \
	echo; echo "6. GENERATED FILES"; echo "------------------"; \
	for f in sim_report.txt dump.vcd lint_report.txt synth_report.txt synth_out.v $(TOP)_rtl.svg $(TOP)_synth.svg $(TOP)_fsm.svg; do \
	  if [ -f "$$f" ]; then echo "  [x] $$f"; else echo "  [ ] $$f (missing)"; fi; \
	done; \
	} > flow_report.txt
	@cat flow_report.txt
	@echo; echo "Report saved to flow_report.txt"
	@! grep -q "FAILED" flow_report.txt

open_schematic: $(TOP)_rtl.svg
	$(call OPEN,$(TOP)_rtl.svg)

open_synth_schematic: $(TOP)_synth.svg
	$(call OPEN,$(TOP)_synth.svg)

open_fsm: fsm
	$(call OPEN,$(TOP)_fsm.svg)

open_lint:
	-@$(MAKE) --no-print-directory lint
	$(call OPEN,lint_report.txt)

open_report:
	-@$(MAKE) --no-print-directory report
	$(call OPEN,flow_report.txt)

# Deletes only files this Makefile creates; your sources are not touched.
clean:
	rm -rf obj_dir obj_gls obj_cov gls cov_annot
	rm -f $(notdir $(DATA_FILES))
	rm -f sim.out compile.log dump.vcd sim_report.txt lint_report.txt synth_report.txt synth_stat.txt synth_out.v oss_dump.v oss_dump.sv rtl_sv2v.v \
	  gls.out gls_report.txt gls_compile.log coverage_all.dat coverage.dat cov_report.txt cov_compile.log cov_sim.txt \
	  *_rtl.dot *_rtl.svg *_synth.dot *_synth.svg fsm_report.txt *.kiss2 *.kiss2.old *_fsm.dot *_fsm.svg \
	  flow_run.txt flow_report.txt
