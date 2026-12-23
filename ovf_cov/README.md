# Coverage, assertion and waveform reports

> In this repository the Makefiles use the report part: `make cov`, `make cov_miss`, `make covhtml`, `make covopen`.
> `make assert` and `make wave` below are not in these Makefiles yet; the scripts can be called by hand.

One set of scripts (`ovf_cov/`, used by the Ubuntu and the Windows flow) makes the reports from Verilator's
coverage files. The Makefile templates call them; you can also call them yourself.

## Commands

In a project (`sim/` folder, `sv/` and `uvm/` templates):

| Task | Command |
|---|---|
| Report in the terminal: summary, every bin HIT/MISS, assertions | `make cov` (all details: `cov_details.txt`) |
| Only what is missed | `make cov_miss` |
| Assertions: PASS, FAIL, NOT TRIGGERED | `make assert` (after `make run` or `make regress`; UVM: after `make cov`) |
| HTML report: code + functional + assertions in one page | `make covhtml`, then `make covopen` |
| More seeds | `make regress SEEDS="1 2 3"`, then `make cov` (UVM: `make cov SEEDS="1 2 3"`) |

The simple template (`counter` example) has `make covtxt` (report), `make covhtml` and `make wave TEST=TC1`.

Without a Makefile (any `coverage.dat` of Verilator):

| Task | Command |
|---|---|
| Report in the terminal | `ovf_cov.py report test1.dat test2.dat` |
| Only missed, or only some parts | `ovf_cov.py report --missed`, `ovf_cov.py report --only functional,condition` |
| Write it to a file | `ovf_cov.py report -o report.txt` |
| HTML | `ovf_cov.py html -o cov_html test1.dat test2.dat`, then `ovf_cov.py open cov_html` |
| Assertions (only if compiled from the copies of `ovf_cov.py prepare`, as the Makefiles do) | `ovf_cov.py assert` |
| All options | `ovf_cov.py --help`, `ovf_cov.py report --help` |

Without file names the scripts read `cov/*.dat`, else `coverage.dat`. Several files are merged.

## The HTML report

`cov_html/index.html` is one file that works offline. The first page says whether all tests
passed and what to look at next. Click a covergroup to see its coverpoints and crosses, click a
coverpoint to see its bins with HIT or MISS, the hit count and the percentage; the path at the top leads back.
The other tabs show code coverage per instance, the source with hit counts, condition tables, state machines and
assertions. Keys: `/` search, `n` and `p` next and previous line that is not covered. Light/Dark is at the top right.

## How the numbers are calculated

| Type | Calculation |
|---|---|
| Line, branch, toggle | points hit / all points; every instance of a module counts separately |
| Covergroup | average of its coverpoints and crosses (with `option.weight`); coverpoint = bins hit / all bins |
| Condition | rows hit / all rows, see below |
| State machine | states and transitions reached / all found in the `case` statement |

**Condition coverage.** For every condition Verilator lists the smallest set of input values that decide the
result. Each one is a row. Example for `if (a && b)`:

| Row | Result | Hit? |
|---|---|---|
| `a=0` | 0 | yes |
| `b=0` | 0 | no |
| `a=1, b=1` | 1 | yes |

2 of 3 rows are hit, so this condition has 66.7%. The total is all rows hit / all rows of all conditions, not the
average of the percentages. The report prints these rows with HIT or MISS, so you see which input values are missing.
VCS and Questa count conditions with their own rules, so their percentages can differ.

## Assertions

| Result | Meaning |
|---|---|
| PASS | it was triggered and never failed |
| FAIL | it failed at least once; the report shows how often and the first time |
| NOT TRIGGERED | its condition (the part before `\|->` or `\|=>`) never happened, so nothing was checked |

To count this, the Makefile compiles copies of your files (in `ovf_src/`) with counters added. Your own files are not
changed, and messages show your own file names and lines. If the counters do not compile with your code, the Makefile
says so with the reason and compiles your original files: coverage works then, only the assertion results are missing.

Listed as NOT COUNTED: `assert final`, `assert #0`, assertions made by a macro, properties with `if` or `case`, an
assertion inside the action of another one, and assertions with `` `ifdef `` inside. They still work as before: a failure is
in the log and the test is FAIL.

A failed assertion does not stop these runs, so coverage is saved, and the test is still reported as FAIL (only an
assertion with its own `else $warning` or `else $display` does not fail the test; the report shows it as FAIL). After
10000 errors the run ends. `$fatal`, `$stop`, `UVM_FATAL`, an illegal bin and 10000 errors end the run without coverage;
`make cov` then names the test.
UVM: assertions are counted in the coverage stage (`make cov`), not in `make run`.

## Waveforms

| Task | Command |
|---|---|
| Run a test with waveform and open it | `make wave TEST=random` |
| Open it again | `make waves TEST=random` (GTKWave: `make gtkwave TEST=random`) |
| Only one instance, or some levels below it | `make wave TEST=random WAVE_SCOPE=tb_top.dut WAVE_DEPTH=1` |
| Only a time window | `make wave TEST=random WAVE_FROM=100ns WAVE_TO=2us` |
| Go to a time, add signals | `make waves TEST=random WAVE_AT=250ns WAVE_ADD="result,*valid*"` |
| VCD instead of FST | add `WAVE_FMT=vcd` |
| What is in the file; full instance names for `WAVE_SCOPE` | `ovf_wave.py info waves_random.fst` |

No `$dumpfile` or `$dumpvars` is needed in the testbench. The viewer opens with the clock, reset and design signals
already shown. If the test failed, it opens at the time of the first failure. To keep your own Surfer view, save it as
`waves_<test>.surf.ron`; `make waves` then uses it.

## Verilator's own commands

They still work, for example `verilator_coverage --report summary coverage.dat`. `make cov` also writes `cov_report.txt`, `cov_annot/` and
`cov_covergroup/` with them.

## Limits compared with VCS/Questa/Verdi
- No UCDB or VDB database; the reports read Verilator's `.dat` files. Exclusions are not supported.
- State machines are found only in `case` statements with named states.
- Assertion results as lines in the waveform (PASS high, FAIL low, INACTIVE in the middle): with `svrun -a`, `uvmrun -a`, and
  `flow assert` for a project with a Makefile. `make waves` does not have them.
- `get_coverage()` works on a whole covergroup only, not on a single coverpoint or cross.

## Files in this folder
- `ovf_cov.py`, `report_page.html`: terminal and HTML reports; `ovf_prepare.py`: adds the counters to the copies
  (`--results`: also a signal with the result of every assertion)
- `ovf_wave.py`: waveform module, run options and viewer files
- `ovf_build.sh`: used by the Makefile templates for the compile
- `ovf_fresh.sh`: run before a compile; makes sure that every edit is compiled (Verilator 5.054 itself misses a
  file that is saved again within about 20 seconds)

Installed to `/opt/eda/open_ver_flow/ovf_cov` (Ubuntu) and `opt\ovf_cov` (Windows). Only Python's standard library is
used. `make <target> OVF=` switches the scripts off (plain Verilator reports).
