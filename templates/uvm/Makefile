# =============================================================================
#  Makefile for a UVM project with Verilator 5.054 and the patched Verilator UVM library
#  WINDOWS version (MSYS2 UCRT64 terminal). Based on the Ubuntu 24.04 template.
#  Windows changes: UVM built with +define+UVM_NO_DPI (no --vpi, no uvm_dpi.cc),
#  C++ built with -O1, CRLF fix before genhtml, Windows browser open, SURFER setting.
#  Start here:   make help
# =============================================================================
#  Expected project layout (change the paths in "EDIT HERE" if yours differ):
#    <project>/rtl/   design files (*.sv, *.v)
#    <project>/sva/   assertion modules + bind statements (optional)
#    <project>/tb/    *_if.sv interfaces, *_pkg.sv UVM package(s), top module
#    <project>/sim/   this Makefile; all outputs are written here
#  UVM_HOME is set by install.py in ~/.bashrc (open a new terminal after installing).
#  The test must print "TEST PASSED" in report_phase when it passes
#  (see alu_base_test in examples/uvm_project/tb/alu_pkg.sv).
#  The top module must call $dumpfile/$dumpvars when +WAVES is given.
#  THREE STAGES, each with its own build folder, so you wait only for what you use:
#    1. make run TEST=<t>          compile + simulate (no waveform, no coverage): the quickest build
#    2. make run TEST=<t> WAVES=1  the same test with a waveform (use the same SEED)
#    3. make cov                   builds with coverage, runs all TESTS, prints the report
#  The quick compile is done by uvm_fast/uvmfast.py: the UVM library is compiled once per PC (1 to 5 minutes) and
#  shared by all projects and stages; after that only your own files are compiled.
#  FAST=0 uses the plain 'verilator --binary' build instead (several minutes, 3 to 4 GB RAM).
# =============================================================================

# ============================== EDIT HERE ====================================
# 1. Top module (the module that calls run_test())
TOP       := tb_top
# 2. Top design module (used by 'make lint' with -Wall and by 'make synth')
RTL_TOP   := alu
# 3. Source directories (relative to this sim/ folder)
RTL_DIR   := ../rtl
SVA_DIR   := ../sva
TB_DIR    := ../tb
# 4. Source files in compile order: interfaces, then packages, then the top module.
#    Default: tb/*_if.sv, then tb/*_pkg.sv, then the other tb/*.sv files.
#    If one package imports another, list them yourself in the right order, e.g.
#    TB_FILES := $(TB_DIR)/my_if.sv $(TB_DIR)/agent_pkg.sv $(TB_DIR)/env_pkg.sv $(TB_DIR)/tb_top.sv
RTL_FILES := $(wildcard $(RTL_DIR)/*.sv $(RTL_DIR)/*.v)
SVA_FILES := $(wildcard $(SVA_DIR)/*.sv)
TB_IFS    := $(wildcard $(TB_DIR)/*_if.sv)
TB_PKGS   := $(wildcard $(TB_DIR)/*_pkg.sv)
TB_FILES  := $(TB_IFS) $(TB_PKGS) $(filter-out $(TB_IFS) $(TB_PKGS),$(wildcard $(TB_DIR)/*.sv))
# 5. Include folders (for `include) and defines (NAME or NAME=VALUE), space separated
INC_DIRS  := $(RTL_DIR) $(SVA_DIR) $(TB_DIR)
DEFINES   :=
# 6. UVM test classes run by 'make regress' (each is passed as +UVM_TESTNAME=<name>)
TESTS     := alu_smoke_test alu_random_test
# 7. Time unit/precision for files that have no `timescale line
TIMESCALE := 1ns/1ps
# =============================================================================

# Options you can give on the command line, e.g.
#   make run TEST=alu_random_test SEED=7 WAVES=1 VERBOSITY=UVM_HIGH
TEST      ?= $(firstword $(TESTS))
SEED      ?= 1
WAVES     ?= 0
WAVE_FMT  ?= vcd
VERBOSITY ?= UVM_MEDIUM
PLUSARGS  ?=
# parallel C++ compile jobs: auto = chosen from the free RAM (plain build: 1, each job needs up to about 3 GB)
JOBS      ?= auto
# 1 = compile with coverage and save cov/<test>.dat (make cov sets this itself)
COV       ?= 0
# C++ optimization of your own classes: -O0 compiles fastest; for very long simulations try OPT=-O1
OPT       ?= -O0
# your own C/C++ (DPI) files, if any
C_FILES   ?=
# Windows: Surfer program (full path if surfer.exe is not on PATH)
SURFER    ?= surfer.exe

# ----------------------------- internals -------------------------------------
# Windows: the default -Os fails to link with MSYS2 GCC 16.2.0, so build the C++ with -O1
WIN_OPT  := -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O1 OPT_GLOBAL=-O1"
SHELL       := /bin/bash
.SHELLFLAGS := -o pipefail -c
ifeq ($(UVM_HOME),)
 $(if $(filter-out help clean,$(or $(MAKECMDGOALS),help)),$(error UVM_HOME is not set. Open a new terminal after install.py, or: export UVM_HOME=<uvm>/src))
endif
# Windows: Verilator is a native program; give it a Windows-style path (C:/...)
UVM_HOME := $(if $(UVM_HOME),$(shell cygpath -m "$(UVM_HOME)"))
UVM_SRCS := $(UVM_HOME)/uvm_pkg.sv
SRCS     := $(RTL_FILES) $(SVA_FILES) $(TB_FILES)
VINC     := +incdir+$(UVM_HOME) $(addprefix +incdir+,$(INC_DIRS))
# Windows: UVM's C part (uvm_dpi.cc) does not link with MSYS2, so UVM runs without DPI
VDEF     := +define+UVM_NO_DPI $(addprefix +define+,$(DEFINES)) --timescale $(TIMESCALE)
# quick build (uvm_fast folder next to the UVM library); without it, or with FAST=0: plain Verilator build
UVM_FAST ?= $(UVM_HOME)/../../uvm_fast
FAST     ?= $(if $(wildcard $(UVM_FAST)/uvmfast.py),1,0)
# coverage report page (ovf_cov folder next to the UVM library); without it, or with OVF=: plain Verilator reports
OVF      ?= $(wildcard $(UVM_HOME)/../../ovf_cov)
TRACE    := $(if $(filter fst,$(WAVE_FMT)),--trace-fst,--trace)
ifeq ($(FAST),1)
  STAGE  := $(if $(filter 1,$(COV)),cov,$(if $(filter 1,$(WAVES)),waves_$(WAVE_FMT),run))
  OBJ    := obj_fast/$(STAGE)
else
  STAGE  := plain
  OBJ    := obj_dir
endif
SIM      := $(OBJ)/V$(TOP)
COVRUN   := $(filter cov plain,$(STAGE))
WAVEFILE := waves_$(TEST).$(WAVE_FMT)
COV_OFF  := uvm_cov_off.vlt
RUNARGS  := +UVM_TESTNAME=$(TEST) +UVM_VERBOSITY=$(VERBOSITY) +UVM_NO_RELNOTES \
            +verilator+seed+$(SEED) $(if $(COVRUN),+verilator+coverage+file+cov/$(TEST).dat) \
            $(if $(filter 1,$(WAVES)),+WAVES +WAVE_FILE=$(WAVEFILE)) $(PLUSARGS)
PASS_CHK := grep -q "TEST PASSED" logs/$$t.log && grep -q "UVM_ERROR :    0" logs/$$t.log \
            && grep -q "UVM_FATAL :    0" logs/$$t.log && ! grep -qE "%Error|[$$]stop, ignored" logs/$$t.log

# one target after the other, also with 'make -j' (else 'run' could simulate the old program while it compiles)
.NOTPARALLEL:
.PHONY: runsim regress_run help check lint lint_tb build sim run regress cov cov_miss cov_report cov_run covhtml covopen waves gtkwave synth clean

help:
	@echo "Targets:"
	@echo "  make check                 show tool versions, UVM_HOME and the source files found"
	@echo "  make lint                  lint RTL+SVA with -Wall (fast)"
	@echo "  make lint_tb               lint the whole UVM testbench (about 10 s)"
	@echo "  make sim TEST=<name>       simulate only: run the last compile again (no compile)"
	@echo "  make build                 stage 1: compile only (add WAVES=1 or COV=1 for the other stages)"
	@echo "  make run TEST=<test>       stage 1: compile what changed + run one test -> logs/<test>.log"
	@echo "      options: SEED=<n> WAVES=1 WAVE_FMT=vcd|fst VERBOSITY=UVM_LOW|UVM_MEDIUM|UVM_HIGH"
	@echo "      WAVES=1 = stage 2: separate build that saves waves_<test>.vcd/.fst"
	@echo "               PLUSARGS=\"+N=500\""
	@echo "  make regress               run all tests in TESTS, print PASS/FAIL table"
	@echo "  make cov                   stage 3: coverage build, runs all TESTS -> cov_report.txt, cov_annot/, cov_covergroup/"
	@echo "  make cov_report            only the report, from the cov/*.dat files already there"
	@echo "  make cov_miss              only what is not covered (bins, lines, conditions)"
	@echo "  make covhtml               HTML report (covergroups, bins, code)  -> cov_html/index.html"
	@echo "  make covopen               open the HTML coverage report in the browser"
	@echo "  make waves TEST=<test>     open waves_<test>.vcd/.fst in Surfer (run with WAVES=1 first)"
	@echo "  make gtkwave TEST=<test>   same, in GTKWave"
	@echo "  make synth                 Yosys synthesis of RTL_TOP -> synth.log"
	@echo "  make clean                 delete all generated files"
	@echo "Current settings: TOP=$(TOP) RTL_TOP=$(RTL_TOP) TEST=$(TEST) SEED=$(SEED) JOBS=$(JOBS) FAST=$(FAST)"
	@echo "TESTS=\"$(TESTS)\""

check:
	@verilator --version
	@verilator_coverage --version | head -1
	@command -v genhtml >/dev/null && genhtml --version | head -1 || echo "genhtml (lcov): MISSING"
	@command -v yosys >/dev/null && yosys -V || echo "yosys: MISSING"
	@command -v "$(SURFER)" >/dev/null && "$(SURFER)" --version || echo "surfer: MISSING ($(SURFER))"
	@echo "UVM_HOME=$(UVM_HOME)"; test -f $(UVM_SRCS) && echo "UVM library: found" || echo "UVM library: MISSING"
	@echo "Source files in compile order:"; for f in $(SRCS); do echo "  $$f"; done

lint:
	verilator --lint-only -Wall $(addprefix +incdir+,$(INC_DIRS)) $(VDEF) --top-module $(RTL_TOP) \
	  $(RTL_FILES) $(SVA_FILES)
	@echo "LINT PASSED"

lint_tb:
	verilator --lint-only --timing -Wno-lint -Wno-style $(VINC) $(VDEF) --top-module $(TOP) \
	  $(UVM_SRCS) $(SRCS)
	@echo "LINT PASSED"

# The .vlt file switches coverage off for the UVM library, so reports show only your code.
$(COV_OFF):
	@printf '`verilator_config\ncoverage_off -file "%s/*"\n' "$(UVM_HOME)" > $@

ifeq ($(FAST),1)
build:
	@echo "== compile for stage: $(STAGE)"
	@UVM_HOME="$(UVM_HOME)" python3 "$(UVM_FAST)/uvmfast.py" --top $(TOP) --out $(OBJ) --jobs $(JOBS) --opt "$(OPT)" \
	  $(if $(filter 1,$(COV)),--cov,$(if $(filter 1,$(WAVES)),--waves $(WAVE_FMT))) \
	  $(addprefix +incdir+,$(INC_DIRS)) $(VDEF) $(SRCS) $(C_FILES)
else
build: $(COV_OFF)
	verilator --binary --assert --coverage $(TRACE) -Wno-fatal -Wno-lint -Wno-style -j $(patsubst auto,1,$(JOBS)) \
	  $(VINC) $(VDEF) --top-module $(TOP) $(WIN_OPT) $(COV_OFF) $(UVM_SRCS) $(SRCS) $(C_FILES)
endif

# Compile + simulate. 'make build' = compile only, 'make sim' = simulate only (no compile).
# The waveform and coverage programs are separate: 'make sim WAVES=1' or COV=1 brings them up to date first.
run: build runsim

sim: $(if $(filter 1,$(FAST)),$(if $(filter 1,$(WAVES) $(COV)),build)) runsim

# Coverage of an older compile cannot be merged with new results (line numbers change), and a test that stops early
# saves none: older files are moved to cov/old/ first.
runsim:
	@test -e $(SIM).exe -o -e $(SIM) || { echo "Not compiled yet: run 'make build' (Compile) first"; exit 1; }
	@mkdir -p logs cov; exe=$(SIM); [ -e $$exe ] || exe=$(SIM).exe; \
	$(if $(COVRUN),for f in $$(find cov -maxdepth 1 -name '*.dat' \( ! -newer $$exe -o -name '$(TEST).dat' \)); do mkdir -p cov/old; mv -f $$f cov/old/; done)
	$(SIM) $(RUNARGS) 2>&1 | tee logs/$(TEST).log || true
	@t=$(TEST); if $(PASS_CHK); \
	  then echo "== $(TEST): PASS"; else echo "== $(TEST): FAIL (see logs/$(TEST).log)"; exit 1; fi

regress: build regress_run
regress_run:
	@fail=0; for t in $(TESTS); do \
	  if $(MAKE) --no-print-directory runsim TEST=$$t >/dev/null 2>&1; then printf "  %-24s PASS\n" $$t; \
	  else fail=1; printf "  %-24s FAIL  (logs/%s.log)\n" $$t $$t; fi; \
	done; \
	if [ $$fail = 0 ]; then echo "REGRESSION PASSED"; else echo "REGRESSION FAILED"; exit 1; fi

# Stage 3: build with coverage, run every test in TESTS, then make the report.
# (More seeds: 'make run TEST=<t> SEED=<n> COV=1' adds cov/<t>.dat, then 'make cov_report'.)
cov: cov_run
	@$(MAKE) --no-print-directory cov_report
cov_run:
	@echo "== coverage: compiling with coverage and running: $(TESTS)"
	@$(MAKE) --no-print-directory build COV=1 WAVES=0
	@$(MAKE) --no-print-directory regress_run COV=1 WAVES=0 || echo "Some tests failed; the report has only the tests that ended normally."

# Verilator's built-in std package (verilated_std.sv) is removed from the reports,
# so the numbers show only your design and testbench.
cov_report:
	@if ! ls cov/*.dat >/dev/null 2>&1; then \
	  if grep -qs 'Verilog $$finish' logs/*.log; then \
	    echo "The tests were run without coverage. Run 'make cov': it compiles with coverage and runs all tests."; \
	  elif ls logs/*.log >/dev/null 2>&1; then \
	    echo "No coverage was saved. Verilator writes coverage only when a test ends normally (\$$finish);"; \
	    echo "a test that stops with \$$fatal, \$$stop or UVM_FATAL saves none."; \
	    echo "Fix the failing test, or run a passing test, then run 'make cov' again."; \
	  else echo "No coverage files in cov/. Run 'make cov' first."; fi; exit 1; fi
	@for l in logs/*.log; do t=$$(basename $$l .log); [ -e $$l ] && [ ! -e cov/$$t.dat ] || continue; \
	  if grep -q 'Verilog $$finish' $$l; then echo "Note: $$t is not in the numbers: it has no coverage from the current build. Run it again: make cov."; \
	  else echo "Note: $$t is not in the numbers: it did not end normally, so no coverage was saved (see $$l)."; fi; done
	verilator_coverage --write coverage_all.dat cov/*.dat
	grep -v verilated_std.sv coverage_all.dat > coverage.dat
	verilator_coverage --report summary,hier coverage.dat > cov_report.txt
	verilator_coverage --annotate cov_annot coverage.dat > /dev/null
	verilator_coverage --filter-type covergroup --annotate cov_covergroup --annotate-points coverage.dat > /dev/null
ifneq ($(OVF),)
	@sed -n '1,/^Hierarchy/p' cov_report.txt | head -n -1
	@python3 "$(OVF)/ovf_cov.py" report --only functional,cover
	@python3 "$(OVF)/ovf_cov.py" report -o cov_details.txt > /dev/null
	@echo "All details: cov_details.txt | only what is missed: make cov_miss | in the browser: make covhtml covopen"
else
	@sed -n '1,/^Hierarchy/p' cov_report.txt | head -n -1
	@echo "Per-module and per-bin details: cov_report.txt | annotated sources: cov_annot/ | covergroup bins: cov_covergroup/"
endif

cov_miss:
	@test -n "$(OVF)" || { echo "This needs the ovf_cov folder of the OSS Flow (OVF= switches it off)."; exit 1; }
	@python3 "$(OVF)/ovf_cov.py" report --missed

covhtml: $(if $(wildcard cov/*.dat),cov_report,cov)
ifneq ($(OVF),)
	@python3 "$(OVF)/ovf_cov.py" html -o cov_html > /dev/null
else
	verilator_coverage --write-info coverage.info coverage.dat
	sed -i -e 's/\r$$//' -e '/^SF:/s#\\#/#g' coverage.info
	genhtml --quiet coverage.info --output-directory cov_html
endif
	@echo "HTML report: cov_html/index.html  (open with: make covopen)"

covopen:
ifneq ($(OVF),)
	@python3 "$(OVF)/ovf_cov.py" open cov_html
else
	cmd //c start "" "$$(cygpath -w cov_html/index.html)"
endif

waves:
	@test -s $(WAVEFILE) || { echo "No waveform $(WAVEFILE). Make it with: make run TEST=$(TEST) WAVES=1 WAVE_FMT=$(WAVE_FMT)"; exit 1; }
	"$(SURFER)" $(WAVEFILE)

gtkwave:
	@command -v gtkwave >/dev/null || { echo "GTKWave is not installed; use 'make waves' (Surfer)"; exit 1; }
	gtkwave $(WAVEFILE)

synth:
	yosys -p "read_verilog -sv $(RTL_FILES); synth -top $(RTL_TOP); stat" > synth.log
	@grep -A30 "Printing statistics" synth.log | tail -n +2
	@echo "Full log: synth.log"

# Deletes only files and folders this Makefile creates; your sources are not touched.
clean:
	rm -rf obj_dir obj_fast logs cov cov_annot cov_covergroup cov_html coverage.dat coverage_all.dat coverage.info \
	  cov_report.txt cov_details.txt synth.log waves_*.vcd waves_*.fst $(COV_OFF)
