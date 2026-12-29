# v0.6.0: pilot release 6 (Windows 10/11, 64-bit)

Same tools as v0.5.0. This release makes UVM much faster and smaller, adds short commands for every step, shows
assertion results in the waveform, and has a new coverage report page. You still do not need Linux, WSL, MSYS2 or
admin rights.

## Download

- `install_oss_flow.cmd`: one-click installer. It downloads the ZIP, checks it, installs to `C:\oss_flow_bundle`,
  creates the shortcuts and runs a self-test. An existing installation is moved aside first, not deleted.
- `oss_flow_windows_v0.6.0.zip`: all tools (about 1.4 GB after unzipping)
- `oss_flow_windows_v0.6.0.zip.sha256`: checksum. Compare it before unzipping by hand (see docs/INSTALL.md).

Direct link to the installer (no need to open this page):
<https://github.com/chekkeradivyateja/Opensource_Windows/releases/download/v0.6.0/install_oss_flow.cmd>

**Classroom / no internet:** put `install_oss_flow.cmd` and `oss_flow_windows_v0.6.0.zip` in the same shared
folder or on a USB stick. Double-clicking the installer there uses that ZIP (after checking its SHA-256) and
downloads nothing.

## What is new

**Quick UVM build**
- The UVM library comes ready-compiled, so only your testbench is compiled. Measured on the test PC
  (`examples/uvm_project`): first build 4:28 min -> **21 s**, peak RAM 3.1 GB -> **0.7 GB**, build folder 891 MB -> 59 MB.
  After an edit in one class: 15 s. Another test or seed without an edit starts at once.
- Constraints are solved inside the simulation when possible: 12,000 transactions with a `dist` constraint
  63.6 s -> 1.4 to 2.5 s. The same seed gives other random values than before.
- `FAST=0` gives the plain Verilator build. Details: `uvm_fast/README.md`.

**Short commands** in the Verification Terminal (all of them: `docs/TERMINAL_CHEATSHEET.md`)

| Command | What it does |
|---|---|
| `vrun tb.v design.v` | compile and simulate Verilog (Icarus) |
| `svrun fifo.sv tb.sv` | compile and simulate SystemVerilog (Verilator) |
| `uvmrun . -t my_test` | compile and run a UVM test |
| `flow run`, `flow wave`, `flow all`, `flow cov`, `flow lint` | the same steps for a project with a Makefile |

- `-w` makes a waveform, `-C` a coverage report, `-a` assertion results, `-o` opens the result. A file, several files or
  a folder can be given; packages are compiled first.
- `uvmrun` now says FAIL when the log has a `UVM_ERROR` or `UVM_FATAL`.

**Assertion results in the waveform**
- `svrun FILES -a -o`, `uvmrun ... -a -o`, or `flow assert` in a project with a Makefile. Every property gets a group with the
  signals it uses and a result line: PASS (green, high), FAIL (red, low), INACTIVE (blue, middle), and a table is printed.
- In the OSS Flow window: the **Assertions** button. The Waveform tab shows the result as a word at the cursor.

**Coverage report page**
- One HTML page with code coverage, covergroups and assertions, and the lines that were missed (`make covhtml`, `flow cov`).

**The OSS Flow window**
- **Browse folder** and **Browse files** open any folder or Verilog/SystemVerilog file. A Makefile is no longer needed:
  Compile, Simulate, Waveform, Lint, Coverage and Assertions work on the files.

## Upgrading from v0.5.0

Run the new `install_oss_flow.cmd`. Your old folder is moved to a backup name; your projects in
`C:\Users\<you>\vlsi_work` are not touched. The shortcuts and the taskbar pin keep working.
Projects made before v0.6.0 keep their old Makefile, so a UVM project made before still uses the slow build. Make a new
project and add your files to get the quick build. `uvmrun` and `flow assert` use the quick build in every project.

## Tested

On the same Windows 11 PC (7.7 GB RAM), in a copy installed from the release ZIP with the installer (ZIP in the same folder, no
download): the tests of the short commands including UVM, the real-click test of the OSS Flow window, the self-test of the window with UVM,
and all example projects. Assertion results were compared clock by clock with a separate model for 25 kinds of properties, and
tried in SystemVerilog and UVM lab projects. The details are in docs/TESTED.md.

## Known limits

- Pilot: not yet tested on other laptops, Windows 10, managed (Device Guard) PCs, or paths with spaces.
- Assertions: a property written with `if` or `case`, and assertions inside a class, get no line in the waveform; the table
  names them with the reason.
- The waveform of a Makefile (`make waves`) has no assertion results; use `flow assert` or the Assertions button.
- A UVM project that does not fit the ready library is compiled alone (1 to 2 minutes, about 1.4 GB of RAM).
- Gate-level simulation has no gate delays (zero-delay netlist), so it does not check timing.
- Verilator simulates 0 and 1 only (no X or Z); a read of never-written memory gives 0, not X.
- UVM runs without its C/DPI part, so there is no register backdoor and no regex in `uvm_config_db`.
- The programs are not digitally signed, so Windows SmartScreen may ask for confirmation.
- The Graphviz and Surfer licence texts are not yet included in the bundle (links are in licenses/README.md).
