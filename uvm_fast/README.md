# uvm_fast: quick UVM builds with Verilator

Used by the UVM Makefile template and by `uvmrun` (`svrun --uvm`). It is one Python script; Verilator and GCC do the work.

**UVM Makefiles work in three stages**, each with its own build folder (`obj_fast/run`, `obj_fast/waves_vcd`,
`obj_fast/cov`), so you only wait for what you use:

| Stage | When | Command |
|---|---|---|
| 1. Compile + simulate | every day, every edit | `make run TEST=<name>` / `make regress` |
| 2. Waveform | when you want to look at signals | `make run TEST=<name> SEED=<same seed> WAVES=1`, then `make waves TEST=<name>` |
| 3. Coverage | at the end | `make cov` (builds with coverage, runs all `TESTS`, prints the report), `make covhtml` |

The messages and results of a test are the same in every stage if the seed is the same. After an edit only the changed
parts are compiled. `FAST=0` (for example `make run FAST=0`) uses the plain `verilator --binary` build instead.

## What makes it quicker

1. **The UVM library is compiled once per PC** and shared by all projects and all three stages. After that only your own
   classes are compiled. `uvmlib.py` splits the C++ that Verilator writes into a UVM part (always the same text) and
   your part. Compiled files are found again by a checksum of their complete text, the compiler and the Verilator version.
2. Six UVM files are replaced by versions that make much less C++ (`uvm_overlay/`): the factory registration keeps its
   logic in one shared class instead of repeating it for every class, and the report macros make one call instead of two.
   The public UVM functions are unchanged.
3. UVM parts that your files never name (register model, its ready-made sequences, TLM2) are left out. If Verilator
   then reports an unknown `uvm_...` name, the build is repeated with more of the library.
4. **Simple constraints are solved inside the simulator** (`uvm_rand.inc`): ranges, `inside`, `dist`, `if`/`->`, comparisons,
   sums, `unique`, `foreach`, `soft`, `solve ... before`, `randc`. Verilator starts the external program z3 for every
   `randomize()` with constraints; z3 is now used only for the rest (values wider than 64 bits, constraints that cannot
   be met, some large arrays). Every result is checked against all constraints before it is used.

`JOBS=auto` chooses the number of parallel compiles from the free RAM.

**The same seed gives other random values than the plain build** (`FAST=0`), because the values come from another solver.
The same seed with the same build gives the same values every time. To use only z3: set the environment variable
`UVM_FAST_RAND=0` when you run the test.

## Shared files

They are in `~/.cache/uvm_fast` (or `$UVM_FAST_CACHE`): about 300 MB for each set of UVM parts that you use (without
registers, with registers, with register sequences). They are only copies; you may delete the folder, and it is made again.

The release ZIP already contains the compiled UVM library (`opt\uvm_fast\shared\`), so nothing has to be compiled for the
normal options. If your project needs another library (for example another `--timescale` or your own `+define+UVM_...`),
it is compiled once (1 to 5 minutes) and kept.

## Measured

Windows 11 laptop, Intel Core 3 100U, 7.7 GB RAM, December 2026. "Plain" is `verilator --binary` with this Makefile (`FAST=0`).

| | Plain build (coverage and waveform included) | Quick build |
|---|---|---|
| Small ALU example: first build | 4:28 min, 3.1 GB | **21 s, 0.7 GB** |
| Small ALU example: after an edit in one class | not measured | **15 s, 0.6 GB** |
| Small ALU example: first waveform build | (included) | 24 s, 0.7 GB |
| 8 agents + register model: first build | 10 to 13 min, 2.1 GB | **110 s, 1.6 GB** |
| 8 agents + register model: after an edit in one class | not measured | **48 s, 1.6 GB** |
| Run again without an edit (other test or seed) | | **0.2 s** before the simulation starts |
| 12,000 transactions with one `dist` constraint: simulation | 63.6 s | **1.4 to 2.5 s** |

The build folder of the small example: 891 MB before, 59 MB now. RAM is the largest single step; the whole PC needs more (Windows, the terminal, several compiles at once). The library
was ready-made. Making it took 9 to 10 minutes for the three usual sets of UVM options.

## Tested

On Windows 11:

- Small, large, register, C code (DPI) and a "uses many UVM features" testbench; waveforms and coverage; two builds at the same time;
  the tool and UVM in other folders than where the library was made.
- Eight behaviour tests (factory, abstract classes, fatal, null object, failed assertion, timeout, register sequence):
  the messages are the same as with the earlier quick build, except folder names and object numbers. That earlier build was compared with plain Verilator in the same way.
- About 130,000 `randomize()` calls: every result met its constraints (`test/rand_check.sv`).
- The self-test of the OSS Flow window: 65 of 65 checks.

## Limits

- If a project does not fit the shared library, everything is compiled for this project alone (1 to 2 minutes, about
  1.4 GB of RAM); the last line of the build then says `UVM compiled for this project alone`.
- In messages from inside UVM the file name starts with `$UVM_HOME` or `uvm_overlay` instead of the full folder name.
- The internal classes `uvm_registry_common` and `uvm_registry_*_creator` do not exist in the changed files; a testbench
  that names them is built with the unchanged library automatically.
- A part of UVM that is only named on the command line (for example `+uvm_set_type_override` to a ready-made register
  sequence) may have been left out: build with `FAST=0`.

## Licence

`uvm_overlay/` contains modified files of the Accellera UVM library (verilator/uvm 656f20d), Apache License 2.0, see
[LICENSE.txt](uvm_overlay/LICENSE.txt) and [NOTICE.txt](uvm_overlay/NOTICE.txt). The other files: MIT, like the rest of
this repository. `uvm_rand.inc` is added to Verilator's own file `verilated_random.cpp` on your PC while it is compiled;
that file is not part of this repository (Verilator: LGPL-3.0-only OR Artistic-2.0).
