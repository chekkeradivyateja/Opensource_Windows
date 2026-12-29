# v0.6.1: pilot release 7 (Windows 10/11, 64-bit)

This release corrects two faults of the installer. The tools, the commands and the OSS Flow window are the same as in v0.6.0.

## Download

- `install_oss_flow.cmd`: one-click installer. It downloads the ZIP, checks it, installs to `C:\oss_flow_bundle`,
  creates the shortcuts and runs a self-test. An existing installation is moved aside first, not deleted.
- `oss_flow_windows_v0.6.1.zip`: all tools (about 1.4 GB after unzipping)
- `oss_flow_windows_v0.6.1.zip.sha256`: checksum. Compare it before unzipping by hand (see docs/INSTALL.md).

Direct link to the installer (no need to open this page):
<https://github.com/chekkeradivyateja/Opensource_Windows/releases/download/v0.6.1/install_oss_flow.cmd>

**Classroom / no internet:** put `install_oss_flow.cmd` and `oss_flow_windows_v0.6.1.zip` in the same shared
folder or on a USB stick. Double-clicking the installer there uses that ZIP (after checking its SHA-256) and
downloads nothing.

## What is corrected

- After a double-click, the v0.6.0 installer ended with `INSTALLED, BUT THE SELF-TEST FAILED`, although the tools were
  installed and worked. The self-test gave Verilator an invalid console input in one step. It now gives an empty input.
  If that step ever fails again, the self-test prints the reason instead of stopping with `KeyError: 'wave'`.
- On a PC where Git or MSYS2 comes first in PATH, the installer used their `tar`, which cannot unpack the ZIP, and stopped
  with `Installing failed`. It now always uses the programs of Windows.

## Upgrading

- **From v0.6.0:** not necessary if your v0.6.0 works. Only the installer was wrong.
- **From v0.5.0 or older:** run the new `install_oss_flow.cmd`. Your old folder is moved to a backup name; your projects in
  `C:\Users\<you>\vlsi_work` are not touched. What is new since v0.5.0: see
  [the notes of v0.6.0](https://github.com/chekkeradivyateja/Opensource_Windows/releases/tag/v0.6.0).

## Tested

On the same Windows 11 PC (7.7 GB RAM): the installer in a real console window, as after a double-click (self-test 66 of 66), and in
the installed copy the tests of the short commands (32 of 32), the button test of the OSS Flow window and the self-test with UVM
(71 of 71). The details are in docs/TESTED.md.

## Known limits

The same as in v0.6.0, see its release notes. Not yet tested on other laptops, Windows 10 or company-managed PCs.
