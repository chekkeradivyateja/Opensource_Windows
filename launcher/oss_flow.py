"""OSS Flow launcher: buttons for the open-source design and verification flow.

Every button runs the same Makefile target a trainee would type in the
Verification Terminal (the command is shown at the bottom of the window),
so the launcher, the terminal and gvim/vi can be mixed freely.
Uses only the Python standard library (tkinter) that ships in the bundle.
"""
import json
import os
import queue
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import zlib
from pathlib import Path
from struct import error as struct_error
from zlib import error as zlib_error

BUNDLE = Path(__file__).resolve().parent.parent
BASH = BUNDLE / "usr" / "bin" / "bash.exe"
GVIM = BUNDLE / "opt" / "gvim" / "vim" / "vim92" / "gvim.exe"
SURFER = BUNDLE / "opt" / "surfer" / "surfer.exe"
TERMINAL_CMD = BUNDLE / "Verification_Terminal.cmd"
EXAMPLES = BUNDLE / "examples"
DOCS = BUNDLE / "docs"
VERSIONS_TXT = BUNDLE / "VERSIONS.txt"
DESIGN_PROJECT_MK = BUNDLE / "templates" / "design_project" / "Makefile"   # New project > Design project (empty)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)

COV_KINDS = ("line", "toggle", "branch", "expr", "covergroup")
COV_RE = re.compile(r"^\s*(line|toggle|branch|expr|covergroup)\s*:\s*([\d.]+)%")
TESTS_RE = re.compile(r"^TESTS\s*[:?]?=\s*(.*)$", re.M)
# New project: the choices in this order (example folder, text). "custom" = your own empty folders.
NEW_PROJECTS = [
    ("design_new", "Design project (empty): your own Verilog / SystemVerilog design and testbench"),
    ("design_alu", "Design (Verilog .v): 8-bit ALU - simulate, waveform, lint, synthesis, schematic"),
    ("design_seq_det", "FSM based design (Verilog .v): sequence detector - the same, plus the FSM diagram"),
    ("sv_project", "SV testbench (SystemVerilog): tests, SVA, coverage, waveform, synthesis"),
    ("uvm_project", "UVM testbench: UVM tests, coverage, waveform, synthesis"),
    ("custom", "Your own folders (empty project): type the folder names below"),
]
FLOW_NAMES = {"design": "Design flow (Verilog)", "sv": "SystemVerilog verification",
              "uvm": "UVM verification", "basic": "Basic SystemVerilog (TC1, TC2 tests)",
              "make": "Your Makefile (tests and regressions read from it)",
              "none": "no Makefile: the files are compiled and run directly (vrun, svrun, uvmrun)"}
# Project type: decides which run options are shown (Seed, Verbosity, UVM test names)
KIND_NAMES = {"design": "Design (Verilog)", "sv": "SV testbench", "uvm": "UVM testbench"}
# targets of a Makefile line "name:" (not "name := value"); simulator-specific variants are hidden
TARGET_RE = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_-]*)\s*:(?!=)", re.M)
SIM_SUFFIX_RE = re.compile(r"_(VCS|Questa|QUESTA|questa|vcs|VERILATOR|Verilator|verilator|IUS|Xcelium|XCELIUM)$")
# test targets of a Makefile: TC1, test2, testcase_3, run_test, run_test1, run_sim2, run_tb1, run_class, run1 ...
# (not the helper targets: compile, report, coverage, regression, clean ...)
TEST_TARGET_RE = re.compile(r"(?i)^(tc_?\d+\w*|tests?(_?\w+)?|testcase\w*|run_\w+|run\d+)$")
NOT_TEST_RE = re.compile(r"(?i)(regress|report|cov|clean|cmp|compile|build|lint|synth|wave|html|help|verdi|^lib$|_lib$)")
SKIP_DIR_RE = re.compile(r"^(obj_|\.|__pycache__)|_(html|annot|bins)$")
# a source position in tool output: "../rtl/alu.sv:12:", "%Error: tb.sv:3:5:", "[Makefile:126: sim]"
SRC_REF_RE = re.compile(r"((?:[A-Za-z]:[\\/])?(?:[\w.\-]+[\\/])*[\w\-.]*\.(?:sv|svh|v|vh|sva|vhd|vhdl|f|mk)|Makefile)[:(](\d+)")
def tidy_refs(line):
    """File paths in tool messages, shown tidy: '../rtl\\../rtl\\alu.sv:3' -> '../rtl/alu.sv:3'."""
    if "\\" not in line and "/." not in line:
        return line
    return SRC_REF_RE.sub(lambda m: os.path.normpath(m.group(1)).replace("\\", "/") + line[m.end(1):m.end()], line)


ANSI_RE = re.compile(r"\x1b(\[[0-9;?]*[A-Za-z]|\][^\x07]*\x07|[()][A-Z0-9])")


def tool_env():
    """Same environment as Verification_Terminal.cmd: bundle tools only."""
    env = dict(os.environ)
    sysroot = env.get("SystemRoot", r"C:\Windows")
    env["PATH"] = ";".join([
        str(BUNDLE / "opt" / "surfer"), str(BUNDLE / "opt" / "graphviz" / "bin"), str(BUNDLE / "opt" / "sv2v"), str(BUNDLE / "opt" / "ovf_cov"),
        str(BUNDLE / "ucrt64" / "bin"), str(BUNDLE / "usr" / "bin"),
        sysroot + r"\System32", sysroot, sysroot + r"\System32\WindowsPowerShell\v1.0"])
    env["MSYSTEM"] = "UCRT64"
    env["CHERE_INVOKING"] = "1"
    env["MSYS2_PATH_TYPE"] = "inherit"
    env["UVM_HOME"] = str(BUNDLE / "opt" / "uvm" / "src").replace("\\", "/")
    env.setdefault("HOME", env.get("USERPROFILE", str(Path.home())))
    return env


ENV = tool_env()


def shq(text):
    return "'" + str(text).replace("'", "'\\''") + "'"


def detect(project):
    """Return (flow, run_dir) for a project folder: design, sv, uvm, basic or make.
    The folder may also be the run folder itself (the one that holds the Makefile, e.g. sim/).
    'make' = any other Makefile (for example a lab Makefile with TC1, regress_12, ...): its own
    targets are used."""
    p = Path(project)
    if (p / "simdir" / "Makefile").exists():
        return "design", p / "simdir"
    if p.name == "simdir" and (p / "Makefile").exists():
        return "design", p
    run_dir = p / "sim" if (p / "sim" / "Makefile").exists() else (p if (p / "Makefile").exists() else None)
    if run_dir is None:
        return None, None
    text = (run_dir / "Makefile").read_text(errors="replace")
    if re.search(r"^TC%:", text, re.M):
        return "basic", run_dir
    # the bundled SV/UVM Makefiles have run, regress and cov; any other Makefile: its own targets
    if not all(re.search(r"^{}\s*:".format(t), text, re.M) for t in ("run", "regress", "cov")):
        return "make", run_dir
    if "UVM_HOME" in text:
        return "uvm", run_dir
    return "sv", run_dir


def make_targets(run_dir):
    """User-facing targets of a Makefile in file order: no .PHONY/.SUFFIXES, no file names
    (with a dot), no simulator-specific variants like TC1_VCS or TC1_VERILATOR."""
    names = []
    for name in TARGET_RE.findall(makefile_text(run_dir)):
        if SIM_SUFFIX_RE.search(name) or name in names:
            continue
        names.append(name)
    return names


def is_test_target(name):
    return bool(TEST_TARGET_RE.match(name)) and not NOT_TEST_RE.search(name)


def make_var(text, var):
    """Value of 'VAR = value' (also ?=, :=) in a Makefile text, or ''."""
    m = re.search(r"^{}\s*[:?]?=[ \t]*(\S*)".format(re.escape(var)), text, re.M)
    return m.group(1) if m else ""


def target_recipe(text, target):
    """The command lines (starting with a tab) under 'target:' in a Makefile text."""
    m = re.search(r"^{}\s*:(?!=)[^\n]*\n((?:\t[^\n]*(?:\n|$))*)".format(re.escape(target)), text, re.M)
    return m.group(1) if m else ""


def uvm_test_of(text, target):
    """UVM test class a Makefile target runs: +UVM_TESTNAME=<name> in its commands, or a variable
    TEST.. given to it (e.g. $(call run_tc,1,$(TEST1)) with TEST1 = ram_single_addr_test). '' if none."""
    rec = target_recipe(text, target)
    m = re.search(r"UVM_TESTNAME=(\$\(\w+\)|\w+)", rec)
    names = [m.group(1)] if m else ["$({})".format(v) for v in re.findall(r"\$\((TEST\w*|TC\w*)\)", rec)]
    for n in names:
        v = make_var(text, n[2:-1]) if n.startswith("$(") else n
        if re.match(r"^[A-Za-z_]\w*$", v or ""):
            return v
    return ""


def verbosity_var(text):
    """Name of the Makefile variable for the UVM verbosity (VERBOSITY or UVM_VERBOSITY), or ''."""
    return next((v for v in ("VERBOSITY", "UVM_VERBOSITY")
                 if re.search(r"^{}\s*[:?]?=".format(v), text, re.M)), "")


def guess_kind(flow, run_dir):
    """Project type from the flow and the Makefile: design, sv or uvm."""
    if flow in ("design", "uvm"):
        return flow
    if flow in ("sv", "basic"):
        return "sv"
    text = makefile_text(run_dir) if run_dir else ""
    if re.search(r"UVM_HOME|UVM_TESTNAME|uvm_pkg|uvmrun", text):
        return "uvm"
    if text and "verilator" not in text.lower() and re.search(r"iverilog|vrun", text):
        return "design"
    return "sv"


def project_folders(top, limit=400):
    """Folders of a project, relative ('.' = the project folder), without build/report folders."""
    top = Path(top)
    out = ["."]
    for dp, dns, _ in os.walk(top):
        dns[:] = sorted(d for d in dns if not SKIP_DIR_RE.search(d))
        rel = Path(dp).relative_to(top).as_posix()
        if rel != ".":
            out.append(rel)
        if len(out) >= limit:
            break
    return out


def folder_error(rel):
    """'' if rel is a usable folder path inside a project (a/b/c, or . for the project folder), else the reason."""
    parts = [p for p in re.split(r"[\\/]+", rel.strip()) if p not in ("", ".")]
    for p in parts:
        if p == ".." or not re.match(r"^[A-Za-z0-9_][\w.-]*$", p) or ":" in p:
            return "Folder names: letters, digits, _ . - only (no spaces, no ..). Use / for a folder inside a folder."
    return ""


def make_simulator(run_dir):
    """(extra make argument, Makefile default) for Makefiles with a SIMULATOR switch.
    If the Makefile has *_VERILATOR targets, every call gets SIMULATOR=VERILATOR."""
    text = makefile_text(run_dir)
    m = re.search(r"^SIMULATOR\s*[:?]?=\s*(\S+)", text, re.M)
    if not m:
        return "", ""
    if re.search(r"^\w+_VERILATOR\s*:", text, re.M):
        return "SIMULATOR=VERILATOR", m.group(1)
    return "", m.group(1)


def make_seed_arg(run_dir, test, seed):
    """SEEDn=<seed> for test TCn if the Makefile has SEEDn, else SEED=<seed> if it has SEED, else ''."""
    seed = seed.strip()
    if not seed:
        return ""
    text = makefile_text(run_dir)
    n = re.search(r"(\d+)$", test or "")
    if n and re.search(r"^SEED{}\s*[:?]?=".format(n.group(1)), text, re.M):
        return "SEED{}={}".format(n.group(1), seed)
    if re.search(r"^SEED\s*[:?]?=", text, re.M):
        return "SEED={}".format(seed)
    return ""


def newest_file(folder, patterns, must_contain=None):
    """The most recently changed file in folder matching one of the glob patterns
    (optionally containing a text in its first 4000 characters)."""
    files = [f for pat in patterns for f in Path(folder).glob(pat) if f.is_file()]
    if must_contain:
        files = [f for f in files if must_contain in f.read_text(errors="replace")[:4000]]
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


def makefile_text(run_dir):
    mk = Path(run_dir) / "Makefile"
    return mk.read_text(errors="replace") if mk.exists() else ""


def tests_from(run_dir):
    m = TESTS_RE.search(makefile_text(run_dir))
    return m.group(1).split() if m else []


def has_target(run_dir, target):
    return re.search(r"^{}\s*:".format(re.escape(target)), makefile_text(run_dir), re.M) is not None


def basic_tb_skipped(run_dir):
    """Basic Makefile whose TB line reads only ../tb/*.sv: the .v testbench files it skips."""
    m = re.search(r"^TB\s*[:?]?=(.*)$", makefile_text(run_dir), re.M)
    if not m or "*.v" in m.group(1) or "*.sv" not in m.group(1):
        return []
    tb = Path(run_dir).parent / "tb"
    return sorted(f.name for f in tb.glob("*.v")) if tb.is_dir() else []


def shell_command(run_dir, cmd):
    """bash --login -c 'cd <dir> && <cmd>' with the bundle's tools."""
    script = "cd {} && {}".format(shq(str(run_dir).replace("\\", "/")), cmd)
    return [str(BASH), "--login", "-c", script]


def make_command(run_dir, args):
    """bash --login -c 'cd <dir> && make <args>' with the bundle's tools."""
    return shell_command(run_dir, "make --no-print-directory " + args)


def file_kind(path):
    """Verilog / SystemVerilog / UVM, from the extension and the contents."""
    p = Path(path)
    if p.suffix.lower() == ".v":
        return "Verilog"
    try:
        text = p.read_text(errors="replace")
    except OSError:
        text = ""
    return "UVM" if re.search(r"uvm_pkg|uvm_macros|extends\s+uvm_", text) else "SystemVerilog"


KIND_TOOL = {"Verilog": "vrun", "SystemVerilog": "svrun", "UVM": "uvmrun"}
PKG_RE = re.compile(r"^\s*package\s+[A-Za-z_]", re.M)


def order_single_files(paths):
    """Several files for the Single file tab: packages first (they must be compiled before their users)."""
    def is_pkg(p):
        try:
            return bool(PKG_RE.search(Path(p).read_text(errors="replace")))
        except OSError:
            return False
    paths = [str(Path(p)) for p in paths]
    return [p for p in paths if is_pkg(p)] + [p for p in paths if not is_pkg(p)]


def path_key(p):
    """One spelling per file (this Python mixes forward and back slashes in paths)."""
    return str(p).replace("\\", "/").lower()


def files_kind(paths):
    """UVM if one file uses UVM, else SystemVerilog if one file is not plain Verilog, else Verilog."""
    kinds = {file_kind(p) for p in paths}
    return next(k for k in ("UVM", "SystemVerilog", "Verilog") if k in kinds or k == "Verilog")


def single_file_command(path, lint=False, extra="", mode="", kind=None, more=()):
    """vrun (Verilog), svrun (SystemVerilog/SVA) or uvmrun (UVM) for one file, like 'vcs file.sv -R'.
    mode: '' = compile + simulate, 'compile' = compile only, 'sim' = simulate the last compile.
    more: other files compiled with it (named relative to the first file's folder)."""
    p = Path(path)
    tool = KIND_TOOL[kind or file_kind(p)]
    flag = " --lint" if lint else (" --" + mode if mode else "")
    names = [p.name]
    for m in more:
        try:
            names.append(os.path.relpath(str(m), str(p.parent)).replace("\\", "/"))
        except ValueError:                      # another drive
            names.append(str(Path(m)).replace("\\", "/"))
    cmd = "{} {}{}".format(tool, " ".join(shq(n) for n in names), flag)
    if extra.strip():
        cmd += " " + extra.strip()
    return p.parent, cmd


def uvm_tests(files):
    """(names of the UVM tests in the files, True if run_test("name") in the code already names one)."""
    text = "\n".join(strip_comments(Path(f).read_text(errors="replace")) for f in files)
    base = dict(re.findall(r"\bclass\s+(\w+)\s+extends\s+(\w+)", text))

    def is_test(name):
        seen = set()
        while name in base and name not in seen:
            seen.add(name)
            name = base[name]
        return name == "uvm_test"
    tests = [n for n in base if is_test(n)]
    leaf = [n for n in tests if n not in base.values()]             # the tests before their base classes
    return leaf + [n for n in tests if n not in leaf], bool(re.search(r'\brun_test\s*\(\s*"\w+"', text))


def files_command(proj, kind, files, chosen=False, step="", waves=False, cov=False, sva=False, top="", seed="", test="",
                  verbosity="", extra=""):
    """vrun / svrun / uvmrun for a project folder without a Makefile (it runs in proj).
    files: the sources; chosen: exactly these files, else every folder that holds one of them.
    step: '' = compile what changed + simulate, 'compile' or 'lint'."""
    proj = Path(proj)
    files = [Path(f) for f in files]
    src = [f for f in files if f.suffix.lower() in HDL_EXTS]
    tool = "uvmrun" if kind == "uvm" else "vrun" if kind == "design" and all(f.suffix.lower() == ".v" for f in src) else "svrun"
    rel = lambda p: os.path.relpath(str(p), str(proj)).replace("\\", "/")
    if chosen:
        items = [rel(f) for f in order_single_files(src)]
    else:
        items = list(dict.fromkeys(rel(f.parent) for f in src))
        for d in dict.fromkeys(rel(f.parent) for f in files):
            if d not in items:                                      # a folder with include files only
                items += ["-I", d]
    words = [tool] + [i if re.match(r"^[\w./-]+$", i) else shq(i) for i in items]
    if step:
        words.append({"compile": "-c", "lint": "-l"}[step])
    if top:
        words += ["--top", top]
    if step != "lint":
        if sva and tool != "vrun":
            words.append("-a")
        else:
            words += ["-w"] * bool(waves) + ["-C"] * bool(cov and tool != "vrun")
        if step != "compile":
            if tool != "vrun" and seed.strip():
                words += ["--seed", seed.strip()]
            if tool == "uvmrun":
                words += (["-t", test] if test else []) + (["-v", verbosity.replace("UVM_", "")] if verbosity else [])
        if extra.strip():
            words.append(extra.strip())
    return " ".join(words)


def files_outputs(lines):
    """{'log', 'wave', 'cov'}: file names that vrun / svrun / uvmrun printed."""
    out = {}
    for line in lines:
        m = re.match(r"== \w+: simulating \(log: (.+)\)$", line)
        if m:
            out["log"], out["cov"] = m.group(1), re.sub(r"\.log$", "", m.group(1)) + "_cov_report.txt"
        m = re.match(r"Waveform: (.+?)(   \(open it: .*\))?$", line)
        if m:
            out["wave"] = m.group(1)
    return out


class Job:
    """A Windows job object: every process started by a run belongs to it, so Stop can end them all.
    (taskkill /T misses MSYS programs, e.g. the simulation that make started.)"""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.nt = ctypes.WinDLL("ntdll")
        self.k.CreateJobObjectW.restype = wintypes.HANDLE
        self.k.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
        self.k.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        self.k.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
        self.k.CloseHandle.argtypes = (wintypes.HANDLE,)
        self.nt.NtResumeProcess.argtypes = (wintypes.HANDLE,)
        self.handle = self.k.CreateJobObjectW(None, None)

    def start(self, cmd, **kw):
        """Start cmd suspended, put it in the job, then let it run (no child can escape)."""
        kw["creationflags"] = kw.get("creationflags", 0) | 0x00000004   # CREATE_SUSPENDED
        proc = subprocess.Popen(cmd, **kw)
        if self.handle:
            self.k.AssignProcessToJobObject(self.handle, int(proc._handle))
        self.nt.NtResumeProcess(int(proc._handle))
        return proc

    def kill(self):
        if self.handle:
            self.k.TerminateJobObject(self.handle, 1)

    def close(self):
        if self.handle:
            self.k.CloseHandle(self.handle)
            self.handle = None


def start_make(run_dir, args, shell=None):
    """Start 'make <args>' (or a shell command) in its own job; returns (process, job)."""
    job = Job()
    cmd = shell_command(run_dir, shell) if shell else make_command(run_dir, args)
    proc = job.start(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     env=ENV, creationflags=NO_WINDOW, text=True, encoding="utf-8", errors="replace")
    return proc, job


def run_make_shell(run_dir, cmd, on_line):
    """Run one shell command (e.g. svrun file.sv) in run_dir, call on_line per line, return exit code."""
    proc, job = start_make(run_dir, "", shell=cmd)
    for line in proc.stdout:
        on_line(line.rstrip("\r\n"))
    rc = proc.wait()
    job.close()
    return rc


def run_make(run_dir, args, on_line):
    """Run one make command, call on_line(text) per output line, return exit code."""
    proc, job = start_make(run_dir, args)
    for line in proc.stdout:
        on_line(line.rstrip("\r\n"))
    rc = proc.wait()
    job.close()
    return rc


def coverage_from(lines):
    found = {}
    for line in lines:
        m = COV_RE.match(line)
        if m:
            found[m.group(1)] = float(m.group(2))
    return found


def min_sec(secs):
    """Elapsed time as min:sec, e.g. 0:07, 1:32, 12:05."""
    secs = max(int(secs), 0)
    return "{}:{:02d}".format(secs // 60, secs % 60)


def line_tag(line):
    low = line.lower()
    if "%error" in low or "assertion failed" in low or "fail" in low or "error:" in low:
        if "uvm_error :    0" not in low and "errors=0" not in low:
            return "bad"
    if "%warning" in low or "warning" in low:
        return "warn"
    if "pass" in low or "created" in low or "completed" in low:
        return "good"
    return ""


def single_starter(name, kind):
    """Small working starter file for the Single file tab (prints something, so the Console shows output)."""
    if kind == "Verilog":
        return ("`timescale 1ns/1ps\n"
                "// {n}.v : Verilog file. Compile and Simulate with vrun (Icarus Verilog).\n"
                "module {n};\n"
                "  reg       clk = 0;\n"
                "  reg [3:0] count = 0;\n\n"
                "  always #5 clk = ~clk;\n"
                "  always @(posedge clk) count <= count + 1;\n\n"
                "  initial begin\n"
                "    $dumpfile(\"dump.vcd\");      // waveform: click Waveform after Simulate\n"
                "    $dumpvars(0, {n});\n"
                "    repeat (8) @(negedge clk) $display(\"time=%0t count=%0d\", $time, count);\n"
                "    $finish;\n"
                "  end\n"
                "endmodule\n").format(n=name)
    if kind == "UVM":
        return ("// {n}.sv : UVM file. Compile once, then Simulate (uvmrun = Verilator + UVM library).\n"
                "// Choose the test with Arguments, e.g. +UVM_TESTNAME={n}_test\n"
                "`include \"uvm_macros.svh\"\n"
                "import uvm_pkg::*;\n\n"
                "class {n}_test extends uvm_test;\n"
                "  `uvm_component_utils({n}_test)\n"
                "  function new(string name, uvm_component parent);\n"
                "    super.new(name, parent);\n"
                "  endfunction\n"
                "  task run_phase(uvm_phase phase);\n"
                "    phase.raise_objection(this);\n"
                "    `uvm_info(\"TEST\", \"Hello from {n}_test\", UVM_LOW)\n"
                "    phase.drop_objection(this);\n"
                "  endtask\n"
                "endclass\n\n"
                "module {n};\n"
                "  initial run_test(\"{n}_test\");\n"
                "endmodule\n").format(n=name)
    return ("// {n}.sv : SystemVerilog file. Compile and Simulate with svrun (Verilator).\n"
            "module {n};\n"
            "  class packet;\n"
            "    rand bit [7:0] addr;\n"
            "    constraint c_addr {{ addr inside {{[10:20]}}; }}\n"
            "  endclass\n\n"
            "  initial begin\n"
            "    static packet p = new();\n"
            "    repeat (5) begin\n"
            "      void'(p.randomize());\n"
            "      $display(\"addr = %0d\", p.addr);\n"
            "    end\n"
            "    $finish;\n"
            "  end\n"
            "endmodule\n").format(n=name)


def module_skeleton(name, is_tb, ext):
    sig = "logic" if ext == ".sv" else "reg"
    wire = "logic" if ext == ".sv" else "wire"
    if is_tb:
        return ("`timescale 1ns/1ps\nmodule {n};\n  {s} clk = 0;\n  always #5 clk = ~clk;\n\n"
                "  initial begin\n    $dumpfile(\"dump.vcd\");\n    $dumpvars(0, {n});\n"
                "    // drive inputs and check outputs here\n    #100;\n"
                "    $display(\"PASS: all checks passed\");\n    $finish;\n  end\nendmodule\n").format(n=name, s=sig)
    return "module {n} (\n  input  {w} clk,\n  input  {w} rst_n\n);\n\nendmodule\n".format(n=name, w=wire)


def file_rule_error(flow, where, ext, reads_sv=False):
    """The Makefiles find files by extension; refuse combinations they would silently ignore.
    reads_sv: a design project made with New project (its Makefile reads .v and .sv)."""
    if flow == "design" and ext not in (".v",) + ((".sv", ".svh", ".vh") if reads_sv else ()):
        return "The Design flow (Icarus) reads .v files only. Choose .v."
    if flow in ("sv", "uvm", "basic") and where == "tb" and ext != ".sv":
        return "In this flow testbench files must be .sv (the Makefile reads tb/*.sv). Choose .sv."
    return ""


# ------------------------------------------------------------------ project explorer: modules and hierarchy
HDL_EXTS = (".v", ".sv")
HDL_INC_EXTS = (".vh", ".svh")
MOD_DECL_RE = re.compile(r"\b(module|macromodule|program|interface)\s+(?:(?:automatic|static)\s+)?([A-Za-z_]\w*)")
MOD_END = {"module": "endmodule", "macromodule": "endmodule", "program": "endprogram", "interface": "endinterface"}
COMMENT_RE = re.compile(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/', re.S)
IDENT_RE = re.compile(r"[A-Za-z_]\w*")


def strip_comments(text):
    """Comments and the text inside strings become spaces (line numbers stay right)."""
    def blank(m):
        s = m.group(0)
        return '"' + " " * (len(s) - 2) + '"' if s.startswith('"') else re.sub(r"[^\n]", " ", s)
    return COMMENT_RE.sub(blank, text)


def skip_parens(text, i):
    """text[i] == '(' -> index just after the matching ')', or -1."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return j + 1
    return -1


def skip_ws(text, i):
    while i < len(text) and text[i].isspace():
        i += 1
    return i


def scan_modules(files):
    """{module: {file, line, kind, ports, insts: [(instance, module, line)]}} for the given .v/.sv files.
    An instance is: module name, optional #(...), instance name, optional [range], '('."""
    mods, bodies = {}, {}
    for f in files:
        try:
            text = strip_comments(Path(f).read_text(errors="replace"))
        except OSError:
            continue
        pos = 0
        while True:
            m = MOD_DECL_RE.search(text, pos)
            if not m:
                break
            kind, name = m.groups()
            end = text.find(MOD_END[kind], m.end())
            end = len(text) if end < 0 else end
            i = skip_ws(text, m.end())
            while text.startswith("import", i):                  # module m import p::*; (...)
                k = text.find(";", i)
                i = skip_ws(text, k + 1) if 0 < k < end else end
            if text.startswith("#", i):                          # parameter list #( ... )
                i = skip_ws(text, i + 1)
                if text.startswith("(", i):
                    i = max(skip_parens(text, i), i + 1)
                i = skip_ws(text, i)
            ports = False
            if text.startswith("(", i):
                close = skip_parens(text, i)
                ports = bool(text[i + 1:close - 1].strip()) if close > 0 else True
                i = close if close > 0 else i
            semi = text.find(";", i)
            body_start = semi + 1 if 0 <= semi < end else i
            if name not in mods:                                 # the first definition wins
                mods[name] = {"file": str(f), "line": text.count("\n", 0, m.start(2)) + 1, "kind": kind,
                              "ports": ports, "insts": []}
                bodies[name] = (text, body_start, end)
            pos = end + 1
    if not mods:
        return mods
    known = re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(mods, key=len, reverse=True)) + r")\b")
    for name, (text, start, end) in bodies.items():
        for m in known.finditer(text, start, end):
            if m.start() > 0 and text[m.start() - 1] in ".$`'":   # a.b, $name, `define, 'name
                continue
            i = skip_ws(text, m.end())
            if text.startswith("#", i):
                i = skip_ws(text, i + 1)
                if not text.startswith("(", i):
                    continue
                i = skip_parens(text, i)
                if i < 0:
                    continue
                i = skip_ws(text, i)
            im = IDENT_RE.match(text, i)
            if not im:
                continue
            j = skip_ws(text, im.end())
            if text.startswith("[", j):                          # instance array u[3:0]
                k = text.find("]", j)
                j = skip_ws(text, k + 1) if k > 0 else j
            if text.startswith("(", j) and m.group(1) != name:
                mods[name]["insts"].append((im.group(0), m.group(1), text.count("\n", 0, m.start()) + 1))
    return mods


def module_roots(mods, names):
    """Modules of names that no module of names instantiates (the tops of the hierarchy), sorted."""
    used = {child for n in names for _, child, _ in mods[n]["insts"]}
    return sorted(n for n in names if n not in used)


def subtree_size(mods, name, seen=None):
    seen = set() if seen is None else seen
    if name in seen or name not in mods:
        return 0
    seen.add(name)
    return 1 + sum(subtree_size(mods, c, seen) for _, c, _ in mods[name]["insts"])


def guess_tops(mods, rtl_names, tb_names):
    """(design top, testbench top) chosen the way a trainee would: the testbench top is a module in tb/
    that nobody instantiates (no ports preferred); the design top is the design module it instantiates,
    else the design module with the biggest hierarchy."""
    tb_roots = module_roots(mods, [n for n in tb_names if mods[n]["kind"] != "interface"])
    tb_roots.sort(key=lambda n: (mods[n]["ports"], not re.search(r"(?i)tb|test|bench|top", n), n))
    tb_top = tb_roots[0] if tb_roots else ""
    design = [c for _, c, _ in (mods[tb_top]["insts"] if tb_top else [])
              if c in rtl_names and mods[c]["kind"] != "interface"]
    if not design:
        roots = module_roots(mods, [n for n in rtl_names if mods[n]["kind"] != "interface"])
        roots.sort(key=lambda n: (-subtree_size(mods, n), n))
        design = roots
    return (design[0] if design else ""), tb_top


MAKE_FILE_RE = re.compile(r"(?i)^(makefile.*|gnumakefile|.+\.mk|.+\.f)$")


def make_files(folder, limit=50):
    """Makefiles (and .mk include files, .f file lists) under folder, without build/output folders."""
    out = []
    folder = Path(folder)
    if not folder.is_dir():
        return out
    for dp, dns, fns in os.walk(folder):
        dns[:] = sorted(d for d in dns if not SKIP_DIR_RE.search(d) and not d.startswith(("svrun_", "vrun_", "obj_dir")))
        for fn in sorted(fns):
            if MAKE_FILE_RE.match(fn):
                out.append(Path(dp) / fn)
                if len(out) >= limit:
                    return out
    return out


def hdl_files(folder, limit=400):
    """.v/.sv files (and include files) under folder, without build/output folders."""
    out = []
    folder = Path(folder)
    if not folder.is_dir():
        return out
    for dp, dns, fns in os.walk(folder):
        dns[:] = sorted(d for d in dns if not SKIP_DIR_RE.search(d) and not d.startswith(("svrun_", "vrun_", "obj_dir")))
        for fn in sorted(fns):
            if fn.lower().endswith(HDL_EXTS + HDL_INC_EXTS) and fn != "oss_dump.v":
                out.append(Path(dp) / fn)
                if len(out) >= limit:
                    return out
    return out


def set_make_var(makefile, var, value):
    """Write 'VAR ?= value' into the Makefile (the line that sets VAR, else a new line at the top)."""
    mk = Path(makefile)
    text = mk.read_text(errors="replace")
    rx = re.compile(r"(?m)^({}[ \t]*\??=)[^\n]*$".format(re.escape(var)))
    if rx.search(text):
        text = rx.sub(lambda m: "{} {}".format(m.group(1), value), text, count=1)
    else:
        text = "{} ?= {}\n".format(var, value) + text
    mk.write_text(text, newline="\n")


# ------------------------------------------------------------------ coverage reports (HTML)
SECTION_RE = re.compile(r"^(\S.*?):\s*$")
METRIC_RE = re.compile(r"^\s+(\w+)\s*:\s*([\d.]+)%\s*\(\s*(\d+)/\s*(\d+)\)")
CG_RE = re.compile(r"^\s+(\S+)\s*:\s*([\d.]+)%\s*\(\s*(\d+)/\s*(\d+)\)")
CODE_KINDS = ("line", "toggle", "branch", "expr")


def parse_cov_report(text):
    """Split verilator_coverage --report summary,hier output into sections."""
    sections, current, owner = {}, None, None
    for raw in text.splitlines():
        m = SECTION_RE.match(raw)
        if m and not raw.startswith(" "):
            current, owner = m.group(1), None
            sections[current] = []
            continue
        if current is None or not raw.strip():
            continue
        if current == "Covergroup Coverage Summary":
            c = CG_RE.match(raw)
            if c:
                sections[current].append((c.group(1), float(c.group(2)), int(c.group(3)), int(c.group(4))))
            continue
        mm = METRIC_RE.match(raw)
        if mm and current == "Coverage Summary":
            sections[current].append((None, mm.group(1), float(mm.group(2)), int(mm.group(3)), int(mm.group(4))))
        elif mm:
            sections[current].append((owner, mm.group(1), float(mm.group(2)), int(mm.group(3)), int(mm.group(4))))
        else:
            owner = raw.strip()
    return sections


def _bar(pct):
    color = "#1a7f37" if pct >= 90 else ("#b26a00" if pct >= 50 else "#c62828")
    return ('<div class="bar"><div style="width:{:.0f}%;background:{}"></div></div>'
            '<span style="color:{}">{:.1f}%</span>').format(pct, color, color, pct)


def _page(title, body):
    return ("<!doctype html><html><head><meta charset='utf-8'><title>{t}</title><style>"
            "body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#222}}"
            "table{{border-collapse:collapse;margin:8px 0 20px}}td,th{{padding:4px 12px;border-bottom:1px solid #ddd;text-align:left}}"
            ".bar{{display:inline-block;width:140px;height:10px;background:#eee;margin-right:8px;vertical-align:middle}}"
            ".bar div{{height:10px}}.miss{{background:#fdecea}}.note{{color:#666;font-size:13px}}"
            "</style></head><body><h1>{t}</h1>{b}</body></html>").format(t=title, b=body)


def write_coverage_html(run_dir):
    """Create code_coverage.html and functional_coverage.html from cov_report.txt (or cov_summary.txt)."""
    run_dir = Path(run_dir)
    src = run_dir / "cov_report.txt"
    if not src.exists():
        src = run_dir / "cov_summary.txt"
    if not src.exists():
        return None, None
    sec = parse_cov_report(src.read_text(errors="replace"))
    summary = sec.get("Coverage Summary", [])
    rows = "".join("<tr><td>{}</td><td>{}</td><td>{}/{}</td></tr>".format(k, _bar(p), a, b)
                   for _, k, p, a, b in summary if k in CODE_KINDS)
    body = "<h2>Overall code coverage</h2><table><tr><th>Type</th><th>Coverage</th><th>Hit/total</th></tr>{}</table>".format(rows)
    for title in ("Design Unit Coverage Summary", "Hierarchy Coverage Summary"):
        items = [r for r in sec.get(title, []) if r[1] in CODE_KINDS]
        if items:
            body += "<h2>{}</h2><table><tr><th>Module / instance</th><th>Type</th><th>Coverage</th><th>Hit/total</th></tr>".format(
                "Per module (design unit)" if title.startswith("Design") else "Per instance (hierarchy)")
            for owner, k, p, a, b in items:
                body += "<tr{}><td>{}</td><td>{}</td><td>{}</td><td>{}/{}</td></tr>".format(
                    ' class="miss"' if p < 100 else "", owner, k, _bar(p), a, b)
            body += "</table>"
    if (run_dir / "cov_html" / "index.html").exists():
        body += '<p><a href="cov_html/index.html">Line-by-line source view (lcov HTML)</a></p>'
    body += ('<p class="note">Source lines that were never executed are marked %00 in the cov_annot/ folder. '
             'Generated from {}.</p>').format(src.name)
    code = run_dir / "code_coverage.html"
    code.write_text(_page("Code coverage", body), encoding="utf-8")

    cg = sec.get("Covergroup Coverage Summary", [])
    users = [r for r in sec.get("Hierarchy Coverage Summary", []) if r[1] == "user"]
    fbody = ""
    if cg:
        fbody += "<h2>Covergroups, coverpoints and bins</h2><table><tr><th>Name</th><th>Coverage</th><th>Hit/total</th></tr>"
        for name, p, a, b in cg:
            depth = name.count(".")
            fbody += "<tr{}><td style='padding-left:{}px'>{}</td><td>{}</td><td>{}/{}</td></tr>".format(
                ' class="miss"' if p < 100 else "", 12 + 18 * max(depth - 1, 0), name, _bar(p), a, b)
        fbody += "</table>"
    covers = [r for r in users if "." in (r[0] or "") and r[0].split(".")[-1].startswith(("c_", "cov", "cp_"))] or users
    if covers:
        fbody += ("<h2>Assertion cover properties (user)</h2><table><tr><th>Instance / cover</th><th>Coverage</th>"
                  "<th>Hit/total</th></tr>")
        for owner, k, p, a, b in covers:
            fbody += "<tr{}><td>{}</td><td>{}</td><td>{}/{}</td></tr>".format(
                ' class="miss"' if p < 100 else "", owner, _bar(p), a, b)
        fbody += "</table>"
    if not fbody:
        fbody = "<p>No functional coverage found. Add covergroups (and SVA cover properties) to your testbench.</p>"
    fbody += '<p class="note">Bins that were never hit are shaded red. Details per bin: cov_covergroup/ folder.</p>'
    func = run_dir / "functional_coverage.html"
    func.write_text(_page("Functional coverage", fbody), encoding="utf-8")
    return code, func


# ------------------------------------------------------------------ result tabs: data helpers
VCD_MAX_BYTES = 60 * 1024 * 1024


def parse_vcd(path):
    """Read a VCD file. Returns {'timescale', 'end', 'signals': [{name, width, id}], 'changes': {id: (times, values)}}."""
    path = Path(path)
    if path.stat().st_size > VCD_MAX_BYTES:
        raise ValueError("{} is {:.0f} MB; the built-in viewer reads up to {:.0f} MB. Use 'Open in Surfer'.".format(
            path.name, path.stat().st_size / 1e6, VCD_MAX_BYTES / 1e6))
    text = path.read_text(errors="replace")
    head, sep, body = text.partition("$enddefinitions")
    if not sep:
        raise ValueError("{} is not a VCD file (no $enddefinitions)".format(path.name))
    toks = head.split()
    signals, scope, timescale, i = [], [], "", 0
    while i < len(toks):
        t = toks[i]
        if t == "$scope" and i + 2 < len(toks):
            scope.append(toks[i + 2]); i += 3
        elif t == "$upscope":
            if scope:
                scope.pop()
            i += 1
        elif t == "$timescale":
            j = i + 1
            while j < len(toks) and toks[j] != "$end":
                timescale += toks[j]; j += 1
            i = j
        elif t == "$var" and i + 4 < len(toks):
            width, vid, ref = toks[i + 2], toks[i + 3], toks[i + 4]
            rng = toks[i + 5] if i + 5 < len(toks) and toks[i + 5].startswith("[") else ""
            signals.append({"name": ".".join(scope + [ref + rng]), "width": int(width) if width.isdigit() else 1,
                            "id": vid})
            i += 5
        else:
            i += 1
    changes = {s["id"]: ([], []) for s in signals}
    btoks = body.split()
    t, end, k = 0, 0, 1   # skip the "$end" that closes $enddefinitions
    while k < len(btoks):
        tok = btoks[k]
        c = tok[0]
        if c == "#":
            try:
                t = int(tok[1:]); end = max(end, t)
            except ValueError:
                pass
        elif c in "bBrR" and k + 1 < len(btoks):
            vid = btoks[k + 1]; k += 1
            if vid in changes:
                tl, vl = changes[vid]
                if not vl or vl[-1] != tok[1:] or tl[-1] != t:
                    tl.append(t); vl.append(tok[1:])
        elif c in "01xXzZuUwWlLhH-":
            vid = tok[1:]
            if vid in changes:
                tl, vl = changes[vid]
                tl.append(t); vl.append(c.lower())
        elif tok == "$comment":
            while k < len(btoks) and btoks[k] != "$end":
                k += 1
        k += 1
    return {"timescale": timescale or "1s", "end": end, "signals": signals, "changes": changes}


FST_MAX_BYTES = 40 * 1024 * 1024


def _uvarint(b, p):
    """Unsigned LEB128 at b[p]: (value, next position)."""
    v = s = 0
    while True:
        c = b[p]
        p += 1
        v |= (c & 0x7F) << s
        s += 7
        if c < 0x80:
            return v, p


def _svarint(b, p):
    """Signed LEB128 at b[p]: (unsigned value, signed value, next position)."""
    v, q = _uvarint(b, p)
    bits = 7 * (q - p)
    return v, (v - (1 << bits) if b[q - 1] & 0x40 else v), q


def _lz4_block(src, size):
    """LZ4 block format (no frame), as the FST writer uses it."""
    dst = bytearray()
    i, n = 0, len(src)
    while i < n:
        tok = src[i]
        i += 1
        lit = tok >> 4
        if lit == 15:
            while True:
                c = src[i]
                i += 1
                lit += c
                if c != 255:
                    break
        dst += src[i:i + lit]
        i += lit
        if i >= n:
            break
        off = src[i] | (src[i + 1] << 8)
        i += 2
        ml = tok & 15
        if ml == 15:
            while True:
                c = src[i]
                i += 1
                ml += c
                if c != 255:
                    break
        ml += 4
        start = len(dst) - off
        if off >= ml:
            dst += dst[start:start + ml]
        else:
            for k in range(ml):
                dst.append(dst[start + k])
    if size and len(dst) != size:
        raise ValueError("FST: bad LZ4 data")
    return bytes(dst)


FST_X_CHARS = "xzhuwl-?"


def parse_fst(path):
    """Read an FST file (the format Verilator writes) into the same form as parse_vcd()."""
    path = Path(path)
    if path.stat().st_size > FST_MAX_BYTES:
        raise ValueError("{} is {:.0f} MB; the built-in viewer reads FST files up to {:.0f} MB. Use 'Open in Surfer'."
                         .format(path.name, path.stat().st_size / 1e6, FST_MAX_BYTES / 1e6))
    data = path.read_bytes()
    u64 = lambda p: struct.unpack_from(">Q", data, p)[0]
    timescale, blocks, hier = -9, [], None
    pos = 0
    while pos + 9 <= len(data):
        btype, blen = data[pos], u64(pos + 1)
        body = pos + 9                      # first byte after the length field
        end = pos + 1 + blen
        if blen < 8 or end > len(data):
            break
        if btype == 0:
            timescale = struct.unpack_from(">b", data, body + 64)[0]
        elif btype == 8:
            blocks.append((body, end))
        elif btype in (1, 5):
            raise ValueError("{}: this FST version is not read by the built-in viewer; use 'Open in Surfer'."
                             .format(path.name))
        elif btype == 4:
            hier = zlib.decompress(data[body + 8:end], 47)
        elif btype == 6:
            hier = _lz4_block(data[body + 8:end], u64(body))
        elif btype == 7:
            once, p = _uvarint(data, body + 8)
            hier = _lz4_block(_lz4_block(data[p:end], once), u64(body))
        pos = end
    if hier is None:
        raise ValueError("{}: no signal list found (the simulation may still be running).".format(path.name))
    # ---- signal list
    signals, widths, reals, scope = [], [], [], []
    p, n = 0, len(hier)
    while p < n:
        tag = hier[p]
        p += 1
        if tag == 254:                       # scope: type, name, component
            p += 1
            e = hier.index(0, p)
            scope.append(hier[p:e].decode(errors="replace"))
            p = hier.index(0, e + 1) + 1
        elif tag == 255:
            if scope:
                scope.pop()
        elif tag == 252:                     # attribute: type, subtype, name, value
            p = hier.index(0, p + 2) + 1
            _, p = _uvarint(hier, p)
        elif tag == 253:
            pass
        else:                                # variable: type, direction, name, width, alias
            p += 1
            e = hier.index(0, p)
            name = hier[p:e].decode(errors="replace").replace(" ", "")
            width, p = _uvarint(hier, e + 1)
            alias, p = _uvarint(hier, p)
            if alias == 0:
                widths.append(width)
                reals.append(tag in (3, 4, 20, 29))
                alias = len(widths)
            signals.append({"name": ".".join(scope + [name]), "width": max(width, 1), "id": str(alias)})
    nh = len(widths)
    changes = {str(h): ([], []) for h in range(1, nh + 1)}

    def put(h, t, v):
        tl, vl = changes[str(h)]
        if vl and vl[-1] == v:
            return
        if tl and tl[-1] == t:
            vl[-1] = v
        else:
            tl.append(t)
            vl.append(v)
    t_end = 0
    for body, end in blocks:
        # time table (at the end of the block)
        tulen, tclen, tcount = u64(end - 24), u64(end - 16), u64(end - 8)
        traw = data[end - 24 - tclen:end - 24]
        traw = zlib.decompress(traw) if tclen != tulen else traw
        times, t, q = [], 0, 0
        for _ in range(tcount):
            d, q = _uvarint(traw, q)
            t += d
            times.append(t)
        if not times:
            continue
        t_end = max(t_end, times[-1])
        # initial values
        q = body + 24
        bulen, q = _uvarint(data, q)
        bclen, q = _uvarint(data, q)
        _, q = _uvarint(data, q)
        bits = data[q:q + bclen]
        bits = zlib.decompress(bits) if bclen != bulen else bits
        q += bclen
        b = 0
        for h in range(1, nh + 1):
            w = widths[h - 1]
            if reals[h - 1]:
                put(h, times[0], repr(struct.unpack_from("<d", bits, b)[0]))
                b += 8
            elif w:
                put(h, times[0], bits[b:b + w].decode().lower())
                b += w
        # waves: handle -> data offset (or alias of another handle)
        maxh, q = _uvarint(data, q)
        pack = chr(data[q])
        wave_base = q
        pos_end = end - 24 - tclen - 8
        pos_start = pos_end - u64(pos_end)
        offs, alias_of = [0] * (maxh + 1), [0] * (maxh + 1)
        q, h, cum, prev_alias = pos_start, 1, 0, 0
        while h <= maxh and q < pos_end:
            uv, sv, q = _svarint(data, q)
            if uv & 1 == 0:
                h += uv >> 1
            else:
                val = sv >> 1
                if val > 0:
                    cum += val
                    offs[h] = cum
                elif val < 0:
                    prev_alias = alias_of[h] = -val
                else:
                    alias_of[h] = prev_alias
                h += 1
        starts = sorted(set(o for o in offs if o))
        ends = {s: (starts[i + 1] if i + 1 < len(starts) else pos_start - wave_base) for i, s in enumerate(starts)}
        for h in range(1, min(maxh, nh) + 1):
            src = h
            if alias_of[h]:
                src = alias_of[h]
                src = src if offs[src] else src
            o = offs[src] if src <= maxh else 0
            if not o:
                continue
            a = wave_base + o
            ulen, a2 = _uvarint(data, a)
            raw = data[a2:wave_base + ends[o]]
            if ulen:
                if pack == "4":
                    raw = _lz4_block(raw, ulen)
                elif pack == "Z":
                    raw = zlib.decompress(raw)
                else:
                    raise ValueError("{}: FST compression '{}' is not read by the built-in viewer; use 'Open in Surfer'."
                                     .format(path.name, pack))
            w, k, ti = widths[h - 1], 0, 0
            if reals[h - 1]:
                while k < len(raw):
                    v, k = _uvarint(raw, k)
                    ti += v >> 1
                    put(h, times[ti], repr(struct.unpack_from("<d", raw, k)[0]))
                    k += 8
            elif w == 1:
                while k < len(raw):
                    v, k = _uvarint(raw, k)
                    if v & 1:
                        ti += v >> 4
                        put(h, times[ti], FST_X_CHARS[(v >> 1) & 7])
                    else:
                        ti += v >> 2
                        put(h, times[ti], "1" if v & 2 else "0")
            elif w:
                nb = (w + 7) // 8
                while k < len(raw):
                    v, k = _uvarint(raw, k)
                    ti += v >> 1
                    if v & 1:
                        put(h, times[ti], raw[k:k + w].decode().lower())
                        k += w
                    else:
                        x = int.from_bytes(raw[k:k + nb], "big") >> (nb * 8 - w)
                        put(h, times[ti], format(x, "0{}b".format(w)))
                        k += nb
    units = {0: "1s", -1: "100ms", -2: "10ms", -3: "1ms", -4: "100us", -5: "10us", -6: "1us", -7: "100ns",
             -8: "10ns", -9: "1ns", -10: "100ps", -11: "10ps", -12: "1ps", -13: "100fs", -14: "10fs", -15: "1fs"}
    return {"timescale": units.get(timescale, "1ps"), "end": t_end, "signals": signals, "changes": changes}


def vcd_value_at(times, values, t):
    import bisect
    i = bisect.bisect_right(times, t) - 1
    return values[i] if i >= 0 else "x"


RADIX_NAMES = {"hex": "Hex", "dec": "Unsigned decimal", "sdec": "Signed decimal", "bin": "Binary"}


def assertion_rows(wave):
    """rows.json of a waveform that 'svrun -a' wrote (<name>_assert.vcd), or None."""
    wave = Path(wave)
    if not wave.name.endswith("_assert.vcd"):
        return None
    rows = wave.parent / ("svrun_" + wave.name[:-len("_assert.vcd")]) / "assert" / "rows.json"
    return rows if rows.is_file() else None


def assertion_signals(wave, signals, results=None):
    """The signals of an assertion waveform, property by property: the signals it uses, then its result. [] if it is none.
    results: a set that gets the names of the result rows."""
    rows = assertion_rows(wave)
    try:
        groups = json.loads(rows.read_text(encoding="utf-8")) if rows else []
    except (OSError, ValueError):
        return []
    known = {}
    for s in signals:
        known.setdefault(re.sub(r"\[.*", "", s["name"]), s)
    names = [".".join(p) for g in groups for p in g["signals"] + [g["row"]]]
    if results is not None:
        results.update(".".join(g["row"]) for g in groups)
    return [known[n] for n in names if n in known]


def fmt_vcd_value(v, width, radix="hex"):
    """A bus value as text: hex (default), unsigned / signed decimal or binary."""
    if width == 1 and v in ("-", "l"):
        return {"-": "inactive", "l": "FAIL"}[v]
    if width <= 1 or not v:
        return v
    if set(v) <= {"0", "1"}:
        b = v.rjust(width, "0") if len(v) < width else v      # VCD leaves out leading zeros
        n = int(b, 2)
        if radix == "bin":
            return b
        if radix == "dec":
            return str(n)
        if radix == "sdec":
            return str(n - (1 << len(b)) if b[0] == "1" else n)
        return "{:X}".format(n)
    if "x" in v or "z" in v:
        if radix == "bin":
            return v.rjust(width, v[0] if v[0] in "xz" else "0")
        return v if len(v) <= 8 else ("x" if "x" in v else "z")
    return v


def coverage_tree(text):
    """Rows (iid, parent, label, pct, hit, total) for the Coverage tab, from cov_report.txt or cov_summary.txt."""
    sec = parse_cov_report(text)
    rows, seen = [], set()

    def add(iid, parent, label, pct=None, hit=None, tot=None):
        if iid not in seen:
            seen.add(iid)
            rows.append((iid, parent, label, pct, hit, tot))
    summ = sec.get("Coverage Summary", [])
    add("code", "", "Code coverage (overall)")
    for _, k, p, a, b in summ:
        if k in CODE_KINDS:
            add("code/" + k, "code", k, p, a, b)
    for title, key, label in (("Design Unit Coverage Summary", "mod", "Code coverage per module"),
                              ("Hierarchy Coverage Summary", "inst", "Code coverage per instance")):
        items = [r for r in sec.get(title, []) if r[1] in CODE_KINDS]
        if items:
            add(key, "", label)
            for owner, k, p, a, b in items:
                add("{}/{}".format(key, owner), key, owner)
                add("{}/{}/{}".format(key, owner, k), "{}/{}".format(key, owner), k, p, a, b)
    cg_total = [r for r in summ if r[1] == "covergroup"]
    cg = sec.get("Covergroup Coverage Summary", [])
    if cg or cg_total:
        p, a, b = (cg_total[0][2], cg_total[0][3], cg_total[0][4]) if cg_total else (None, None, None)
        add("func", "", "Functional coverage (covergroups, coverpoints, bins)", p, a, b)
        names = []
        for name, p, a, b in cg:
            parent = "func"
            for prev in sorted(names, key=len, reverse=True):
                if name.startswith(prev + "."):
                    parent = "cg/" + prev
                    break
            label = name if parent == "func" else name[len(parent) - 3 + 1:]
            add("cg/" + name, parent, label, p, a, b)
            names.append(name)
    users = [r for r in sec.get("Hierarchy Coverage Summary", []) if r[1] == "user" and r[0] and "." in r[0]]
    if users:
        add("asrt", "", "Assertion cover properties")
        for owner, k, p, a, b in users:
            add("asrt/" + owner, "asrt", owner, p, a, b)
    return rows


def parse_cov_dat(path):
    """Every coverage point of a verilator_coverage .dat file: dicts with type (line, toggle, branch, expr,
    covergroup, user), file, line, desc, hier, page, bin and count. Verilator's own std package is skipped."""
    points = []
    with open(path, errors="replace") as f:
        for raw in f:
            if not raw.startswith("C '"):
                continue
            body, _, cnt = raw.rstrip("\r\n").rpartition("' ")
            kv = dict(p.split("\x02", 1) for p in body[3:].split("\x01") if "\x02" in p)
            fname = kv.get("f", "").replace("\\", "/")
            if fname.endswith(("verilated_std.sv", "oss_waves.sv")):
                continue
            try:
                count = int(cnt)
            except ValueError:
                continue
            points.append({"type": kv.get("t") or kv.get("page", "?").split("/")[0].replace("v_", ""),
                           "file": fname, "line": int(kv["l"]) if kv.get("l", "").isdigit() else 0,
                           "desc": kv.get("o", ""), "hier": kv.get("h", ""), "page": kv.get("page", ""),
                           "bin": kv.get("B", ""), "count": count})
    return points


def cov_dat_for(report):
    """The .dat file that belongs to a coverage report (same name, or the usual names in its folder)."""
    p = Path(report)
    names = [p.stem + ".dat", "coverage.dat", "design.dat", "merged.dat"]
    if p.name.endswith("_cov_report.txt"):          # single file: <name>_cov_report.txt -> <name>.coverage.dat
        names.insert(0, p.name[:-len("_cov_report.txt")] + ".coverage.dat")
    for n in names:
        if (p.parent / n).is_file():
            return p.parent / n
    return newest_file(p.parent, ["*.dat"])


def covergroup_tree(points):
    """{covergroup: {coverpoint/cross: [(bin, count), ...]}} from the covergroup points of a .dat file."""
    tree = {}
    for pt in points:
        if pt["type"] != "covergroup" or not pt["bin"] or not pt["hier"].endswith("." + pt["bin"]):
            continue
        cp_path = pt["hier"][:-len(pt["bin"]) - 1]
        cg, _, cp = cp_path.rpartition(".")
        tree.setdefault(cg or cp_path, {}).setdefault(cp, []).append((pt["bin"], pt["count"]))
    return tree


DOT_DPI = 80     # Graphviz picture resolution; gui() raises it on high-DPI screens


def make_dpi_aware():
    """Tell Windows this program draws itself at the real screen resolution. Without this, Windows draws
    the window at 100 % and stretches the picture (125 %, 150 %, ... display scaling), which looks blurry."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)        # system DPI aware (Windows 8.1 and later)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()          # older Windows
        except Exception:
            pass


def render_dot_png(dot_path):
    """Draw a Graphviz .dot file as PNG next to it (for the Schematic / FSM tabs). Returns the PNG path."""
    dot_path = Path(dot_path)
    png = dot_path.with_suffix(".png")
    if not png.exists() or png.stat().st_mtime < dot_path.stat().st_mtime:
        exe = BUNDLE / "opt" / "graphviz" / "bin" / "dot.exe"
        r = subprocess.run([str(exe), "-Tpng", "-Gdpi={}".format(DOT_DPI), str(dot_path), "-o", str(png)], env=ENV,
                           creationflags=NO_WINDOW, capture_output=True, text=True)
        if r.returncode != 0 or not png.exists():
            raise RuntimeError("Graphviz could not draw {}: {}".format(dot_path.name, r.stderr.strip()[:300]))
    return png


# ------------------------------------------------------------------ GUI
def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    make_dpi_aware()
    root = tk.Tk()
    root.title("OSS Flow: design and verification")
    try:      # window + taskbar icon, also used by every dialog of this program
        root.iconbitmap(default=str(Path(__file__).resolve().parent / "oss_flow.ico"))
    except tk.TclError:
        pass
    # Screen scaling: 1.0 at 100 %, 1.5 at 150 % ... Fonts follow by themselves; pixel sizes use px().
    UI = max(1.0, root.winfo_fpixels("1i") / 96.0)

    def px(n):
        return int(round(n * UI))
    global DOT_DPI
    DOT_DPI = px(80)
    ttk.Style(root).configure("Treeview", rowheight=px(22))
    root.geometry("{}x{}".format(px(1150), px(820)))
    if root.winfo_screenheight() < px(900) or root.winfo_screenwidth() < px(1200):
        root.state("zoomed")      # small screens: use the whole screen for the result tabs
    state = {"project": None, "flow": None, "run": None, "proc": None, "lines": []}
    q = queue.Queue()

    proj_var = tk.StringVar(value="(no project yet: Browse folder, Browse files or New project)")
    flow_var = tk.StringVar(value="")
    kind_var = tk.StringVar(value="")   # Project type (KIND_NAMES text)
    test_var = tk.StringVar()
    seed_var = tk.StringVar(value="1")
    verb_var = tk.StringVar(value="UVM_MEDIUM")
    waves_var = tk.BooleanVar(value=False)
    fmt_var = tk.StringVar(value="vcd")
    reg_var = tk.StringVar()        # 'Your Makefile' projects: regression target
    target_var = tk.StringVar()     # 'Your Makefile' projects: any other target
    cmd_var = tk.StringVar(value="Command used: -")
    status_var = tk.StringVar(value="Ready")
    cov_vars = {k: tk.StringVar(value="-") for k in COV_KINDS}

    # pop-ups always belong to the main window, so they open on top of it
    smoke = bool(os.environ.get("OSSFLOW_GUI_SMOKE"))     # window check: print pop-ups, never wait for a click

    def info(msg):
        if smoke:
            print("  (pop-up) " + msg.replace("\n", " "))
            return
        messagebox.showinfo("OSS Flow", msg, parent=root)

    def warn(msg):
        if smoke:
            print("  (warning pop-up) " + msg.replace("\n", " "))
            return
        messagebox.showwarning("OSS Flow", msg, parent=root)

    def dialog(title):
        win = tk.Toplevel(root)
        win.title(title)
        win.transient(root)
        win.resizable(False, False)
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        win.update_idletasks()
        win.geometry("+{}+{}".format(root.winfo_rootx() + 120, root.winfo_rooty() + 90))
        win.lift()
        win.grab_set()
        win.focus_force()
        return win, frame

    # Two tabs: "Single file" (quick exercises, like vcs/qrun on one file) and "Project" (Makefile flows)
    # Window: status bar (bottom) | Design column (left, both tabs: Hierarchy + Processes, like ISE)
    # | tabs and result tabs (right). 'main' is packed after the status bar, so the bar always shows.
    # the Design column and the right side are in a split: drag the bar between them left / right,
    # and the bar between Hierarchy and Processes up / down
    main = ttk.Frame(root)
    ttk.Style().configure("Sash", sashthickness=px(8), gripcount=12)
    hpane = ttk.PanedWindow(main, orient="horizontal")
    hpane.pack(fill="both", expand=True, padx=(8, 0), pady=(8, 0))
    design_pane = ttk.PanedWindow(hpane, orient="vertical")
    right_col = ttk.Frame(hpane)
    hpane.add(design_pane, weight=0)
    hpane.add(right_col, weight=1)
    tabs = ttk.Notebook(right_col)
    tabs.pack(fill="x", padx=8, pady=(0, 0))
    single = ttk.Frame(tabs, padding=(4, 6))
    ptab = ttk.Frame(tabs, padding=(4, 6))
    tabs.add(single, text="  Single file  ")
    tabs.add(ptab, text="  Project  ")

    def fit_top(*_):
        # the top area takes the height of the taller tab (same on both tabs, so the result tabs never jump)
        root.update_idletasks()
        tabs.configure(height=max(single.winfo_reqheight(), ptab.winfo_reqheight()))
    tabs.bind("<<NotebookTabChanged>>", lambda e: (fit_top(), show_panel(), state.get("side_ready") and switch_side()))

    # Single file tab: same layout as the Project tab (file row, type row, 1. Write code, 2. Run, 3. Results);
    # its buttons are added after button() below, so they are also listed under Processes
    args_var = tk.StringVar(value="")
    file_var = tk.StringVar(value="(no file yet: New file or Choose file)")
    skind_var = tk.StringVar(value="SystemVerilog")     # type of the single file (Project type is kind_var)
    srow1 = ttk.Frame(single)
    srow1.pack(fill="x", padx=4)
    ttk.Label(srow1, text="File").pack(side="left")
    ttk.Entry(srow1, textvariable=file_var, state="readonly").pack(side="left", fill="x", expand=True, padx=6)
    ttk.Button(srow1, text="Choose file", command=lambda: choose_single()).pack(side="left")
    ttk.Button(srow1, text="New file", command=lambda: new_single()).pack(side="left", padx=4)
    ttk.Button(srow1, text="Terminal here",
               command=lambda: terminal_here(Path(state["single"]).parent if state.get("single") else None)
               ).pack(side="left")
    skind_row = ttk.Frame(single)
    skind_row.pack(fill="x", padx=4, pady=(6, 0))
    ttk.Label(skind_row, text="File type").pack(side="left")
    ttk.Combobox(skind_row, textvariable=skind_var, values=["Verilog", "SystemVerilog", "UVM"], width=18,
                 state="readonly").pack(side="left", padx=6)
    ttk.Label(skind_row, text="Verilog = vrun (Icarus)  |  SystemVerilog = svrun  |  UVM = uvmrun",
              padding=(6, 0)).pack(side="left")
    sbody = ttk.Frame(single, padding=(4, 0))
    sbody.pack(fill="x")
    s_write = ttk.LabelFrame(sbody, text="1. Write code (opens gvim; save with Ctrl+S, then click a Run button)", padding=6)
    s_run = ttk.LabelFrame(sbody, text="2. Run", padding=6)
    s_res = ttk.LabelFrame(sbody, text="3. Results", padding=6)
    for frame in (s_write, s_run, s_res):
        frame.pack(fill="x", pady=3)
    s_args = ttk.Frame(s_run)
    s_args.pack(fill="x")
    ttk.Label(s_args, text="Arguments").pack(side="left")
    ttk.Entry(s_args, textvariable=args_var, width=40).pack(side="left", padx=6)
    ttk.Label(s_args, text="optional, e.g. +UVM_TESTNAME=my_test  --waves  --cov  --assertions", foreground="#555555").pack(side="left")
    srow2 = ttk.Frame(s_run)          # Compile / Simulate / Lint
    srow2.pack(fill="x", pady=(6, 0))
    s_res_row = ttk.Frame(s_res)
    s_res_row.pack(fill="x")
    ttk.Label(single, foreground="#555555", justify="left", padding=(4, 4, 0, 0), text=(
        "Choose the testbench file (initial with $display, or the UVM top). Several files: Ctrl+click them in "
        "'Choose file'. A whole folder: Project tab, 'Browse folder'.")).pack(anchor="w")

    top = ttk.Frame(ptab)
    top.pack(fill="x", padx=4)
    ttk.Label(top, text="Project").pack(side="left")
    ttk.Entry(top, textvariable=proj_var, state="readonly").pack(side="left", fill="x", expand=True, padx=6)
    ttk.Button(top, text="Browse folder", command=lambda: browse_folder()).pack(side="left")
    ttk.Button(top, text="Browse files", command=lambda: browse()).pack(side="left", padx=(4, 0))
    recent_btn = ttk.Menubutton(top, text="Recent")
    recent_menu = tk.Menu(recent_btn, tearoff=0)
    recent_btn.configure(menu=recent_menu)
    recent_btn.pack(side="left", padx=(4, 0))
    ttk.Button(top, text="New project", command=lambda: new_project()).pack(side="left", padx=4)
    ttk.Button(top, text="Terminal here", command=lambda: terminal_here()).pack(side="left")
    kind_row = ttk.Frame(ptab)
    kind_row.pack(fill="x", padx=4, pady=(6, 0))
    ttk.Label(kind_row, text="Project type").pack(side="left")
    kind_box = ttk.Combobox(kind_row, textvariable=kind_var, values=list(KIND_NAMES.values()), width=18, state="readonly")
    kind_box.pack(side="left", padx=6)
    kind_box.bind("<<ComboboxSelected>>", lambda e: kind_changed())
    ttk.Label(kind_row, textvariable=flow_var, padding=(6, 0)).pack(side="left")

    body = ttk.Frame(ptab, padding=(4, 0))
    body.pack(fill="x")
    right = body
    # Design column: Hierarchy (modules, files, top modules) over Processes (double-click runs a step)
    expl = ttk.LabelFrame(design_pane, text="Design: hierarchy", padding=4)
    procs = ttk.LabelFrame(design_pane, text="Processes", padding=4)
    design_pane.add(expl, weight=3)
    design_pane.add(procs, weight=2)
    ex_tree = ttk.Treeview(expl, show="tree", height=14, selectmode="browse")
    ex_tree.column("#0", width=px(300), stretch=True)
    ex_scroll = ttk.Scrollbar(expl, orient="vertical", command=ex_tree.yview)
    ex_tree.configure(yscrollcommand=ex_scroll.set)
    ex_btns = ttk.Frame(expl)
    ex_btns.pack(side="bottom", fill="x", pady=(4, 0))
    ex_scroll.pack(side="right", fill="y")
    ex_tree.pack(side="left", fill="both", expand=True)
    ex_tree.tag_configure("head", font=("Segoe UI", 9, "bold"))
    ex_tree.tag_configure("top", foreground="#1565c0", font=("Segoe UI", 9, "bold"))
    ex_tree.tag_configure("missing", foreground="#c62828")
    ex_tree.tag_configure("file", foreground="#555555")
    ex_tree.tag_configure("folder", foreground="#8a5a00", font=("Segoe UI", 9, "bold"))
    ex_tree.tag_configure("make", foreground="#1565c0")
    pr_tree = ttk.Treeview(procs, show="tree", height=10, selectmode="browse")
    pr_tree.column("#0", width=px(300), stretch=True)
    pr_scroll = ttk.Scrollbar(procs, orient="vertical", command=pr_tree.yview)
    pr_tree.configure(yscrollcommand=pr_scroll.set)
    ttk.Label(procs, text="double-click a process to run it", foreground="#555555").pack(side="bottom", anchor="w")
    pr_scroll.pack(side="right", fill="y")
    pr_tree.pack(side="left", fill="both", expand=True)
    pr_tree.tag_configure("head", font=("Segoe UI", 9, "bold"))
    pr_tree.tag_configure("ok", foreground="#1a7f37")
    pr_tree.tag_configure("fail", foreground="#c62828")
    pr_tree.tag_configure("running", foreground="#1f6feb")
    write_row = ttk.LabelFrame(right, text="1. Write code (opens gvim; save with Ctrl+S, then click a Run button)", padding=6)
    run_row = ttk.LabelFrame(right, text="2. Run", padding=6)
    res_row = ttk.LabelFrame(right, text="3. Results", padding=6)
    for frame in (write_row, run_row, res_row):
        frame.pack(fill="x", pady=3)
    opts_row = ttk.Frame(run_row)
    btn_row = ttk.Frame(run_row)
    des_row = ttk.Frame(run_row)        # Lint and the Yosys steps ("Check and synthesize" under Processes)
    cov_row = ttk.Frame(res_row)
    res_btn_row = ttk.Frame(res_row)

    bottom = ttk.Frame(root, padding=8)
    bottom.pack(side="bottom", fill="x")
    main.pack(fill="both", expand=True)
    clean_text = tk.StringVar(value="Clean file outputs")
    theme_text = tk.StringVar(value="Dark console")

    def line_tags(line, tag=None):
        """Colour tag of an output line, plus 'link' when it names a source file and line."""
        tag = line_tag(line) if tag is None else tag
        if tag not in ("bad", "warn", "cmd"):
            tag = (tag + " other").strip()
        return tuple(t for t in (tag, "link" if SRC_REF_RE.search(line) else "") if t)

    def find_src(name, side):
        """The file a tool message names: relative to the run folder (or the single file's folder),
        else the project file with that name."""
        name = name.replace("\\", "/")
        if side == "S":
            bases = [Path(state["single"]).parent] if state.get("single") else []
        else:
            bases = [b for b in (state.get("run"), state.get("project")) if b]
        for b in bases:
            p = Path(os.path.normpath(str(Path(b) / name)))
            if p.is_file():
                return p
        base_name = Path(name).name
        for r in bases[-1:]:
            for p in hdl_files(r) + make_files(r):
                if p.name == base_name:
                    return p
        return None

    def open_src_ref(txt, event, side):
        idx = txt.index("@{},{}".format(event.x, event.y))
        line = txt.get(idx + " linestart", idx + " lineend")
        m = SRC_REF_RE.search(line)
        if not m:
            return "break"
        p = find_src(m.group(1), side)
        if p:
            subprocess.Popen([str(GVIM), "+{}".format(m.group(2)), str(p)], cwd=str(p.parent), env=ENV)
            cmd_var.set("Opened {} at line {} in gvim".format(p, m.group(2)))
        else:
            info("Could not find the file {} (named in this line) in the project.".format(m.group(1)))
        return "break"

    def add_find(bar, txt):
        """Find box (Enter: next match, Shift+Enter: previous) and the 'Errors and warnings only' switch."""
        box = ttk.Frame(bar)
        box.pack(side="right", padx=(8, 2))
        only = tk.BooleanVar(value=False)
        ttk.Checkbutton(box, text="Errors and warnings only", variable=only,
                        command=lambda: (txt.tag_configure("other", elide=only.get()), txt.see("end"))).pack(
            side="right", padx=(8, 0))
        count = tk.StringVar()
        ttk.Label(box, textvariable=count, width=12, foreground="#555555").pack(side="right")
        ttk.Button(box, text="Next", width=6, command=lambda: find(1)).pack(side="right", padx=1)
        ttk.Button(box, text="Prev", width=6, command=lambda: find(-1)).pack(side="right", padx=1)
        ent = ttk.Entry(box, width=22)
        ent.pack(side="right", padx=2)
        ttk.Label(box, text="Find").pack(side="right")
        txt.tag_configure("found", background="#ffe066", foreground="#000000")
        txt.tag_configure("found_now", background="#ff9f1a", foreground="#000000")
        txt.tag_raise("found")
        txt.tag_raise("found_now")

        def find(step):
            word = ent.get()
            txt.tag_remove("found", "1.0", "end")
            txt.tag_remove("found_now", "1.0", "end")
            if not word:
                count.set("")
                return "break"
            hits, at = [], "1.0"
            while True:
                at = txt.search(word, at, stopindex="end", nocase=True)
                if not at:
                    break
                end = "{}+{}c".format(at, len(word))
                if not txt.tag_nextrange("other", at, end) or not only.get():   # hidden lines are not found
                    hits.append(at)
                    txt.tag_add("found", at, end)
                at = end
            if not hits:
                count.set("not found")
                return "break"
            cur = txt.index("insert")
            if step > 0:
                pick = next((h for h in hits if txt.compare(h, ">", cur)), hits[0])
            else:
                pick = next((h for h in reversed(hits) if txt.compare(h, "<", cur)), hits[-1])
            txt.mark_set("insert", pick)
            txt.tag_add("found_now", pick, "{}+{}c".format(pick, len(word)))
            txt.see(pick)
            count.set("{} of {}".format(hits.index(pick) + 1, len(hits)))
            return "break"
        ent.bind("<Return>", lambda e: find(1))
        ent.bind("<Shift-Return>", lambda e: find(-1))
        ent.bind("<Escape>", lambda e: (ent.delete(0, "end"), find(1)))
        txt.find_entry = ent
        txt.only_errors = only

    def focus_find(event=None):
        """Ctrl+F: the find box of the text tab in front (Console, Log or Report)."""
        nb = state["panel"].nb
        frame = root.nametowidget(nb.select())
        t = next((w for w in frame.winfo_children() if isinstance(w, tk.Text)), None)
        if t is not None and hasattr(t, "find_entry"):
            t.find_entry.focus_set()
            t.find_entry.select_range(0, "end")
        return "break"

    def make_results(side):
        # ---- result tabs below the buttons: Console, Log, Report, Coverage, Schematic, FSM, Waveform
        outtabs = ttk.Notebook(right_col)
        # packed by show_panel()

        def text_tab(title, with_bar=True):
            frame = ttk.Frame(outtabs)
            bar = ttk.Frame(frame)
            if with_bar:
                bar.pack(fill="x", pady=2)
            txt = tk.Text(frame, wrap="none", font=("Consolas", 10))
            ys = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
            xs = ttk.Scrollbar(frame, orient="horizontal", command=txt.xview)
            txt.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
            xs.pack(side="bottom", fill="x")
            ys.pack(side="right", fill="y")
            txt.pack(fill="both", expand=True)
            for tag, col in (("good", "#1a7f37"), ("bad", "#c62828"), ("warn", "#b26a00"), ("cmd", "#555555")):
                txt.tag_configure(tag, foreground=col)
            # lines with a source position (file:line) are underlined; double-click opens gvim there
            txt.tag_configure("link", underline=True)
            txt.tag_bind("link", "<Enter>", lambda e, t=txt: t.configure(cursor="hand2"))
            txt.tag_bind("link", "<Leave>", lambda e, t=txt: t.configure(cursor="xterm"))
            txt.tag_bind("link", "<Double-1>", lambda e, t=txt: open_src_ref(t, e, side))
            add_find(bar, txt)
            outtabs.add(frame, text="  {}  ".format(title))
            return frame, bar, txt

        con_f, _, out = text_tab("Console")
        viewers = {}
        for key, title in (("log", "Log"), ("report", "Report")):
            frame, bar, txt = text_tab(title)
            var = tk.StringVar(value="Nothing loaded yet. It fills in after a run (or click 'Open log' / a report button).")
            ttk.Label(bar, textvariable=var).pack(side="left", padx=4)
            viewers[key] = {"frame": frame, "txt": txt, "var": var, "path": None}
            ttk.Button(bar, text="Open in gvim", command=lambda k=key: viewers[k]["path"] and subprocess.Popen(
                [str(GVIM), str(viewers[k]["path"])], env=ENV)).pack(side="right", padx=2)
            ttk.Button(bar, text="Reload", command=lambda k=key: viewers[k]["path"] and show_text(
                k, viewers[k]["path"])).pack(side="right", padx=2)

        def show_text(key, path, select=True):
            v = viewers[key]
            path = Path(path)
            if not path.exists():
                v["var"].set("{} does not exist yet. Run the step that creates it first.".format(path.name))
                if select:
                    outtabs.select(v["frame"])
                return
            data = path.read_text(errors="replace")
            if len(data) > 3_000_000:
                data = "... (only the last 3 MB shown; 'Open in gvim' shows everything)\n" + data[-3_000_000:]
            t = v["txt"]
            t.configure(state="normal")
            t.delete("1.0", "end")
            for line in data.splitlines():
                line = tidy_refs(line)
                t.insert("end", line + "\n", line_tags(line))
            v["path"] = path
            v["var"].set("{}   ({})".format(path.name, path.parent))
            if select:
                outtabs.select(v["frame"])

        # Coverage tab: code coverage + functional coverage tree
        cov_f = ttk.Frame(outtabs)
        outtabs.add(cov_f, text="  Coverage  ")
        cov_bar = ttk.Frame(cov_f)
        cov_bar.pack(fill="x", pady=2)
        cov_src = tk.StringVar(value="No coverage yet. Project: run tests, then click Coverage. "
                                     "Single file: put --cov in Arguments, Compile and Simulate, then Coverage.")
        ttk.Label(cov_bar, textvariable=cov_src).pack(side="left", padx=4)
        cov_tree = ttk.Treeview(cov_f, columns=("pct", "bar", "hit"), show="tree headings")
        cov_tree.heading("#0", text="Item")
        cov_tree.heading("pct", text="Coverage")
        cov_tree.heading("bar", text="")
        cov_tree.heading("hit", text="Hit / total")
        cov_tree.column("#0", width=px(420))
        cov_tree.column("pct", width=90, anchor="e")
        cov_tree.column("bar", width=px(130))
        cov_tree.column("hit", width=px(110), anchor="e")
        cov_tree.tag_configure("good", foreground="#1a7f37")
        cov_tree.tag_configure("mid", foreground="#b26a00")
        cov_tree.tag_configure("low", foreground="#c62828")
        cov_ys = ttk.Scrollbar(cov_f, orient="vertical", command=cov_tree.yview)
        cov_tree.configure(yscrollcommand=cov_ys.set)
        cov_ys.pack(side="right", fill="y")
        cov_tree.pack(fill="both", expand=True)
        cov_state = {"dir": None, "annot": None}

        def cov_html():
            if state.get("run") and cov_state["dir"] == state["run"]:
                run("covhtml", lambda: open_default(state["run"] / "cov_html" / "index.html"))
            else:
                info("The line-by-line HTML page is made in projects (button Coverage, then this button).")

        ttk.Button(cov_bar, text="Line-by-line HTML (browser)", command=cov_html).pack(side="right", padx=2)
        ttk.Button(cov_bar, text="Uncovered lines (folder)", command=lambda: cov_state["annot"] and open_default(
            cov_state["annot"])).pack(side="right", padx=2)

        def cov_values(hit, tot):
            pct = 100.0 * hit / tot if tot else 0.0
            n = int(round(pct / 10))
            tag = ("good",) if pct >= 90 else (("mid",) if pct >= 50 else ("low",))
            return ("{:.1f}%".format(pct), "█" * n + "░" * (10 - n), "{} / {}".format(hit, tot)), tag

        def add_bins(report):
            """Functional coverage with every bin (from the .dat file next to the report):
            covergroup -> coverpoint / cross -> bin with its hit count, HIT green / MISSED red."""
            dat = cov_dat_for(report)
            try:
                cov_state["points"] = parse_cov_dat(dat) if dat else []
            except OSError:
                cov_state["points"] = []
            cov_state["datfile"] = dat
            cgt = covergroup_tree(cov_state["points"])
            if not cgt:
                return
            if not cov_tree.exists("func"):
                allc = [c for cps in cgt.values() for b in cps.values() for _, c in b]
                vals, tag = cov_values(sum(c > 0 for c in allc), len(allc))
                cov_tree.insert("", "end", iid="func", text="Functional coverage (covergroups, coverpoints, bins)",
                                values=vals, tags=tag, open=True)
            cov_tree.delete(*cov_tree.get_children("func"))
            for cg, cps in cgt.items():
                # SystemVerilog covergroup coverage = average of its coverpoints and crosses (like
                # get_coverage() and the VCS/Questa reports), not the share of all bins
                allc = [c for b in cps.values() for _, c in b]
                cp_pcts = [100.0 * sum(c > 0 for _, c in b) / len(b) for b in cps.values() if b]
                pct = sum(cp_pcts) / len(cp_pcts) if cp_pcts else 0.0
                n = int(round(pct / 10))
                tag = ("good",) if pct >= 90 else (("mid",) if pct >= 50 else ("low",))
                vals = ("{:.1f}%".format(pct), "█" * n + "░" * (10 - n),
                        "{} / {} bins".format(sum(c > 0 for c in allc), len(allc)))
                cg_id = "fcg\x00" + cg
                cov_tree.insert("func", "end", iid=cg_id, text="covergroup " + cg, values=vals, tags=tag, open=True)
                for cp, bins in cps.items():
                    counts = [c for _, c in bins]
                    vals, tag = cov_values(sum(c > 0 for c in counts), len(counts))
                    is_cross = all(b.startswith("<") for b, _ in bins)
                    cp_id = "fcp\x00" + cg + "\x00" + cp
                    cov_tree.insert(cg_id, "end", iid=cp_id, values=vals, tags=tag, open=len(bins) <= 24,
                                    text="{} {}  ({} bins, {} missed)".format("cross" if is_cross else "coverpoint", cp,
                                                                             len(bins), sum(c == 0 for c in counts)))
                    for b, c in bins:
                        cov_tree.insert(cp_id, "end", iid="fbin\x00{}\x00{}\x00{}".format(cg, cp, b),
                                        text="bin " + b, tags=("good",) if c else ("low",),
                                        values=("HIT" if c else "MISSED", "", "hits {}".format(c)))

        def cov_selection(iid):
            """(title, points) behind a row of the Coverage tab."""
            pts = cov_state.get("points") or []
            parts = iid.split("/")
            if iid.startswith(("fcg\x00", "fcp\x00")) or iid == "func" or parts[0] == "cg":
                cg_pts = [p for p in pts if p["type"] == "covergroup"]
                if iid.startswith("fcp\x00"):
                    _, cg, cp = iid.split("\x00")
                    return "{}.{}".format(cg, cp), [p for p in cg_pts if p["hier"].startswith(cg + "." + cp + ".")]
                if iid.startswith("fcg\x00"):
                    cg = iid.split("\x00")[1]
                    return "covergroup " + cg, [p for p in cg_pts if p["hier"].startswith(cg + ".")]
                return "Functional coverage (all bins)", cg_pts
            if parts[0] == "asrt":
                return "cover properties", [p for p in pts if p["type"] == "user"]
            kinds = CODE_KINDS
            if parts[0] == "code":
                k = parts[1] if len(parts) > 1 else None
                return ("{} coverage".format(k) if k else "Code coverage"), \
                       [p for p in pts if (p["type"] == k if k else p["type"] in kinds)]
            if parts[0] in ("mod", "inst") and len(parts) > 1:
                k = parts[-1] if parts[-1] in kinds else None
                owner = "/".join(parts[1:-1] if k else parts[1:])
                if parts[0] == "mod":
                    match = lambda p: p["page"].split("/", 1)[-1] == owner
                else:
                    match = lambda p: p["hier"] == owner
                return "{} {} {}".format("module" if parts[0] == "mod" else "instance", owner, k or "code coverage"), \
                       [p for p in pts if match(p) and (p["type"] == k if k else p["type"] in kinds)]
            return iid, []

        def cov_details(event=None):
            iid = cov_tree.identify_row(event.y) if event is not None else cov_tree.focus()
            if not iid:
                return
            if iid.startswith("fbin\x00"):          # a bin: show its whole coverpoint / cross
                iid = "fcp\x00" + "\x00".join(iid.split("\x00")[1:3])
            if not cov_state.get("points"):
                info("No coverage data file (.dat) was found next to the report, so the details cannot be shown.")
                return
            title, pts = cov_selection(iid)
            if not pts:
                info("No coverage points for: {}".format(title))
                return
            open_cov_details(title, pts)

        def open_cov_details(title, pts):
            """Table of every coverage point behind a Coverage-tab row: missed first, striped rows,
            sortable columns, double-click opens the source line in gvim."""
            win = tk.Toplevel(root)
            win.title("Coverage details: " + title)
            win.geometry("{}x{}".format(px(1000), px(580)))
            win.transient(root)
            functional = all(p["type"] == "covergroup" for p in pts)
            hit, tot = sum(p["count"] > 0 for p in pts), len(pts)
            head = ttk.Frame(win)
            head.pack(fill="x", padx=8, pady=(8, 2))
            ttk.Label(head, text=title, font=("Segoe UI", 11, "bold")).pack(anchor="w")
            ttk.Label(head, text="{} of {} hit  ({:.1f} %)      {} missed".format(
                hit, tot, 100.0 * hit / tot, tot - hit)).pack(anchor="w")
            style = ttk.Style(win)
            style.configure("Details.Treeview", rowheight=px(24))
            style.configure("Details.Treeview.Heading", font=("Segoe UI", 10, "bold"))
            if functional:
                cols = (("status", "Status", 90, "w"), ("count", "Hits", 70, "e"), ("cp", "Coverpoint / cross", 220, "w"),
                        ("bin", "Bin", 260, "w"), ("where", "File : line", 200, "w"))
            else:
                cols = (("status", "Status", 90, "w"), ("count", "Hits", 70, "e"), ("kind", "Type", 80, "w"),
                        ("what", "Point", 300, "w"), ("where", "File : line", 200, "w"), ("inst", "Instance", 220, "w"))
            grid = ttk.Frame(win)           # table + scrollbars (packed below the header lines)
            tv = ttk.Treeview(grid, columns=[c[0] for c in cols], show="headings", style="Details.Treeview")
            tv.tag_configure("good", foreground="#1a7f37")
            tv.tag_configure("low", foreground="#c62828")
            tv.tag_configure("odd", background="#eef2f7")
            tv.tag_configure("even", background="#ffffff")

            def values(p):
                status = "hit" if p["count"] else "MISSED"
                where = "{}:{}".format(Path(p["file"]).name, p["line"])
                if functional:
                    cp = p["hier"][:-len(p["bin"]) - 1].rpartition(".")[2] if p["bin"] else ""
                    kind = "cross" if p["bin"].startswith("<") else "coverpoint"
                    return (status, p["count"], "{} ({})".format(cp, kind), p["bin"], where)
                return (status, p["count"], p["type"], p["desc"], where, p["hier"])

            rows, order = {}, {"key": None, "rev": False}
            only = tk.BooleanVar(value=False)

            def fill():
                tv.delete(*tv.get_children())
                rows.clear()
                data = sorted(pts, key=lambda p: (p["count"] > 0, p["file"], p["line"]))
                if order["key"] is not None:
                    i = order["key"]
                    data.sort(key=lambda p: (values(p)[i] if not isinstance(values(p)[i], str) else values(p)[i].lower()),
                              reverse=order["rev"])
                n = 0
                for p in data:
                    if only.get() and p["count"]:
                        continue
                    iid = tv.insert("", "end", values=values(p),
                                    tags=("good" if p["count"] else "low", "odd" if n % 2 else "even"))
                    rows[iid] = p
                    n += 1
                shown.set("{} rows shown".format(n))

            def sort_by(i):
                order["rev"] = (not order["rev"]) if order["key"] == i else False
                order["key"] = i
                fill()

            for i, (col, text, w, anchor) in enumerate(cols):
                tv.heading(col, text=text, anchor="center", command=lambda i=i: sort_by(i))
                tv.column(col, width=px(w), anchor="center", stretch=col in ("bin", "what", "inst"))

            def open_src(event):
                p = rows.get(tv.identify_row(event.y))
                if not p or not cov_state.get("dir"):
                    return
                src = Path(os.path.normpath(str(Path(cov_state["dir"]) / p["file"])))
                if src.exists():
                    subprocess.Popen([str(GVIM), "+{}".format(p["line"]), str(src)], cwd=str(src.parent), env=ENV)
                else:
                    info("Source file not found: {}".format(src))

            bar = ttk.Frame(win)
            bar.pack(fill="x", padx=8)
            shown = tk.StringVar()
            ttk.Checkbutton(bar, text="Show missed only", variable=only, command=fill).pack(side="left")
            ttk.Label(bar, textvariable=shown, foreground="#555555").pack(side="left", padx=12)
            ttk.Label(win, text="Missed first. Click a column title to sort. Double-click a row to open the source line in gvim.",
                      foreground="#555555").pack(anchor="w", padx=8)
            grid.pack(fill="both", expand=True, padx=8, pady=4)
            ys = ttk.Scrollbar(grid, orient="vertical", command=tv.yview)
            xs = ttk.Scrollbar(grid, orient="horizontal", command=tv.xview)
            tv.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
            tv.grid(row=0, column=0, sticky="nsew")
            ys.grid(row=0, column=1, sticky="ns")
            xs.grid(row=1, column=0, sticky="ew")
            grid.rowconfigure(0, weight=1)
            grid.columnconfigure(0, weight=1)
            tv.bind("<Double-1>", open_src)
            fill()
            cov_state["last_details"] = (win, tv)

        cov_tree.bind("<Double-1>", cov_details)
        ttk.Label(cov_bar, text="Double-click a row for details (every bin / line / toggle, hit or missed)",
                  foreground="#555555").pack(side="left", padx=12)

        def show_coverage(path, select=True):
            path = Path(path)
            if not path.exists():
                cov_tree.delete(*cov_tree.get_children())       # never show the previous project's numbers
                cov_state.update(points=[], datfile=None)
                cov_src.set("{} not found. Run tests (and Coverage) first.".format(path.name))
                if select:
                    outtabs.select(cov_f)
                return
            cov_tree.delete(*cov_tree.get_children())
            for iid, parent, label, pct, hit, tot in coverage_tree(path.read_text(errors="replace")):
                vals = ("", "", "")
                tags = ()
                if pct is not None:
                    n = int(round(pct / 10))
                    vals = ("{:.1f}%".format(pct), "█" * n + "░" * (10 - n), "{} / {}".format(hit, tot))
                    tags = ("good",) if pct >= 90 else (("mid",) if pct >= 50 else ("low",))
                cov_tree.insert(parent, "end", iid=iid, text=label, values=vals, tags=tags,
                                open=parent in ("", "code", "func"))
            add_bins(path)
            cov_state["dir"] = path.parent
            annot = [d for d in (path.parent / "cov_annot", path.parent / (path.name.replace("_cov_report.txt", "") + "_cov_annot"),
                                 path.parent / (path.stem + "_annot"))
                     if d.exists()]
            cov_state["annot"] = annot[0] if annot else None
            cov_src.set("{}   ({})".format(path.name, path.parent))
            if select:
                outtabs.select(cov_f)

        # Schematic and FSM tabs: Graphviz drawings shown as images
        def image_tab(title, choices):
            frame = ttk.Frame(outtabs)
            outtabs.add(frame, text="  {}  ".format(title))
            bar = ttk.Frame(frame)
            bar.pack(fill="x", pady=2)
            view = {"frame": frame, "var": tk.StringVar(value="Nothing drawn yet. Design flow project: click the "
                                                                   "{} button.".format(title)),
                    "zoom": tk.StringVar(value="100%"), "which": tk.StringVar(value=choices[0] if choices else ""),
                    "full": None, "img": None, "dot": None}
            if len(choices) > 1:
                cb = ttk.Combobox(bar, textvariable=view["which"], values=choices, width=16, state="readonly")
                cb.pack(side="left", padx=4)
                cb.bind("<<ComboboxSelected>>", lambda e: schematic_choice())
            ttk.Label(bar, text="Zoom").pack(side="left", padx=(8, 2))
            zb = ttk.Combobox(bar, textvariable=view["zoom"], values=["100%", "50%", "25%"], width=6, state="readonly")
            zb.pack(side="left")
            zb.bind("<<ComboboxSelected>>", lambda e: apply_zoom(view))
            ttk.Label(bar, textvariable=view["var"]).pack(side="left", padx=8)
            ttk.Button(bar, text="Open in browser", command=lambda: view["dot"] and open_default(
                Path(view["dot"]).with_suffix(".svg"))).pack(side="right", padx=2)
            canvas = tk.Canvas(frame, background="white")
            ys = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
            xs = ttk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
            canvas.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
            xs.pack(side="bottom", fill="x")
            ys.pack(side="right", fill="y")
            canvas.pack(fill="both", expand=True)
            view["canvas"] = canvas
            return view

        def apply_zoom(view):
            if view["full"] is None:
                return
            f = {"100%": 1, "50%": 2, "25%": 4}[view["zoom"].get()]
            view["img"] = view["full"] if f == 1 else view["full"].subsample(f)
            c = view["canvas"]
            c.delete("all")
            c.create_image(0, 0, anchor="nw", image=view["img"])
            c.configure(scrollregion=(0, 0, view["img"].width(), view["img"].height()))

        def show_image(view, dot_path, select=True):
            dot_path = Path(dot_path)
            if select:
                outtabs.select(view["frame"])
            if not dot_path.exists():
                view["var"].set("{} not found. Run the step first.".format(dot_path.name))
                return
            try:
                png = render_dot_png(dot_path)
            except RuntimeError as exc:
                view["var"].set(str(exc))
                return
            view["full"] = tk.PhotoImage(file=str(png))
            view["dot"] = dot_path
            root.update_idletasks()
            w = view["canvas"].winfo_width() or 800
            view["zoom"].set("100%" if view["full"].width() <= w * 1.3 else ("50%" if view["full"].width() <= w * 2.6 else "25%"))
            apply_zoom(view)
            view["var"].set("{}   ({} x {} px)".format(dot_path.name, view["full"].width(), view["full"].height()))

        sch_view = image_tab("Schematic", ["RTL schematic", "Gate schematic"])
        fsm_view = image_tab("FSM", [])

        def schematic_choice():
            if state.get("flow") != "design":
                return
            suffix = "_rtl.dot" if sch_view["which"].get().startswith("RTL") else "_synth.dot"
            show_image(sch_view, state["run"] / (top_name() + suffix))

        # Waveform tab: built-in VCD viewer
        wv_f = ttk.Frame(outtabs)
        outtabs.add(wv_f, text="  Waveform  ")
        wbar = ttk.Frame(wv_f)
        wbar.pack(fill="x", pady=2)
        wv_file = tk.StringVar(value="No waveform loaded. Simulate with 'Save waveform' (VCD), then click Waveform.")
        wv_cur = tk.StringVar(value="")
        wv = {"data": None, "shown": [], "t0": 0.0, "scale": 1.0, "cursor": None, "path": None, "sel": None,
              "unit_ps": 1.0, "radix": {}, "marker": None}
        NAME_W, VAL_W, ROW_H, TOP_H = px(210), px(90), px(26), px(26)
        for text, cmd in (("Open VCD...", lambda: wv_open()), ("Zoom in", lambda: wv_zoom(2.0)),
                          ("Zoom out", lambda: wv_zoom(0.5)), ("Fit", lambda: wv_fit()),
                          ("Open in Surfer", lambda: wv["path"] and open_surfer(wv["path"]))):
            ttk.Button(wbar, text=text, command=cmd).pack(side="left", padx=2)
        ttk.Label(wbar, textvariable=wv_file).pack(side="left", padx=8)
        wbar2 = ttk.Frame(wv_f)
        wbar2.pack(fill="x", pady=(0, 2))
        ttk.Button(wbar2, text="< Prev edge", command=lambda: wv_edge(-1)).pack(side="left", padx=2)
        ttk.Button(wbar2, text="Next edge >", command=lambda: wv_edge(1)).pack(side="left", padx=2)
        ttk.Label(wbar2, text="Radix").pack(side="left", padx=(10, 2))
        wradix = ttk.Combobox(wbar2, state="readonly", width=16, values=list(RADIX_NAMES.values()))
        wradix.set(RADIX_NAMES["hex"])
        wradix.pack(side="left")
        wradix.bind("<<ComboboxSelected>>", lambda e: wv_set_radix(
            next(k for k, v in RADIX_NAMES.items() if v == wradix.get()), only_sel=False))
        ttk.Button(wbar2, text="Clear marker", command=lambda: (wv.update(marker=None), wv_show_cursor(), wv_draw())).pack(
            side="left", padx=(10, 2))
        ttk.Label(wbar2, textvariable=wv_cur, foreground="#c62828").pack(side="left", padx=8)
        ttk.Label(wbar2, text="click: cursor | Shift+click: marker | right-click a name: radix, move",
                  foreground="#555555").pack(side="right", padx=4)
        wpane = ttk.PanedWindow(wv_f, orient="horizontal")
        wpane.pack(fill="both", expand=True)
        wleft = ttk.Frame(wpane, width=px(240))
        wright = ttk.Frame(wpane)
        wpane.add(wleft, weight=0)
        wpane.add(wright, weight=1)
        wfilter = tk.StringVar(value="")
        ttk.Label(wleft, text="Signals (filter):").pack(anchor="w")
        ttk.Entry(wleft, textvariable=wfilter).pack(fill="x")
        wlist = tk.Listbox(wleft, selectmode="extended", font=("Consolas", 9), exportselection=False)
        wlist.pack(fill="both", expand=True)
        wbtns = ttk.Frame(wleft)
        wbtns.pack(fill="x")
        ttk.Button(wbtns, text="Add >", command=lambda: wv_add()).pack(side="left", fill="x", expand=True)
        ttk.Button(wbtns, text="Remove", command=lambda: wv_remove()).pack(side="left", fill="x", expand=True)
        wcanvas = tk.Canvas(wright, background="white", highlightthickness=0)
        wvs = ttk.Scrollbar(wright, orient="vertical", command=wcanvas.yview)
        whs = ttk.Scrollbar(wright, orient="horizontal", command=lambda *a: wv_hscroll(*a))
        wcanvas.configure(yscrollcommand=wvs.set)
        whs.pack(side="bottom", fill="x")
        wvs.pack(side="right", fill="y")
        wcanvas.pack(fill="both", expand=True)

        def wv_time(t):
            ps = t * wv["unit_ps"]
            for div, unit in ((1e6, "us"), (1e3, "ns"), (1, "ps")):
                if abs(ps) >= div or unit == "ps":
                    return "{:g} {}".format(round(ps / div, 3), unit)

        def wv_names():
            f = wfilter.get().strip().lower()
            return [s for s in wv["data"]["signals"] if f in s["name"].lower()] if wv["data"] else []

        def wv_fill_list(*_):
            wlist.delete(0, "end")
            for s in wv_names():
                wlist.insert("end", s["name"])

        wfilter.trace_add("write", wv_fill_list)
        wlist.bind("<Double-Button-1>", lambda e: wv_add())

        def wv_add():
            names = wv_names()
            for i in wlist.curselection():
                s = names[i]
                if s not in wv["shown"]:
                    wv["shown"].append(s)
            wv_save_list()
            wv_draw()

        def wv_remove():
            if wv["sel"] is not None and wv["sel"] < len(wv["shown"]):
                wv["shown"].pop(wv["sel"])
                wv["sel"] = None
                wv_save_list()
                wv_draw()
            else:
                info("Click a signal name in the waveform first, then Remove.")

        def wv_list_file():
            return wv["path"].with_name(wv["path"].name + ".signals") if wv["path"] else None

        def wv_save_list():
            """The signals shown (and their radix) are kept next to the waveform: dump.vcd -> dump.vcd.signals."""
            f = wv_list_file()
            if not f:
                return
            try:
                f.write_text("".join("{} {}\n".format(x["name"], wv["radix"].get(x["name"], "hex"))
                                     for x in wv["shown"]))
            except OSError:
                pass

        def wv_read_list(sigs):
            f = wv_list_file()
            if not f or not f.exists():
                return None
            by_name = {x["name"]: x for x in sigs}
            shown = []
            for line in f.read_text(errors="replace").splitlines():
                parts = line.split()
                if parts and parts[0] in by_name:
                    shown.append(by_name[parts[0]])
                    if len(parts) > 1 and parts[1] in RADIX_NAMES:
                        wv["radix"][parts[0]] = parts[1]
            return shown or None

        def wv_set_radix(radix, only_sel=True):
            if wv["sel"] is not None and wv["sel"] < len(wv["shown"]):
                targets = [wv["shown"][wv["sel"]]]
            else:
                targets = [] if only_sel else wv["shown"]
            for x in targets:
                wv["radix"][x["name"]] = radix
            wv_save_list()
            wv_draw()

        def wv_show_cursor():
            parts = []
            if wv["cursor"] is not None:
                parts.append("cursor: " + wv_time(wv["cursor"]))
            if wv["marker"] is not None:
                parts.append("marker: " + wv_time(wv["marker"]))
                if wv["cursor"] is not None:
                    parts.append("delta: " + wv_time(abs(wv["cursor"] - wv["marker"])))
            wv_cur.set("   ".join(parts))

        def wv_edge(direction):
            """Cursor to the next / previous value change of the selected signal (none selected: any shown signal)."""
            import bisect
            if not wv["data"] or not wv["shown"]:
                return
            sigs = [wv["shown"][wv["sel"]]] if wv["sel"] is not None and wv["sel"] < len(wv["shown"]) else wv["shown"]
            cur = wv["cursor"] if wv["cursor"] is not None else (wv["t0"] if direction > 0 else wv["t0"] + wv_span())
            found = []
            for x in sigs:
                times, vals = wv["data"]["changes"][x["id"]]
                if direction > 0:
                    i = bisect.bisect_right(times, cur)
                    while 0 < i < len(times) and vals[i] == vals[i - 1]:
                        i += 1
                    if i < len(times):
                        found.append(times[i])
                else:
                    i = bisect.bisect_left(times, cur) - 1
                    while i > 0 and vals[i] == vals[i - 1]:
                        i -= 1
                    if i >= 0 and times[i] < cur:
                        found.append(times[i])
            if not found:
                wv_cur.set("no more changes {} this point".format("after" if direction > 0 else "before"))
                return
            wv["cursor"] = min(found) if direction > 0 else max(found)
            if not wv["t0"] <= wv["cursor"] <= wv["t0"] + wv_span():
                wv["t0"] = wv["cursor"] - wv_span() / 2
                wv_clamp()
            wv_show_cursor()
            wv_draw()

        wname_menu = tk.Menu(wcanvas, tearoff=0)
        wname_radix = tk.StringVar(value="hex")
        for key, label in RADIX_NAMES.items():
            wname_menu.add_radiobutton(label=label, value=key, variable=wname_radix,
                                       command=lambda: wv_set_radix(wname_radix.get()))
        wname_menu.add_separator()
        wname_menu.add_command(label="Move up", command=lambda: wv_move(-1))
        wname_menu.add_command(label="Move down", command=lambda: wv_move(1))
        wname_menu.add_command(label="Remove", command=lambda: wv_remove())

        def wv_move(step):
            i = wv["sel"]
            if i is None or not 0 <= i + step < len(wv["shown"]):
                return
            wv["shown"][i], wv["shown"][i + step] = wv["shown"][i + step], wv["shown"][i]
            wv["sel"] = i + step
            wv_save_list()
            wv_draw()

        def wv_name_menu(e):
            if not wv["data"] or e.x >= NAME_W:
                return
            row = int((wcanvas.canvasy(e.y) - TOP_H) // ROW_H)
            if not 0 <= row < len(wv["shown"]):
                return
            wv["sel"] = row
            wname_radix.set(wv["radix"].get(wv["shown"][row]["name"], "hex"))
            wv_draw()
            wname_menu.tk_popup(e.x_root, e.y_root)

        def wv_load(path, select=True):
            path = Path(path)
            if select:
                outtabs.select(wv_f)
            try:
                d = parse_fst(path) if path.suffix.lower() == ".fst" else parse_vcd(path)
            except (ValueError, OSError, IndexError, KeyError, struct_error, zlib_error) as exc:
                if path.suffix.lower() == ".fst":     # an FST this viewer cannot read: Surfer can
                    wv_file.set("{}: {} - opened in Surfer.".format(path.name, exc))
                    subprocess.Popen([str(SURFER), str(path)], cwd=str(path.parent), env=ENV)
                else:
                    wv_file.set(str(exc))
                return
            m = re.match(r"(\d+)\s*([munpf]?s)", d["timescale"])
            mult = {"s": 1e12, "ms": 1e9, "us": 1e6, "ns": 1e3, "ps": 1.0, "fs": 1e-3}
            wv["unit_ps"] = int(m.group(1)) * mult.get(m.group(2), 1.0) if m else 1.0
            results = set()
            grouped = assertion_signals(path, d["signals"], results)
            keep = [s["name"] for s in wv["shown"]] if wv["path"] == path and not grouped else []
            wv.update(data=d, path=path, cursor=None, sel=None, marker=None, results=results)
            fails = [t for s in grouped if s["name"] in results for t, v in zip(*d["changes"][s["id"]]) if v == "l"]
            if fails:
                wv["cursor"] = min(fails)            # the first failure
            sigs = d["signals"]
            saved = None if keep or grouped else wv_read_list(sigs)
            if grouped:
                wv["shown"] = grouped
            elif keep:
                wv["shown"] = [s for s in sigs if s["name"] in keep]
            elif saved:
                wv["shown"] = saved
            else:
                depth = min((s["name"].count(".") for s in sigs), default=0)
                top = [s for s in sigs if s["name"].count(".") == depth]
                wv["shown"] = (top if len(top) >= 3 else sigs)[:20]
            wfilter.set("")
            wv_fill_list()
            wv_file.set("{}   ({} signals, end {}){}".format(path.name, len(sigs), wv_time(d["end"]),
                                                       "   signal list restored" if saved else ""))
            wv_cur.set("")
            root.update_idletasks()
            wv_fit()

        def wv_open():
            start = Path(wv["path"]).parent if wv["path"] else (state.get("run") or Path(ENV["HOME"]))
            f = filedialog.askopenfilename(parent=root, title="Open a waveform", initialdir=str(start),
                                           filetypes=[("Waveform (VCD / FST)", "*.vcd *.fst"), ("All files", "*.*")])
            if f:
                wv_load(f)

        def wv_span():
            return max(wcanvas.winfo_width() - NAME_W - VAL_W - 10, 100) / wv["scale"]

        def wv_clamp():
            end = max(wv["data"]["end"], 1) if wv["data"] else 1
            wv["t0"] = min(max(wv["t0"], 0.0), max(end - wv_span(), 0.0))

        def wv_fit():
            if not wv["data"]:
                return
            wv["scale"] = max(wcanvas.winfo_width() - NAME_W - VAL_W - 10, 100) / max(wv["data"]["end"], 1)
            wv["t0"] = 0.0
            wv_draw()

        def wv_zoom(f, center=None):
            if not wv["data"]:
                return
            span = wv_span()
            c = center if center is not None else wv["t0"] + span / 2
            wv["scale"] = min(wv["scale"] * f, 400.0)
            wv["t0"] = c - (c - wv["t0"]) / f
            wv_clamp()
            wv_draw()

        def wv_hscroll(*a):
            if not wv["data"]:
                return
            end = max(wv["data"]["end"], 1)
            if a[0] == "moveto":
                wv["t0"] = float(a[1]) * end
            elif a[0] == "scroll":
                step = wv_span() * (0.9 if a[2] == "pages" else 0.1)
                wv["t0"] += int(a[1]) * step
            wv_clamp()
            wv_draw()

        def nice_step(x):
            import math
            p = 10 ** math.floor(math.log10(max(x, 1e-12)))
            for m in (1, 2, 5, 10):
                if m * p >= x:
                    return m * p
            return 10 * p

        def wv_draw(*_):
            import bisect
            c = wcanvas
            c.delete("all")
            d = wv["data"]
            if not d:
                c.create_text(20, 20, anchor="nw", text="No waveform loaded.", fill="#555555")
                return
            W = max(c.winfo_width(), 400)
            x0 = NAME_W + VAL_W
            scale, t0 = wv["scale"], wv["t0"]
            span = wv_span()
            t1 = t0 + span
            end = max(d["end"], 1)
            step = nice_step(span / 8)
            t = (int(t0 // step) + 1) * step
            while t < t1:
                x = x0 + (t - t0) * scale
                c.create_line(x, TOP_H - 6, x, TOP_H + len(wv["shown"]) * ROW_H, fill="#eeeeee")
                c.create_text(x, 4, anchor="n", text=wv_time(t), font=("Segoe UI", 8), fill="#555555")
                t += step
            c.create_line(0, TOP_H - 2, W, TOP_H - 2, fill="#cccccc")
            c.create_text(4, 4, anchor="nw", text="Signal", font=("Segoe UI", 8, "bold"))
            c.create_text(NAME_W + 4, 4, anchor="nw", text="Value @ cursor", font=("Segoe UI", 8, "bold"))
            for i, s in enumerate(wv["shown"]):
                y = TOP_H + i * ROW_H
                yh, yl = y + px(5), y + ROW_H - px(5)
                ym = (yh + yl) / 2
                if wv["sel"] == i:
                    c.create_rectangle(0, y, NAME_W, y + ROW_H, fill="#dbeafe", outline="")
                short = ".".join(s["name"].split(".")[-2:])
                result = s["name"] in wv.get("results", ())          # the result row of a property ('svrun -a')
                if result:
                    c.create_line(0, y + ROW_H, W, y + ROW_H, fill="#9ca3af")
                c.create_text(4, ym, anchor="w", text=short, font=("Consolas", 9, "bold") if result else ("Consolas", 9))
                times, vals = d["changes"][s["id"]]
                if wv["cursor"] is not None and times:
                    now = vcd_value_at(times, vals, wv["cursor"])
                    word, ink = {"1": ("PASS", "#1a7f37"), "l": ("FAIL", "#c62828"), "-": ("INACTIVE", "#1d4ed8")}.get(now, (now, "#c62828"))
                    c.create_text(NAME_W + 4, ym, anchor="w", font=("Consolas", 9, "bold") if result else ("Consolas", 9),
                                  fill=ink if result else "#c62828",
                                  text=word if result else fmt_vcd_value(now, s["width"], wv["radix"].get(s["name"], "hex")))
                if not times:
                    continue
                k = max(bisect.bisect_right(times, t0) - 1, 0)
                while k < len(times) and times[k] <= t1:
                    ta = max(times[k], t0)
                    tb = min(times[k + 1] if k + 1 < len(times) else end, t1)
                    if tb >= ta:
                        xa, xb = x0 + (ta - t0) * scale, x0 + (tb - t0) * scale
                        v = vals[k]
                        if s["width"] == 1:
                            if v in ("1", "h"):
                                c.create_line(xa, yh, xb, yh, fill="#1a7f37", width=2)
                            elif v == "l":           # svrun -a: a failed assertion
                                c.create_line(xa, yl, xb, yl, fill="#c62828", width=2)
                            elif v == "-":           # svrun -a: the assertion is inactive
                                c.create_line(xa, ym, xb, ym, fill="#1d4ed8", width=2)
                            elif v == "0":
                                c.create_line(xa, yl, xb, yl, fill="#1a7f37", width=2)
                            else:
                                c.create_line(xa, ym, xb, ym, fill="#c62828" if v == "x" else "#b26a00", width=2)
                            if k > 0 and times[k] >= t0:
                                c.create_line(xa, yh, xa, yl, fill="#1a7f37")
                        else:
                            col = "#c62828" if ("x" in v or "z" in v) else "#1d4ed8"
                            c.create_line(xa + 2, yh, xb, yh, fill=col)
                            c.create_line(xa + 2, yl, xb, yl, fill=col)
                            c.create_line(xa, ym, xa + 2, yh, fill=col)
                            c.create_line(xa, ym, xa + 2, yl, fill=col)
                            txt = fmt_vcd_value(v, s["width"], wv["radix"].get(s["name"], "hex"))
                            if xb - xa > 7 * len(txt) + 8:
                                c.create_text((xa + xb) / 2, ym, text=txt, font=("Consolas", 8), fill=col)
                    k += 1
            if wv["marker"] is not None and t0 <= wv["marker"] <= t1:
                x = x0 + (wv["marker"] - t0) * scale
                c.create_line(x, TOP_H - 6, x, TOP_H + len(wv["shown"]) * ROW_H, fill="#1d4ed8", dash=(6, 3))
            if wv["cursor"] is not None and t0 <= wv["cursor"] <= t1:
                x = x0 + (wv["cursor"] - t0) * scale
                c.create_line(x, TOP_H - 6, x, TOP_H + len(wv["shown"]) * ROW_H, fill="#c62828", dash=(4, 2))
            c.configure(scrollregion=(0, 0, W, TOP_H + len(wv["shown"]) * ROW_H + 10))
            whs.set(t0 / end, min(1.0, t1 / end))

        def wv_click(e):
            if not wv["data"]:
                return
            y = wcanvas.canvasy(e.y)
            if e.x < NAME_W:
                row = int((y - TOP_H) // ROW_H)
                wv["sel"] = row if 0 <= row < len(wv["shown"]) else None
            elif e.x > NAME_W + VAL_W:
                t = wv["t0"] + (e.x - NAME_W - VAL_W) / wv["scale"]
                wv["marker" if e.state & 0x0001 else "cursor"] = t       # Shift+click: marker
                wv_show_cursor()
            wcanvas.focus_set()
            wv_draw()

        wcanvas.bind("<Button-1>", wv_click)
        wcanvas.bind("<Shift-Button-1>", wv_click)
        wcanvas.bind("<Button-3>", wv_name_menu)
        wcanvas.bind("<Left>", lambda e: wv_edge(-1))
        wcanvas.bind("<Right>", lambda e: wv_edge(1))
        wcanvas.bind("<Configure>", wv_draw)
        wcanvas.bind("<MouseWheel>", lambda e: wcanvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        wcanvas.bind("<Control-MouseWheel>", lambda e: wv_zoom(1.5 if e.delta > 0 else 1 / 1.5,
                                                               wv["t0"] + max(e.x - NAME_W - VAL_W, 0) / wv["scale"]))
        wcanvas.bind("<Shift-MouseWheel>", lambda e: wv_hscroll("scroll", -1 if e.delta > 0 else 1, "units"))
        outtabs.select(con_f)

        def clear_all():
            """Empty every result tab of this side: console, log, report, coverage, pictures, waveform."""
            for t in (out, viewers["log"]["txt"], viewers["report"]["txt"]):
                t.delete("1.0", "end")
            for v in viewers.values():
                v["path"] = None
                v["var"].set("Nothing loaded yet. It fills in after a run.")
            cov_tree.delete(*cov_tree.get_children())
            cov_src.set("No coverage yet.")
            cov_state.update(dir=None, annot=None, points=[], datfile=None)
            for view in (sch_view, fsm_view):
                view["canvas"].delete("all")
                view.update(full=None, img=None, dot=None)
                view["var"].set("Nothing drawn yet.")
            wv.update(data=None, shown=[], t0=0.0, scale=1.0, cursor=None, path=None, sel=None, marker=None)
            wlist.delete(0, "end")
            wv_file.set("No waveform loaded.")
            wv_cur.set("")
            wv_draw()
            outtabs.select(con_f)

        from types import SimpleNamespace
        return SimpleNamespace(nb=outtabs, wv_f=wv_f, con_f=con_f, out=out, viewers=viewers, show_text=show_text,
                               show_coverage=show_coverage, cov_tree=cov_tree, cov_src=cov_src,
                               cov_state=cov_state, cov_selection=cov_selection, open_cov_details=open_cov_details,
                               show_image=show_image, sch_view=sch_view, fsm_view=fsm_view, wv=wv,
                               wv_load=wv_load, wv_file=wv_file, wv_draw=wv_draw, wv_zoom=wv_zoom,
                               wv_edge=wv_edge, wv_set_radix=wv_set_radix, wv_cur=wv_cur,
                               wv_hscroll=wv_hscroll, wv_time=wv_time, wcanvas=wcanvas, clear_all=clear_all,
                               texts=[out, viewers["log"]["txt"], viewers["report"]["txt"]])

    P = make_results("P")   # result tabs of the Project side
    S = make_results("S")   # result tabs of the Single file side

    def show_panel(*_):
        on_single = tabs.select() == str(single)
        (P if on_single else S).nb.pack_forget()
        (S if on_single else P).nb.pack(fill="both", expand=True, padx=8, pady=(6, 0))
        # the Design column shows on both tabs (same place, same size), so switching tabs moves nothing
        clean_text.set("Clean file outputs" if on_single else "Clean project (make clean)")
    show_panel()

    # status badge first (left), buttons (right), then the command line, which is the part cut off when long
    badge = ttk.Label(bottom, text="|  READY  |", foreground="#6b7280", font=("Segoe UI", 10, "bold"))
    badge.pack(side="left", padx=(0, 10))
    ttk.Button(bottom, text="Stop", command=lambda: stop()).pack(side="right")
    ttk.Button(bottom, text="Help", command=lambda: show_help()).pack(side="right", padx=(0, 4))
    ttk.Button(bottom, textvariable=clean_text, command=lambda: clean_current()).pack(side="right", padx=4)
    ttk.Button(bottom, text="Clear (all result tabs)", command=lambda: current_panel().clear_all()).pack(side="right")
    ttk.Button(bottom, textvariable=theme_text, command=lambda: toggle_theme()).pack(side="right", padx=4)
    ttk.Label(bottom, textvariable=cmd_var).pack(side="left", fill="x", expand=True)
    BADGE = {"ready": "#6b7280", "running": "#1f6feb", "stopping": "#b26a00", "done": "#1a7f37",
             "warn": "#b26a00", "fail": "#c62828", "stopped": "#6b7280"}

    def set_status(kind, text):
        """Bottom-left status in coloured text: READY grey, RUNNING blue, DONE green, warnings amber,
        FAILED / error lines red."""
        status_var.set(text)
        badge.config(text="|  {}  |".format(text), foreground=BADGE[kind])

    def tick_running(started):
        """While a command runs: RUNNING with the elapsed time, updated every second."""
        if state.get("run_started") == started and state.get("running"):
            secs = int(time.time() - started)
            set_status("running", "RUNNING  {}".format(min_sec(secs)))
            if secs == 60:      # once per run
                state["panel"].out.insert("end", (
                    "== still running after 1:00 (min:sec). A long compile is normal for a large UVM project. A simulation that "
                    "never ends usually means the testbench has no $finish: press Stop.\n"), "warn")
                state["panel"].out.see("end")
            root.after(1000, lambda: tick_running(started))

    # ---- console theme (dark / light), remembered per user
    SETTINGS = Path(ENV["HOME"]) / ".oss_flow_settings.json"
    THEMES = {False: {"bg": "#ffffff", "fg": "#000000", "good": "#1a7f37", "bad": "#c62828", "warn": "#b26a00",
                      "cmd": "#555555", "sel": "#cce4ff"},
              True: {"bg": "#1e1e1e", "fg": "#d4d4d4", "good": "#6ad46a", "bad": "#ff6b6b", "warn": "#e5c07b",
                     "cmd": "#8b949e", "sel": "#264f78"}}

    def load_settings():
        try:
            import json
            return json.loads(SETTINGS.read_text())
        except Exception:
            return {}

    def apply_theme(dark):
        c = THEMES[dark]
        for pn in (P, S):
            for t in pn.texts:
                t.configure(background=c["bg"], foreground=c["fg"], insertbackground=c["fg"],
                            selectbackground=c["sel"])
                for tag in ("good", "bad", "warn", "cmd"):
                    t.tag_configure(tag, foreground=c[tag])
        state["dark"] = dark
        theme_text.set("Light console" if dark else "Dark console")

    def save_settings(**kw):
        """Keep the other settings (theme, project types) when one changes."""
        try:
            import json
            data = load_settings()
            data.update(kw)
            SETTINGS.write_text(json.dumps(data))
        except (OSError, TypeError, ValueError):
            pass

    def toggle_theme():
        apply_theme(not state.get("dark", False))
        save_settings(dark=state["dark"])

    def current_panel():
        return S if tabs.select() == str(single) else P

    def clean_current():
        if current_panel() is S:
            clean_single()
        else:
            clean_project()

    apply_theme(bool(load_settings().get("dark", False)))

    def clear(frame):
        for w in frame.winfo_children():
            w.destroy()

    def need_project():
        if not state["run"]:
            if state["project"]:
                info("This project has no Makefile yet.\nSave your Makefile in sim/ (or in the project folder): "
                     "the Run buttons and the test list appear by themselves.")
            else:
                info("Choose a project first (Browse folder, Browse files or New project).")
            return False
        return True

    def need_folder():
        """Writing files needs only a project folder (a Makefile is not needed yet)."""
        if not state["project"]:
            info("Choose a project first (Browse folder, Browse files or New project).")
            return False
        return True

    def busy():
        if state["proc"]:
            info("A command is still running. Wait, or press Stop.")
            return True
        return False

    # ---- running make (or a single-file command) in a thread, output through the queue
    def run(args, after=None, shell=None, where=None, done=None, panel=None):
        """after(): only when the run passed; done(rc): always (e.g. load the log into the Log tab).
        panel: the result tabs to use (S for single files, P for projects)."""
        if shell is None and not need_project():
            return
        if busy():
            return
        pn = panel or (S if shell is not None else P)
        state["panel"] = pn
        out = pn.out
        pn.nb.select(pn.con_f)
        run_dir = where or state["run"]
        shown = shell or "make " + args
        cmd_var.set("Command used: {}   (in {})".format(shown, run_dir))
        started = time.time()
        state.update(lines=[], n_warn=0, n_bad=0, running=True, run_started=started)
        set_status("running", "RUNNING  0:00")
        root.after(1000, lambda: tick_running(started))
        out.insert("end", "\n$ {}\n".format(shown), "cmd")
        out.see("end")

        def work():
            try:
                proc, job = start_make(run_dir, args, shell=shell)
                state["proc"], state["job"], state["stopped"] = proc, job, False
                for line in proc.stdout:
                    # drop terminal control codes (e.g. from 'clear' or coloured tool output)
                    q.put(("line", ANSI_RE.sub("", line.rstrip("\r\n"))))
                rc = proc.wait()
                job.close()
                q.put(("done", (rc, after, done)))
            except OSError as exc:
                q.put(("line", "Could not start the tools: {}".format(exc)))
                q.put(("done", (1, None, None)))
        threading.Thread(target=work, daemon=True).start()

    def pump():
        try:
            while True:
                kind, data = q.get_nowait()
                out = state["panel"].out
                if kind == "line":
                    state["lines"].append(data)
                    tag = line_tag(data)
                    if tag == "warn":
                        state["n_warn"] = state.get("n_warn", 0) + 1
                    elif tag == "bad":
                        state["n_bad"] = state.get("n_bad", 0) + 1
                    data = tidy_refs(data)
                    out.insert("end", data + "\n", line_tags(data, tag))
                    out.see("end")
                else:
                    rc, after, done = data
                    state["proc"] = None
                    state["running"] = False
                    secs = int(time.time() - state.get("run_started", time.time()))
                    if state.get("stopped"):
                        set_status("stopped", "STOPPED  after {}".format(min_sec(secs)))
                        out.insert("end", "== stopped by you (all tool processes ended) ==\n", "warn")
                        out.see("end")
                        continue
                    nb, nw = state.get("n_bad", 0), state.get("n_warn", 0)
                    if rc != 0:
                        set_status("fail", "FAILED  exit {}  ({})".format(rc, min_sec(secs)))
                    elif nb:
                        set_status("fail", "DONE  {} error/fail line{} in the output  ({})".format(nb, "s" if nb > 1 else "", min_sec(secs)))
                    elif nw:
                        set_status("warn", "DONE  {} warning{}  ({})".format(nw, "s" if nw > 1 else "", min_sec(secs)))
                    else:
                        set_status("done", "DONE  ({})".format(min_sec(secs)))
                    out.insert("end", "== exit {} ==\n".format(rc), "good" if rc == 0 else "bad")
                    out.see("end")
                    if state.get("proc_active"):
                        side, step = state["proc_active"]
                        state.setdefault("proc_status" if side == "P" else "sproc_status", {})[step] = (
                            "ok" if rc == 0 else "fail")
                        state["proc_active"] = None
                        fill_processes()
                    for k, v in coverage_from(state["lines"]).items():
                        cov_vars[k].set("{:.1f}%".format(v))
                    if done:
                        try:
                            done(rc)
                        except Exception as exc:      # a viewer problem must never break the window
                            out.insert("end", "(could not update a result tab: {})\n".format(exc), "warn")
                    if after and rc == 0:
                        after()
        except queue.Empty:
            pass
        root.after(100, pump)

    def direct_outputs(folder):
        """What vrun, svrun and uvmrun made in a folder (never a source file)."""
        stems = sorted({re.sub(r"\.build\.txt$", "", p.name).split("run_", 1)[1] for t in ("svrun_*", "vrun_*") for p in folder.glob(t)})
        items = [p for n in stems for p in single_outputs(folder / (n + ".sv")) if p.suffix.lower() not in HDL_EXTS]
        return list(dict.fromkeys(items))

    def clean_files():
        """A folder without a Makefile: delete what vrun, svrun and uvmrun made in it."""
        proj = state["project"]
        items = direct_outputs(proj)
        if not items:
            P.clear_all()
            info("No generated files in\n{}\n(nothing to delete). All result tabs were cleared.".format(proj))
        elif messagebox.askyesno("Clean project", "Delete these generated files in\n{}?\n\n{}\n\nYour source files are NOT touched.".format(
                proj, "\n".join("  " + p.name + ("/" if p.is_dir() else "") for p in items)), parent=root, default="no"):
            for p in items:
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    p.unlink()
            P.clear_all()
            state["files_out"] = {}
            P.out.insert("end", "Cleaned: {}\n".format(", ".join(p.name for p in items)), "cmd")

    def clean_project():
        if state["project"] and not state["run"]:
            if not busy():
                clean_files()
            return
        if not need_project() or busy():
            return
        ok = messagebox.askyesno(
            "Clean project",
            "Run 'make clean' in\n{}?\n\nIt deletes only the files the flow created (build folder, logs, "
            "waveforms, reports, coverage, schematics).\nYour rtl/, tb/ and sva/ files are NOT touched.".format(state["run"]),
            parent=root, default="no")
        if ok:
            for v in cov_vars.values():
                v.set("-")
            names = ["code_coverage.html", "functional_coverage.html"]          # created by this launcher
            if state["flow"] == "design":
                names += [top_name() + sfx for sfx in ("_rtl.png", "_synth.png", "_fsm.png")]
            for n in names:
                f = state["run"] / n
                if f.exists():
                    f.unlink()
            for p in direct_outputs(state["run"]):          # of the Assertions button
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                elif p.exists():
                    p.unlink()
            run(("clean " + sim_arg()).strip(), done=lambda rc: P.clear_all(), panel=P)

    def sim_arg():
        """SIMULATOR=VERILATOR for 'Your Makefile' projects whose Makefile switches simulators."""
        return make_simulator(state["run"])[0] if state["flow"] == "make" else ""

    def single_outputs(f):
        """Files and folders that svrun / vrun / uvmrun created for this file (never the source itself)."""
        f = Path(f)
        d, n = f.parent, f.stem
        cands = [d / ("svrun_" + n), d / ("svrun_" + n + ".build.txt"), d / (n + ".log"), d / (n + ".out"),
                 d / (n + ".coverage.dat"), d / (n + "_cov_report.txt"), d / (n + "_cov_annot"),
                 d / (n + "_cov_html"), d / ("vrun_" + n)]
        if any((d / (t + n)).is_dir() for t in ("svrun_", "vrun_")):
            cands += [d / (n + e) for e in (".vcd", "_assert.vcd", "_assert.view.sucl", "_assert.view.gtkw")]   # written by -w and -a
        try:
            m = re.search(r'\$dumpfile\s*\(\s*"([^"]+)"', f.read_text(errors="replace"))
        except OSError:
            m = None
        if m and "/" not in m.group(1) and "\\" not in m.group(1):
            cands.append(d / m.group(1))                     # the waveform file named in the code
        return [p for p in cands if p.exists() and p.resolve() != f.resolve()]

    def clean_single():
        f = state.get("single")
        if not f or busy():
            S.clear_all()
            return
        items = single_outputs(f)
        if not items:
            S.clear_all()
            info("No generated files for {} (nothing to delete). All result tabs were cleared.".format(Path(f).name))
            return
        ok = messagebox.askyesno(
            "Clean file outputs",
            "Delete the files generated for {}?\n\n{}\n\nYour source file is NOT touched.".format(
                Path(f).name, "\n".join("  " + p.name + ("/" if p.is_dir() else "") for p in items)),
            parent=root, default="no")
        if ok:
            for p in items:
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    p.unlink()
            S.clear_all()
            S.out.insert("end", "Cleaned: {}\n".format(", ".join(p.name for p in items)), "cmd")

    def stop():
        if state["proc"] and state.get("job"):
            state["stopped"] = True
            state["job"].kill()          # ends make, compiler, simulation: the whole run
            set_status("stopping", "STOPPING ...")

    def on_close():
        """Closing the window during a run: ask, then end the whole run (make, compiler, simulation), so no
        tool keeps running in the background without a window."""
        if state["proc"] and state.get("job"):
            if not messagebox.askyesno("OSS Flow", "A command is still running:\n{}\n\nStop it and close OSS Flow?"
                                       .format(cmd_var.get().replace("Command used: ", "")), parent=root):
                return
            try:
                state["job"].kill()
            except Exception:
                pass
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.bind_all("<Control-f>", focus_find)

    # ---- files and viewers
    def open_surfer(path):
        """Surfer; a waveform of 'svrun -a' opens with its groups (one for each property) and colours."""
        path = Path(path)
        rows = assertion_rows(path)
        if rows:
            cmd = [str(BUNDLE / "ucrt64" / "bin" / "python3.exe"), str(BUNDLE / "opt" / "ovf_cov" / "ovf_wave.py"), "view", path.name,
                   "--rows", str(rows), "--log", path.name[:-len("_assert.vcd")] + ".log"]
            subprocess.Popen(cmd, cwd=str(path.parent), env=ENV, creationflags=NO_WINDOW)
        else:
            subprocess.Popen([str(SURFER), str(path)], cwd=str(path.parent), env=ENV)

    def open_with(program, path):
        where = state["run"] or state["project"] or Path(path).parent
        subprocess.Popen([str(program), str(path)], cwd=str(where), env=ENV)

    def open_default(path):
        path = Path(path)
        if path.exists():
            os.startfile(str(path))
        else:
            info("{} does not exist yet. Run the step that creates it first.".format(path.name))

    def edit(sub):
        if not need_folder():
            return
        ext = [("Verilog / SystemVerilog", "*.v *.sv *.svh"), ("All files", "*.*")]
        # lab projects use other folder names (test/, env/, env_lib/): take the first that exists
        names = {"rtl": ["rtl"], "tb": ["tb", "test", "env", "env_lib", "testbench"]}.get(sub, [sub])
        start = next((state["project"] / n for n in names if (state["project"] / n).is_dir()), state["project"])
        f = filedialog.askopenfilename(parent=root, title="Open a file in gvim",
                                       initialdir=str(start), filetypes=ext)
        if f:
            open_with(GVIM, f)

    def new_file(folder=None):
        """New .v / .sv file in any folder of the project (also a new folder: type a/b/c)."""
        if not need_folder():
            return
        proj = state["project"]
        folders = project_folders(proj)
        win, fr = dialog("New file")
        name_var = tk.StringVar()
        start = folder or next((f for f in ("rtl", "tb") if f in folders), folders[-1] if len(folders) > 1 else ".")
        dir_var = tk.StringVar(value=start)
        kind_v = tk.StringVar(value="tb" if start.split("/")[0] in ("tb", "test", "testbench") else "rtl")
        sv_design = reads_sv() and make_var(makefile_text(state["run"]), "HDL").lower().startswith(("sv", "system"))
        ext_var = tk.StringVar(value=".sv" if sv_design else
                               ".v" if state["flow"] == "design" or state.get("kind") == "design" else ".sv")
        ttk.Label(fr, text="Folder (choose one, or type a new one: a/b makes b inside a; . = the project folder):"
                  ).grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Combobox(fr, textvariable=dir_var, values=folders, width=40).grid(row=1, column=0, columnspan=3, sticky="we", pady=4)
        ttk.Label(fr, text="Module name (the file gets the same name, e.g. alu -> alu.v):").grid(row=2, column=0, columnspan=3, sticky="w")
        entry = ttk.Entry(fr, textvariable=name_var, width=30)
        entry.grid(row=3, column=0, columnspan=3, sticky="we", pady=4)
        ttk.Radiobutton(fr, text="Design module", variable=kind_v, value="rtl").grid(row=4, column=0, sticky="w")
        ttk.Radiobutton(fr, text="Testbench module", variable=kind_v, value="tb").grid(row=4, column=1, sticky="w")
        ttk.Radiobutton(fr, text="Verilog (.v)", variable=ext_var, value=".v").grid(row=5, column=0, sticky="w")
        ttk.Radiobutton(fr, text="SystemVerilog (.sv)", variable=ext_var, value=".sv").grid(row=5, column=1, sticky="w")
        ttk.Radiobutton(fr, text="SV header (.svh)", variable=ext_var, value=".svh").grid(row=5, column=2, sticky="w")
        rule = {"design": "Design project: .v or .sv files in rtl/ (design) and tb/ (testbench); any file names."
                if reads_sv() else "Design flow: .v files in rtl/ and tb/ (the Makefile reads only these).",
                "sv": "SV flow: design files .v or .sv in rtl/; testbench files .sv in tb/.",
                "uvm": "UVM flow: design files .v or .sv in rtl/; testbench files .sv in tb/.",
                "basic": "Basic flow: design files .v or .sv in rtl/; testbench files .sv in tb/.",
                "make": "Your Makefile: add the new file to the Makefile's file list too.",
                "none": "No Makefile: the new file is compiled together with the other files of the folder."}[state["flow"]]
        ttk.Label(fr, text=rule, foreground="#555555").grid(row=6, column=0, columnspan=3, sticky="w", pady=(4, 0))
        err = ttk.Label(fr, text="", foreground="#c62828")
        err.grid(row=7, column=0, columnspan=3, sticky="w")

        def create():
            name, rel, ext = name_var.get().strip(), dir_var.get().strip() or ".", ext_var.get()
            problem = folder_error(rel)
            if problem:
                err.config(text=problem)
                return
            if not re.match(r"^[A-Za-z_]\w*$", name):
                err.config(text="Module name: letters, digits and _ only, starting with a letter.")
                return
            top_dir = rel.replace("\\", "/").strip("/").split("/")[0]
            if state["flow"] in ("design", "sv", "uvm", "basic") and top_dir in ("rtl", "tb"):
                problem = file_rule_error(state["flow"], top_dir, ext, reads_sv())
                if problem:
                    err.config(text=problem)
                    return
            f = proj / rel / (name + ext)
            if not f.exists():
                f.parent.mkdir(parents=True, exist_ok=True)
                text = ("// {}{}\n".format(name, ext) if ext == ".svh"
                        else module_skeleton(name, kind_v.get() == "tb", ext))
                f.write_text(text, newline="\n")
            win.destroy()
            P.out.insert("end", "== file {}  (folder {})\n".format(f.name, f.parent), "cmd")
            refresh_explorer()
            open_with(GVIM, f)
        ttk.Button(fr, text="Create and open in gvim", command=create).grid(row=8, column=0, pady=(8, 0), sticky="w")
        ttk.Button(fr, text="Cancel", command=win.destroy).grid(row=8, column=2, pady=(8, 0), sticky="e")
        entry.focus_set()
        win.bind("<Return>", lambda e: create())

    def new_folder():
        """One or more new folders inside the project; a/b/c makes nested folders."""
        if not need_folder():
            return
        proj = state["project"]
        win, fr = dialog("New folder")
        parent_var = tk.StringVar(value=".")
        ttk.Label(fr, text="Inside this folder (. = the project folder):").grid(row=0, column=0, sticky="w")
        ttk.Combobox(fr, textvariable=parent_var, values=project_folders(proj), width=40).grid(row=1, column=0, sticky="we", pady=4)
        ttk.Label(fr, text="New folder names, one per line (a/b makes b inside a), e.g.\n"
                           "APB_agt_top\nSPI_agt_top\ntest\nsim").grid(row=2, column=0, sticky="w")
        box = tk.Text(fr, width=40, height=6)
        box.grid(row=3, column=0, sticky="we", pady=4)
        err = ttk.Label(fr, text="", foreground="#c62828")
        err.grid(row=4, column=0, sticky="w")

        def create():
            base = parent_var.get().strip() or "."
            names = [l.strip() for l in box.get("1.0", "end").splitlines() if l.strip()]
            for rel in [base] + names:
                problem = folder_error(rel)
                if problem:
                    err.config(text="{}: {}".format(rel, problem))
                    return
            if not names:
                err.config(text="Type at least one folder name.")
                return
            for n in names:
                (proj / base / n).mkdir(parents=True, exist_ok=True)
            win.destroy()
            P.out.insert("end", "== folders made in {}: {}\n".format(proj / base, ", ".join(names)), "cmd")
            info("Folders made in\n{}:\n{}\n\nAdd files with New file (choose the folder there).".format(
                proj / base, "\n".join(names)))
        ttk.Button(fr, text="Create folders", command=create).grid(row=5, column=0, pady=(8, 0), sticky="w")
        ttk.Button(fr, text="Cancel", command=win.destroy).grid(row=5, column=0, pady=(8, 0), sticky="e")
        box.focus_set()

    def log_path():
        run_dir, flow, t = state["run"], state["flow"], test_var.get()
        if flow == "design":
            return run_dir / "sim_report.txt"
        if flow == "basic":
            return run_dir / "{}.log".format(t)
        if flow == "make":          # the newest log the Makefile wrote (test1.log, vcs.log, ...)
            return newest_file(run_dir, ["*.log"]) or run_dir / "(no .log file yet: run a test first)"
        return run_dir / "logs" / "{}.log".format(t)

    def open_log():
        if need_project():
            P.show_text("log", log_path())

    def waveform():
        if not need_project():
            return
        flow = state["flow"]
        if flow == "design":
            f, hint = state["run"] / "dump.vcd", "Click Simulate first."
        elif flow == "basic":
            f, hint = state["run"] / "waves.vcd", "Tick 'Save waveform' and click Run test first."
        elif flow == "make":        # the newest waveform the Makefile wrote
            f = newest_file(state["run"], ["*.vcd", "*.fst"]) or state["run"] / "(no .vcd or .fst file)"
            hint = "Run a test first (the Makefile decides the waveform file)."
        else:
            f = state["run"] / "waves_{}.{}".format(test_var.get(), fmt_var.get())
            hint = "Tick 'Save waveform', then Compile and Simulate."
        if not f.exists():
            info("{} not found. {}".format(f.name, hint))
            return
        P.wv_load(f)

    def terminal_here(where=None):
        """Opens the OSS Flow terminal (Verification_Terminal.cmd) in the given folder,
        else in the project's run folder, else in the home folder."""
        where = where or state["run"] or state["project"] or Path(ENV["HOME"])
        subprocess.Popen([str(TERMINAL_CMD)], cwd=str(where), creationflags=NEW_CONSOLE)

    def choose_single():
        start = Path(state["single"]).parent if state.get("single") else (state["project"] or Path(ENV["HOME"]))
        fs = filedialog.askopenfilenames(parent=root, initialdir=str(start),
                                         title="Choose a .sv or .v file (Ctrl+click: several files, e.g. package + "
                                               "design + testbench)",
                                         filetypes=[("SystemVerilog / Verilog", "*.sv *.v *.svh *.vh"),
                                                    ("All files", "*.*")])
        fs = list(fs or [])
        if not fs:
            return
        spaced = [f for f in fs if " " in f]
        if spaced:
            warn("The path has a space:\n{}\nMove the file to a folder without spaces.".format(spaced[0]))
            return
        fs = order_single_files(fs)
        set_single(fs[0], more=fs[1:])

    def add_single(f):
        """Explorer: one more file compiled together with the chosen file(s)."""
        if not state.get("single"):
            set_single(f)
            return
        files = [state["single"]] + list(state.get("single_more", []))
        if path_key(f) not in {path_key(x) for x in files}:
            files = order_single_files(files + [str(Path(f))])
            set_single(files[0], more=files[1:])

    def set_single(f, kind=None, more=()):
        state["single"] = str(f)
        state["single_more"] = [str(Path(m)) for m in more]
        files = [str(f)] + state["single_more"]
        skind_var.set(kind or files_kind(files))
        file_var.set(str(Path(f)) + ("   + " + ", ".join(Path(m).name for m in more) if more else ""))
        state["sproc_status"] = {}
        if on_single():
            refresh_explorer()
            fill_processes()

    def new_single():
        win, fr = dialog("New file")
        folder_var = tk.StringVar(value=str(Path(state["single"]).parent) if state.get("single")
                                  else str(Path(ENV["HOME"]) / "vlsi_work" / "single_files"))
        name_var = tk.StringVar(value="")
        nkind = tk.StringVar(value="SystemVerilog")
        starter = tk.BooleanVar(value=True)
        ttk.Label(fr, text="Save in folder (no spaces):").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Entry(fr, textvariable=folder_var, width=52).grid(row=1, column=0, columnspan=2, sticky="we")

        def pick_folder():
            d = filedialog.askdirectory(parent=win, title="Folder for the new file", initialdir=folder_var.get()
                                        if Path(folder_var.get()).exists() else str(Path(ENV["HOME"])))
            if d:
                folder_var.set(d)
        ttk.Button(fr, text="Browse...", command=pick_folder).grid(row=1, column=2, padx=4)
        ttk.Label(fr, text="File name (without extension):").grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))
        entry = ttk.Entry(fr, textvariable=name_var, width=30)
        entry.grid(row=3, column=0, columnspan=3, sticky="w")
        ttk.Label(fr, text="Type:").grid(row=4, column=0, columnspan=3, sticky="w", pady=(8, 0))
        for i, (label, k) in enumerate((("Verilog (.v)  - runs with vrun (Icarus Verilog)", "Verilog"),
                                        ("SystemVerilog (.sv)  - runs with svrun (Verilator)", "SystemVerilog"),
                                        ("UVM (.sv)  - runs with uvmrun (Verilator + UVM library)", "UVM"))):
            ttk.Radiobutton(fr, text=label, variable=nkind, value=k).grid(row=5 + i, column=0, columnspan=3, sticky="w")
        ttk.Checkbutton(fr, text="Start with a small working example (recommended)", variable=starter).grid(
            row=8, column=0, columnspan=3, sticky="w", pady=(8, 0))
        err = ttk.Label(fr, text="", foreground="#c62828")
        err.grid(row=9, column=0, columnspan=3, sticky="w")

        def create():
            name = name_var.get().strip()
            for ext in (".sv", ".v"):
                if name.lower().endswith(ext):
                    name = name[: -len(ext)]
            folder = Path(folder_var.get().strip())
            if not re.match(r"^[A-Za-z_]\w*$", name):
                err.config(text="File name: letters, digits and _ only, starting with a letter.")
                return
            if " " in str(folder):
                err.config(text="The folder path has a space. Choose a folder without spaces.")
                return
            k = nkind.get()
            f = folder / (name + (".v" if k == "Verilog" else ".sv"))
            if f.exists():
                if not messagebox.askyesno("New file", "{} already exists.\nOpen the existing file instead?".format(f),
                                           parent=win):
                    return
            else:
                folder.mkdir(parents=True, exist_ok=True)
                body = single_starter(name, k) if starter.get() else (
                    "module {} ;\n  initial begin\n\n  end\nendmodule\n".format(name))
                f.write_text(body, newline="\n")
            win.destroy()
            set_single(f, k)
            tabs.select(single)
            subprocess.Popen([str(GVIM), str(f)], cwd=str(f.parent), env=ENV)
            S.out.insert("end", "\nCreated {} ({}). Write your code in gvim, save with Ctrl+S, then Compile and "
                              "Simulate.\n".format(f, k), "cmd")
        ttk.Button(fr, text="Create and open in gvim", command=create).grid(row=10, column=0, pady=(8, 0), sticky="w")
        ttk.Button(fr, text="Cancel", command=win.destroy).grid(row=10, column=2, pady=(8, 0), sticky="e")
        entry.focus_set()
        win.bind("<Return>", lambda e: create())

    def single_edit():
        if not state.get("single"):
            info("Click 'Choose file...' first.")
            return
        subprocess.Popen([str(GVIM), state["single"]], cwd=str(Path(state["single"]).parent), env=ENV)

    def single_run(mode):
        f = state.get("single")
        if not f:
            info("Click 'Choose file...' first (a .sv or .v file).")
            return
        lint = mode == "lint"
        kind = skind_var.get()
        where, cmd = single_file_command(f, lint=lint, extra="" if lint else args_var.get(),
                                         mode="" if lint else mode, kind=kind, more=state.get("single_more", []))
        if kind == "UVM" and mode in ("", "compile"):
            S.out.insert("end", "\nUVM file: the first compile takes up to a minute, longer without the quick build. Simulate reuses it.\n", "warn")
        name = Path(f).stem

        def loaded(rc):
            if mode in ("", "sim"):
                S.show_text("log", Path(f).parent / (name + ".log"), select=False)
                if "--cov" in args_var.get():
                    S.show_coverage(Path(f).parent / (name + "_cov_report.txt"), select=False)
        run("", shell=cmd, where=where, done=loaded, panel=S)

    def single_waveform():
        f = state.get("single")
        folder = Path(f).parent if f else Path(ENV["HOME"])
        vcds = sorted(list(folder.glob("*.vcd")) + list(folder.glob("*.fst")), key=lambda p: p.stat().st_mtime,
                      reverse=True)
        if vcds:
            S.wv_load(vcds[0])
        else:
            info("No .vcd file in {}.\nPut --waves in Arguments, "
                 "then Compile and Simulate. Or use 'Open VCD...' in the Waveform tab."
                 .format(folder))

    def single_coverage():
        f = state.get("single")
        if not f:
            info("Click 'Choose file...' first.")
            return
        S.show_coverage(Path(f).parent / (Path(f).stem + "_cov_report.txt"))

    def run_args():
        a = "TEST={} SEED={}".format(test_var.get(), seed_var.get().strip() or "1")
        if state["flow"] == "uvm":
            a += " VERBOSITY={}".format(verb_var.get())
        if waves_var.get():
            a += " WAVES=1 WAVE_FMT={}".format(fmt_var.get())
        return a

    def top_name():
        return make_var(makefile_text(state["run"]), "TOP") or "top"

    PROC_GROUP = {}         # button row -> process group shown in the Processes list (filled below)
    pr_items = {}           # process tree item -> (name, command)

    def on_single():
        return tabs.select() == str(single)

    def button(row, text, cmd, side="P"):
        """A step button; the same step is listed under Processes (double-click runs it).
        side: "P" Project tab, "S" Single file tab (each tab keeps its own list and marks)."""
        def press():
            if state.get("running"):         # busy: the command refuses; the running step keeps its mark
                cmd()
                return
            state["proc_active"] = (side, text)      # pump() marks it OK / failed when its command ends
            cmd()
            if not state.get("running"):     # nothing started (an editor, a viewer, a dialog, a refusal)
                state["proc_active"] = None
            fill_processes()
        ttk.Button(row, text=text, command=press).pack(side="left", padx=2)
        group = PROC_GROUP.get(str(row))
        if group:
            state.setdefault("procs" if side == "P" else "sprocs", []).append((group, text, press))

    def fill_processes():
        """Processes of the selected tab, grouped like its step rows, with the last result of each step."""
        pr_tree.delete(*pr_tree.get_children())
        pr_items.clear()
        side = "S" if on_single() else "P"
        status = state.setdefault("proc_status" if side == "P" else "sproc_status", {})
        heads = {}
        order = ["Write code", "Run", "Check and synthesize", "Results"]
        items = state.get("procs" if side == "P" else "sprocs", [])
        items = sorted(items, key=lambda it: order.index(it[0]) if it[0] in order else len(order))
        for group, text, press in items:
            if group not in heads:
                heads[group] = pr_tree.insert("", "end", text=group, open=True, tags=("head",))
            st = ("running" if state.get("proc_active") == (side, text) and state.get("running")
                  else status.get(text))
            mark = {"ok": "✔", "fail": "✖", "running": "▶"}.get(st, "•")
            iid = pr_tree.insert(heads[group], "end", text="{}  {}".format(mark, text), tags=(st,) if st else ())
            pr_items[iid] = (text, press)
        if side == "S":
            name = Path(state["single"]).name if state.get("single") else ""
        else:
            name = top_var.get() if state["flow"] == "design" else ""
        procs.configure(text="Processes: {}".format(name) if name else "Processes")

    # Single file tab buttons (same rows and Processes list as the Project tab)
    PROC_GROUP.update({str(s_write): "Write code", str(srow2): "Run", str(s_res_row): "Results"})
    for _row, _text, _cmd in ((s_write, "New file", lambda: new_single()), (s_write, "Choose file", lambda: choose_single()),
                              (s_write, "Edit", lambda: single_edit()),
                              (srow2, "Compile", lambda: single_run("compile")), (srow2, "Simulate", lambda: single_run("sim")),
                              (srow2, "Lint", lambda: single_run("lint")),
                              (s_res_row, "Waveform", lambda: single_waveform()),
                              (s_res_row, "Coverage", lambda: single_coverage())):
        button(_row, _text, _cmd, side="S")

    def pr_run(_=None):
        sel = pr_tree.selection()
        item = pr_items.get(sel[0]) if sel else None
        if item:
            item[1]()
    pr_tree.bind("<Double-1>", pr_run)
    pr_tree.bind("<Return>", pr_run)

    # ---- project explorer: files, module hierarchy, top modules (Design flow: written into the Makefile)
    ex_info = {}                    # tree item -> (file, line, module)
    top_var = tk.StringVar()        # design top (Makefile TOP)
    tbtop_var = tk.StringVar()      # testbench top (Makefile TB_TOP)

    def reads_sv():
        """A design project made with New project: its Makefile reads every .v/.sv file and takes TOP/TB_TOP."""
        rd = state["run"]
        return state["flow"] == "design" and bool(rd) and "RTL_FILES" in makefile_text(rd)

    def source_sets():
        """(design files, testbench files) of the open project. Design flow: the Makefile's RTL_DIR / TB_DIR;
        other projects: files under a folder named rtl/ (or design/, src/) are design, the rest testbench."""
        proj, rd = state["project"], state["run"]
        if not proj:
            return [], []
        if state["flow"] == "design" and rd:
            text = makefile_text(rd)
            rtl = hdl_files((Path(rd) / (make_var(text, "RTL_DIR") or "../rtl")).resolve())
            tb = hdl_files((Path(rd) / (make_var(text, "TB_DIR") or "../tb")).resolve())
            return rtl, tb
        files = hdl_files(proj)
        is_rtl = lambda f: any(p.lower() in ("rtl", "design", "src", "hdl") for p in f.relative_to(proj).parts[:-1])
        return [f for f in files if is_rtl(f)], [f for f in files if not is_rtl(f)]

    def sources_stamp():
        rtl, tb = source_sets()
        out = []
        for f in rtl + tb:
            try:
                out.append((str(f), f.stat().st_mtime))
            except OSError:
                pass
        return tuple(out)

    def refresh_explorer(auto_top=True):
        """Read the sources again, fill the tree; a Design project with no TOP/TB_TOP yet gets them found
        automatically (written into its Makefile, like a trainee would type them)."""
        if on_single():
            refresh_single()
            return
        ex_tree.delete(*ex_tree.get_children())
        ex_info.clear()
        state["src_stamp"] = sources_stamp()
        ex_add_text.set("Add files")
        if not state["project"]:
            ex_tree.insert("", "end", text="No project yet: Browse folder, Browse files or New project", tags=("missing",))
            return
        proj = state["project"]
        rtl, tb = source_sets()
        mods = scan_modules([f for f in rtl + tb if f.suffix.lower() in HDL_EXTS])
        state["mods"] = mods
        rtl_set = {str(f) for f in rtl}
        rtl_names = sorted(n for n, m in mods.items() if m["file"] in rtl_set)
        tb_names = sorted(n for n in mods if n not in rtl_names)
        state["mod_names"] = (rtl_names, tb_names)
        design = state["flow"] == "design" and state["run"]
        top, tb_top = "", ""
        if design:
            text = makefile_text(state["run"])
            top, tb_top = make_var(text, "TOP"), make_var(text, "TB_TOP")
            # a top is found again while it is empty or was found automatically (not chosen by the user)
            auto = state.setdefault("auto_tops", {}).setdefault(str(state["run"]), {})
            redo = lambda var, cur: not cur or auto.get(var) == cur
            if auto_top and mods and (redo("TOP", top) or redo("TB_TOP", tb_top)):
                g_top, g_tb = guess_tops(mods, rtl_names, tb_names)
                found = []
                if redo("TOP", top) and g_top and g_top != top:
                    set_make_var(state["run"] / "Makefile", "TOP", g_top)
                    top = auto["TOP"] = g_top
                    found.append("design top TOP = " + g_top)
                if redo("TB_TOP", tb_top) and g_tb and g_tb != tb_top:
                    set_make_var(state["run"] / "Makefile", "TB_TOP", g_tb)
                    tb_top = auto["TB_TOP"] = g_tb
                    found.append("testbench top TB_TOP = " + g_tb)
                if found:
                    state["mk_mtime"] = mk_stamp(state["run"])
                    P.out.insert("end", "== Top modules found: {} (written into {}; change them in the "
                                 "Top boxes or the explorer)\n".format(", ".join(found), state["run"] / "Makefile"), "cmd")
                    P.out.see("end")
            top_var.set(top)
            tbtop_var.set(tb_top)
            for b, vals in zip(state.get("top_boxes") or (), (rtl_names + tb_names, tb_names + rtl_names)):
                if b.winfo_exists():
                    b.configure(values=vals)
        rel = lambda f: Path(f).relative_to(proj).as_posix() if str(f).startswith(str(proj)) else Path(f).name

        add_mod = lambda parent, name, label, path, tags=(): ex_add_mod(mods, rel, parent, name, label, path, tags)
        reached = set()
        mark = lambda name, seen: ex_mark(mods, name, seen)
        if design:
            sec = ex_tree.insert("", "end", text="Testbench top: {}".format(tb_top or "(not chosen)"), open=True, tags=("head",))
            if tb_top:
                add_mod(sec, tb_top, tb_top, (), ("top",))
                mark(tb_top, reached)
            sec = ex_tree.insert("", "end", text="Design top: {}".format(top or "(not chosen)"), open=True, tags=("head",))
            if top:
                add_mod(sec, top, top, (), ("top",))
                mark(top, reached)
        else:
            roots = module_roots(mods, list(mods))
            sec = ex_tree.insert("", "end", text="Hierarchy ({} top module{})".format(len(roots), "" if len(roots) == 1 else "s"),
                                 open=True, tags=("head",))
            for r in roots:
                if subtree_size(mods, r) > 1:
                    add_mod(sec, r, r, (), ("top",))
                    mark(r, reached)
        # files whose modules are not in the hierarchy above (separate designs, unused files, include files)
        alone = []
        for f in rtl + tb:
            names = [n for n, m in mods.items() if m["file"] == str(f)]
            # files with no module (UVM classes, packages, include files) are listed only under Files by folder
            if names and not all(n in reached for n in names):
                alone.append((f, [n for n in names if n not in reached]))
        if alone:
            sec = ex_tree.insert("", "end", text="Separate files (not in the hierarchy above)", open=True, tags=("head",))
            for f, names in alone:
                label = rel(f) + ("   module oss_waves (made by the Makefile for the waveform)" if f.name == "oss_waves.sv"
                                  else "   module " + ", ".join(names) if names else
                                  "   (include file)" if f.suffix.lower() in HDL_INC_EXTS else "   (no module)")
                iid = ex_tree.insert(sec, "end", text=label, tags=("file",))
                ex_info[iid] = (str(f), mods[names[0]]["line"] if names else 1, names[0] if names else "")
        files = rtl + [f for f in tb if f not in rtl]
        files += [f for f in make_files(proj) if f not in files]
        if files:
            sec = ex_tree.insert("", "end", text="Files by folder ({})   in {}".format(len(files), proj.name),
                                 open=len(files) <= 40, tags=("head",))
            ex_folder_tree(sec, proj, files)
        if not rtl and not tb:
            ex_tree.insert("", "end", text="No .v / .sv files yet: click Add files or New file", tags=("missing",))

    def ex_add_mod(mods, rel, parent, name, label, path, tags=(), missing="not found in the project files"):
        """One module and (open) everything below it, with its file path; a module seen higher up is not
        opened again."""
        m = mods.get(name)
        if not m:
            iid = ex_tree.insert(parent, "end", text="{}  ({})".format(label, missing), tags=("missing",))
            ex_info[iid] = (None, 0, name)
            return
        iid = ex_tree.insert(parent, "end", text="{}   [{}]".format(label, rel(m["file"])),
                             open=len(path) < 6, tags=tags)
        ex_info[iid] = (m["file"], m["line"], name)
        if name in path:
            return
        for inst, child, line in m["insts"]:
            ex_add_mod(mods, rel, iid, child, "{} : {}".format(inst, child), path + (name,), (), missing)

    def ex_mark(mods, name, seen):
        if name in seen or name not in mods:
            return
        seen.add(name)
        for _, c, _ in mods[name]["insts"]:
            ex_mark(mods, c, seen)

    def ex_folder_tree(parent, base, files):
        """Files under their folders (rtl/, tb/, env/ ...), as in the project folder."""
        def parts(f):
            try:
                return Path(f).relative_to(base).parts
            except ValueError:
                return (Path(f).name,)
        counts = {}
        for f in files:
            p = parts(f)
            for i in range(1, len(p)):
                counts[p[:i]] = counts.get(p[:i], 0) + 1
        nodes = {(): parent}
        for f in sorted(files, key=lambda f: (parts(f)[:-1], parts(f)[-1].lower())):
            p = parts(f)
            for i in range(1, len(p)):
                if p[:i] not in nodes:
                    nodes[p[:i]] = ex_tree.insert(nodes[p[:i - 1]], "end", open=True, tags=("folder",),
                                                  text="{}/   ({})".format(p[i - 1], counts[p[:i]]))
            used = state["run"] and Path(f) == Path(state["run"]) / "Makefile"
            iid = ex_tree.insert(nodes[p[:-1]], "end", tags=("make",) if MAKE_FILE_RE.match(p[-1]) else ("file",),
                                 text=p[-1] + ("   (used by the Run buttons)" if used else ""))
            ex_info[iid] = (str(f), 1, "")

    def single_folder_files():
        """HDL files in the folder(s) of the chosen file(s)."""
        f = state.get("single")
        if not f:
            return []
        folders = list(dict.fromkeys(Path(x).parent for x in [f] + list(state.get("single_more", []))))
        found = []
        for folder in folders:
            try:
                found += sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in HDL_EXTS + HDL_INC_EXTS),
                                key=lambda p: p.name.lower())
            except OSError:
                pass
        return found

    def single_stamp():
        out = []
        for p in single_folder_files():
            try:
                out.append((str(p), p.stat().st_mtime))
            except OSError:
                pass
        return tuple(out)

    def refresh_single():
        """Single file tab: the modules of the chosen file as a hierarchy, and the other files of its folder."""
        ex_tree.delete(*ex_tree.get_children())
        ex_info.clear()
        ex_add_text.set("Choose file")
        state["single_stamp"] = single_stamp()
        f = state.get("single")
        if not f:
            ex_tree.insert("", "end", text="No file yet: New file or Choose file", tags=("missing",))
            return
        f = Path(f)
        files = [f] + [Path(m) for m in state.get("single_more", [])]
        mods = scan_modules([x for x in files if x.exists()])
        rel = lambda x: Path(x).name
        head = ("File: {}   in {}".format(f.name, f.parent) if len(files) == 1 else
                "Files ({}): {}   in {}".format(len(files), ", ".join(x.name for x in files), f.parent))
        sec = ex_tree.insert("", "end", text=head, open=True, tags=("head",))
        if not mods:
            ex_tree.insert(sec, "end", text="(no module found yet)" if f.exists() else "(file not found)",
                           tags=("missing",))
        reached = set()
        for r in module_roots(mods, list(mods)):
            ex_add_mod(mods, rel, sec, r, r, (), ("top",), missing="not in the chosen files")
            ex_mark(mods, r, reached)
        for n in sorted(n for n in mods if n not in reached):     # e.g. modules that instantiate each other
            ex_add_mod(mods, rel, sec, n, n, (), ("top",), missing="not in the chosen files")
        chosen = {path_key(x) for x in files}
        others = [p for p in single_folder_files() if path_key(p) not in chosen]
        n_dirs = len({p.parent for p in others})
        if others:
            sec = ex_tree.insert("", "end", text="Other files in {} ({})   right-click: use it, or add it"
                                 .format("this folder" if n_dirs <= 1 else "these folders", len(others)),
                                 open=len(others) <= 20, tags=("head",))
            for p in others:
                iid = ex_tree.insert(sec, "end", text=p.name if n_dirs <= 1 else "{}/{}".format(p.parent.name, p.name),
                                     tags=("file",))
                ex_info[iid] = (str(p), 1, "")

    def ex_selected():
        sel = ex_tree.selection()
        return ex_info.get(sel[0]) if sel else None

    def ex_open(_=None):
        item = ex_selected()
        if item and item[0]:
            where = (None if on_single() else state["run"] or state["project"]) or Path(item[0]).parent
            subprocess.Popen([str(GVIM), "+{}".format(item[1]), item[0]], cwd=str(where), env=ENV)

    def set_top(var, name):
        """Write TOP or TB_TOP into the design Makefile (basic Makefile: TOP = the testbench top),
        then show the new hierarchy."""
        if not name or state["flow"] not in ("design", "basic") or not state["run"]:
            return
        if busy():
            return
        set_make_var(state["run"] / "Makefile", var, name)
        state.setdefault("auto_tops", {}).setdefault(str(state["run"]), {}).pop(var, None)   # the user's choice stays
        state["mk_mtime"] = mk_stamp(state["run"])
        P.out.insert("end", "== {} = {} (written into {})\n".format(var, name, state["run"] / "Makefile"), "cmd")
        P.out.see("end")
        build_rows()
        refresh_explorer(auto_top=False)
        fit_top()

    def find_tops():
        """Find the top modules again (overwrites TOP and TB_TOP)."""
        mods = state.get("mods") or {}
        rtl_names, tb_names = state.get("mod_names", ([], []))
        g_top, g_tb = guess_tops(mods, rtl_names, tb_names)
        if not g_top and not g_tb:
            info("No modules found yet in the design and testbench folders.")
            return
        auto = state.setdefault("auto_tops", {}).setdefault(str(state["run"]), {})
        if g_tb:
            set_make_var(state["run"] / "Makefile", "TB_TOP", g_tb)
            auto["TB_TOP"] = g_tb
        if g_top:
            set_make_var(state["run"] / "Makefile", "TOP", g_top)
            auto["TOP"] = g_top
        state["mk_mtime"] = mk_stamp(state["run"])
        P.out.insert("end", "== Top modules found: TOP = {}, TB_TOP = {}\n".format(g_top or "-", g_tb or "-"), "cmd")
        build_rows()
        refresh_explorer(auto_top=False)
        fit_top()

    ex_menu = tk.Menu(root, tearoff=0)
    ex_menu.add_command(label="Open in gvim", command=ex_open)
    ex_menu.add_command(label="Set as design top (TOP)",
                        command=lambda: ex_selected() and set_top("TOP", ex_selected()[2]))
    ex_menu.add_command(label="Set as testbench top (TB_TOP)",
                        command=lambda: ex_selected() and set_top("TB_TOP", ex_selected()[2]))
    ex_menu.add_command(label="Use this file (Single file tab)",
                        command=lambda: ex_selected() and ex_selected()[0] and set_single(ex_selected()[0]))
    ex_menu.add_command(label="Add to the files compiled (Single file tab)",
                        command=lambda: ex_selected() and ex_selected()[0] and add_single(ex_selected()[0]))
    ex_menu.add_separator()
    ex_menu.add_command(label="Refresh", command=lambda: refresh_explorer())

    def ex_popup(e):
        iid = ex_tree.identify_row(e.y)
        if not iid:
            return
        ex_tree.selection_set(iid)
        mod = (ex_info.get(iid) or (None, 0, ""))[2]
        top_ok = "normal" if mod and state["flow"] == "design" and not on_single() else "disabled"
        ex_menu.entryconfigure(1, state=top_ok)
        ex_menu.entryconfigure(2, state=top_ok)
        f = (ex_info.get(iid) or (None,))[0]
        ex_menu.entryconfigure(3, state="normal" if on_single() and f and f != state.get("single") else "disabled")
        chosen = {path_key(x) for x in [state.get("single") or ""] + list(state.get("single_more", []))}
        ex_menu.entryconfigure(4, state="normal" if on_single() and f and state.get("single")
                               and path_key(f) not in chosen else "disabled")
        ex_menu.tk_popup(e.x_root, e.y_root)
    ex_tree.bind("<Double-1>", ex_open)
    ex_tree.bind("<Return>", ex_open)
    ex_tree.bind("<Button-3>", ex_popup)
    ex_add_text = tk.StringVar(value="Add files")
    ttk.Button(ex_btns, textvariable=ex_add_text,
               command=lambda: choose_single() if on_single() else add_files()).pack(side="left")
    ttk.Button(ex_btns, text="Refresh", command=lambda: refresh_explorer()).pack(side="left", padx=4)
    ttk.Label(ex_btns, text="double-click: open | right-click: more", foreground="#555555").pack(side="left", padx=4)

    def add_files():
        """Copy existing .v/.sv files into a project folder (design files to rtl/, testbench files to tb/)."""
        if not need_folder():
            return
        proj = state["project"]
        picked = filedialog.askopenfilenames(parent=root, title="Add existing Verilog / SystemVerilog files",
                                             filetypes=[("Verilog / SystemVerilog", "*.v *.sv *.vh *.svh"),
                                                        ("All files", "*.*")])
        if not picked:
            return
        picked = [Path(p) for p in picked]
        folders = project_folders(proj)
        looks_tb = all(re.search(r"(?i)(^|_)(tb|test|testbench|bench)(_|\d|$)", p.stem) for p in picked)
        start = "tb" if looks_tb and "tb" in folders else "rtl" if "rtl" in folders else folders[-1]
        win, fr = dialog("Add files")
        dir_var = tk.StringVar(value=start)
        ttk.Label(fr, text="{} file(s):".format(len(picked))).grid(row=0, column=0, sticky="w")
        ttk.Label(fr, text="\n".join(p.name for p in picked[:12]) + ("\n..." if len(picked) > 12 else ""),
                  foreground="#555555").grid(row=1, column=0, sticky="w", padx=(12, 0))
        ttk.Label(fr, text="Copy into this project folder (design files: rtl, testbench files: tb):").grid(
            row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(fr, textvariable=dir_var, values=folders, width=40).grid(row=3, column=0, sticky="we", pady=4)
        err = ttk.Label(fr, text="", foreground="#c62828")
        err.grid(row=4, column=0, sticky="w")

        def copy():
            rel = dir_var.get().strip() or "."
            problem = folder_error(rel)
            if not problem and state["flow"] == "design" and rel.split("/")[0] in ("rtl", "tb"):
                bad = [p.name for p in picked if file_rule_error("design", rel, p.suffix.lower(), reads_sv())]
                problem = "Not read by this project's Makefile (.v only): {}".format(", ".join(bad)) if bad else ""
            if problem:
                err.config(text=problem)
                return
            dest = proj / rel
            same = [p for p in picked if (dest / p.name).exists() and (dest / p.name).resolve() != p.resolve()]
            if same and not messagebox.askyesno("OSS Flow", "These files already exist in {}:\n{}\n\nReplace them?".format(
                    dest, "\n".join(p.name for p in same)), parent=win):
                return
            dest.mkdir(parents=True, exist_ok=True)
            done = []
            for p in picked:
                if (dest / p.name).resolve() != p.resolve():
                    shutil.copy2(p, dest / p.name)
                done.append(p.name)
            win.destroy()
            P.out.insert("end", "== added to {}: {}\n".format(dest, ", ".join(done)), "cmd")
            P.out.see("end")
            refresh_explorer()
        ttk.Button(fr, text="Copy files", command=copy).grid(row=5, column=0, pady=(8, 0), sticky="w")
        ttk.Button(fr, text="Cancel", command=win.destroy).grid(row=5, column=0, pady=(8, 0), sticky="e")

    # ---- build the button rows for the detected flow
    def build_rows():
        PROC_GROUP.update({str(write_row): "Write code", str(opts_row): "Run", str(btn_row): "Run",
                           str(des_row): "Check and synthesize",
                           str(res_btn_row): "Results"})
        state["procs"] = []
        _build_rows()
        fill_processes()

    def _build_rows():
        for f in (write_row, opts_row, btn_row, des_row, cov_row, res_btn_row):
            clear(f)
        des_row.pack_forget()
        flow, rd = state["flow"], state["run"]
        button(write_row, "New file", new_file)
        button(write_row, "Add files", add_files)
        button(write_row, "New folder", new_folder)
        button(write_row, "Edit RTL", lambda: edit("rtl"))
        button(write_row, "Edit testbench", lambda: edit("tb"))
        button(write_row, "Edit Makefile", edit_makefile)
        if flow == "none":
            opts_row.pack(fill="x")
            if run_sources():
                build_file_rows()
            else:
                ttk.Label(opts_row, foreground="#b26a00", text=(
                    "No .v or .sv file in this folder yet. Click New file or Add files (or save a Makefile in sim/): "
                    "the Run buttons appear here by themselves.")).pack(side="left")
            return
        opts_row.pack(fill="x")
        btn_row.pack(fill="x", pady=4)
        des_row.pack(fill="x", pady=(0, 4), after=btn_row)
        res_btn_row.pack(fill="x", pady=4)
        if flow == "design":
            button(des_row, "Lint", lambda: run("lint", done=lambda rc: P.show_text("report", rd / "lint_report.txt", select=False)))
        elif flow != "make" or has_target(rd, "lint"):
            button(des_row, "Lint", lambda: run(("lint " + sim_arg()).strip()))
        if flow == "uvm":
            button(des_row, "Lint testbench", lambda: run("lint_tb"))
        if flow == "make":
            yosys_steps(rd)
            build_make_rows(rd)
            return
        if flow == "design":
            def sch(which):
                P.sch_view["which"].set("RTL schematic" if which == "rtl" else "Gate schematic")
                run("schematic", lambda: P.show_image(P.sch_view, rd / (top_name() + ("_rtl.dot" if which == "rtl" else "_synth.dot"))))
            # top modules: every module found in the project files; the choice is written into the Makefile
            rtl_names, tb_names = state.get("mod_names", ([], []))
            text = makefile_text(rd)
            top_var.set(make_var(text, "TOP"))
            tbtop_var.set(make_var(text, "TB_TOP"))
            ttk.Label(opts_row, text="Design top").pack(side="left")
            box1 = ttk.Combobox(opts_row, textvariable=top_var, values=rtl_names + tb_names, width=18, state="readonly")
            box1.pack(side="left", padx=4)
            box1.bind("<<ComboboxSelected>>", lambda e: set_top("TOP", top_var.get()))
            ttk.Label(opts_row, text="Testbench top").pack(side="left", padx=(8, 0))
            box2 = ttk.Combobox(opts_row, textvariable=tbtop_var, values=tb_names + rtl_names, width=18, state="readonly")
            box2.pack(side="left", padx=4)
            box2.bind("<<ComboboxSelected>>", lambda e: set_top("TB_TOP", tbtop_var.get()))
            state["top_boxes"] = (box1, box2)
            button(opts_row, "Find tops", find_tops)
            if reads_sv():
                ttk.Label(opts_row, text="Language: {}".format(
                    "SystemVerilog" if make_var(text, "HDL").lower().startswith(("sv", "system")) else "Verilog"),
                    foreground="#555555").pack(side="left", padx=8)
            if has_target(rd, "compile"):
                button(btn_row, "Compile", lambda: run("compile"))
            button(btn_row, "Simulate", lambda: run("sim", done=lambda rc: P.show_text("log", rd / "sim_report.txt", select=False)))
            button(btn_row, "Waveform", waveform)
            button(des_row, "Synthesize", lambda: run("synth", lambda: P.show_text("report", rd / "synth_stat.txt")))
            button(des_row, "Schematic", lambda: sch("rtl"))
            button(des_row, "Gate schematic", lambda: sch("synth"))
            button(des_row, "FSM diagram", lambda: run("fsm", lambda: P.show_image(P.fsm_view, rd / (top_name() + "_fsm.dot"))))
            if has_target(rd, "gls"):       # projects made from the template since Priority 2
                def gls_done(rc):
                    P.show_text("log", rd / "gls_report.txt", select=False)
                    if (rd / "gls" / "dump.vcd").exists():
                        P.wv_load(rd / "gls" / "dump.vcd", select=False)
                button(des_row, "Gate-level sim", lambda: run("gls", done=gls_done))
            if has_target(rd, "cov"):
                button(res_btn_row, "Coverage", lambda: run("cov", lambda: P.show_coverage(rd / "cov_report.txt")))
            button(res_btn_row, "Full report", lambda: run("report", done=lambda rc: P.show_text("report", rd / "flow_report.txt")))
            button(res_btn_row, "Open log", open_log)
            ttk.Label(res_btn_row, text="(results open in the tabs below)", foreground="#555555").pack(side="left", padx=8)
            return
        if flow == "basic":     # its Makefile's TOP is the testbench top module
            rtl_names, tb_names = state.get("mod_names", ([], []))
            cur = make_var(makefile_text(rd), "TOP")
            tbtop_var.set(cur)
            ttk.Label(opts_row, text="Testbench top").pack(side="left")
            tb_box = ttk.Combobox(opts_row, textvariable=tbtop_var, values=tb_names + rtl_names, width=16, state="readonly")
            tb_box.pack(side="left", padx=4)
            tb_box.bind("<<ComboboxSelected>>", lambda e: set_top("TOP", tbtop_var.get()))
            if cur and (tb_names or rtl_names) and cur not in tb_names + rtl_names:
                ttk.Label(opts_row, foreground="#c62828", text="(the Makefile's TOP = {} is not a module of this "
                          "project: choose the testbench top)".format(cur)).pack(side="left", padx=(0, 8))
        tests = tests_from(rd)
        test_var.set(tests[0] if tests else "")       # never keep the previous project's test name
        ttk.Label(opts_row, text="Test").pack(side="left")
        ttk.Combobox(opts_row, textvariable=test_var, values=tests, width=22).pack(side="left", padx=4)
        if flow != "basic":
            ttk.Label(opts_row, text="Seed").pack(side="left")
            ttk.Entry(opts_row, textvariable=seed_var, width=7).pack(side="left", padx=4)
        if flow == "uvm":
            ttk.Label(opts_row, text="Verbosity").pack(side="left")
            ttk.Combobox(opts_row, textvariable=verb_var, width=12,
                         values=["UVM_LOW", "UVM_MEDIUM", "UVM_HIGH"]).pack(side="left", padx=4)
        ttk.Checkbutton(opts_row, text="Save waveform", variable=waves_var).pack(side="left", padx=8)
        show_log = lambda rc: P.show_text("log", log_path(), select=False)
        if flow != "basic":
            ttk.Radiobutton(opts_row, text="VCD", variable=fmt_var, value="vcd").pack(side="left")
            ttk.Radiobutton(opts_row, text="FST", variable=fmt_var, value="fst").pack(side="left")
            if has_target(rd, "sim"):
                button(btn_row, "Compile", lambda: run("build WAVE_FMT={}".format(fmt_var.get())))
                button(btn_row, "Simulate", lambda: run("sim " + run_args(), done=show_log))
                ttk.Label(opts_row, text="(after changing VCD/FST, click Compile again)",
                          foreground="#555555").pack(side="left", padx=6)
            else:
                button(btn_row, "Run test", lambda: run("run " + run_args(), done=show_log))
        else:
            button(btn_row, "Run test", lambda: run(test_var.get() + (" WAVES=1" if waves_var.get() else ""), done=show_log))
        assertion_button(btn_row, lambda: test_var.get() if flow == "basic" else "{} SEED={}{}".format(
            test_var.get(), seed_var.get().strip() or "1", " VERBOSITY=" + verb_var.get() if flow == "uvm" else ""))
        button(btn_row, "Regression", lambda: run("regress"))
        button(btn_row, "Waveform", waveform)
        own_synth = flow != "basic" and has_target(rd, "synth")     # basic: its RTL_TOP is often still 'counter'
        if own_synth:
            button(des_row, "Synthesize", lambda: run("synth", lambda: P.show_text("report", rd / "synth.log")))
        yosys_steps(rd, synth=not own_synth)
        cov_target = "covtxt" if flow == "basic" else "cov"
        cov_file = rd / ("cov_summary.txt" if flow == "basic" else "cov_report.txt")
        button(res_btn_row, "Coverage", lambda: run(cov_target, lambda: P.show_coverage(cov_file)))
        button(res_btn_row, "Open log", open_log)
        hint = "(results open in the tabs below"
        hint += "; a UVM compile needs about 1 to 1.6 GB of free RAM)" if flow == "uvm" else ")"
        skipped = basic_tb_skipped(rd) if flow == "basic" else []
        if skipped:
            ttk.Label(res_btn_row, foreground="#c62828", text=(
                "Not compiled: {} (this Makefile's TB line reads only .sv files; Edit Makefile and write "
                "TB ?= $(wildcard ../tb/*.sv ../tb/*.v) )").format(", ".join(skipped))).pack(side="left", padx=8)
        else:
            ttk.Label(res_btn_row, text=hint, foreground="#555555").pack(side="left", padx=8)

    # ---- a folder without a Makefile: its files are run directly with vrun / svrun / uvmrun
    AUTO, FROM_CODE = "(automatic)", "(named in the code)"
    ftop_var, ftest_var = tk.StringVar(value=AUTO), tk.StringVar()
    fargs_var, fcov_var, fsva_var = tk.StringVar(), tk.BooleanVar(value=False), tk.BooleanVar(value=False)

    def run_sources():
        """The files that Compile and Simulate use: the files chosen with 'Browse files', else all of the folder."""
        files = [Path(f) for f in state.get("files") or [] if Path(f).is_file()]
        if not files:
            rtl, tb = source_sets()
            files = rtl + [f for f in tb if f not in rtl]
        return files if any(f.suffix.lower() in HDL_EXTS for f in files) else []

    def files_run(step=""):
        files, kind = run_sources(), state.get("kind") or "sv"
        if not files:
            info("No .v or .sv file in\n{}".format(state["project"]))
            return
        if " " in str(state["project"]):
            warn("The path has a space:\n{}\nMove the files to a folder without spaces.".format(state["project"]))
            return
        seed = seed_var.get().strip()
        if step == "" and kind != "design" and seed and not re.match(r"^[1-9]\d{0,8}$", seed):
            info("Seed: a number from 1 to 999999999 (or empty).")
            return
        top, test = ftop_var.get(), ftest_var.get().strip()
        cmd = files_command(state["project"], kind, files, chosen=bool(state.get("files")), step=step, waves=waves_var.get(),
                            cov=fcov_var.get(), sva=fsva_var.get(), top="" if top == AUTO else top, seed=seed,
                            test="" if test == FROM_CODE else test, verbosity=verb_var.get().strip(), extra=fargs_var.get())
        if cmd.startswith("uvmrun") and step != "lint":
            P.out.insert("end", "\nUVM: the first compile takes up to a minute, longer without the quick build. Later runs reuse it.\n", "warn")

        def results(rc):
            if step:
                return
            made = state["files_out"] = files_outputs(state["lines"])
            if "log" in made:
                P.show_text("log", state["project"] / made["log"], select=False)
            if " -C" in cmd and "cov" in made:
                P.show_coverage(state["project"] / made["cov"], select=False)
            if "wave" in made:
                P.wv_load(state["project"] / made["wave"], select=" -a" in cmd)     # assertions: show them at once
        run("", shell=cmd, where=state["project"], done=results, panel=P)

    def files_wave():
        made = state.get("files_out", {}).get("wave")
        f = state["project"] / made if made else newest_file(state["project"], ["*.vcd", "*.fst"])
        if f and f.is_file():
            P.wv_load(f)
        else:
            info("No waveform yet. Tick 'Save waveform' or 'Assertions', then click Simulate.")

    def files_show(what):
        made = state.get("files_out", {}).get(what)
        f = state["project"] / made if made else newest_file(state["project"], ["*.log"] if what == "log" else ["*_cov_report.txt"])
        if not f or not f.is_file():
            info("Click Simulate first." if what == "log" else "No coverage yet. Tick 'Coverage', then click Simulate.")
        elif what == "log":
            P.show_text("log", f)
        else:
            P.show_coverage(f)

    def build_file_rows():
        files, kind = run_sources(), state.get("kind") or "sv"
        src = [f for f in files if f.suffix.lower() in HDL_EXTS]
        btn_row.pack(fill="x", pady=4)
        des_row.pack(fill="x", pady=(0, 4), after=btn_row)
        res_btn_row.pack(fill="x", pady=4)
        mods = {n: m for n, m in state.get("mods", {}).items() if m["file"] in {str(f) for f in src}}
        roots = module_roots(mods, list(mods))
        tops = [AUTO] + roots + sorted(n for n in mods if n not in roots)
        if ftop_var.get() not in tops:
            ftop_var.set(AUTO)
        ttk.Label(opts_row, text="Top").pack(side="left")
        ttk.Combobox(opts_row, textvariable=ftop_var, values=tops, width=16, state="readonly").pack(side="left", padx=4)
        if kind == "uvm":
            tests, named = uvm_tests(src)
            tests = ([FROM_CODE] if named else []) + tests
            if ftest_var.get() not in tests:
                ftest_var.set(tests[0] if tests else "")
            ttk.Label(opts_row, text="Test").pack(side="left")
            ttk.Combobox(opts_row, textvariable=ftest_var, values=tests, width=22).pack(side="left", padx=4)
            ttk.Label(opts_row, text="Verbosity").pack(side="left")
            ttk.Combobox(opts_row, textvariable=verb_var, width=12, state="readonly",
                         values=["UVM_LOW", "UVM_MEDIUM", "UVM_HIGH"]).pack(side="left", padx=4)
        if kind != "design":
            ttk.Label(opts_row, text="Seed").pack(side="left")
            ttk.Entry(opts_row, textvariable=seed_var, width=7).pack(side="left", padx=4)
        ttk.Label(opts_row, text="Arguments").pack(side="left")
        ttk.Entry(opts_row, textvariable=fargs_var, width=16).pack(side="left", padx=4)
        button(btn_row, "Compile", lambda: files_run("compile"))
        button(btn_row, "Simulate", files_run)
        button(btn_row, "Waveform", files_wave)
        ttk.Checkbutton(btn_row, text="Save waveform", variable=waves_var).pack(side="left", padx=(12, 4))
        if kind != "design":            # assertions and coverage have their own builds: one of them at a time
            ttk.Checkbutton(btn_row, text="Coverage", variable=fcov_var, command=lambda: fcov_var.get() and fsva_var.set(False)
                            ).pack(side="left", padx=4)
            ttk.Checkbutton(btn_row, text="Assertions (PASS / FAIL / INACTIVE in the waveform)", variable=fsva_var,
                            command=lambda: fsva_var.get() and fcov_var.set(False)).pack(side="left", padx=4)
        button(des_row, "Lint", lambda: files_run("lint"))
        if state.get("files"):
            text = "Runs only: " + ", ".join(f.name for f in src[:4]) + (" + {} more".format(len(src) - 4) if len(src) > 4 else "")
            button(des_row, "Use all files", lambda: choose_files(None))
        else:
            text = "Runs all {} file{} of the folder. Only some of them: Browse files.".format(len(src), "" if len(src) == 1 else "s")
            if len(roots) > 1 and ftop_var.get() == AUTO:
                text += "  {} top modules found: choose one in 'Top' if they do not belong together.".format(len(roots))
        ttk.Label(des_row, text=text, foreground="#555555").pack(side="left", padx=8)
        if kind != "design":
            button(res_btn_row, "Coverage", lambda: files_show("cov"))
        button(res_btn_row, "Open log", lambda: files_show("log"))
        ttk.Label(res_btn_row, text="(results open in the tabs below)", foreground="#555555").pack(side="left", padx=8)

    def files_type():
        """Project type of a folder without a Makefile, from its files."""
        src = [f for f in run_sources() if f.suffix.lower() in HDL_EXTS]
        return {"Verilog": "design", "SystemVerilog": "sv", "UVM": "uvm"}[files_kind(src)] if src else "sv"

    def choose_files(files):
        """Compile and run only these files of the open folder (None: all)."""
        state.update(files=files, files_out={}, proc_status={})
        state["kind"] = files_type()
        kind_var.set(KIND_NAMES[state["kind"]])
        build_rows()
        fit_top()

    def assertion_button(row, args):
        """'Assertions' for a project with a Makefile: 'flow assert' takes the files, options and test from the Makefile."""
        rd = state["run"]
        if not re.search(r"verilator|uvmfast", makefile_text(rd), re.I):
            return

        def results(rc):
            made = files_outputs(state["lines"])
            if "log" in made:
                P.show_text("log", rd / made["log"], select=False)
            if "wave" in made:
                P.wv_load(rd / made["wave"])
        button(row, "Assertions", lambda: run("", shell="flow assert {} --no-open".format(args()).replace("  ", " "), where=rd,
                                              done=results, panel=P))

    def yosys_steps(rd, synth=True):
        """Synthesize / Schematic / Gate schematic / FSM diagram for a project whose Makefile has no such steps:
        the bundle's design Makefile runs on the project's design files (rtl/) in <run folder>/yosys/.
        The project's own Makefile and its files are not touched."""
        if not source_sets()[0]:
            return
        out = Path(rd) / "yosys"

        def ys_top():
            rtl_names, tb_names = state.get("mod_names", ([], []))
            text = makefile_text(rd)
            for var in ("TOP", "RTL_TOP", "DUT"):
                if make_var(text, var) in rtl_names:
                    return make_var(text, var)
            return guess_tops(state.get("mods", {}), rtl_names, tb_names)[0] if rtl_names else ""

        def ys(target, after):
            rtl, top = source_sets()[0], ys_top()
            if not rtl or not top:
                info("No design module was found in the design folder (rtl/) of this project.")
                return
            out.mkdir(exist_ok=True)
            src = os.path.commonpath([str(f.parent) for f in rtl])
            try:
                src = os.path.relpath(src, str(out))
            except ValueError:
                pass
            src = shq(src.replace("\\", "/"))
            hdl = "systemverilog" if any(f.suffix.lower() == ".sv" for f in rtl) else "verilog"
            tmpl = shq(str(BUNDLE / "templates" / "design_project" / "Makefile").replace("\\", "/"))
            run("-f {} RTL_DIR={} TB_DIR={} TOP={} HDL={} {}".format(tmpl, src, src, top, hdl, target),
                lambda: after(top), where=out)

        def sch(which):
            P.sch_view["which"].set("RTL schematic" if which == "rtl" else "Gate schematic")
            ys("schematic", lambda top: P.show_image(P.sch_view, out / (top + ("_rtl.dot" if which == "rtl" else "_synth.dot"))))
        if synth:
            button(des_row, "Synthesize", lambda: ys("synth", lambda top: P.show_text("report", out / "synth_stat.txt")))
        button(des_row, "Schematic", lambda: sch("rtl"))
        button(des_row, "Gate schematic", lambda: sch("synth"))
        button(des_row, "FSM diagram", lambda: ys("fsm", lambda top: P.show_image(P.fsm_view, out / (top + "_fsm.dot"))))
        ttk.Label(des_row, text="(Yosys results in {})".format(out.name + "/"), foreground="#555555").pack(side="left", padx=8)

    # ---- 'Your Makefile' projects: tests, regressions and other targets are read from the Makefile
    def build_make_rows(rd):
        text = makefile_text(rd)
        kind = state.get("kind") or "sv"
        targets = make_targets(rd)
        simarg, simdef = make_simulator(rd)
        test_names = [t for t in targets if is_test_target(t)]
        regs = [t for t in targets if t.lower().startswith("regress")]
        others = [t for t in targets if t not in test_names and t not in regs]
        # UVM testbench: show the UVM test each target runs, e.g. "run_test1  -  ram_ten_addr_test"
        tests = []
        for t in test_names:
            u = uvm_test_of(text, t) if kind == "uvm" else ""
            tests.append("{}  -  {}".format(t, u) if u else t)
        test_var.set(tests[0] if tests else "")
        reg_var.set(regs[-1] if regs else "")
        target_var.set(next((t for t in others if t.lower().startswith("report")), others[0] if others else ""))
        seed_var.set("")
        vvar = verbosity_var(text) if kind == "uvm" else ""
        if vvar:
            verb_var.set(make_var(text, vvar) or "UVM_MEDIUM")

        def mk(*parts):
            extra = ("{}={}".format(vvar, verb_var.get()),) if vvar and verb_var.get().strip() else ()
            return " ".join(p for p in parts + extra + (simarg,) if p)

        def cov_report():
            return newest_file(rd, ["*.txt"], must_contain="Coverage Summary")

        def show_results(rc, log=True):
            if log:
                P.show_text("log", log_path(), select=False)
            cov = cov_report()
            if cov:
                P.show_coverage(cov, select=False)

        def run_test():
            t = (test_var.get().split() or [""])[0]      # the target; the text after it is the UVM test name
            if not t:
                info("No test target (TC1, run_test1, run_sim, ...) was found in the Makefile.\n"
                     "Use 'Other target', or add a test target to the Makefile and save it.")
                return
            run(mk(t, make_seed_arg(rd, t, seed_var.get()) if kind != "design" else ""), done=show_results)

        def run_regression():
            t = reg_var.get().strip()
            if not t:
                info("No regression target (regress...) was found in the Makefile.")
                return
            run(mk(t), done=show_results)

        def run_target():
            t = target_var.get().strip()
            if t:
                run(mk(t), done=lambda rc: show_results(rc, log=False))

        def coverage():
            cov = cov_report()
            if cov:
                P.show_coverage(cov)
            else:
                info("No coverage report yet in\n{}\nRun a test or a regression first.".format(rd))

        ttk.Label(opts_row, text="Test ({})".format(len(tests))).pack(side="left")
        width = min(48, max(14, max((len(t) for t in tests), default=0) + 2))
        ttk.Combobox(opts_row, textvariable=test_var, values=tests, width=width, state="readonly").pack(side="left", padx=4)
        if kind != "design":
            ttk.Label(opts_row, text="Seed").pack(side="left")
            ttk.Entry(opts_row, textvariable=seed_var, width=11).pack(side="left", padx=4)
            ttk.Label(opts_row, text="(empty: the Makefile's seed)", foreground="#555555").pack(side="left", padx=(0, 10))
        if kind == "uvm":
            ttk.Label(opts_row, text="Verbosity").pack(side="left")
            vb = ttk.Combobox(opts_row, textvariable=verb_var, width=12,
                              values=["UVM_NONE", "UVM_LOW", "UVM_MEDIUM", "UVM_HIGH", "UVM_FULL", "UVM_DEBUG"])
            vb.pack(side="left", padx=4)
            if not vvar:
                vb.configure(state="disabled")
                ttk.Label(opts_row, text="(this Makefile has no VERBOSITY option)", foreground="#555555").pack(side="left")
        button(opts_row, "Run test", run_test)
        if tests:
            def test_words():
                t = test_var.get().split()[0]
                return mk(t, make_seed_arg(rd, t, seed_var.get()) if kind != "design" else "")
            assertion_button(opts_row, test_words)
        ttk.Label(btn_row, text="Regression").pack(side="left")
        ttk.Combobox(btn_row, textvariable=reg_var, values=regs, width=14).pack(side="left", padx=4)
        button(btn_row, "Run regression", run_regression)
        ttk.Label(btn_row, text="Other target").pack(side="left", padx=(12, 0))
        ttk.Combobox(btn_row, textvariable=target_var, values=others, width=14).pack(side="left", padx=4)
        button(btn_row, "Run target", run_target)
        button(btn_row, "Waveform", waveform)
        button(res_btn_row, "Coverage", coverage)
        button(res_btn_row, "Open log", open_log)
        if simarg:
            note = "Every make command gets {} (the Makefile's own default is {}).".format(simarg, simdef)
        elif simdef:
            note = "Note: this Makefile has no VERILATOR part; SIMULATOR={} needs tools that are not installed.".format(simdef)
        else:
            note = "Targets found in the Makefile: {}".format(len(targets))
        ttk.Label(res_btn_row, text=note, foreground="#555555").pack(side="left", padx=8)

    def show_flow():
        flow, rd = state["flow"], state["run"]
        flow_var.set("Flow: {}".format(FLOW_NAMES[flow]) + ("   |   run folder: {}".format(rd) if rd else ""))

    def mk_stamp(rd):
        mk = Path(rd) / "Makefile" if rd else None
        try:
            return mk.stat().st_mtime if mk else None
        except OSError:
            return None

    def set_project(path, quiet=False, files=None):
        """Open a project. A folder without a Makefile opens too (flow 'none'): its files are run with
        vrun / svrun / uvmrun. files: run only these files, also when the folder has a Makefile."""
        chosen = Path(path)
        flow, run_dir = (None, None) if files else detect(chosen)
        if not flow:
            if not chosen.is_dir():
                warn("Folder not found:\n{}".format(chosen))
                return
            flow = "none"
            path = chosen
        else:
            # a chosen sim/ or simdir/ folder: the project is the folder above it
            path = run_dir.parent if Path(run_dir) == chosen else chosen
        state.update(project=Path(path), flow=flow, run=run_dir, chosen=chosen, mk_mtime=mk_stamp(run_dir),
                     proc_status={}, proc_active=None, files=files, files_out={})
        saved = load_settings().get("types", {}).get(str(Path(path)))
        fixed = flow in ("design", "sv", "uvm", "basic")    # the bundled Makefiles decide the type
        state["kind"] = guess_kind(flow, run_dir) if fixed or saved not in KIND_NAMES else saved
        if flow == "none" and (files or saved not in KIND_NAMES):
            state["kind"] = files_type()
        kind_var.set(KIND_NAMES[state["kind"]])
        proj_var.set(str(path))
        show_flow()
        for v in cov_vars.values():
            v.set("-")
        tabs.select(ptab)           # first: the explorer below fills the Project view
        refresh_explorer()          # before build_rows: it finds the top modules the Design rows show
        build_rows()
        fit_top()          # the project's buttons were just added: give the Project tab its full height
        remember_project(Path(path))

    def kind_changed():
        """Project type chosen by the user: Design / SV testbench / UVM testbench."""
        if not state["project"]:
            kind_var.set("")
            info("Choose a project first (Browse folder, Browse files or New project).")
            return
        kind = next(k for k, v in KIND_NAMES.items() if v == kind_var.get())
        if state["flow"] in ("design", "sv", "uvm", "basic") and kind != guess_kind(state["flow"], state["run"]):
            kind_var.set(KIND_NAMES[state["kind"]])
            info("This project uses the bundled {} Makefile, so its type is {}.\nFor another type: New project "
                 "(choose the type there), or Browse to a project with your own Makefile."
                 .format(FLOW_NAMES[state["flow"]], KIND_NAMES[state["kind"]]))
            return
        state["kind"] = kind
        types = load_settings().get("types", {})
        types[str(state["project"])] = kind
        save_settings(types=types)
        build_rows()
        fit_top()

    def edit_makefile():
        """Open the project's Makefile in gvim (a new one in sim/ if there is none yet)."""
        if not need_folder():
            return
        if state["run"]:
            open_with(GVIM, state["run"] / "Makefile")
            return
        f = state["project"] / "sim" / "Makefile"
        if not messagebox.askyesno("OSS Flow", "No Makefile yet. Create an empty one in\n{}\nand open it in gvim?\n\n"
                                   "Write (or paste) your targets, save with Ctrl+S: the tests appear in the launcher."
                                   .format(f.parent), parent=root):
            return
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists():
            f.write_text("# Makefile for {}\n# Test targets (TC1, run_test1, run_sim ...) appear in the launcher's "
                         "Test list when you save this file.\n\nhelp:\n\t@echo \"make <target>\"\n".format(state["project"].name),
                         newline="\n")
        open_with(GVIM, f)

    def remember_project(path):
        """The project just opened goes first in the Recent list (8 projects); it opens again at the next start."""
        rec = [p for p in load_settings().get("recent", []) if p != str(path)]
        save_settings(recent=[str(path)] + rec[:7])
        fill_recent()

    def fill_recent():
        recent_menu.delete(0, "end")
        rec = [p for p in load_settings().get("recent", []) if Path(p).is_dir()]
        for p in rec:
            recent_menu.add_command(label=p, command=lambda p=p: set_project(p))
        if rec:
            recent_menu.add_separator()
            recent_menu.add_command(label="Clear this list", command=lambda: (save_settings(recent=[]), fill_recent()))
        else:
            recent_menu.add_command(label="(no projects yet)", state="disabled")

    def show_help():
        win, fr = dialog("Help")
        build = next((l.strip() for l in (VERSIONS_TXT.read_text(errors="replace").splitlines()
                                          if VERSIONS_TXT.exists() else []) if l.startswith("Bundle build")), "")
        ttk.Label(fr, text="OSS Flow: open-source design and verification", font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(fr, text=build or "Bundle: {}".format(BUNDLE), foreground="#555555").grid(
            row=1, column=0, columnspan=3, sticky="w")
        ttk.Label(fr, justify="left", text=(
            "Quick start\n"
            "  Single file tab: New file (or Choose file) -> Compile -> Simulate -> Waveform.\n"
            "  Project tab: New project (or Browse folder / Browse files / Recent) -> Add files -> check the top modules ->\n"
            "  Compile, Simulate, Lint, Synthesize ... (buttons, or double-click under Processes).\n\n"
            "Tips\n"
            "  Double-click an underlined file:line in the Console, Log or Report: gvim opens at that line.\n"
            "  Ctrl+F: find in the Console, Log or Report; 'Errors and warnings only' hides the other lines.\n"
            "  Waveform: Shift+click sets a marker, Prev / Next edge (or the arrow keys) jump between changes,\n"
            "  right-click a signal name for its radix. The signal list is kept next to the waveform file.\n"
            "  Single file tab: Choose file takes several files (Ctrl+click), e.g. package + design + testbench.\n"
            "  Hierarchy: double-click opens the file, right-click sets the top module.\n"
            "  Drag the bars between the panels to resize them. Stop ends every running tool.")).grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(10, 10))
        docs = [("Trainee guide", DOCS / "TRAINEE_GUIDE.md"), ("Terminal commands", DOCS / "TERMINAL_CHEATSHEET.md"),
                ("Tool versions", VERSIONS_TXT)]
        for i, (label, f) in enumerate(docs):
            ttk.Button(fr, text=label, state="normal" if f.exists() else "disabled",
                       command=lambda f=f: subprocess.Popen([str(GVIM), "-R", str(f)], env=ENV)).grid(
                row=3, column=i, sticky="w", padx=(0, 6))
        ttk.Button(fr, text="Close", command=win.destroy).grid(row=4, column=2, sticky="e", pady=(10, 0))

    def switch_side():
        """Tab changed: the Design column shows that tab's hierarchy and processes (same place, same size)."""
        refresh_explorer(auto_top=False)
        fill_processes()
    state["side_ready"] = True

    def watch_makefile():
        """Every 1.5 s: when the Makefile was saved (or one appeared), read it again and rebuild the
        test, regression and target lists. The chosen test stays chosen if it still exists.
        Single file tab: when a file in the chosen file's folder was saved, show its modules again."""
        try:
            if on_single():
                if not state.get("running") and single_stamp() != state.get("single_stamp"):
                    refresh_single()
            elif state["project"] and not state.get("running") and not state["proc"]:
                rd = state["run"]
                if rd and mk_stamp(rd) != state.get("mk_mtime") or not rd and not state.get("files") and detect(state["chosen"])[0]:
                    refresh_makefile()
                elif sources_stamp() != state.get("src_stamp"):
                    # a source file was saved, added or deleted: modules and hierarchy may have changed
                    refresh_explorer()
                    if state["flow"] == "none" and str(state["project"]) not in load_settings().get("types", {}):
                        state["kind"] = files_type()
                        kind_var.set(KIND_NAMES[state["kind"]])
                    if state["flow"] in ("design", "none"):
                        build_rows()
                        fit_top()
        except Exception as exc:        # never stop watching because of one bad read
            if os.environ.get("OSSFLOW_DEBUG"):
                print("watch_makefile:", repr(exc))
        root.after(1500, watch_makefile)

    def refresh_makefile():
        keep = [(v, v.get()) for v in (test_var, reg_var, target_var, seed_var)]
        old_flow = state["flow"]
        flow, rd = detect(state["chosen"])
        if not flow:
            flow, rd = "none", None
        state.update(flow=flow, run=rd, mk_mtime=mk_stamp(rd))
        if old_flow == "none" and flow != "none":
            if flow in ("design", "sv", "uvm", "basic") or str(state["project"]) not in load_settings().get("types", {}):
                state["kind"] = guess_kind(flow, rd)
                kind_var.set(KIND_NAMES[state["kind"]])
        show_flow()
        refresh_explorer()
        build_rows()
        for var, old in keep:
            combo_values = [w.cget("values") for w in list(opts_row.winfo_children()) + list(btn_row.winfo_children())
                            if isinstance(w, ttk.Combobox) and str(w.cget("textvariable")) == str(var)]
            vals = [str(x) for x in (combo_values[0] if combo_values else ())]
            first = old.split()[0] if old.split() else ""
            match = next((x for x in vals if x == old or (first and x.split()[0] == first)), None)
            if match:
                var.set(match)
            elif var is seed_var:
                var.set(old)
        fit_top()
        n = len(make_targets(rd)) if rd else 0
        P.out.insert("end", "== Makefile {}: lists updated ({} targets){}\n".format(
            "saved" if old_flow != "none" else "found", n,
            "" if flow != "none" else " - no Makefile now"), "cmd")
        P.out.see("end")

    def browse_folder():
        """Any folder: with a Makefile its targets are used, without one its files are run directly."""
        d = filedialog.askdirectory(parent=root, title="Open a folder (with or without a Makefile)", mustexist=True,
                                    initialdir=str(state["project"] or Path(ENV["HOME"])))
        if d:
            open_picked([d])

    def browse():
        """A Makefile (its project opens) or .sv / .v files (exactly these are run)."""
        picked = filedialog.askopenfilenames(
            parent=root, title="Open .sv / .v files (Ctrl+click: several) or a Makefile",
            initialdir=str(state["run"] or state["project"] or Path(ENV["HOME"])),
            filetypes=[("Verilog, SystemVerilog, Makefile", "*.sv *.v *.svh *.vh Makefile* makefile* *.mk"), ("All files", "*.*")])
        if picked:
            open_picked(list(picked))

    def open_picked(picked):
        """Open what was chosen in Browse: one folder, a Makefile, or source files."""
        if busy():
            return
        picked = [Path(p) for p in picked]
        if picked[0].is_dir():
            set_project(str(picked[0]))
            return
        d = picked[0].parent
        # a file picked in rtl/, tb/ ...: the project is the folder above, when that one has the Makefile
        made = next((p for p in (d, d.parent) if detect(p)[0]), None)
        src = [str(p) for p in picked if p.suffix.lower() in HDL_EXTS]
        if made and src:
            names = ", ".join(Path(f).name for f in src[:4]) + (" ..." if len(src) > 4 else "")
            if not messagebox.askyesno("OSS Flow", "This project has a Makefile:\n{}\n\nYes: open the project and use its Makefile.\n"
                                       "No: run only {}.".format(detect(made)[1] / "Makefile", names), parent=root):
                made = None
        if made:
            set_project(str(made))
        else:
            set_project(str(d), files=src or None)

    def create_project(parent, choice, name, folders_text="", hdl="verilog"):
        """Make the project; returns '' or the reason it was not made."""
        if not re.match(r"^[A-Za-z_][\w-]*$", name):
            return "Project name: letters, digits, _ or - only (no spaces)."
        parent = str(parent).strip()
        if not parent or not Path(parent).is_absolute():
            return "Project location: choose a folder (Browse)."
        if re.search(r"\s", parent):
            return "Project location: no spaces in the folder path (the tools do not accept them)."
        target = Path(parent) / name
        if target.exists():
            return "{} already exists. Choose another name.".format(target.name)
        if choice == "design_new":
            if not DESIGN_PROJECT_MK.exists():
                return "Template missing: {}".format(DESIGN_PROJECT_MK)
            for d in ("rtl", "tb", "simdir"):
                (target / d).mkdir(parents=True, exist_ok=True)
            text = DESIGN_PROJECT_MK.read_text(errors="replace")
            text = re.sub(r"(?m)^HDL[ \t]*\?=.*$", "HDL     ?= " + hdl, text, count=1)
            (target / "simdir" / "Makefile").write_text(text, newline="\n")
            set_project(target, quiet=True)
            P.out.insert("end", "== New {} design project {}\n   Next: Add files (existing code) or New file "
                         "(design files in rtl/, testbench files in tb/). The explorer finds the modules and the top "
                         "modules by itself.\n".format("SystemVerilog" if hdl == "systemverilog" else "Verilog", target), "cmd")
            return ""
        if choice == "custom":
            folders = [l.strip() for l in folders_text.splitlines() if l.strip()]
            if not folders:
                return "Type the folders, one per line (a/b makes b inside a)."
            bad = next((f for f in folders if folder_error(f)), None)
            if bad:
                return "{}: {}".format(bad, folder_error(bad))
            for f in folders:
                (target / f).mkdir(parents=True, exist_ok=True)
            set_project(target, quiet=True)
            return ""
        if not (EXAMPLES / choice).is_dir():
            return "Example {} is missing in {}".format(choice, EXAMPLES)
        Path(parent).mkdir(parents=True, exist_ok=True)
        shutil.copytree(EXAMPLES / choice, target)
        set_project(target)
        return ""

    def new_project():
        choices = [(ex, text) for ex, text in NEW_PROJECTS if ex == "custom" or (EXAMPLES / ex).is_dir()
                   or ex == "design_new" and DESIGN_PROJECT_MK.exists()]
        win, fr = dialog("New project")
        ex_var = tk.StringVar(value=choices[0][0])
        name_var = tk.StringVar(value="my_" + choices[0][0])
        hdl_var = tk.StringVar(value="verilog")
        loc_var = tk.StringVar(value=load_settings().get("new_project_dir") or str(Path(ENV["HOME"]) / "vlsi_work"))
        hdl_buttons = []
        ttk.Label(fr, text="Project type:").grid(row=0, column=0, sticky="w")
        box = tk.Text(fr, width=44, height=7, state="disabled", background="#eeeeee")

        def chosen(ex):
            name_var.set("my_project" if ex == "custom" else "my_design" if ex == "design_new" else "my_" + ex)
            for rb in hdl_buttons:
                rb.configure(state="normal" if ex == "design_new" else "disabled")
            box.configure(state="normal" if ex == "custom" else "disabled",
                          background="#ffffff" if ex == "custom" else "#eeeeee")
            if ex == "custom":
                box.focus_set()
        for i, (ex, text) in enumerate(choices, start=1):
            ttk.Radiobutton(fr, text="{}. {}".format(i, text), variable=ex_var, value=ex,
                            command=lambda e=ex: chosen(e)).grid(row=i, column=0, columnspan=2, sticky="w")
        r = len(choices) + 1
        ttk.Label(fr, text="Your own folders, one per line (a/b makes b inside a). Example for SPI:",
                  foreground="#555555").grid(row=r, column=0, columnspan=2, sticky="w", pady=(6, 0))
        box.configure(state="normal")
        box.insert("1.0", "rtl\nAPB_agt_top\nSPI_agt_top\ntest\nsim")
        box.configure(state="disabled")
        box.grid(row=r + 1, column=0, columnspan=2, sticky="we", padx=(18, 0))
        hdl_row = ttk.Frame(fr)
        hdl_row.grid(row=r + 2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(hdl_row, text="HDL language (design project):").pack(side="left")
        hdl_buttons = [ttk.Radiobutton(hdl_row, text=t, variable=hdl_var, value=v)
                       for t, v in (("Verilog", "verilog"), ("SystemVerilog", "systemverilog"))]
        for rb in hdl_buttons:
            rb.pack(side="left", padx=6)
        ttk.Label(fr, text="Project name (no spaces):").grid(row=r + 3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(fr, textvariable=name_var, width=30).grid(row=r + 4, column=0, columnspan=2, sticky="we")
        ttk.Label(fr, text="Project location (the project folder is made inside it; no spaces):").grid(
            row=r + 5, column=0, columnspan=2, sticky="w", pady=(8, 0))
        loc_row = ttk.Frame(fr)
        loc_row.grid(row=r + 6, column=0, columnspan=2, sticky="we")
        ttk.Entry(loc_row, textvariable=loc_var, width=48).pack(side="left", fill="x", expand=True)

        def pick_location():
            d = filedialog.askdirectory(parent=win, title="Project location", initialdir=loc_var.get() or None)
            if d:
                loc_var.set(str(Path(d)))
        ttk.Button(loc_row, text="Browse", command=pick_location).pack(side="left", padx=4)
        err = ttk.Label(fr, text="", foreground="#c62828")
        err.grid(row=r + 7, column=0, columnspan=2, sticky="w")

        def create():
            problem = create_project(loc_var.get(), ex_var.get(), name_var.get().strip(), box.get("1.0", "end"),
                                     hdl_var.get())
            if problem:
                err.config(text=problem)
                return
            save_settings(new_project_dir=loc_var.get().strip())
            win.destroy()
        ttk.Button(fr, text="Create project", command=create).grid(row=r + 8, column=0, pady=(8, 0), sticky="w")
        ttk.Button(fr, text="Cancel", command=win.destroy).grid(row=r + 8, column=1, pady=(8, 0), sticky="e")
        chosen(ex_var.get())

    if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir():
        set_project(sys.argv[1])
    if os.environ.get("OSSFLOW_GUI_SMOKE"):
        # maintainer check: build the window, open a project and both tabs, then close
        root.update()
        print("  Screen scaling: {:.0f} % (UI {:.2f}) | Tk scaling {:.2f} | window {} | Graphviz dpi {}".format(
            UI * 100, UI, float(root.tk.call("tk", "scaling")), root.geometry(), DOT_DPI))
        def cov_check(tag):
            t, cs = P.cov_tree, P.cov_state
            print("  {} coverage data: {} | points: {}".format(
                tag, cs.get("datfile") and Path(cs["datfile"]).name, len(cs.get("points") or [])))
            for cg in (t.get_children("func") if t.exists("func") else ()):
                print("    {} {}".format(t.item(cg, "text"), list(t.item(cg, "values"))))
                for cp in t.get_children(cg):
                    bins = t.get_children(cp)
                    print("      {} -> {} | first bins: {}".format(t.item(cp, "text"), t.item(cp, "values")[0],
                          [(t.item(b, "text"), t.item(b, "values")[0], t.item(b, "values")[2]) for b in bins][:3]))
            probes = ["code/line", "code/toggle", "func"]
            mods = t.get_children("mod") if t.exists("mod") else ()
            if mods and t.get_children(mods[0]):
                probes.append(t.get_children(mods[0])[0])
            cgs = t.get_children("func") if t.exists("func") else ()
            if cgs:
                probes.append(cgs[0])
                if t.get_children(cgs[0]):
                    probes.append(t.get_children(cgs[0])[-1])
            for iid in probes:
                title, pts = P.cov_selection(iid)
                if not pts:
                    print("    details '{}': no points".format(title))
                    continue
                P.open_cov_details(title, pts)
                root.update()
                win, tv = cs["last_details"]
                rows = tv.get_children()
                print("    details '{}': {} rows, {} missed, first row {}".format(
                    title, len(rows), sum(p["count"] == 0 for p in pts), list(tv.item(rows[0], "values"))[:4]))
                shot(win, "details_{}".format(probes.index(iid)))
                win.destroy()

        def shot(w, name):
            """Maintainer check only (OSSFLOW_GUI_SMOKE_SHOT=<folder>): save a screenshot of a window."""
            folder = os.environ.get("OSSFLOW_GUI_SMOKE_SHOT")
            if not folder:
                return
            w.attributes("-topmost", True)
            w.lift()
            w.update()
            time.sleep(0.4)
            w.update()
            x, y, wd, ht = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
            ps = ("Add-Type -AssemblyName System.Drawing; $b=New-Object System.Drawing.Bitmap {2},{3}; "
                  "$g=[System.Drawing.Graphics]::FromImage($b); $g.CopyFromScreen({0},{1},0,0,$b.Size); "
                  "$b.Save('{4}'); $g.Dispose(); $b.Dispose()").format(x, y, wd, ht, str(Path(folder) / (name + ".png")))
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=NO_WINDOW)

        def files_check(folder):
            """OSSFLOW_GUI_SMOKE_FILES=<new folder>: Browse on folders and files without a Makefile, with real button clicks."""
            work, bad = Path(folder), []
            if not state.get("pump_started"):
                state["pump_started"] = True
                root.after(100, pump)

            def check(name, ok, seen=""):
                print("  {:<62} {}  {}".format(name, "PASS" if ok else "FAIL", seen), flush=True)
                if not ok:
                    bad.append(name)

            def widgets():
                return [w for f in (opts_row, btn_row, des_row, res_btn_row) if f.winfo_ismapped() for w in f.winfo_children()]

            def click(text):
                next(w for w in widgets() if hasattr(w, "invoke") and w.cget("text").startswith(text)).invoke()
                t_end = time.time() + 400
                while (state.get("running") or state["proc"]) and time.time() < t_end:
                    root.update()
                    time.sleep(0.03)
                root.update()
                return cmd_var.get().split("   (in")[0].replace("Command used: ", "")

            def buttons():
                root.update()
                return [w.cget("text") for w in widgets() if hasattr(w, "invoke")]
            text = lambda: P.out.get("1.0", "end")
            asked = []
            real_ask = messagebox.askyesno

            def answer(yes):
                messagebox.askyesno = lambda title, msg, **k: (asked.append(msg), yes)[1]

            one = work / "one"
            shutil.copytree(EXAMPLES / "sv_project", work / "with_make")
            for sub in ("rtl", "sva", "tb"):
                shutil.copytree(EXAMPLES / "sv_project" / sub, work / "no_make" / sub)
            one.mkdir()
            (one / "a.sv").write_text("module a; logic clk = 0, x = 0; always #5 clk = ~clk; always @(posedge clk) x <= ~x;\n"
                                      "  p_bad: assert property (@(posedge clk) x |=> x);\n  p_good: assert property (@(posedge clk) x |=> !x);\n"
                                      "  initial begin #60 $display(\"file a\"); $finish; end\nendmodule\n", newline="\n")
            (one / "b.sv").write_text("module b; initial begin $display(\"file b\"); $finish; end\nendmodule\n", newline="\n")
            (work / "empty").mkdir()
            (work / "plain").mkdir()
            (work / "plain" / "t.v").write_text("module t; reg r; initial begin r = 1; #5 $display(\"plain verilog\"); $finish; end\nendmodule\n", newline="\n")

            open_picked([str(work / "empty")])
            check("empty folder: opens, no Run buttons, says what to do", state["project"] == work / "empty" and "Simulate" not in buttons())
            (work / "empty" / "new.sv").write_text("module n; endmodule\n")
            watch_makefile()
            check("empty folder: a file was saved, Run buttons appear", "Simulate" in buttons())

            open_picked([str(one / "b.sv")])
            check("one file: only this file is run", click("Simulate") == "svrun b.sv --seed 1" and "file b" in text() and "file a" not in text(), cmd_var.get())
            check("one file: DONE, log in the Log tab", status_var.get().startswith("DONE") and "b.log" in P.viewers["log"]["var"].get(), status_var.get())
            click("Use all files")
            check("'Use all files': the folder is used again", not state["files"] and "svrun . -c" in click("Compile"), cmd_var.get())

            open_picked([str(one / "a.sv")])
            fsva_var.set(True)
            cmd = click("Simulate")
            fsva_var.set(False)
            shown = [(s["name"].split(".")[-1], set(P.wv["data"]["changes"][s["id"]][1])) for s in P.wv["shown"]] if P.wv["data"] else []
            check("assertions: signals and result of each property in the tab", [n for n, _ in shown] == ["clk", "x", "p_bad", "clk", "x", "p_good"],
                  "{} {}".format(cmd, [n for n, _ in shown]))
            check("assertions: FAIL is low, PASS is high, INACTIVE in the middle", bool(shown) and shown[2][1] == {"-", "l"} and shown[5][1] == {"-", "1"})
            P.wv_draw()
            colours = {P.wcanvas.itemcget(i, "fill") for i in P.wcanvas.find_all() if P.wcanvas.type(i) == "line"}
            check("assertions: red, green and blue lines are drawn", {"#c62828", "#1a7f37", "#1d4ed8"} <= colours)
            check("assertions: the badge says it failed", status_var.get().startswith("FAILED"), status_var.get())

            open_picked([str(work / "no_make")])
            waves_var.set(True)
            fcov_var.set(True)
            cmd = click("Simulate")
            waves_var.set(False)
            fcov_var.set(False)
            check("folder rtl/ sva/ tb/: all files are run", "TEST PASSED" in text() and status_var.get().startswith("DONE"), cmd)
            check("folder: waveform and coverage in the tabs", bool(P.wv["shown"]) and bool(P.cov_tree.get_children()), P.cov_src.get()[:50])
            check("folder: Lint", click("Lint").startswith("svrun rtl sva tb -l"), status_var.get())
            answer(True)
            clean_current()
            messagebox.askyesno = real_ask
            left = sorted(p.relative_to(work / "no_make").as_posix() for p in (work / "no_make").rglob("*") if p.is_file())
            check("Clean: only the source files are left", left == ["rtl/alu.sv", "sva/alu_sva.sv", "tb/alu_tb_pkg.sv", "tb/tb_top.sv"], left if len(left) < 9 else len(left))

            open_picked([str(work / "plain" / "t.v")])
            check("Verilog file: vrun", click("Simulate") == "vrun t.v" and "plain verilog" in text(), cmd_var.get())

            made = work / "with_make"
            open_picked([str(made)])
            check("folder with a Makefile: as before", state["flow"] == "sv" and "Regression" in buttons(), state["flow"])
            open_picked([str(made / "sim" / "Makefile")])
            check("Makefile chosen: as before", state["flow"] == "sv" and state["project"] == made)
            answer(True)
            open_picked([str(made / "rtl" / "alu.sv")])
            check("file of a Makefile project, Yes: the Makefile is used", state["flow"] == "sv" and state["project"] == made)
            answer(False)
            open_picked([str(made / "rtl" / "alu.sv")])
            messagebox.askyesno = real_ask
            watch_makefile()
            check("file of a Makefile project, No: only this file", state["flow"] == "none" and click("Lint") == "svrun alu.sv -l", cmd_var.get())
            real = filedialog.askdirectory, filedialog.askopenfilenames
            offered = []
            filedialog.askdirectory = lambda **k: str(work / "no_make")
            filedialog.askopenfilenames = lambda **k: (offered.append(k["filetypes"][0][1]), (str(one / "a.sv"), str(one / "b.sv")))[1]
            top_btns = {w.cget("text"): w for w in top.winfo_children() if isinstance(w, ttk.Button)}
            top_btns["Browse folder"].invoke()
            check("button 'Browse folder' opens the chosen folder", state["project"] == work / "no_make" and "Simulate" in buttons())
            top_btns["Browse files"].invoke()
            check("button 'Browse files' shows .sv/.v files and takes several", state["files"] == [str(one / "a.sv"), str(one / "b.sv")]
                  and "*.sv" in offered[0] and "Makefile*" in offered[0] and "Simulate" in buttons(), offered)
            filedialog.askdirectory, filedialog.askopenfilenames = real
            for sub in ("duv", "sim"):
                (work / "lab" / sub).mkdir(parents=True)
            shutil.copy2(one / "a.sv", work / "lab" / "duv" / "a.sv")
            (work / "lab" / "sim" / "Makefile").write_text(
                "SRC = ../duv/*.sv\nsv_cmp:\n\tverilator --binary --timing --assert --timescale 1ns/1ps --top-module a -o simv $(SRC) > comp.log 2>&1\n"
                "run_sim:\n\t./obj_dir/simv +N=5 | tee test.log\nrun_test: sv_cmp run_sim\nclean:\n\t@echo cleaned\n", newline="\n")
            open_picked([str(work / "lab")])
            cmd = click("Assertions")
            check("lab Makefile: 'Assertions' opens the Waveform tab", P.nb.select() == str(P.wv_f) and [s["name"].split(".")[-1]
                  for s in P.wv["shown"]] == ["clk", "x", "p_bad", "clk", "x", "p_good"], cmd + " | " + status_var.get())
            root.update()
            P.wv_draw()
            words = {P.wcanvas.itemcget(i, "text") for i in P.wcanvas.find_all() if P.wcanvas.type(i) == "text"}
            check("lab Makefile: the words FAIL and PASS at the first failure", {"FAIL", "PASS"} <= words, P.wv["cursor"])
            fake, seen = work / "fake.cmd", work / "seen.txt"
            fake.write_text('@cd > "{0}"\n@echo %* >> "{0}"\n'.format(seen))
            ENV["SURFER"] = str(fake)
            next(w for f in P.wv_f.winfo_children() for w in f.winfo_children() if isinstance(w, ttk.Button)
                 and w.cget("text") == "Open in Surfer").invoke()
            t_end = time.time() + 20
            while time.time() < t_end and not (seen.exists() and seen.read_text().count("\n") > 1):
                time.sleep(0.1)
            ENV.pop("SURFER")
            check("'Open in Surfer': started with the groups and colours", seen.exists() and "a_assert.view.sucl" in seen.read_text()
                  and "assert" in seen.read_text().splitlines()[0], seen.read_text().split("\n")[0] if seen.exists() else "")
            answer(True)
            clean_current()
            t_end = time.time() + 60
            while (state.get("running") or state["proc"]) and time.time() < t_end:
                root.update()
                time.sleep(0.03)
            messagebox.askyesno = real_ask
            left = sorted(p.name for p in (work / "lab" / "sim").iterdir())
            check("lab Makefile: Clean removes them again", left == ["Makefile"], left)
            check("the question was asked twice", len([m for m in asked if "has a Makefile" in m]) == 2)
            if os.environ.get("OSSFLOW_GUI_SMOKE_UVM"):
                for sub in ("rtl", "tb"):
                    shutil.copytree(EXAMPLES / "uvm_project" / sub, work / "uvm" / sub)
                open_picked([str(work / "uvm")])
                ftest_var.set("alu_random_test")
                cmd = click("Simulate")
                check("UVM folder: the chosen test runs", cmd.startswith("uvmrun rtl tb") and "-t alu_random_test" in cmd
                      and "Running test alu_random_test" in text() and status_var.get().startswith("DONE"), cmd + " | " + status_var.get())
            print("BROWSE CHECK {}".format("FAILED: " + "; ".join(bad) if bad else "PASSED"))
            if bad:
                print(text()[-3000:])

        if not os.environ.get("OSSFLOW_GUI_SMOKE_SHOT"):
            root.geometry("+{}+0".format(root.winfo_screenwidth() + 200))      # beside the screen: it does not disturb
            root.update()
        if os.environ.get("OSSFLOW_GUI_SMOKE_FILES"):
            files_check(os.environ["OSSFLOW_GUI_SMOKE_FILES"])
        for d in os.environ["OSSFLOW_GUI_SMOKE"].split(";"):
            if d:
                set_project(d)
                root.update()
                need, got = ptab.winfo_reqheight(), ptab.winfo_height()
                print("  Project tab height: needs {} px, gets {} px -> {}".format(
                    need, got, "OK, all buttons visible" if got >= need else "CUT OFF (bug)"))
                print("GUI OK with project:", d, "| flow:", state["flow"],
                      "| buttons:", ", ".join(w.cget("text") for w in btn_row.winfo_children() if hasattr(w, "invoke")),
                      "|", ", ".join(w.cget("text") for w in des_row.winfo_children() if hasattr(w, "invoke")),
                      "|", ", ".join(w.cget("text") for w in res_btn_row.winfo_children() if hasattr(w, "invoke")))
                rd = state["run"]
                if state["flow"] == "design":
                    P.show_text("log", rd / "sim_report.txt")
                    P.show_text("report", rd / "flow_report.txt")
                    root.update()
                    print("  Log tab:", P.viewers["log"]["var"].get(), "| lines:", int(P.viewers["log"]["txt"].index("end").split(".")[0]) - 1)
                    print("  Report tab:", P.viewers["report"]["var"].get())
                    P.show_image(P.sch_view, rd / (top_name() + "_rtl.dot"))
                    root.update()
                    print("  Schematic tab:", P.sch_view["var"].get(), "| zoom", P.sch_view["zoom"].get())
                    P.show_image(P.fsm_view, rd / (top_name() + "_fsm.dot"))
                    root.update()
                    print("  FSM tab:", P.fsm_view["var"].get())
                    P.wv_load(rd / "dump.vcd")
                elif state["flow"] in ("sv", "uvm"):
                    P.show_coverage(rd / "cov_report.txt")
                    root.update()
                    if (rd / "cov_report.txt").exists():
                        cov_check("Template project:")
                    print("  Coverage tab:", P.cov_src.get(), "| rows:", len(P.cov_tree.get_children()),
                          "top-level, e.g.", [P.cov_tree.item(i, "text") + " " + str(P.cov_tree.item(i, "values")[0])
                                              for i in P.cov_tree.get_children()][:4])
                    test_var.set("random")
                    P.show_text("log", log_path())
                    root.update()
                    print("  Log tab:", P.viewers["log"]["var"].get())
                    fmt_var.set("vcd")
                    waveform()
                elif state["flow"] == "make":
                    combos = {str(w.cget("textvariable")): list(w.cget("values"))
                              for w in list(opts_row.winfo_children()) + list(btn_row.winfo_children())
                              if isinstance(w, ttk.Combobox)}
                    print("  Makefile dropdowns: test {} | regression {} | other {} | verbosity {}".format(
                        *[combos.get(str(v), "-") for v in (test_var, reg_var, target_var, verb_var)]))
                    print("  Preselected: test '{}' | regression '{}' | other '{}' | seed '{}'".format(
                        test_var.get(), reg_var.get(), target_var.get(), seed_var.get()))
                    print("  Note:", [w.cget("text") for w in res_btn_row.winfo_children() if isinstance(w, ttk.Label)])
                    if os.environ.get("OSSFLOW_GUI_SMOKE_MAKE_RUN"):
                        if not state.get("pump_started"):
                            state["pump_started"] = True
                            root.after(100, pump)
                        seed_var.set("77")
                        run_btn = [w for w in opts_row.winfo_children() if hasattr(w, "invoke") and w.cget("text") == "Run test"][0]
                        n_exit = P.out.get("1.0", "end").count("== exit")
                        run_btn.invoke()
                        t_end = time.time() + 900
                        t_shot = time.time() + 4
                        while P.out.get("1.0", "end").count("== exit") == n_exit and time.time() < t_end:
                            root.update()
                            time.sleep(0.05)
                            if t_shot and time.time() > t_shot:
                                print("  while running, badge:", status_var.get(), "| colour", str(badge.cget("foreground")))
                                shot(root, "main_while_running")
                                t_shot = None
                        root.update()
                        print("  Run test pressed ->", cmd_var.get().split("   (in")[0], "| badge:", status_var.get(),
                              "| colour", str(badge.cget("foreground")))
                        shot(root, "main_after_run")
                        print("    Log tab:", P.viewers["log"]["var"].get().split("   (")[0],
                              "| Coverage tab:", P.cov_src.get().split("   (")[0], "| coverage rows:", len(P.cov_tree.get_children()))
                        waveform()
                        print("    Waveform:", P.wv_file.get())
                        cov_check("After Run test:")
                if P.wv["data"]:
                    root.update()
                    n0 = len(P.wcanvas.find_all())
                    P.wv_zoom(4.0)
                    P.wv_hscroll("scroll", 3, "pages")
                    P.wv["cursor"] = P.wv["t0"] + 10 / P.wv["scale"]
                    P.wv_draw()
                    root.update()
                    print("  Waveform tab:", P.wv_file.get(), "| shown:", len(P.wv["shown"]), "| items fit/zoomed:", n0,
                          len(P.wcanvas.find_all()), "| t0 after scroll:", P.wv_time(P.wv["t0"]))
        tabs.select(single)
        root.update()
        print("GUI OK: single-file tab buttons:", ", ".join(w.cget("text") for f in (s_write, srow2, s_res_row) for w in f.winfo_children() if isinstance(w, ttk.Button)))
        need, got = single.winfo_reqheight(), single.winfo_height()
        print("  Single file tab height: needs {} px, gets {} px -> {} | result tabs height: {} px".format(
            need, got, "OK" if got >= need else "CUT OFF (bug)", S.nb.winfo_height()))
        tabs.select(ptab)
        root.update()
        need, got = ptab.winfo_reqheight(), ptab.winfo_height()
        print("  Back to Project tab: needs {} px, gets {} px -> {}".format(
            need, got, "OK" if got >= need else "CUT OFF (bug)"))
        tabs.select(single)
        root.update()
        sdir = os.environ.get("OSSFLOW_GUI_SMOKE_SINGLE")
        if sdir:
            if not state.get("pump_started"):
                state["pump_started"] = True
                root.after(100, pump)

            def press(mode):
                n_exit = S.out.get("1.0", "end").count("== exit")
                single_run(mode)
                t_end = time.time() + 900
                while S.out.get("1.0", "end").count("== exit") == n_exit and time.time() < t_end:
                    root.update()
                    time.sleep(0.05)
                root.update()
            kinds = ["Verilog", "SystemVerilog"] + (["UVM"] if os.environ.get("OSSFLOW_GUI_SMOKE_UVM") else [])
            for k in kinds:
                name = "starter_" + k.lower()
                f = Path(sdir) / (name + (".v" if k == "Verilog" else ".sv"))
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(single_starter(name, k), newline="\n")
                set_single(f)
                S.out.delete("1.0", "end")
                press("compile")
                press("sim")
                text = S.out.get("1.0", "end").splitlines()
                shown = [l for l in text if l.startswith(("time=", "addr =", "UVM_INFO")) and "RELNOTES" not in l]
                print("  Single file {} -> type {} -> command '{}': console shows {} output lines, e.g. {}".format(
                    f.name, skind_var.get(), cmd_var.get().split("   (in")[0].replace("Command used: ", ""),
                    len(shown), shown[:2]))
                print("    Log tab:", S.viewers["log"]["var"].get().split("   (")[0],
                      "| last console line:", [l for l in text if l.strip()][-1])
            # Single file and Project must not share results
            ptext = P.out.get("1.0", "end")
            print("  Separation: project console has single-file output? {} | single waveform from project? {}".format(
                "YES (bug)" if "starter_" in ptext else "no, OK",
                "YES (bug)" if S.wv["path"] and state["run"] and str(state["run"]) in str(S.wv["path"]) else "no, OK"))
            # Clean file outputs (answer Yes to the question automatically)
            messagebox.askyesno = lambda *a, **k: True
            last = Path(state["single"])
            before = [p.name for p in single_outputs(last)]
            clean_single()
            root.update()
            print("  Clean file outputs for {}: removed {} | left {} | source kept: {} | console lines {} | log tab: {}".format(
                last.name, before, [p.name for p in single_outputs(last)], last.exists(),
                int(S.out.index("end").split(".")[0]) - 2, S.viewers["log"]["var"].get()[:30]))
        S.wv_load(next(iter(Path(sdir).glob("*.vcd")), None)) if sdir and list(Path(sdir).glob("*.vcd")) else None
        S.out.insert("end", "some text\n")
        S.clear_all()
        root.update()
        print("  Clear: console empty: {} | waveform empty: {} | coverage rows: {} | project tabs untouched: {}".format(
            S.out.get("1.0", "end").strip() == "", S.wv["data"] is None, len(S.cov_tree.get_children()),
            P.wv["data"] is not None or not os.environ.get("OSSFLOW_GUI_SMOKE").strip(";")))
        was = state.get("dark", False)
        toggle_theme()
        bg1 = S.out.cget("background")
        toggle_theme()
        print("  Theme switch: {} -> {} -> {} | button now: {}".format(
            "dark" if was else "light", bg1, S.out.cget("background"), theme_text.get()))
        root.destroy()
        return
    fill_recent()
    last = next((p for p in load_settings().get("recent", []) if Path(p).is_dir()), None)
    if last and not os.environ.get("OSSFLOW_NO_REOPEN"):
        try:
            set_project(last, quiet=True)       # the project used last time opens again
        except Exception as exc:                # a broken old project must never stop the window
            P.out.insert("end", "(could not reopen {}: {})\n".format(last, exc), "warn")
    switch_side()           # fill the Design column for the tab shown at start
    root.after(100, pump)
    root.after(1500, watch_makefile)
    root.mainloop()


# ------------------------------------------------------------------ self-test (no window)
def selftest(workdir, with_uvm):
    """Runs the launcher's own functions on copies of the examples. Prints PASS/FAIL per check."""
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=False)
    results = []

    def check(name, ok, info=""):
        results.append(ok)
        print("{:<50} {}  {}".format(name, "PASS" if ok else "FAIL", info), flush=True)

    names = ["design_alu", "design_seq_det", "sv_project", "counter"] + (["uvm_project"] if with_uvm else [])
    for ex in names:
        shutil.copytree(EXAMPLES / ex, work / ex)
    lines = []
    collect = lines.append
    # a lab-style UVM Makefile: tests in file order, UVM test names, verbosity, project type
    lab = work / "lab_uvm" / "sim"
    lab.mkdir(parents=True)
    (lab / "Makefile").write_text(
        "TEST1 = ram_single_addr_test\nTEST2 = ram_ten_addr_test\nVERBOSITY ?= UVM_MEDIUM\nUVM_HOME ?= x\n"
        "help:\n\t@echo help\nsv_cmp:\n\t@echo cmp\nrun_test: sv_cmp\n\t$(call run_tc,1,$(TEST1))\n"
        "run_test1:\n\t./simv +UVM_TESTNAME=$(TEST2)\nTC3:\n\t./simv +UVM_TESTNAME=my_third_test\n"
        "regress: run_test run_test1\nreport:\n\t@echo r\ncov:\n\t@echo c\nclean:\n\t@echo c\n", newline="\n")
    flow, rd = detect(work / "lab_uvm")
    text = makefile_text(rd)
    tests = [t for t in make_targets(rd) if is_test_target(t)]
    check("lab Makefile: flow make, type uvm", (flow, guess_kind(flow, rd)) == ("make", "uvm"), flow)
    check("lab Makefile: tests in order", tests == ["run_test", "run_test1", "TC3"], " ".join(tests))
    check("lab Makefile: UVM test names", [uvm_test_of(text, t) for t in tests] ==
          ["ram_single_addr_test", "ram_ten_addr_test", "my_third_test"])
    check("lab Makefile: verbosity variable", verbosity_var(text) == "VERBOSITY")
    check("folder names: a/b ok, .. and spaces refused",
          not folder_error("a/b_c") and folder_error("../x") and folder_error("my dir") and not folder_error("."))
    flow, rd = detect(work / "design_alu")
    check("detect design_alu", flow == "design", flow)
    lines.clear()
    check("design_alu: make sim passes", run_make(rd, "sim", collect) == 0
          and any("PASS: all checks passed" in l for l in lines))
    flow, rd = detect(work / "design_seq_det")
    check("detect design_seq_det", flow == "design", flow)
    for t in ("sim", "lint", "synth", "schematic", "fsm", "report"):
        check("design: make " + t, run_make(rd, t, collect) == 0)
    check("design: dump.vcd for Waveform", (rd / "dump.vcd").exists())
    check("design: rtl, gate and FSM svg created",
          all((rd / n).exists() for n in ("seq_det_rtl.svg", "seq_det_synth.svg", "seq_det_fsm.svg")))
    flow, rd = detect(work / "sv_project")
    check("detect sv_project", flow == "sv", flow)
    tests = tests_from(rd)
    check("sv: tests read from Makefile", tests == ["smoke", "random"], " ".join(tests))
    lines.clear()
    check("sv: make sim before Compile says so", run_make(rd, "sim TEST=smoke", collect) != 0
          and any("Not compiled yet" in l for l in lines))
    lines.clear()
    check("sv: Compile (make build) only", run_make(rd, "build WAVE_FMT=vcd", collect) == 0
          and not any("== smoke" in l for l in lines))
    lines.clear()
    check("sv: Simulate (make sim) without compiling", run_make(rd, "sim TEST=smoke SEED=1", collect) == 0
          and any("== smoke: PASS" in l for l in lines) and not any("verilator --binary" in l for l in lines))
    check("sv: make run TEST=random SEED=3 WAVES=1 WAVE_FMT=fst",
          run_make(rd, "run TEST=random SEED=3 WAVES=1 WAVE_FMT=fst", collect) == 0)
    check("sv: waves_random.fst for Waveform", (rd / "waves_random.fst").exists())
    check("sv: make regress", run_make(rd, "regress", collect) == 0)
    lines.clear()
    check("sv: make cov", run_make(rd, "cov", collect) == 0)
    cov = coverage_from(lines)
    check("sv: coverage numbers parsed", "line" in cov and "covergroup" in cov, str(cov))
    check("sv: make covhtml + index.html", run_make(rd, "covhtml", collect) == 0 and (rd / "cov_html" / "index.html").exists())
    check("sv: has synth target + make synth", has_target(rd, "synth") and run_make(rd, "synth", collect) == 0)
    check("sv: log for Open log", (rd / "logs" / "random.log").exists())
    code, func = write_coverage_html(rd)
    ctext = code.read_text(encoding="utf-8") if code else ""
    ftext = func.read_text(encoding="utf-8") if func else ""
    check("sv: code coverage report written", "Per module" in ctext and "toggle" in ctext and "cov_html/index.html" in ctext)
    check("sv: functional report lists bins", "alu_cg.cp_op.add" in ftext and "Covergroups" in ftext)
    check("sv: functional report lists cover properties", "c_add_carry" in ftext)
    check("file rule: design + .sv refused", file_rule_error("design", "rtl", ".sv") != "")
    check("file rule: sv tb + .v refused, sv rtl + .v allowed",
          file_rule_error("sv", "tb", ".v") != "" and file_rule_error("sv", "rtl", ".v") == "")
    check("skeleton .sv uses logic, .v uses wire", "logic" in module_skeleton("a", False, ".sv") and "wire" in module_skeleton("a", False, ".v"))
    flow, rd = detect(work / "counter")
    check("detect counter (basic template)", flow == "basic", flow)
    check("basic: tests read from Makefile", tests_from(rd) == ["TC1", "TC2"], " ".join(tests_from(rd)))
    check("basic: make TC1 WAVES=1", run_make(rd, "TC1 WAVES=1", collect) == 0)
    check("basic: waves.vcd for Waveform", (rd / "waves.vcd").exists())
    check("basic: TC1.log for Open log", (rd / "TC1.log").exists())
    check("basic: make regress", run_make(rd, "regress", collect) == 0)
    lines.clear()
    check("basic: make covtxt", run_make(rd, "covtxt", collect) == 0)
    check("basic: coverage numbers parsed", "line" in coverage_from(lines))
    lines.clear()
    check("basic: has synth target + make synth", has_target(rd, "synth") and run_make(rd, "synth", collect) == 0)
    check("basic: synth statistics printed", any("cells" in l for l in lines))
    for ex in ("design_seq_det", "sv_project", "counter"):
        flow, rd = detect(work / ex)
        src = sorted(str(p.relative_to(work / ex)) for p in (work / ex).rglob("*")
                     if p.is_file() and p.parts[len((work / ex).parts)] in ("rtl", "tb", "sva"))
        rc = run_make(rd, "clean", collect)
        left = sorted(str(p.relative_to(work / ex)) for p in (work / ex).rglob("*")
                      if p.is_file() and p.parts[len((work / ex).parts)] in ("rtl", "tb", "sva"))
        for n in ("code_coverage.html", "functional_coverage.html"):
            if (rd / n).exists():
                (rd / n).unlink()
        outputs = [p.name for p in rd.iterdir() if p.name != "Makefile"]
        check("clean {}: exit 0, sources kept".format(ex), rc == 0 and src == left and len(src) > 0, "{} source files".format(len(src)))
        check("clean {}: outputs removed".format(ex), not outputs, " ".join(outputs))
    # Stop: a long make run must end completely, including the program make started
    import time
    stop_dir = work / "stop_test" / "sim"
    stop_dir.mkdir(parents=True)
    (stop_dir / "Makefile").write_text("long:\n\t@cp /usr/bin/sleep.exe oss_stop.exe; echo started; ./oss_stop.exe 300; echo should-not-print\n", newline="\n")

    def sleeps():               # own program name: another sleep.exe on the PC must not count
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq oss_stop.exe", "/NH"], capture_output=True, text=True)
        return r.stdout.lower().count("oss_stop.exe")
    base = sleeps()
    proc, job = start_make(stop_dir, "long")
    time.sleep(4)
    running = sleeps() - base
    job.kill()
    time.sleep(2)
    check("stop: run was going before Stop", running >= 1, "{} oss_stop.exe".format(running))
    check("stop: make and its child ended", proc.poll() is not None and sleeps() - base == 0,
          "left: {}".format(sleeps() - base))
    job.close()
    # a folder without a Makefile (Browse folder / Browse files): the command the buttons use
    nm = work / "no_make"
    for sub in ("rtl", "sva", "tb"):
        shutil.copytree(EXAMPLES / "sv_project" / sub, nm / sub)
    (nm / "inc").mkdir()
    (nm / "inc" / "d.svh").write_text("\n")
    src = hdl_files(nm)
    check("no Makefile: command for the whole folder", files_command(nm, "sv", src, waves=True, cov=True, seed="3")
          == "svrun rtl sva tb -I inc -w -C --seed 3", files_command(nm, "sv", src, waves=True, cov=True, seed="3"))
    check("no Makefile: command for chosen files", files_command(nm / "tb", "sv", [nm / "tb" / "tb_top.sv", nm / "tb" / "alu_tb_pkg.sv"],
          chosen=True, step="compile", sva=True, top="tb_top") == "svrun alu_tb_pkg.sv tb_top.sv -c --top tb_top -a")
    check("no Makefile: UVM tests found", uvm_tests(hdl_files(EXAMPLES / "uvm_project"))[0] != [], uvm_tests(hdl_files(EXAMPLES / "uvm_project")))
    lines.clear()
    rc = run_make_shell(nm, files_command(nm, "sv", src, sva=True), collect)
    made = files_outputs(lines)
    check("no Makefile: assertions run, files named", rc == 0 and all((nm / made.get(k, "?")).is_file() for k in ("log", "wave")), made or " | ".join(lines[-3:]))
    d = parse_vcd(nm / made["wave"]) if "wave" in made else {"signals": [], "changes": {}}
    shown = assertion_signals(nm / made["wave"], d["signals"]) if "wave" in made else []
    check("no Makefile: assertion groups for the Waveform tab", len(shown) > 8 and
          any("1" in d["changes"][s["id"]][1] and "-" in d["changes"][s["id"]][1] for s in shown), len(shown))
    # Single file: svrun / vrun, the same commands the 'Single file' buttons use
    sf = work / "single"
    sf.mkdir()
    (sf / "const_top.sv").write_text(
        "class pkt; rand int a; real b; constraint c1 {a inside {[555:655]};}\n"
        "  function void post_randomize; b = a/10.0; endfunction endclass\n"
        "module const_top; initial begin static pkt p = new();\n"
        "  repeat (5) begin void'(p.randomize()); $display(\"value %0.1f\", p.b); end end endmodule\n", newline="\n")
    (sf / "and2.v").write_text(
        "module and2(input a, b, output y); assign y = a & b; endmodule\n"
        "module and2_tb; reg a, b; wire y; and2 d(a, b, y);\n"
        "  initial begin {a,b} = 2'b11; #1 $display(\"y=%b\", y); end endmodule\n", newline="\n")
    lines.clear()
    where, cmd = single_file_command(sf / "const_top.sv")
    rc = run_make_shell(where, cmd, collect)
    vals = [float(l.split()[1]) for l in lines if l.startswith("value ")]
    check("single file: svrun prints constrained values", rc == 0 and len(vals) == 5 and all(55.5 <= v <= 65.5 for v in vals),
          " ".join(str(v) for v in vals))
    lines.clear()
    where, cmd = single_file_command(sf / "and2.v")
    check("single file: vrun runs Verilog", run_make_shell(where, cmd, collect) == 0 and "y=1" in lines)
    lines.clear()
    where, cmd = single_file_command(sf / "const_top.sv", mode="compile")
    rc = run_make_shell(where, cmd, collect)
    check("single file: Compile only (no simulation output)", rc == 0 and any("COMPILE PASSED" in l for l in lines)
          and not any(l.startswith("value ") for l in lines))
    lines.clear()
    where, cmd = single_file_command(sf / "const_top.sv", mode="sim")
    rc = run_make_shell(where, cmd, collect)
    check("single file: Simulate only (no compile)", rc == 0 and not any("compiling" in l for l in lines)
          and len([l for l in lines if l.startswith("value ")]) == 5)
    lines.clear()
    shutil.copy(sf / "and2.v", sf / "fresh2.v")
    where, cmd = single_file_command(sf / "fresh2.v", mode="sim")
    rc = run_make_shell(where, cmd, collect)
    check("single file: Simulate before Compile says so", rc != 0 and any("Not compiled yet" in l for l in lines))
    lines.clear()
    where, cmd = single_file_command(sf / "and2.v", lint=True)
    rc = run_make_shell(where, cmd, collect)
    check("single file: lint reports -Wall findings", rc != 0 and any("DECLFILENAME" in l for l in lines))
    lines.clear()
    rc = run_make_shell(sf, "python3 /usr/bin/test_flow_tool.py Verdict Sources CoveragePage Mistakes Flow", collect)
    check("short commands: their own quick tests", rc == 0 and "OK" in " ".join(lines[-3:]), lines[-1] if lines else "no output")
    sk = module_skeleton("my_tb", True, ".v")
    check("new file: testbench skeleton has PASS line + dump", "PASS: all checks passed" in sk and "$dumpfile" in sk)
    if with_uvm:
        flow, rd = detect(work / "uvm_project")
        check("detect uvm_project", flow == "uvm", flow)
        check("uvm: make run (VERBOSITY, WAVES)", run_make(
            rd, "run TEST=alu_smoke_test SEED=1 VERBOSITY=UVM_LOW WAVES=1 WAVE_FMT=vcd", collect) == 0)
        check("uvm: waveform file", (rd / "waves_alu_smoke_test.vcd").exists())
        lines.clear()
        check("uvm: make cov", run_make(rd, "cov", collect) == 0)
        check("uvm: coverage numbers parsed", "covergroup" in coverage_from(lines))
    print("SELFTEST {}: {} of {} checks passed".format(
        "PASSED" if all(results) else "FAILED", sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--selftest":
        sys.exit(selftest(sys.argv[2], "--uvm" in sys.argv))
    gui()
