# How the release bundle is built (for the trainer/maintainer)

Trainees do **not** need this page. It records how `oss_flow_windows_v0.6.1.zip` was made so it can be
rebuilt or updated.

## 1. Build PC

The build PC is a Windows PC with MSYS2 (UCRT64), which is used only as the build toolbox. Packages (exact versions are in
[TOOLS.md](TOOLS.md)):
```bash
pacman -S --needed mingw-w64-ucrt-x86_64-verilator mingw-w64-ucrt-x86_64-gcc make perl \
  mingw-w64-ucrt-x86_64-python mingw-w64-ucrt-x86_64-z3 lcov mingw-w64-ucrt-x86_64-lz4 \
  mingw-w64-ucrt-x86_64-iverilog mingw-w64-ucrt-x86_64-yosys vim
```
Before installing anything, check the package list with `pacman -S --print`. Pin versions; never update blindly.

v0.6.1 has the same tools as v0.6.0. It was made from the released v0.6.0 ZIP: unpack it and copy this repository's files over it
(see section 3 for the folders). v0.6.0 was made from v0.5.0 in the same way, plus `opt\uvm_fast\shared\`.

## 2. Downloaded parts (check SHA-256)

| Part | URL | SHA-256 |
|---|---|---|
| UVM | `https://github.com/verilator/uvm/archive/656f20d087370a7c742e00188d20bbf30fa95339.tar.gz` | `fd28a1b0a789376dd83c3903f4f06cc38d4e5969f64062bea36da8e88c0c07b8` |
| Surfer | `https://gitlab.com/api/v4/projects/42073614/packages/generic/surfer/v0.7.0/surfer_win_v0.7.0.zip` | `4fbb0ad93e1aa958f6944c036a8d01b36b267a96e7f904683317235cd041fc24` |
| Graphviz | `https://gitlab.com/api/v4/projects/4207231/packages/generic/graphviz-releases/16.1.2/windows_10_cmake_Release_Graphviz-16.1.2-win64.zip` | `0924501672e796e05d3b6dd402d518e352ed28e9329dc668f40ce52357aa9f4b` |
| gvim | `https://github.com/vim/vim-win32-installer/releases/download/v9.2.1398/gvim_9.2.1398_x64.zip` | `0161b9deb47f10c788e9965e1b2ca96604a2b0aed9e68b99c562ba806d8f3566` |
| sv2v | `https://github.com/zachjs/sv2v/releases/download/v0.0.13/sv2v-Windows.zip` | `5fd5ae5177d88999e333db21cdfa1796e60e557586df10bc0bdd378b94e9eb71` (unzip; copy the files of `sv2v-Windows\` into `opt\sv2v\`) |

UVM patch: see [TOOLS.md](TOOLS.md#uvm-patch-windows-and-verilator). After applying it, check that undoing the
rename gives back the original file's SHA-256.

## 3. Bundle layout

```
oss_flow_bundle\
  usr\  ucrt64\  etc\  tmp\  var\tmp\   copy of the MSYS2 folders, trimmed (see below)
  opt\uvm\  opt\uvm_fast\  opt\ovf_cov\  opt\surfer\  opt\graphviz\  opt\gvim\  opt\sv2v\
  launcher\oss_flow.py   OSS_Flow.cmd   Verification_Terminal.cmd
  templates\  examples\  docs\  licenses\  VERSIONS.txt
```
`opt\ovf_cov\` is a copy of the repository's `ovf_cov\` folder (coverage report page). Without it the
Makefiles use the plain Verilator reports.

`opt\uvm_fast\` is a copy of the repository's `uvm_fast\` folder (quick UVM build). Without it the UVM Makefile and
`uvmrun` use the plain Verilator build. Its folder `shared\` (about 75 MB) holds the ready-compiled UVM library, so trainees do
not have to compile it. Make it in the terminal of the finished bundle, and again whenever `uvm_fast`, UVM, Verilator
or GCC changes (5 to 15 minutes):
```bash
UVM_FAST_CACHE=/tmp/uvm_prepare python3 /opt/uvm_fast/uvmfast.py --prepare --export "$(cygpath -m /opt/uvm_fast/shared)"
```
Check: the first `make build` in a copy of `examples/uvm_project` must not print `compiling the UVM library`.

The bundle also contains:
- `usr\bin`: copy everything in `tools\` there (`vrun`, `svrun`, `uvmrun`, `flow`, `flow_tool.py`, `test_flow_tool.py`).
  After every change of these files run all their tests in the Verification Terminal (about 5 minutes):
  `UVM=1 python3 /usr/bin/test_flow_tool.py`. The Ubuntu repository has the same files in `flow_tools/`; keep them identical.
- `usr\bin\vi`, a script: `exec /usr/bin/vim "$@"`
- `usr\bin\gvim`, a script: `exec /opt/gvim/vim/vim92/gvim.exe "$@"`. gvim's own folder is not on PATH,
  because it contains its own `tee.exe`/`diff.exe`.

Left out when copying (with robocopy `/XD` and `/XF`):
- `usr\share\{man,info,doc,locale}`
- `ucrt64\share\{man,info,doc,locale}`
- `ucrt64\lib\python3.14\test`
- `ucrt64\lib\ghdl`
- `ucrt64\lib\gcc\x86_64-w64-mingw32\16.2.0\{adalib,adainclude}`
- `var\` (the pacman database)
- files `pacman*`, `makepkg*`, `repo-*`, `libLLVM*.dll`, `gnat*`, `ghdl*`, `verilator_bin_dbg.exe`

## 4. Start scripts

`Verification_Terminal.cmd` sets these for its own window only:
- `PATH` = `opt\surfer; opt\graphviz\bin; opt\sv2v; ucrt64\bin; usr\bin; System32`
- `MSYSTEM=UCRT64`, `CHERE_INVOKING=1`, `MSYS2_PATH_TYPE=inherit` (MSYSTEM must stay: /etc/profile uses it to
  put `ucrt64in` on PATH)
- `MSYS2_PS1` = prompt `OSS Flow <folder>` and window title `OSS Flow Terminal` (instead of MSYS2's `UCRT64`)
- `UVM_HOME=<bundle>/opt/uvm/src`
- `HOME=%USERPROFILE%`

It then starts `usr\bin\bash.exe --login`. `.cmd` files must have CRLF line endings, and Makefiles must have
LF line endings with real TABs. `.gitattributes` enforces this.

## 5. Test before every release

1. Unzip the new ZIP to a new folder and run everything through its `Verification_Terminal.cmd`:
   - design: `make report`
   - SV: `make regress covhtml` + FST waves
   - basic: `make regress covtxt synth`
   - UVM: `make regress covhtml`
2. Run the launcher self-test with the bundle's Python:
   `ucrt64\bin\python3.exe launcher\oss_flow.py --selftest <new empty folder> --uvm`.
   It must print `SELFTEST PASSED`.
3. Check the windows on screen: launcher, gvim, Surfer, schematic, FSM diagram, coverage reports.
4. Update [TESTED.md](TESTED.md) with real results only.

## 6. Make the ZIP

Zip a clean staging copy, so test files in `tmp\` and the launcher's `__pycache__` are not shipped
(the `__pycache__` folders of the Python library are kept, because they make start-up faster):

```powershell
$S = "D:\oss_flow_release\vX.Y.Z\stage\oss_flow_bundle"
robocopy D:\oss_flow_bundle $S /E /XD D:\oss_flow_bundle\tmp D:\oss_flow_bundle\launcher\__pycache__
New-Item -ItemType Directory "$S\tmp"
cd D:\oss_flow_release\vX.Y.Z\stage
tar.exe -a -c -f ..\oss_flow_windows_vX.Y.Z.zip oss_flow_bundle
(Get-FileHash ..\oss_flow_windows_vX.Y.Z.zip -Algorithm SHA256).Hash.ToLower()
```
The `.sha256` file holds one line, `<hash>  oss_flow_windows_vX.Y.Z.zip`. Building the ZIP takes about 6 minutes.
Upload the ZIP and its `.sha256` file to a GitHub **Release**. They must never go into git: GitHub refuses
files over 100 MB in a repository, while Release files may be up to 2 GB.

## 7. Update the installer for a new release

At the top of `install_oss_flow.cmd`, change only these settings: `VERSION`, `ZIP_NAME`, `DOWNLOAD_BASE`
(the download address, which is the one setting to change if the repository moves) and `ZIP_SHA256`.
Keep CRLF line endings: `sed -i` in MSYS2 or Git Bash removes them, and then the installer runs its steps in the wrong order.
Check it before publishing: `tr -cd '\r' < install_oss_flow.cmd | wc -c` must give the same number as
`wc -l < install_oss_flow.cmd`. Attach `install_oss_flow.cmd` to the Release as well.

Run the installer once in a real console window, as a double-click does (`conhost.exe cmd /c install_oss_flow.cmd ...`): a
fault of the v0.6.0 self-test showed only there, not in scripted runs without a console.

Run the installer tests before publishing. They use environment variables that trainees never need:
- `OSSFLOW_NO_PAUSE=1`: don't wait for a key at the end (for scripted tests)
- `OSSFLOW_NO_SHORTCUTS=1`: skip creating shortcuts
- `OSSFLOW_TEST_ARCH`, `OSSFLOW_TEST_BUILD`, `OSSFLOW_TEST_FREE_GB`, `OSSFLOW_TEST_OFFLINE`: fake a wrong
  processor, old Windows, low disk, or no internet
- `OSSFLOW_TEST_SHA`: a wrong expected checksum
- `OSSFLOW_TEST_BREAK_EXTRACT`: a failed unpack (checks the rollback)

The test cases and their results are listed in [TESTED.md](TESTED.md).
