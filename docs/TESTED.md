# What was tested, and what was not

Only real results are listed here. Tested on **one PC**:
- Windows 11 Pro, build 26200
- Intel Core 3 100U, **7.7 GB RAM**
- November and December 2026

| Area | Test | Result |
|---|---|---|
| Design flow | fresh `design_seq_det` (Moore "1011" FSM): sim 1016 checks / 0 errors, lint clean, synth (14 cells, 5 flip-flops), RTL + gate schematics, FSM diagram (10 transitions), report | PASS |
| Design flow, failure cases | unused signal → lint FAILED; wrong FSM transition → simulation FAILED; design without FSM → "No FSM found" | correctly detected |
| SV flow | `sv_project`: lint, regression (2 tests), seeds, VCD/FST waveforms, code coverage, functional coverage (covergroups 100%), SVA, synth | PASS |
| Basic flow | `counter`: TC1/TC2, waveforms, coverage, synth | PASS |
| UVM | `uvm_project`: lint, testbench lint, regression (2 tests), single test with seed/verbosity/waveform, coverage | PASS (build 6–8 min, peak about 3.4–3.6 GB) |
| UVM, failure case | adder environment with a deliberate +1 bug: 50/50 mismatches reported, UVM_ERROR 51 | correctly detected |
| Quick UVM build (after v0.5.0, December 2026) | `uvm_project` through `Verification_Terminal.cmd`, with the changed files put into an unpacked v0.5.0: `make regress`, `make run WAVES=1`, `make cov covhtml`, `uvmrun` with one file; launcher self-test with UVM 65/65 | PASS (first build 21 s, after an edit 15 s; numbers in [uvm_fast/README.md](../uvm_fast/README.md)) |
| Bundle only | everything above run through `Verification_Terminal.cmd` with **no other tools on PATH**: all tools came from the bundle | PASS |
| Different folder/drive | copies of the tool folder on `D:\` and under `C:\Users\...` | PASS |
| Editors | gvim and vi open, colour Verilog/SV, edit and save; simulation afterwards PASS | PASS (checked on screen) |
| OSS Flow window | all buttons, dialogs on top, Stop ends all processes, Clean keeps sources, coverage reports; built-in self-test 44/44 | PASS (window checked on screen) |
| Viewers | Surfer (VCD, FST), schematics and FSM in the browser, coverage HTML | PASS (checked on screen) |
| Trainee guide | every command run exactly as written | PASS |
| Release ZIP v0.1.0 | SHA-256 checked, unzipped into a new folder `C:\oss_ziptest`; INSTALL.md first-run commands (design `make report`, SV `make regress` + `covhtml`) and launcher self-test with UVM (49/49) all from the unzipped copy | PASS |
| OSS Flow window v0.2.0 | result tabs (Console, Log, Report, Coverage, Schematic, FSM, Waveform); Single file tab: New file, Type, Compile, Simulate for Verilog, SystemVerilog and UVM; Single file and Project results kept apart; Clear, Clean file outputs, make clean; dark/light console; tab heights (no buttons cut off) | PASS (window check script + checked on screen by the trainer) |
| OSS Flow status text and details table (after v0.3.0) | status in coloured text at the bottom left (RUNNING blue with seconds, DONE green, warnings amber, error lines / FAILED red, STOPPED grey), checked by screenshots during and after a run; details window as a table (separate coverpoint and bin columns, centred, striped, sortable); terminal control codes removed from the console; a real button click in the normal event loop runs the command (this caught a bug the window check missed: a local `import time` broke every run); window check + Single file checks pass | PASS (screenshots + real-click test + checked on screen by the trainer) |
| OSS Flow Coverage tab: bins and details (after v0.3.0) | lab-style project after Run test: covergroup -> 5 coverpoints + 20-bin cross with HIT/MISSED and hit counts, covergroup 45.8 % = report; details windows for line (61 points, 7 missed), toggle (52, 20 missed), a module, the covergroup and the cross; `sv_project`: `alu_cg` 3 coverpoints + 12-bin cross all HIT, details for every type; no stale numbers when a project has no report; launcher self-test 53/53 | PASS (window check script + checked on screen by the trainer) |
| OSS Flow window, own Makefiles (after v0.3.0) | a lab-style Makefile (targets `TC1`-`TC3`, `regress_12/123`, `report_*`, `SIMULATOR` switch with a VERILATOR part): Browse to the project or its `sim/` folder; Test/Regression/Other target dropdowns filled from the Makefile, `*_VCS`/`*_Questa` hidden; Run test -> `make TC1 SEED1=77 SIMULATOR=VERILATOR` exit 0, Log tab `test1.log`, Coverage tab `urgReport1.txt`, FST waveform opens in Surfer; design/basic/sv/uvm examples still detected as before; launcher self-test 53/53 | PASS (window check script + checked on screen by the trainer) |
| OSS Flow window v0.3.0 | sharp at 150 % display scaling (DPI aware; window check reports 150 %, all tabs fit); Terminal here on the Single file tab; window icon | PASS (window check script + checked on screen by the trainer) |
| Shortcuts v0.3.0 | `Make_Shortcuts.cmd`: desktop + Start menu shortcuts start pythonw.exe / cmd.exe with icons; OSS Flow pinned to the taskbar and started from the pin | PASS (checked on screen by the trainer) |
| Terminal v0.3.0 | title "OSS Flow Terminal", prompt `OSS Flow <folder>`, tools still from the bundle (`MSYSTEM=UCRT64`) | PASS |
| Installer (after v0.4.0, in v0.5.0): ZIP next to the installer | folder with `install_oss_flow.cmd` + ZIP, no `--zip`: "Using the ZIP next to the installer, no download", SHA-256 PASS, self-test 53/53 (248 s); without any options (like a double-click) the ZIP is found too (answered No to replacing the real installation: nothing changed); installer alone in a folder: downloads as before; damaged ZIP next to the installer: SHA-256 FAIL before anything is changed, no folder created. Online install from the published v0.4.0 release (download 442,643,009 bytes): SHA-256 PASS, self-test PASS | PASS |
| OSS Flow window v0.5.0: projects and layout | New project -> Design project (empty), Verilog and SystemVerilog, Add files (subfolders), tops found by themselves; Design column (hierarchy + Processes) and draggable bars; Recent list and the last project reopened at start; double-click on an error line opens gvim at that line (`gvim +2 alu.sv`); hint after 1:00; simulation stopped at `SIM_TIMEOUT`; closing the window during a run asks, then stops the run; Help | PASS (real-click test scripts and window check; trainer looked at the window) |
| OSS Flow window v0.5.0: results | Find (Ctrl+F) with count, Errors and warnings only, tidy paths; Waveform tab: Prev/Next edge every 5 ns, radix per signal (A0 = 160 / -96 / 10100000), marker with time difference, signal list saved and restored, FST file with 468 signals; status as min:sec (`RUNNING 0:00` ... `1:00` ... `FAILED exit 2 (1:42)`) | PASS (real-click test scripts) |
| Single file tab, several files | package + design + testbench chosen together: Compile, Simulate (PASS), Lint | PASS (real-click test script) |
| Gate-level sim and Coverage (design projects) | Gate-level sim on 7 designs (Verilog and SV), `seq_det` 1016 checks pass at gate level; a design with a testbench error fails correctly. Coverage on 6 designs (e.g. line 95.2 %, toggle 67.1 %, branch 81.8 %); a run that stops with `$fatal` gives the "No coverage was saved" message | PASS |
| sv2v (SystemVerilog synthesis) | SV designs with a package, enums and structs: synthesis (99 and 6 cells), RTL + gate schematics, FSM diagram; lint unchanged | PASS |
| Check and synthesize row (every project type) | Lint, Synthesize, Schematic, Gate schematic, FSM diagram shown for design, SV, basic and lab-style projects; in projects whose Makefile has no such step, Yosys runs on `rtl/` into `yosys/` (FSM project: synth, schematics, FSM diagram with 10 transitions; `counter` and `sv_project`: synth + schematic); basic flow: Testbench top box rewrites `TOP`, red notes for a wrong `TOP` and for `.v` testbench files an older Makefile skips; Run test then PASS; empty module: clear "nothing to draw" message | PASS (real-click test script + window check, all buttons visible) |
| Online install of the published v0.6.1 | published installer, ZIP and checksum file identical to the tested files (size and SHA-256); installer downloaded from the release, run alone in a new folder in a real console window: ZIP downloaded, SHA-256 PASS, installed, self-test 66/66 (251 s in all); the 65 files of this repository in the installed copy are identical | PASS (29 Dec 2026) |
| Release ZIP v0.6.1 | 462,504,305 bytes, SHA-256 `d91f5ae6…4eca9f2a11`, made from the released v0.6.0 ZIP; only `launcher/oss_flow.py`, `docs/TRAINEE_GUIDE.md` and `VERSIONS.txt` are different; the 65 files of this repository in the installed copy are identical to the repository | PASS (29 Dec 2026) |
| v0.6.1 installer in a real console window (as after a double-click) | installer and ZIP in one folder, new install folder, no download, shortcuts turned off, Git's `tar` first in PATH: SHA-256 PASS, installed, self-test 66/66 (3:29 min in all). Before the PATH correction the same test stopped at `tar: Cannot connect to D: resolve failed` and left no folder. Old Windows version and wrong checksum: refused, nothing installed | PASS (29 Dec 2026) |
| v0.6.1 in the installed copy | tests of the short commands (32, UVM included), button test of the OSS Flow window with UVM, self-test with UVM 71/71 in a real console window | PASS (29 Dec 2026) |
| v0.6.0 installer in a real console window (as after a double-click) | two offline installs into new folders: installed, but the self-test stops at `no Makefile: assertions run, files named`. Cause: the self-test gives `svrun` an invalid console input, so Verilator cannot start (`WinError 6`). The other v0.6.0 installs in this table had no console window. The OSS Flow window is not affected (the same step started like its icon: PASS) | FAIL (self-test only; the tools work); corrected in v0.6.1 |
| Release ZIP v0.6.0 | 462,504,226 bytes, SHA-256 `edca7dd5…2d5acbc51e6`, made from the released v0.5.0 ZIP plus the files of this repository and the ready UVM library; installer and ZIP in one folder, new install folder, no download: SHA-256 PASS, self-test 66/66 (3.5 min in all); the 65 files of this repository in it are identical to the repository | PASS (29 Dec 2026) |
| v0.6.0 in an installed copy | tests of the short commands (32, UVM included), real-click test of the OSS Flow window with UVM, self-test with UVM 71/71, `design_seq_det` report, `sv_project` and `counter` regressions with coverage, `uvm_project` regression with coverage (54 s) and a waveform run (25 s). Done on the build before the final one; the final one differs only in the self-test's own Stop check | PASS (29 Dec 2026) |
| Assertion results in the waveform (v0.6.0) | 25 kinds of properties with random signals, every clock compared with a separate model; bind, interfaces, generate loops; two SystemVerilog lab projects and one UVM lab project through their Makefiles (`flow assert`, **Assertions** button) | PASS (properties with `if`/`case` and assertions in classes get no line; the table says so). The colours in Surfer were not checked separately |
| Online install of the published v0.6.0 | published installer, ZIP and checksum file identical to the tested files (size and SHA-256); installer downloaded from the release, run alone in a new folder: ZIP downloaded (462,504,226 bytes), SHA-256 PASS, installed, self-test 66/66 (5:30 min in all); the 65 files of this repository in it are identical to the repository | PASS (29 Dec 2026) |
| Release ZIP v0.5.0 | 448,667,429 bytes, SHA-256 `c55626de…b9db9320ac`, built from a clean staging copy (no `tmp` test files, no launcher `__pycache__`), with sv2v 0.0.13; installer and ZIP in one folder, no options: "Using the ZIP next to the installer", SHA-256 PASS, self-test 60/60 (217 s); launcher self-test with UVM 65/65 PASS (747 s; run on the build before the launcher's line endings were set back to LF, the only change in the final ZIP); installed launcher, Makefile templates, trainee guide, VERSIONS.txt and Verification_Terminal.cmd identical to the repo | PASS |
| Online install of the published v0.5.0 | installer downloaded from the release page link (identical to the built file), run alone in a new folder: GitHub reachable, ZIP downloaded (448,667,429 bytes), SHA-256 PASS, installed, self-test 60/60 (492 s in all); launcher, design template, guide, VERSIONS.txt and sv2v.exe identical to the tested installation | PASS |
| Release ZIP v0.4.0 | 442,643,009 bytes, SHA-256 `e20c1a92…6364be3aeb`, built from a clean staging copy (no `tmp` test files, no launcher `__pycache__`); offline install with `install_oss_flow.cmd --zip` into a new folder: SHA-256 PASS, unpack PASS, launcher self-test 53/53 PASS (390 s in all); installed launcher and trainee guide identical to the repo | PASS |
| Release ZIP v0.3.0 | 442,629,579 bytes, SHA-256 `6ab1bc80…529bcd27`; offline install with `install_oss_flow.cmd --zip` into a new folder: SHA-256 PASS, unpack PASS, launcher self-test 53/53 PASS (238 s in all); new files present, no test files | PASS |
| Release ZIP v0.2.0 | 442,607,824 bytes, SHA-256 `e245caf6…b3eea46`; offline install with `install_oss_flow.cmd --zip` into a new folder: SHA-256 PASS, unpack PASS, launcher self-test 53/53 PASS (174 s in all) | PASS |

## One-click installer (`install_oss_flow.cmd`)

All cases below were run on the test PC, with test folders under `C:\oss_inst_test`.

| Case | Expected | Result |
|---|---|---|
| `--check` | all checks shown, nothing changed | PASS (8/8 checks) |
| Wrong processor (ARM64), old Windows (build 16299), low disk (1 GB), no internet without `--zip`, path with a space, existing folder that is not OSS Flow, missing local ZIP | stop with a clear FAIL, nothing changed | PASS (7/7; nothing created) |
| Clean offline install (`--zip`) | checks, SHA-256, unpack, self-test | PASS: self-test 44/44, 201 s |
| Second run, same version | "already installed, nothing to do" | PASS: 3 s, file count unchanged (34,682) |
| Older version present, user answers No | nothing changed | PASS |
| Wrong checksum | stop **before** moving the old version | PASS |
| Unpack fails after the old version was moved | old version restored automatically | PASS |
| Older version present, user answers yes | old version moved to `_backup_<date>`, new version installed | PASS: self-test 44/44 |
| Shortcuts | desktop + Start menu: OSS Flow, Verification Terminal | PASS (target and start folder checked) |
| `--uninstall`: No / yes / again | nothing changed / shortcuts removed + folder moved to `_removed_<date>` / "nothing found" | PASS |
| Online install (download from the GitHub release) | download, SHA-256 matches, install, self-test | PASS: 442,618,481 bytes, self-test 44/44, 277 s |
| Second online install | reuse the downloaded ZIP (no new download) | PASS. The run took 21 min, compared with under 5 min before; the cause was not found (other load on the PC is possible) |

Not tested for the installer:
- **double-clicking** the downloaded `.cmd` in a browser download (SmartScreen prompt, the pause at the end)
- a PC without the developer tools
- a managed PC (Device Guard)
- a non-English Windows

## NOT tested yet

- A PC that **never had MSYS2** installed. This was the closest possible test: all other tools were removed from PATH.
- Other Windows versions (Windows 10), other laptops, other antivirus products, or **company-managed PCs**
  (Device Guard / App Control may block the tools).
- User names or paths **with spaces**.
- The release ZIP downloaded through a browser. It was tested unzipped on the test PC only. SmartScreen may
  warn about the unsigned programs.
- Network drives and OneDrive folders.
- Larger designs, long UVM regressions, and RAM use above the examples.

**These will be checked in a pilot with a few trainees before wider use.**
