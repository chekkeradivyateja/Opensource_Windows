# v0.4.0: pilot release 4 (Windows 10/11, 64-bit)

Same tools as v0.1.0 to v0.3.0. This release improves the OSS Flow window: it runs your own Makefiles,
shows every coverage bin, and shows clearly whether a command is running, done or failed.
You still do not need Linux, WSL, MSYS2 or admin rights.

## Download

- `install_oss_flow.cmd`: one-click installer. It downloads the ZIP, checks it, installs to `C:\oss_flow_bundle`,
  creates the shortcuts and runs a self-test. An existing installation is moved aside first, not deleted.
- `oss_flow_windows_v0.4.0.zip`: all tools (about 1.3 GB after unzipping)
- `oss_flow_windows_v0.4.0.zip.sha256`: checksum. Compare it before unzipping by hand (see docs/INSTALL.md).

## What is new

- **Your own Makefiles** (for example lab Makefiles with `TC1`, `TC2`, `regress_12`, `report_12`):
  **Browse** to the project folder or straight to its `sim/` folder. The Project tab reads the targets from the
  Makefile: **Test** (`TC1`, `TC2`, ...), **Regression** (`regress_...`) and **Other target** (`report_...`,
  `covtxt`, `clean`, ...). Targets for one simulator (`TC1_VCS`, `TC1_Questa`) are hidden; a Makefile with a
  `SIMULATOR` switch and a VERILATOR part gets `SIMULATOR=VERILATOR` automatically. Log, Coverage and Waveform
  show the newest files the Makefile wrote.
- **Every coverage bin**: Functional coverage opens into covergroup → coverpoint / cross → every bin with its
  hit count, HIT in green and MISSED in red. The covergroup percentage is the average of its coverpoints, as in
  VCS/Questa.
- **Coverage details**: double-click any coverage row (line, toggle, branch, expression, a module, a covergroup,
  a coverpoint, a bin) for a table of every point: hits, file:line, missed first, "Show missed only", sort by
  any column. Double-click a point to open that source line in gvim.
- **Status at the bottom left**: `| RUNNING 12 s |` in blue while a command runs, then `| DONE |` in green,
  `| DONE 3 warnings |` in amber, or `| FAILED |` / `| DONE 1 error/fail line in the output |` in red.
- Fixes: the VCD/FST choice was shown twice; the Test box kept the previous project's test; the Coverage tab
  kept the previous project's numbers; terminal control codes (from `clear`) no longer appear in the Console.

## Upgrading from v0.3.0

Run the new `install_oss_flow.cmd`. Your old folder is moved to a backup name; your projects in
`C:\Users\<you>\vlsi_work` are not touched. The shortcuts and the taskbar pin keep working.

## Tested

On the same Windows 11 PC (7.7 GB RAM, 150 % display scaling): a lab-style project with its own Makefile
(tests, regressions, coverage bins, details tables), the example projects and the Single file tab, a real
button click in the window, the launcher self-test, and the installer from the new ZIP. The details are in
docs/TESTED.md.

## Known limits

- Pilot: not yet tested on other laptops, Windows 10, managed (Device Guard) PCs, or paths with spaces.
- The HTML line-coverage report (`genhtml`) fails for lab-style projects on Windows (it cannot read the source
  paths); the text report, the Coverage tab and the details tables work.
- Verilator simulates 0 and 1 only (no X or Z); a read of never-written memory gives 0, not X.
- UVM runs without its C/DPI part, so there is no register backdoor and no regex in `uvm_config_db`.
- A UVM build takes 4-8 minutes and needs about 4 GB of free RAM.
- The programs are not digitally signed, so Windows SmartScreen may ask for confirmation.
- The Graphviz and Surfer licence texts are not yet included in the bundle (links are in licenses/README.md).
