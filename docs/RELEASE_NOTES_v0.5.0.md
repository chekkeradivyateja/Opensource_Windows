# v0.5.0: pilot release 5 (Windows 10/11, 64-bit)

Same tools as v0.4.0, plus **sv2v** (SystemVerilog to Verilog, for synthesis). This release adds your own design
projects (Verilog or SystemVerilog), gate-level simulation, code coverage for design projects, and a much more
helpful OSS Flow window. You still do not need Linux, WSL, MSYS2 or admin rights.

## Download

- `install_oss_flow.cmd`: one-click installer. It downloads the ZIP, checks it, installs to `C:\oss_flow_bundle`,
  creates the shortcuts and runs a self-test. An existing installation is moved aside first, not deleted.
- `oss_flow_windows_v0.5.0.zip`: all tools (about 1.3 GB after unzipping)
- `oss_flow_windows_v0.5.0.zip.sha256`: checksum. Compare it before unzipping by hand (see docs/INSTALL.md).

Direct link to the installer (no need to open this page):
<https://github.com/chekkeradivyateja/Opensource_Windows/releases/download/v0.5.0/install_oss_flow.cmd>

**Classroom / no internet:** put `install_oss_flow.cmd` and `oss_flow_windows_v0.5.0.zip` in the same shared
folder or on a USB stick. Double-clicking the installer there uses that ZIP (after checking its SHA-256) and
downloads nothing.

## What is new

**Your own design project**
- **New project → Design project (empty)**, in Verilog or SystemVerilog. **Add files** copies your design and
  testbench in; subfolders of `rtl/` and `tb/` are read, files with a `package` are compiled first, and the
  design top and testbench top are found by themselves.
- SystemVerilog design projects simulate with Verilator (packages, classes, `randomize`, assertions); Verilog
  projects with Icarus Verilog.
- Memory files (`.hex`, `.mem`, `.dat`, `.bin`) are copied next to the simulation, so `$readmemh` finds them.
- A simulation stops after 120 s (`SIM_TIMEOUT`) with "does the testbench call $finish?". After one minute the
  Console says what is normal and what is not.
- **Synthesis of SystemVerilog RTL** (packages, enums, structs, `'{...}`): sv2v converts it, then Yosys
  synthesizes it. Schematics and FSM diagrams work for SystemVerilog too.
- **Gate-level sim**: synthesize, then run the netlist with the same testbench (in `gls/`, so the RTL waveform
  stays).
- **Coverage** for design projects: line, toggle, branch and expression coverage in the Coverage tab.
- **Synthesize, Schematic, Gate schematic and FSM diagram for every project** with design files in `rtl/`
  (SV, UVM, basic and your own Makefiles too), in a new **Check and synthesize** row together with **Lint**.
  When the Makefile has no such step, Yosys runs on the `rtl/` files and the results go into `yosys/`.
- Basic flow (`TC1`, `TC2`): a **Testbench top** box, a red note when the Makefile's `TOP` is not a module of
  the project, and `.v` testbench files are compiled too (a red note names them when an older Makefile skips
  them).

**The OSS Flow window**
- Both tabs (Single file and Project) look the same. On the left, the **Design** column: the module hierarchy
  with the files, then every file by folder (Makefiles included), and **Processes** (double-click runs a step).
  Drag the bars between the panels to resize them.
- **Browse** shows Makefiles: click a project's Makefile to open it. **Recent** lists the last 8 projects, and
  the last project opens again at the next start.
- **Double-click an error line** (`%Error: ../rtl/alu.sv:12:5: ...`) and gvim opens at that line. File paths
  in messages are shown tidy (no more `../rtl\../rtl\alu.sv`).
- **Find** (Ctrl+F) in the Console, Log and Report, and an **Errors and warnings only** switch.
- **Waveform tab**: opens FST files too; radix per signal (hex, decimal, signed, binary); a second marker with
  the time between cursor and marker; Prev / Next edge (also with the arrow keys); move signals up and down;
  the signal list is kept next to the waveform file.
- **Single file tab**: choose several files at once (package + design + testbench).
- **Help** button: version, quick start, tips, and the guides.
- The running time is shown as min:sec (`RUNNING 1:32`, `DONE (0:07)`).
- Closing the window while a step runs asks first and then stops it, so no tool keeps running unseen.

**SV and UVM projects**
- When a test stops with an error, the Coverage step explains why no coverage was saved, and names each test
  that saved none.

**Installer**
- A ZIP of this release in the same folder as `install_oss_flow.cmd` is used automatically (shared folder,
  USB stick): no download.

## Upgrading from v0.4.0

Run the new `install_oss_flow.cmd`. Your old folder is moved to a backup name; your projects in
`C:\Users\<you>\vlsi_work` are not touched. The shortcuts and the taskbar pin keep working.
Design projects made before v0.5.0 keep their old Makefile, so they do not get Gate-level sim and Coverage;
make a new design project and add your files to get them.

## Tested

On the same Windows 11 PC (7.7 GB RAM, 150 % display scaling): new design projects in Verilog and
SystemVerilog, gate-level simulation and coverage on 7 designs, sv2v synthesis of SystemVerilog designs,
the new window features with real-click test scripts, the launcher self-test with UVM (65 of 65), and the
installer from the new ZIP in a shared folder (no download). The details are in docs/TESTED.md.

## Known limits

- Pilot: not yet tested on other laptops, Windows 10, managed (Device Guard) PCs, or paths with spaces.
- Gate-level simulation has no gate delays (zero-delay netlist), so it does not check timing.
- Yosys messages for SystemVerilog designs give line numbers in the converted file `rtl_sv2v.v`.
- Single file tab with several files: the log and build folder are named after the first file compiled
  (a package, if there is one).
- The HTML line-coverage report (`genhtml`) fails for lab-style projects on Windows (it cannot read the source
  paths); the text report, the Coverage tab and the details tables work.
- Verilator simulates 0 and 1 only (no X or Z); a read of never-written memory gives 0, not X.
- UVM runs without its C/DPI part, so there is no register backdoor and no regex in `uvm_config_db`.
- A UVM build takes 4-8 minutes and needs about 4 GB of free RAM.
- The programs are not digitally signed, so Windows SmartScreen may ask for confirmation.
- The Graphviz and Surfer licence texts are not yet included in the bundle (links are in licenses/README.md).
