# Terminal cheat sheet (OSS Flow on Windows)

Open the terminal: desktop shortcut **Verification Terminal**, or **Terminal here** in the OSS Flow window
(Project tab: the project's run folder; Single file tab: the chosen file's folder). The prompt shows `OSS Flow`.
All tools are on PATH in that window only. `make help`, `svrun --help` and `vrun --help` list everything.

```bash
mkdir -p ~/vlsi_work && cd ~/vlsi_work     # your work folder = C:\Users\<you>\vlsi_work (no spaces in names)
gvim file.sv &                             # editor window   (or: vi file.sv   ->  i  type  Esc  :wq)
```

## 0. Short commands

**Files without a Makefile:**

| You want | Verilog `.v` | SystemVerilog `.sv` | UVM |
|---|---|---|---|
| Compile + simulate | `vrun .` | `svrun .` | `uvmrun . -t my_test` |
| Another test or seed, no compile | `vrun . -s +N=5` | `svrun . -s --seed 5` | `uvmrun . -s -t my_test2` |
| Compile only | `vrun . -c` | `svrun . -c` | `uvmrun . -c` |
| Waveform, and open it | `vrun . -w -o` | `svrun . -w -o` | `uvmrun . -t my_test -w -o` |
| Coverage, and open the page | – | `svrun . -C -o` | `uvmrun . -t my_test -C -o` |
| Assertions: waveform + table | – | `svrun . -a -o` | `uvmrun . -t my_test -a -o` |
| Lint | `vrun . -l` | `svrun . -l` | `uvmrun . -l` |
| More or fewer UVM messages | – | – | `-v HIGH`, `-v LOW` |

- `.` = all `.v`/`.sv` files of this folder; interfaces and packages are compiled first. Or name the files:
  `svrun my_if.sv my_pkg.sv top.sv`. A file list works too: `svrun -f files.f`.
- Nothing changed since the last compile? Then it is not compiled again. If you use `-s` after an edit, the command
  says that the **old** program runs.
- `-w` needs no `$dumpfile` in your code. `-w` and `-C` have their own build: use the same letters again with `-s`.
- `-a` writes the waveform `<name>_assert.vcd` with one group for every property: the signals it uses, then its result:
  - PASS: green line, high. FAIL: red line, low. Both at the clock where the check ends.
  - INACTIVE: flat blue line in the middle, nothing was checked at that clock.
  - Without `property` (plain `assert (...)`) the line keeps the last result.

  With `-o` Surfer opens at the first failure. The colours are set by `-o`; when you open the file yourself, use `-a -o`.
  A table with PASS, FAIL and NOT TRIGGERED is printed. Your files are not changed; copies are compiled. An assertion
  without a line is listed with the reason.
- The last line is always `RESULT: ...`; the exit code is 0 only if the run was good.
- `svrun` cannot compile in a folder with a space in its name (GNU make); it says so.
- All options: `vrun --help`, `svrun --help`, `uvmrun --help`.

**A project with a Makefile:** In the project folder or its `sim` folder. `flow` reads the Makefile and calls `make` for you:

| Command | Does |
|---|---|
| `flow` | show the tests of this project and what you can do |
| `flow run` / `flow run my_test` | compile what changed, run one test (`--seed 5`, `-v HIGH`) |
| `flow wave my_test` | the same with a waveform, and open it |
| `flow assert` or `flow assert TEST` | run a test and open the waveform with PASS / FAIL / INACTIVE of every property, print a table (SystemVerilog and UVM) |
| `flow all` | all tests, PASS / FAIL |
| `flow cov`, then `flow open` | all tests with coverage and the report; open the page |
| `flow lint`, `flow synth`, `flow clean` | as `make lint`, `make synth`, `make clean` |

- `flow run -n` only shows the `make` command. A wrong test name is an error, and the tests are listed.
- Lab Makefiles with `run_test`, `run_test1`, ... work too: `flow run 2` is the second test.

## 1. Single files, no Makefile (like `vcs -R` / `qrun`)

The long options of the short commands above:

| Step | Verilog `.v` (Icarus) | SystemVerilog / SVA `.sv` (Verilator) | UVM `.sv` (Verilator + UVM) |
|---|---|---|---|
| Compile | `vrun tb.v --compile` | `svrun tb.sv --compile` | `uvmrun tb.sv --compile` |
| Simulate | `vrun tb.v --sim` | `svrun tb.sv --sim` | `uvmrun tb.sv --sim +UVM_TESTNAME=my_test` |
| Both | `vrun tb.v` | `svrun tb.sv` | `uvmrun tb.sv +UVM_TESTNAME=my_test` |
| Lint (-Wall) | `vrun tb.v --lint` | `svrun tb.sv --lint` | `uvmrun tb.sv --lint` (about 15 s) |
| Waveform | `vrun tb.v --waves` → `surfer tb.vcd &` | `svrun tb.sv --waves` → `surfer tb.vcd &` (or the name in your `$dumpfile`) | same as SV |
| Coverage | not available (Icarus has none) | `svrun tb.sv --cov` → `<name>_cov_report.txt`, `<name>_cov_annot/` | `uvmrun tb.sv --cov` |
| Assertions | immediate `assert` only | concurrent SVA always on; a failure gives `RESULT: FAIL` | same as SV |
| Several files | `vrun dut.v tb.v` | `svrun my_if.sv my_pkg.sv top.sv` (interfaces, packages, top) | same as SV |

Options for all three: `--top NAME`, `-DNAME=VAL`, `-I dir`, and any `+plusarg` (e.g. `+UVM_VERBOSITY=UVM_HIGH`).
Output next to your file: `<name>.log`; build folder `svrun_<name>/` or `<name>.out`.
`NOTHING WAS PRINTED` = you ran a design file alone: run the testbench, or list design + testbench together.

## 2. Design project (`.v`): sim → waves → lint → synth → schematic → FSM → report

```bash
cp -r /examples/design_seq_det . && cd design_seq_det/simdir
```

| Command | Does | Output |
|---|---|---|
| `make sim` | Icarus simulation | `sim_report.txt`, `dump.vcd` |
| `make waves` | sim, then open Surfer | |
| `make lint` | Verilator -Wall on the RTL | `lint_report.txt` (`make open_lint`) |
| `make synth` | Yosys synthesis | `synth_report.txt`, `synth_stat.txt`, `synth_out.v` |
| `make schematic` | RTL + gate schematics | `<top>_rtl.svg`, `<top>_synth.svg` (`make open_schematic`, `make open_synth_schematic`) |
| `make fsm` | FSM state diagram (set `DETECT`) | `<top>_fsm.svg` (`make open_fsm`) |
| `make report` | all of the above | `flow_report.txt` (`make open_report`) |
| `make clean` | delete generated files only | |

Own design: set `TOP`, `TB_TOP`, `DETECT` at the top of the Makefile. One module per file, file named after it.

Design projects made with **New project → Design project (empty)** (Makefile from `/templates/design_project/`)
also have:

| Command | Does | Output |
|---|---|---|
| `make files` | list the files read (subfolders too) and the compile order (packages first) | |
| `make compile` | compile only (Icarus; Verilator when `HDL = systemverilog`) | `compile.log` (SV) |
| `make gls` | synthesize, then simulate the netlist with the testbench | `gls_report.txt`, `gls/dump.vcd` |
| `make cov` | code coverage (Verilator `--coverage`) | `cov_report.txt`, `cov_annot/` |
| `make sim SIM_TIMEOUT=300` | longer simulation time limit (default 120 s) | |

## 3. SV verification project (`.sv` + SVA)

```bash
cp -r /examples/sv_project . && cd sv_project/sim
```

| Command | Does |
|---|---|
| `make lint` | lint RTL + SVA, then the testbench |
| `make build` | **compile** only |
| `make sim TEST=smoke SEED=1` | **simulate** only (no compile) → `logs/smoke.log` |
| `make run TEST=random SEED=3 WAVES=1` | compile + simulate, write `waves_random.vcd` (`WAVE_FMT=fst` for FST) |
| `make waves TEST=random` | open the waveform in Surfer |
| `make regress` | all tests, PASS/FAIL table |
| `make cov` | code + functional coverage → `cov_report.txt`, `cov_annot/`, `cov_covergroup/` |
| `make covhtml` / `make covopen` | HTML report → `cov_html/index.html` (covergroups → coverpoints → bins HIT/MISS, code coverage per line), open in browser |
| `make cov_miss` | only what is not covered: bins, lines, branches, conditions |
| `make synth` | Yosys synthesis of `RTL_TOP` |
| `make clean` | delete generated files only (`rtl/`, `tb/`, `sva/` kept) |

Assertions live in `sva/` and are attached with `bind`; a failing `assert property` is printed in the log and the
test is FAIL. `cover property` hits appear in the coverage report.

## 4. UVM project

```bash
cp -r /examples/uvm_project . && cd uvm_project/sim
```

| Command | Does |
|---|---|
| `make lint` / `make lint_tb` | lint RTL + SVA / the whole UVM testbench |
| `make build` | stage 1: **compile** (after an edit only the changed parts) |
| `make sim TEST=alu_smoke_test` | **simulate** only, seconds |
| `make run TEST=alu_smoke_test` | compile what changed, then simulate |
| `make sim TEST=alu_random_test SEED=7 VERBOSITY=UVM_HIGH` | other test / seed / verbosity, still no compile |
| `make run TEST=alu_random_test SEED=7 WAVES=1` | stage 2: the same with a waveform (it has its own build) |
| `make waves TEST=alu_random_test` | open the waveform |
| `make regress` | all tests, PASS/FAIL table |
| `make cov` / `make covhtml` / `make covopen` | stage 3: compiles with coverage, runs all tests, makes the report |
| `make run FAST=0` | plain Verilator build (4–8 min, about 3.5 GB RAM) |
| `make clean` | delete generated files only |

PASS/FAIL comes from the log: `UVM_ERROR`/`UVM_FATAL` count > 0 means FAIL even if the program exits normally.

## 5. Everyday shell

| Command | Does |
|---|---|
| `pwd`, `ls`, `cd folder`, `cd ..`, `cd ~/vlsi_work` | where am I, list, move |
| `mkdir -p name`, `cp -r src dst`, `mv a b` | make folder, copy, move/rename |
| `cat file`, `less file` (`q` quits), `tail -f logs/smoke.log` | read files |
| `grep -n "UVM_ERROR" logs/*.log` | search in files |
| `clear`, `Ctrl+C` (stop a run), `exit` | clear screen, stop, close |
| `explorer .` | open this folder in Windows Explorer |
