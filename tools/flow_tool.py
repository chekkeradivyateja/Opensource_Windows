"""flow_tool.py - the short commands vrun, svrun, uvmrun and flow (Windows and Ubuntu, same file).

vrun, svrun, uvmrun : compile and run source files, no Makefile (Icarus / Verilator / Verilator + UVM)
flow                : the everyday steps of a project that has a Makefile

Only the Python standard library is used, and no shell: file names with spaces or special characters are safe.
Tests: python3 test_flow_tool.py (next to this file).
"""
import argparse
import hashlib
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

WIN = os.name == "nt"
EXE = ".exe" if WIN else ""
OK, FAILED, USAGE, STOPPED = 0, 1, 2, 130
C_FILES = (".c", ".cc", ".cpp", ".cxx")
RULE = "-" * 70


class Stop(Exception):
    """End the command with a message and an exit code."""

    def __init__(self, text, code=USAGE):
        super().__init__(text)
        self.code = code


class Closed(Exception):
    """Nobody reads our output any more, e.g. 'svrun a.sv | head'."""


def show(data):
    try:
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
    except OSError:                         # Linux: broken pipe; Windows: invalid argument
        raise Closed() from None


def say(text=""):
    show((text + "\n").encode("utf-8", "replace"))


def tool(name):
    """Full path of a program. On Windows 'verilator' is a script that only a shell can start: use the real program."""
    found = (shutil.which(name + "_bin") if WIN and name.startswith("verilator") else None) or shutil.which(name)
    if not found:
        raise Stop("%s is not on PATH. Windows: use the Verification Terminal. Ubuntu: open a new terminal after install.py." % name)
    return found


def coverage_page_tool():
    """ovf_cov.py: next to our folder or on PATH (shutil.which finds .py files only on some Windows PCs)."""
    folders = [Path(__file__).resolve().parent.parent / "ovf_cov"] + [Path(d) for d in os.environ.get("PATH", "").split(os.pathsep) if d]
    return next((d / "ovf_cov.py" for d in folders if (d / "ovf_cov.py").is_file()), None)


def stream(cmd, log=None, quiet=False, env=None):
    """Run a program; show its output while it runs (unless quiet) and keep it in the file 'log'. Returns the exit code."""
    out = open(log, "wb") if log else None
    proc = None
    try:
        proc = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        while True:
            data = proc.stdout.read1(65536)
            if not data:
                break
            if out:
                out.write(data)
                out.flush()
            if not quiet:
                show(data)
        return proc.wait()
    except OSError as e:
        if proc is not None:            # the log file cannot be written
            raise
        raise Stop("cannot start %s: %s" % (cmd[0], e), FAILED)
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        if out:
            out.close()


def verilator_env():
    """The Windows build of Verilator looks for its library in /ucrt64 of the current drive: name the right folder."""
    if not WIN:
        return None
    root = Path(tool("verilator")).resolve().parent.parent / "share" / "verilator"
    if not (root / "include" / "verilated.mk").is_file():
        raise Stop("the Verilator library is missing: %s" % root.as_posix())
    return dict(os.environ, VERILATOR_ROOT=root.as_posix())


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        raise Stop("cannot read %s: %s" % (path, e.strerror))


def open_file(path):
    """Open a waveform in Surfer (else GTKWave), any other file in its usual program. FLOW_NO_OPEN=1: only say so."""
    path = Path(path)
    say("Opening %s" % path.as_posix())
    if os.environ.get("FLOW_NO_OPEN"):
        return
    if path.suffix in (".vcd", ".fst"):
        viewer = shutil.which("surfer") or shutil.which("gtkwave")
    else:
        viewer = None if WIN else shutil.which("xdg-open")
        if WIN:
            os.startfile(str(path.resolve()))
            return
    if not viewer:
        say("  No program to open it was found; open the file yourself.")
        return
    subprocess.Popen([viewer, str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=not WIN)


# ---------------------------------------------------------------- source files
def no_comments(text):
    """Source text without comments; strings are kept (a string may contain //)."""
    return re.sub(r'("(?:\\.|[^"\\\n])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or " ", text, flags=re.S)


def includes_of(files, folders):
    """Every file that the given files `include, as far as it is found in the include folders."""
    seen, todo = [], list(files)
    while todo:
        f = Path(todo.pop())
        for name in re.findall(r'`include\s+"([^"]+)"', no_comments(read(f))):
            hit = next((d / name for d in [f.parent, *map(Path, folders)] if (d / name).is_file()), None)
            if hit is not None and hit.resolve() not in [s.resolve() for s in seen]:
                seen.append(hit)
                todo.append(hit)
    return seen


def folder_files(*folders):
    """The source files of folders in compile order: interfaces, packages (each after the ones it uses), the rest."""
    files = [p for d in folders for p in sorted(Path(d).iterdir()) if p.is_file() and p.suffix in (".v", ".sv")]
    inside = {p.resolve() for p in includes_of(files, folders)}
    files = [p for p in files if p.resolve() not in inside]
    if not files:
        raise Stop("no .v or .sv file in %s" % " ".join(Path(d).as_posix() for d in folders))
    text = {p: re.sub(r'"(?:\\.|[^"\\\n])*"', '""', no_comments(read(p))) for p in files}
    home = {name: p for p in files for name in re.findall(r"^\s*package\s+(?:automatic\s+|static\s+)?(\w+)", text[p], re.M)}
    order, busy = [], set()

    def add(p):
        if p in order or p in busy:
            return
        busy.add(p)
        for name in re.findall(r"\b(\w+)::", text[p]):
            if name in home:
                add(home[name])
        order.append(p)

    is_if = {p for p in files if re.search(r"^\s*interface\s+(?!class\b)\w", text[p], re.M)}
    for group in (is_if, set(home.values()), set(files)):
        for p in files:
            if p in group:
                add(p)
    return order


def top_module(files):
    """The only module that no other module uses, or None if that is not clear."""
    text = "\n".join(re.sub(r'"(?:\\.|[^"\\\n])*"', '""', no_comments(read(f))) for f in files)
    names = set(re.findall(r"\bmodule\s+(?:automatic\s+|static\s+)?(\w+)", text))
    used = {n for n in names if re.search(r"(?<!\bmodule )(?<!\bautomatic )(?<!\bstatic )(?<!\bendmodule : )(?<!\bendmodule: )\b%s\s*(?:#\s*\(|\w+\s*(?:\[[^]]*\]\s*)?\()" % n,
                                          re.sub(r"\s+", " ", text))}
    left = sorted(names - used)
    return left[0] if len(left) == 1 else None


# ---------------------------------------------------------------- vrun, svrun, uvmrun
HELP = {
    "vrun": "compile and run Verilog files with Icarus Verilog (like 'vcs -R file.v')",
    "svrun": "compile and run SystemVerilog / SVA / UVM files with Verilator (like 'vcs -sverilog -R file.sv')",
    "uvmrun": "compile and run a UVM testbench with Verilator (like 'vcs -sverilog -ntb_opts uvm -R')",
}
EXAMPLES = {
    "vrun": "examples:\n  vrun dut.v tb.v          compile + simulate\n  vrun .                   all files of this folder\n"
            "  vrun . -w -o             also write the waveform and open it\n  vrun tb.v -l             lint only\n",
    "svrun": "examples:\n  svrun dut.sv tb.sv       compile + simulate\n  svrun .                  all files of this folder, in the right order\n"
             "  svrun . -w -o            also write the waveform and open it\n  svrun . -C -o            coverage, and open the report\n"
             "  svrun . -a -o            assertions: PASS / FAIL / INACTIVE in the waveform, and a table\n"
             "  svrun . --seed 5         another random seed\n",
    "uvmrun": "examples:\n  uvmrun . -t my_test      all files of this folder, run the test my_test\n  uvmrun . -s -t test_b    another test, no compile\n"
              "  uvmrun . -t my_test -w -o        waveform\n  uvmrun . -t my_test -C -o        coverage\n"
              "  uvmrun . -t my_test -v HIGH      UVM_HIGH messages\n",
}


def parser(name):
    p = argparse.ArgumentParser(prog=name, description=HELP[name], epilog=EXAMPLES[name], allow_abbrev=False,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("items", nargs="*", metavar="FILE | FOLDER | +PLUSARG",
                   help="source files in compile order, or a folder (. = this folder); +anything goes to the simulation")
    step = p.add_mutually_exclusive_group()
    step.add_argument("-c", "--compile", action="store_true", help="compile only")
    step.add_argument("-s", "--sim", action="store_true", help="simulate only: run the last compile again")
    step.add_argument("-l", "--lint", action="store_true", help="check the code only (Verilator -Wall)")
    p.add_argument("-w", "--waves", action="store_true", help="write a waveform (your code needs no $dumpfile)")
    p.add_argument("-o", "--open", action="store_true", help="open the waveform (-w, -a) or the coverage page (-C) after the run")
    p.add_argument("--top", metavar="NAME", help="top module (default: found automatically)")
    p.add_argument("-D", action="append", default=[], metavar="NAME[=VAL]", help="define a macro")
    p.add_argument("-I", action="append", default=[], metavar="DIR", help="include folder (also +incdir+DIR)")
    p.add_argument("-f", action="append", default=[], metavar="LIST", help="read files and options from a file list")
    if name != "vrun":
        p.add_argument("-C", "--cov", action="store_true", help="code + functional coverage, with a report")
        p.add_argument("-a", "--assertions", action="store_true",
                       help="waveform with a PASS / FAIL / INACTIVE row for every assertion, and a table")
        p.add_argument("-t", "--test", metavar="NAME", help="UVM test (same as +UVM_TESTNAME=NAME)")
        p.add_argument("-v", "--verbosity", metavar="LEVEL", help="UVM messages: LOW, MEDIUM, HIGH, FULL, DEBUG")
        p.add_argument("--seed", type=int, metavar="N", help="random seed (default: 1)")
        p.add_argument("--timescale", metavar="U/P", help="time unit and precision of files without `timescale, e.g. 1ns/1ps")
        p.add_argument("--cflags", action="append", metavar="=OPTIONS", help="options for the C files, e.g. --cflags=-DFAST")
        p.add_argument("--verilator", action="append", metavar="=OPTION", help="one more Verilator option, e.g. --verilator=--x-initial-edge")
        p.add_argument("--uvm", action="store_true", help="add the UVM library (automatic if a file uses UVM)")
    return p


def file_list(path, depth=0):
    """The words of a -f file list, without comments. Lists may contain -f; $NAME is replaced."""
    if depth > 20:
        raise Stop("file list %s includes itself" % path)
    if not Path(path).is_file():
        raise Stop("file list not found: %s" % path)
    text = re.sub(r"(?m)(^|\s)(//|#).*$", r"\1", re.sub(r"/\*.*?\*/", " ", read(path), flags=re.S))
    words = [os.path.expandvars(w.replace('"', "")) for w in re.findall(r'(?:"[^"]*"|[^\s"])+', text)]
    out = []
    while words:
        w = words.pop(0)
        if w == "-f":
            if not words:
                raise Stop("%s: -f without a file name" % path)
            out += file_list(words.pop(0), depth + 1)
        else:
            out.append(w)
    return out


def options(name, argv):
    p = parser(name)
    a = p.parse_intermixed_args(argv)
    for item in a.f:
        more = p.parse_intermixed_args(file_list(item))
        a.items += more.items
        a.D += more.D
        a.I += more.I
        a.top = a.top or more.top
    a.name, a.files, a.plus, a.defs, a.inc = name, [], [], list(a.D), list(a.I)
    for x in a.items:
        if x.startswith("+incdir+"):
            a.inc += [d for d in x[8:].split("+") if d]
        elif x.startswith("+define+"):
            a.defs += [d for d in x[8:].split("+") if d]
        elif x.startswith("+"):
            a.plus.append(x)
        elif Path(x).is_dir():
            if a.files and isinstance(a.files[-1], list):       # folders next to each other are sorted together
                a.files[-1].append(x)
            else:
                a.files.append([x])
            a.inc.append(str(Path(x)))
        elif Path(x).is_file():
            a.files.append(Path(x))
        else:
            raise Stop("file not found: %s" % x)
    a.files = list(dict.fromkeys(f for x in a.files for f in (folder_files(*x) if isinstance(x, list) else [x])))
    if not a.files:
        raise Stop("give at least one source file, or . for all files of this folder (see: %s --help)" % name)
    for d in a.inc:
        if not Path(d).is_dir():
            raise Stop("include folder not found: %s" % d)
    a.csrc = [f for f in a.files if f.suffix in C_FILES]
    a.src = [f for f in a.files if f.suffix not in C_FILES]
    if not a.src:
        raise Stop("no Verilog or SystemVerilog file was given")
    a.inc = list(dict.fromkeys(a.inc + [str(f.parent) for f in a.src]))
    a.shown = " ".join('"%s"' % x if " " in x else x for x in (f.as_posix() for f in a.files))
    a.stem = a.src[0].stem
    a.log = a.stem + ".log"
    for old in ("cov", "uvm", "assertions", "timescale", "cflags", "verilator"):
        setattr(a, old, getattr(a, old, False))
    if name == "vrun":
        if a.csrc:
            raise Stop("C files need svrun")
        return a
    text = "\n".join(no_comments(read(f)) for f in a.src)
    a.uvm = a.uvm or name == "uvmrun" or bool(re.search(r"\buvm_pkg\b|uvm_macros|\bextends\s+uvm_", text))
    if a.test:
        a.plus.append("+UVM_TESTNAME=" + a.test)
    if a.verbosity:
        level = a.verbosity.upper().replace("UVM_", "")
        if level not in ("NONE", "LOW", "MEDIUM", "HIGH", "FULL", "DEBUG"):
            raise Stop("--verbosity: use LOW, MEDIUM, HIGH, FULL or DEBUG")
        a.plus.append("+UVM_VERBOSITY=UVM_" + level)
    if (a.test or a.verbosity) and not a.uvm:
        raise Stop("--test and --verbosity are for UVM files; none of these files uses UVM")
    if a.assertions and a.cov:
        raise Stop("give -a (assertions) or -C (coverage), not both")
    if a.assertions and not coverage_page_tool():
        raise Stop("-a needs the ovf_cov folder of this flow; it is not installed")
    if a.seed is not None:
        if a.seed < 1 or a.seed > 0x7fffffff:
            raise Stop("--seed: give a number from 1 to 2147483647")
        a.plus.append("+verilator+seed+%d" % a.seed)
    return a


def lint(a):
    cmd = [tool("verilator"), "--lint-only", "-Wall", "--timing"] + ["-D" + d for d in a.defs] + ["+incdir+" + i for i in a.inc]
    if a.uvm:
        u = uvm_home()
        cmd += ["+define+UVM_NO_DPI", "--timescale", "1ns/1ps", "+incdir+" + u, "-Wno-lint", "-Wno-style", u + "/uvm_pkg.sv"]
    if a.top:
        cmd += ["--top-module", a.top]
    say("== %s: checking %s" % (a.name, a.shown))
    if stream(cmd + a.src, env=verilator_env()) == 0:
        say("LINT PASSED: no warnings or errors")
        return OK
    say("LINT FAILED: fix the %Warning/%Error lines above (file:line:column)")
    return FAILED


def uvm_home():
    u = os.environ.get("UVM_HOME", "").replace("\\", "/").rstrip("/")
    if not Path(u, "uvm_pkg.sv").is_file() or not u:
        raise Stop("UVM_HOME is not set to the UVM library. Windows: use the Verification Terminal. Ubuntu: open a new terminal.")
    return u


def wave_plan(a, build):
    """(file name of the waveform, extra source file that writes it or None)"""
    text = "" if a.assertions else "\n".join(no_comments(read(f)) for f in a.src + includes_of(a.src, a.inc))
    named = re.search(r'\$dumpfile\s*\(\s*"([^"]+)"', text)
    if "$dumpfile" in text or "$dumpvars" in text:
        return (named.group(1) if named else None), None
    top = a.top or top_module(a.src)
    if a.name != "vrun" and not top:
        raise Stop("the top module is not clear: add --top NAME")
    extra, name = build / "flow_waves.sv", a.stem + ("_assert.vcd" if a.assertions else ".vcd")
    dumped = (build / "raw.vcd").as_posix() if a.assertions else name
    body = "// written by %s -w\nmodule flow_waves;\n  initial begin $dumpfile(\"%s\"); $dumpvars; end\nendmodule\n" % (a.name, dumped)
    if a.name != "vrun":
        body += "bind %s flow_waves flow_waves_i();\n" % top
    if not extra.is_file() or read(extra) != body:
        extra.write_bytes(body.encode())
    return name, extra


def checksum(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return "missing"


class Build:
    """A build folder and the note about what is in it (flow_state.json). No note = no usable program."""

    def __init__(self, a, folder):
        self.a, self.folder, self.note = a, folder, folder / "flow_state.json"
        if a.sim and not self.note.is_file():
            raise Stop("Not compiled yet, or the last compile failed: run  %s %s%s  first"
                       % (a.name, a.shown, " -a" if a.assertions else " -w" if a.waves else " -C" if a.cov else ""), FAILED)
        folder.mkdir(parents=True, exist_ok=True)

    def load(self):
        try:
            state = json.loads(self.note.read_text(encoding="utf-8"))
            return state if isinstance(state, dict) and isinstance(state.get("files"), dict) else {}
        except (OSError, ValueError):
            return {}

    def changed(self, key):
        """What is different from the compiled program: a file name, 'the options', or '' (nothing)."""
        state = self.load()
        if state.get("key") != key:
            return "the file list or the options"
        return next((f for f, s in state["files"].items() if checksum(f) != s), "")

    def begin(self):
        self.note.unlink(missing_ok=True)

    def done(self, key, files, started):
        """Remember the files. One that was saved while the compile ran counts as changed."""
        def state(f):
            try:
                return "edited during the compile" if os.stat(f).st_mtime_ns > started else checksum(f)
            except OSError:
                return "missing"
        self.note.write_text(json.dumps({"key": key, "files": {str(f): state(f) for f in files}}), encoding="utf-8")


def clock(folder):
    """Now, by the clock of the disk that has the files."""
    mark = folder / "flow_clock"
    mark.write_bytes(b"")
    return os.stat(mark).st_mtime_ns


def verilator_inputs(record, folder):
    """Source files that Verilator read, from its own record; not the files that a build writes itself."""
    names = re.findall(r'^S .*"(.*)"$', read(record), re.M) if record.is_file() else []
    own = folder.resolve()
    return [n for n in names if Path(n).suffix.lower() not in (".exe", "") and not Path(n).name.startswith("verilator_bin")
            and own not in Path(n).resolve().parents]


def compile_failed(txt, csrc=()):
    lines = [l for l in read(txt).splitlines() if re.search(r"%Error|%Warning|error:|^uvmfast:|undefined reference", l)]
    say("\n".join(lines[:30] or read(txt).splitlines()[-30:]))
    if csrc and "undefined reference" in read(txt):
        say('Hint: C files are compiled as C++. Write  extern "C"  before each function that SystemVerilog imports:\n'
            '  #ifdef __cplusplus\n  extern "C"\n  #endif\n  int my_function(int x) { ... }')
    say("COMPILE FAILED (full output: %s)" % Path(txt).as_posix())
    return FAILED


def with_results(a, folder, files):
    """Copies of the source files in which every assertion has a result signal; (files, include folders) for Verilator."""
    p = subprocess.run([sys.executable, str(coverage_page_tool()), "prepare", "--results", "--no-fsm", "--lines", "--out", (folder / "src").as_posix(),
                        *files, *("+incdir+" + Path(i).as_posix() for i in a.inc)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    lines = p.stdout.decode("utf-8", "surrogateescape").split("\n")
    if p.returncode:
        raise Stop("the assertions could not be prepared:\n" + p.stderr.decode("utf-8", "replace"), FAILED)
    lines = [l.strip("\r") for l in lines if l.strip()]
    return [l for l in lines if not l.startswith("+")], [l for l in lines if l.startswith("+")]


def verilator_compile(a, build, name, extra, txt):
    u = uvm_home() if a.uvm else ""
    args = ["-D" + d for d in a.defs] + ["+incdir+" + Path(i).as_posix() for i in a.inc]
    src = [f.as_posix() for f in a.src]
    if a.assertions:
        src, folders = with_results(a, build.folder, src)
        args = ["-D" + d for d in a.defs] + folders
    args += a.verilator or []
    src += [f.as_posix() for f in a.csrc] + ([extra.as_posix()] if extra else [])
    if a.top:
        args += ["--top-module", a.top]
    fast = Path(u, "../../uvm_fast/uvmfast.py")
    use_fast = a.uvm and os.environ.get("SVRUN_FAST", "1") != "0" and fast.is_file()
    if a.uvm:
        args += ["--timescale", "1ns/1ps"] + (["+define+UVM_NO_DPI"] if WIN else ["--vpi"])
        src += [] if WIN else [u + "/dpi/uvm_dpi.cc"]
    elif a.timescale:
        args += ["--timescale", a.timescale]
    full = build.folder.resolve().as_posix()
    if not use_fast and re.search(r"\s", full):
        raise Stop("the C++ build (GNU make) does not work in a folder with a space in its name: %s\n"
                   "Rename the folder or file, for example my_lab instead of 'my lab'." % full)
    say("== %s: compiling %s -> %s/" % (a.name, a.shown, build.folder.as_posix()))
    if use_fast:
        cmd = [sys.executable, fast.resolve(), "--out", build.folder.as_posix(), "--name", "sim"]
        cmd += (["--waves", "vcd"] if a.waves else []) + (["--cov"] if a.cov or a.assertions else [])
        args = [x for x in args if x != "--top-module"]
        if a.top:
            args.remove(a.top)
            cmd += ["--top", a.top]
        code = stream(cmd + args + src, log=txt, quiet=True)
        record = build.folder / "cpp" / "Vsim__verFiles.dat"
    else:
        if a.uvm:
            say("   (plain UVM build: this takes several minutes)")
            args += ["+incdir+" + u, "-Wno-lint", "-Wno-style"]
            src = [u + "/uvm_pkg.sv"] + src
        cmd = [tool("verilator"), "--binary", "--timing", "--assert", "-Wno-fatal", "-j", "1", "--no-skip-identical",
               "--prefix", "Vsim", "--Mdir", build.folder.as_posix(), "-o", "sim",
               "-MAKEFLAGS", "OPT_FAST=-O1 OPT_SLOW=-O1 OPT_GLOBAL=-O1"]
        cmd += (["--trace"] if a.waves else []) + (["--coverage"] if a.cov or a.assertions else [])
        cmd += [x for c in a.cflags or [] for x in ("-CFLAGS", c)]
        code = stream(cmd + args + src, log=txt, quiet=True, env=verilator_env())
        record = build.folder / "Vsim__verFiles.dat"
    if code != 0 or not (build.folder / name).is_file():
        return None
    warnings = [l for l in read(txt).splitlines() if l.startswith("%Warning")]
    if warnings:
        say("\n".join(warnings[:20]))
    return verilator_inputs(record, build.folder) + [str(f) for f in a.files + includes_of(a.src, a.inc)]


def icarus_compile(a, build, name, extra, txt):
    say("== vrun: compiling %s -> %s" % (a.shown, name))
    cmd = [tool("iverilog"), "-g2012"] + ["-D" + d for d in a.defs]
    for i in a.inc:
        cmd += ["-I", i]
    if a.top:
        cmd += ["-s", a.top] + (["-s", "flow_waves"] if extra else [])
    code = stream(cmd + ["-o", name] + a.src + ([extra] if extra else []), log=txt)
    return None if code else [str(f) for f in a.src + includes_of(a.src, a.inc)]


def verdict(text, code):
    """Why a simulation failed, or '' if it did not. The text is the complete simulation output."""
    count = {}
    for kind, n in re.findall(r"^UVM_(ERROR|FATAL)\s*:\s*(\d+)\s*$", text, re.M):
        count[kind] = int(n)                                    # the last summary counts
    if not count:                                               # no summary: count the messages
        for kind in re.findall(r"^UVM_(ERROR|FATAL)\s.*@\s*[\d.]+", text, re.M):
            count[kind] = count.get(kind, 0) + 1
    bad = ["%d UVM_%s" % (n, k) for k, n in sorted(count.items()) if n]
    if bad:
        return " and ".join(bad)
    if re.search(r"Assertion failed|%Error|^(ERROR|FATAL): \S+:\d+:", text, re.M):
        return "an error or a failed assertion (see above)"
    if code:
        return "the simulation ended with exit code %d" % code
    for line in text.splitlines():
        if re.search(r"\bFAIL(ED|URE)?\b", line) and not line.startswith("ovf_assert FAIL") and not re.search(
                r"\b(0|no|NO|No|zero|without)\s+(\w+\s+)?FAIL|\bFAIL(ED|URE)?S?\s*[:=]\s*0+\b", line):
            return "the testbench printed: %s" % line.strip()[:100]
    return ""


def coverage_report(a, dat):
    vc = tool("verilator_coverage")
    report, annot, page = Path(a.stem + "_cov_report.txt"), a.stem + "_cov_annot", a.stem + "_cov_html"
    full = dat.with_name(a.stem + ".all.tmp")
    os.replace(dat, full)                   # leave out Verilator's own package and the waveform helper
    dat.write_bytes(b"".join(l for l in full.read_bytes().splitlines(True)
                             if b"verilated_std.sv" not in l and b"flow_waves.sv" not in l))
    full.unlink()
    if stream([vc, "--report", "summary,hier", dat], log=report, quiet=True):
        say("The coverage report could not be made (see %s)" % report)
        return FAILED
    say(read(report).split("Hierarchy")[0].rstrip())
    say("Coverage report: %s" % report)
    if stream([vc, "--annotate", annot, dat], log=os.devnull, quiet=True) == 0:
        say("Annotated sources: %s/ (lines marked %%00 were never hit)" % annot)
    ovf = coverage_page_tool()
    if ovf and stream([sys.executable, ovf, "html", "-o", page, dat], log=os.devnull, quiet=True) == 0:
        say("Coverage page: %s/index.html" % page)
        if a.open:
            open_file(Path(page, "index.html"))
    return OK


def assertion_report(a, dat, listing):
    """The table with PASS, FAIL and NOT TRIGGERED."""
    p = subprocess.run([sys.executable, str(coverage_page_tool()), "assert", "--logs", ".", "--sva", str(listing), str(dat)],
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    say(p.stdout.decode("utf-8", "replace").replace("\r\n", "\n").rstrip())
    try:
        without = [e for e in json.loads(Path(listing).read_text(encoding="utf-8")) if not e.get("signal")]
    except (OSError, ValueError):
        without = []
    if without:
        say("No row in the waveform for:")
    for e in without:
        say("  %s:%s %s   (%s)" % (e["file"], e["line"], e["name"], e.get("why") or e.get("no_row") or "it is not in a module or interface"))


def result_lines(a, folder, wave):
    """The waveform with the results as lines: PASS high, FAIL low, INACTIVE in the middle. True if there is one."""
    raw = folder / "raw.vcd"
    if not raw.is_file():
        return False
    code = stream([sys.executable, str(coverage_page_tool().with_name("ovf_wave.py")), "rows", raw, "--list", folder / "src" / "ovf_assert.json",
                   "--rows", folder / "rows.json", "-o", wave])
    raw.unlink()
    return code == 0


def open_assertions(a, wave, rows):
    if a.open:
        cmd = [sys.executable, str(coverage_page_tool().with_name("ovf_wave.py")), "view", wave, "--rows", rows, "--log", a.log]
        stream(cmd + (["--no-open"] if os.environ.get("FLOW_NO_OPEN") else []))


def run_files(name, argv):
    a = options(name, argv)
    if a.lint:
        return lint(a)
    a.waves = a.waves or a.assertions
    return build_and_run(a, name)


def build_and_run(a, name):
    icarus = name == "vrun"
    base = Path("svrun_" + a.stem)
    if icarus:
        base = Path("vrun_" + a.stem)
    folder = base / ("assert" if a.assertions else "waves_cov" if a.waves and a.cov else "waves" if a.waves else "cov" if a.cov else "run")
    build = Build(a, folder)
    program = a.stem + ".out" if icarus else "sim" + EXE
    where = Path(program) if icarus else folder / program
    txt = folder / "build.txt" if icarus else Path("svrun_%s.build.txt" % a.stem)
    wave, extra = wave_plan(a, folder) if a.waves else (None, None)
    key = [name if icarus else "verilator", a.uvm, a.waves, a.assertions, os.environ.get("SVRUN_FAST", "1"), a.top, a.defs, a.inc, [str(f) for f in a.files]] + ([a.timescale] if a.timescale else []) + (a.cflags or []) + (a.verilator or [])
    if a.assertions and coverage_page_tool():             # rows made by an older version of the flow are made again
        key.append(checksum(coverage_page_tool().with_name("ovf_prepare.py")))
    changed = build.changed(key) if where.is_file() else "no program"
    if icarus and changed == "" and build.load().get("program") != checksum(where):
        changed = "the program (another vrun wrote %s)" % program
    old = ""
    if a.sim:
        if changed == "no program":
            raise Stop("Not compiled yet: run  %s %s  first" % (name, a.shown), FAILED)
        if changed:
            old = "%s changed after the last compile" % changed
            say("NOTE: %s. This runs the OLD program; leave out -s to compile the new code." % old)
    elif changed:
        started = clock(folder)
        build.begin()
        files = (icarus_compile if icarus else verilator_compile)(a, build, program, extra, txt)
        if files is None:
            if icarus:
                say("COMPILE FAILED (see errors above)")
                return FAILED
            if a.assertions:                # the original files show whether the code or the added signals are the problem
                first = next((l for l in read(txt).splitlines() if re.search(r"%Error|error:", l)), "see the build log")
                a.assertions = False
                code = build_and_run(a, name)
                if (base / "waves" / "flow_state.json").is_file():
                    say("NOTE: no assertion rows; they could not be added to this code (your code is not the problem):\n  " + first)
                return code
            return compile_failed(txt, a.csrc)
        build.done(key, list(dict.fromkeys(files)), started)
        if icarus:
            build.note.write_text(json.dumps(dict(build.load(), program=checksum(where))), encoding="utf-8")
        say("COMPILE PASSED: %s" % where.as_posix())
    else:
        say("COMPILE PASSED: nothing changed since the last compile (%s)" % where.as_posix())
    if a.compile:
        say("Next: %s %s -s   (simulate without compiling again)" % (name, a.shown))
        return OK

    dat = folder / (a.stem + ".dat") if a.assertions else Path(a.stem + ".coverage.dat")
    if a.cov or a.assertions:
        dat.unlink(missing_ok=True)         # never report the coverage of an earlier run
    if a.assertions:
        (folder / "raw.vcd").unlink(missing_ok=True)
    before = os.stat(wave).st_mtime_ns if wave and Path(wave).is_file() else 0
    cmd = [tool("vvp"), "-n", program] if icarus else [where.resolve()]
    cmd += a.plus + (["+verilator+coverage+file+" + dat.as_posix()] if a.cov or a.assertions else [])
    cmd += ["+verilator+error+limit+10000"] if a.assertions else []     # go on after a failed assertion
    say("== %s: simulating (log: %s)" % (name, a.log))
    say(RULE)
    code = stream(cmd, log=a.log)
    say(RULE)
    text = read(a.log)
    if not any(l.strip() and not re.match(r"- (S i m u l a t i o n|Verilator:)", l) for l in text.splitlines()):
        say("NOTHING WAS PRINTED: %s has no testbench code that prints (no initial block with $display)." % a.shown)
        say("  A design file alone does nothing by itself. Choose your testbench file,")
        say("  or give design + testbench together:  %s counter.sv counter_tb.sv" % name)
    why = verdict(text, code)
    if a.waves:
        if (result_lines(a, folder, wave) if a.assertions else wave and Path(wave).is_file() and os.stat(wave).st_mtime_ns != before):
            say("Waveform: %s%s" % (wave, "" if a.open else "   (open it: %s)" % ("the same command with -o" if a.assertions else "surfer " + wave)))
            if a.assertions:
                open_assertions(a, wave, folder / "rows.json")
            elif a.open:
                open_file(wave)
        else:
            say("No new waveform was written%s" % ("" if wave else ": check the $dumpfile line of your code"))
    if a.assertions:
        if dat.is_file():
            assertion_report(a, dat, folder / "src" / "ovf_assert.json")
        else:
            say("No assertion table: it is written only when the simulation ends normally ($finish).")
    if a.cov:
        if dat.is_file():
            if coverage_report(a, dat) and not why:
                why = "the coverage report could not be made"
        else:
            say("No coverage was saved: Verilator writes it only when the simulation ends normally ($finish).")
    tail = "   (OLD program: %s)" % old if old else ""
    if why:
        say("RESULT: FAIL - %s%s" % (why, tail))
        return FAILED
    say("RESULT: run finished without errors (exit 0)%s" % tail)
    return OK


# ---------------------------------------------------------------- flow: projects with a Makefile
FLOW_HELP = """flow - the everyday steps of a project with a Makefile. Start it in the project folder or in its sim folder.

  flow                  show this project: its tests and what you can do
  flow run [TEST]       compile what changed and run one test   (labs: flow run 2)
  flow wave [TEST]      run one test with a waveform and open it
  flow assert [TEST]    run one test, open the waveform with PASS / FAIL / INACTIVE of every property, print a table
  flow all              run all tests, print PASS / FAIL
  flow cov              run all tests with coverage and print the report
  flow open             open the coverage page in the browser
  flow lint             check the code
  flow synth            synthesis (Yosys)
  flow clean            delete the generated files of this project
  flow NAME             any other target of the Makefile

  --seed N    random seed (run, wave)          -v LEVEL    UVM messages: LOW, MEDIUM, HIGH (run, wave)
  -n          only show the make commands      NAME=VALUE  passed to make, e.g. PLUSARGS="+N=500"
  --no-open   assert: do not open the waveform
"""


class Project:
    """What the Makefile offers. The Makefile is only read here; make does the work."""

    def __init__(self):
        self.dir = next((d for d in (Path("."), Path("sim"), Path("simdir")) if (d / "Makefile").is_file()), None)
        if self.dir is None:
            raise Stop("no Makefile here (looked in ., sim/ and simdir/). For single files use vrun, svrun or uvmrun.")
        text = re.sub(r"\\\r?\n", " ", read(self.dir / "Makefile"))
        self.targets = []
        for names in re.findall(r"^([A-Za-z_][\w%. -]*?)\s*:(?!=)", text, re.M):
            self.targets += [n for n in names.split() if n not in self.targets]
        m = re.search(r"^TESTS\s*[:?]?=\s*([^#\n]*)", text, re.M)
        self.tests = m.group(1).split() if m and "$" not in m.group(1) else []
        have = self.targets.__contains__
        if have("run") and have("regress") and have("waves"):
            self.kind = "template"              # sv and uvm templates
        elif have("TC%"):
            self.kind = "simple"
        elif have("sim") and have("synth"):
            self.kind, self.tests = "design", []
        else:
            self.kind = "lab"
            numbered = [(int(n or 0) + 1, "run_test" + n) for n in
                        (t[8:] for t in self.targets if re.fullmatch(r"run_test\d*", t))]
            numbered = sorted(numbered) or sorted((int(t[2:]), t) for t in self.targets if re.fullmatch(r"TC\d+", t))
            numbered = numbered or list(enumerate((t for t in self.targets if re.fullmatch(r"run_\w+", t)), 1))
            self.tests = [t for _, t in numbered]
            self.number = {str(n): t for n, t in numbered}

    def test(self, name):
        """The test to run; a wrong name is an error here, not a simulation that does nothing."""
        if self.kind == "design":
            if name:
                raise Stop("this design project has one simulation; use: flow run")
            return ""
        if self.kind == "lab" and name:
            name = self.number.get(name, name)
        if not name:
            if not self.tests:
                raise Stop("this Makefile names no tests; its targets: %s" % " ".join(self.targets))
            return self.tests[0]
        if self.tests and name not in self.tests and name not in (self.targets if self.kind == "lab" else ()):
            raise Stop("no test '%s'. Tests: %s" % (name, " ".join(self.tests)))
        return name

    def need(self, *names):
        """The first of these targets that exists."""
        found = next((n for n in names if n in self.targets), None)
        if not found:
            raise Stop("this Makefile has no '%s'. Its targets: %s" % (names[0], " ".join(t for t in self.targets if "%" not in t)))
        return found


def flow_steps(p, what, test, extra):
    """The make commands for one step: a list of argument lists."""
    if what in ("run", "wave"):
        t = p.test(test)
        if p.kind == "template":
            run = ["run", "TEST=" + t] + extra
            return [run] if what == "run" else [run + ["WAVES=1"], ["waves", "TEST=" + t]]
        if p.kind == "simple":
            return [[t] + extra + (["WAVES=1"] if what == "wave" else [])]
        if p.kind == "design":
            return [[p.need("waves") if what == "wave" else "sim"] + extra]
        if what == "run":
            return [[t] + extra]
        n = next((k for k, v in p.number.items() if v == t), "1")
        if "view_wave" + n in p.targets:
            return [[t] + extra, ["view_wave" + n]]
        return [[t] + extra, [p.need("view_wave")] + (["WAVE=wave_file%s.vcd" % n] if t.startswith("TC") else [])]
    if what == "all":
        if p.kind == "design":
            return [["sim"] + extra]
        full = sorted((t for t in p.targets if re.fullmatch(r"regress_\d+", t)), key=len, reverse=True)
        return [[p.need("regress", *full, "run_test")] + extra]
    if what == "cov":
        if p.kind == "simple":
            return [["regress"] + extra, ["covtxt"], ["covhtml"]]
        if p.kind == "template":            # the uvm template runs the tests itself
            return ([] if "cov_run" in p.targets else [["regress"] + extra]) + [["cov"] + extra, ["covhtml"]]
        if p.kind == "design":
            return [[p.need("cov")] + extra]
        if not any(re.match(r"regress|cov", t) for t in p.targets) or "coverage" not in read(p.dir / "Makefile"):
            raise Stop("this Makefile makes no coverage")
        return flow_steps(p, "all", "", extra)  # labs: their regress ends with the report
    if what == "open":
        return [[p.need("covopen", *(["cov", "covhtml"] if p.kind == "lab" else ["open_report"]))]]
    return [[p.need(what)] + extra]


def recipe_commands(p, goal):
    """The shell commands 'make <goal>' would run, each as a list of words. Nothing is run: the Makefile is read with the
    word make in place of $(MAKE), because make runs such lines even with -n."""
    text = re.sub(r"\$[({]MAKE[)}]", "make", read(p.dir / "Makefile"))
    r = subprocess.run([tool("make"), "--no-print-directory", "-C", str(p.dir), "-f", "-", "-n", "-B"] + goal, input=text.encode("utf-8"),
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    commands, values = [], {}                   # values: s=1 of the recipe, used later as $s
    for line in re.sub(r"\\\r?\n", " ", r.stdout.decode("utf-8", "replace")).splitlines():
        lex = shlex.shlex(line, posix=True, punctuation_chars=";|&<>")
        lex.whitespace_split, lex.commenters = True, ""
        try:
            words = list(lex)
        except ValueError:                      # one line of a quoted text
            continue
        command, skip = [], False
        for w in words + [";"]:
            if set(w) <= set(";|&"):
                while command and re.match(r"\w+=", command[0]):
                    left, _, right = command.pop(0).partition("=")
                    values.setdefault(left, right)
                if command and command[0] not in ("echo", "printf", "if", "then", "else", "fi", "[", "test"):
                    known = [re.sub(r"\$\{?(\w+)\}?", lambda m: values.get(m.group(1), m.group()), x) for x in command]
                    commands.append([x for x in known if not re.match(r"\+.*(\$|=$|\+$)", x) and not re.match(r"\+verilator\+seed\+\D", x)])
                command, skip = [], False
            elif set(w) <= set("<>&"):
                if command and command[-1].isdigit():           # 2>file
                    command.pop()
                skip = True
            elif not skip:
                command.append(w)
    return commands


def assert_command(p, test, extra):
    """(command name, arguments) of svrun / uvmrun -a with the files, options and test of this Makefile."""
    is_compiler = lambda c: any(re.fullmatch(r"verilator(_bin)?(\.exe)?|uvmfast\.py", re.split(r"[\\/]", w)[-1]) for w in c)
    todo, seen, build, plus = [flow_steps(p, "run", test, extra)[0]], [], None, None
    todo += [[t] + extra for t in ("build", "sv_cmp", "compile", "comp", "cmp") if t in p.targets]
    icarus = False
    while todo and (build is None or plus is None):
        goal = todo.pop(0)
        if goal in seen or len(seen) > 12:
            continue
        seen.append(goal)
        inner = []
        for c in recipe_commands(p, goal):
            if is_compiler(c):
                build = build or c
            elif c[0] == "make":
                inner.append([w for w in c[1:] if not w.startswith("-")] + extra)
            elif c[0] == "iverilog":
                icarus = True
            elif plus is None and any(re.match(r"\+[A-Za-z_]", w) for w in c[1:]) and c[0] not in ("grep", "sed", "awk", "test", "["):
                plus = [w for w in c[1:] if re.match(r"\+[A-Za-z_]", w) and not re.match(r"\+(verilator\+(coverage|error)|WAVE|DUMP|FSDB)", w, re.I)]
        todo = [g for g in inner if g] + todo
    if build is None:
        raise Stop("this project is compiled with Icarus Verilog, which does not check properties; use a SystemVerilog project"
                   if icarus else "no Verilator command found in this Makefile; use: svrun FILES -a -o")
    files, args, flags, more, uvm, words = [], [], [], [], False, list(build)
    value = lambda: words.pop(0) if words else ""
    while words:
        w = words.pop(0)
        name = re.split(r"[\\/]", w)[-1]
        if w in ("--top-module", "--top", "-top"):
            args += ["--top", value()]
        elif w in ("--timescale", "-timescale"):
            args += ["--timescale", value()]
        elif w in ("-f", "-F"):
            args += ["-f", value()]
        elif w in ("-y", "-I"):
            args += ["-I", value()]
        elif re.fullmatch(r"--x-[a-z-]+", w):                   # they can change the result of a test
            more += ["--verilator=" + w] + (["--verilator=" + value()] if w in ("--x-assign", "--x-initial") else [])
        elif w == "-CFLAGS":
            flags += ["--cflags=" + value()]
        elif w in ("-LDFLAGS", "-MAKEFLAGS", "--Mdir", "-Mdir", "-o", "--out", "--opt", "--jobs", "-j", "--name", "--prefix"):
            value()
        elif w.startswith("+incdir+"):
            for d in w[8:].split("+"):
                if (p.dir / d / "uvm_pkg.sv").is_file():
                    uvm = True
                elif d:
                    args += ["-I", d]
        elif w.startswith("+define+"):
            args += [x for d in w[8:].split("+") if d and d != "UVM_NO_DPI" for x in ("-D", d)]
        elif re.match(r"-[DI]\w", w):
            args += [w[:2], w[2:]] if w != "-DUVM_NO_DPI" else []
        elif name == "uvmfast.py" or name == "uvm_pkg.sv":
            uvm = True
        elif name in ("uvm_dpi.cc", "oss_waves.sv"):            # our own: UVM library, waveform of the Makefile
            pass
        elif re.search(r"\.(v|sv|c|cc|cpp)$", w):
            found = [w]
            if re.search(r"[*?]", w):
                found = sorted(os.path.relpath(q, str(p.dir)).replace("\\", "/") for q in glob.glob(str(p.dir / w)))
            files += found
    args = [x for i in range(0, len(args), 2) if args[i] != "-I" or (p.dir / args[i + 1]).is_dir() for x in args[i:i + 2]]
    for i, w in enumerate(plus or []):
        m = re.fullmatch(r"(\+verilator\+seed\+)(\d+)", w)
        if m and int(m.group(2)) > 0x7fffffff:                  # more than Verilator takes
            plus[i] = m.group(1) + str(int(m.group(2)) % 0x7fffffff + 1)
    return "uvmrun" if uvm else "svrun", files + args + more + (flags if any(re.search(r"\.(c|cc|cpp)$", f) for f in files) else []) + ["-a"] + (plus or [])


def flow_assert(p, test, extra, show, dry):
    name, argv = assert_command(p, test, extra)
    say("== %s %s   (in %s)" % (name, " ".join('"%s"' % w if re.search(r"\s", w) else w for w in argv), p.dir.as_posix()))
    if dry:
        return OK
    os.chdir(str(p.dir))
    for f in argv[:next((i for i, w in enumerate(argv) if w[:1] in "-+"), len(argv))]:
        if not Path(f).exists() and re.search(r"(?m)^%s\s*:" % re.escape(f), read("Makefile")):        # a source that the Makefile writes
            subprocess.call([tool("make"), "--no-print-directory", f])
    return run_files(name, argv + (["-o"] if show else []))


def flow_show(p):
    say("Project: %s   (Makefile in %s)" % (p.dir.resolve().parent.name if p.dir.resolve().name in ("sim", "simdir")
                                            else p.dir.resolve().name, p.dir.resolve().as_posix()))
    if p.kind == "lab":
        say("Tests:   %s" % ("  ".join("%s = %s" % (n, t) for n, t in p.number.items()) or "(no numbered tests)"))
    elif p.tests:
        say("Tests:   %s" % "  ".join(p.tests))
    say("Targets: %s" % " ".join(t for t in p.targets if "%" not in t))
    say("")
    say(FLOW_HELP.split("\n\n")[1])
    say("\nAll options: flow --help")
    return OK


def run_flow(argv):
    if argv and argv[0] in ("-h", "--help", "help"):
        say(FLOW_HELP)
        return OK
    ap = argparse.ArgumentParser(prog="flow", add_help=False, allow_abbrev=False)
    ap.add_argument("words", nargs="*")
    ap.add_argument("--seed", type=int)
    ap.add_argument("-v", "--verbosity")
    ap.add_argument("-n", "--dry-run", action="store_true")
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_intermixed_args(argv)
    extra = [w for w in a.words if re.match(r"[A-Za-z_]\w*=", w)]
    words = [w for w in a.words if w not in extra]
    p = Project()
    if not words:
        return flow_show(p)
    what, rest = words[0], words[1:]
    if len(rest) > (1 if what in ("run", "wave", "assert") else 0):
        raise Stop("too many words: %s (see: flow --help)" % " ".join(rest))
    if (a.seed is not None or a.verbosity) and (what not in ("run", "wave", "assert") or p.kind in ("simple", "design")):
        raise Stop("--seed and -v work with 'flow run' and 'flow wave' of SystemVerilog and UVM projects")
    if a.seed is not None:
        text = read(p.dir / "Makefile")
        known = set(re.findall(r"^(SEED\d*)\s*[:?]?=", text, re.M)) | set(re.findall(r"\$\((SEED)\)", text))
        t = p.test(rest[0] if rest else "")
        number = next((k for k, v in getattr(p, "number", {}).items() if v == t), "")
        setting = next((n for n in ("SEED", "SEED" + number) if n in known), None)
        if not setting:
            raise Stop("this Makefile has no SEED setting")
        extra.append("%s=%d" % (setting, a.seed))
    if a.verbosity:
        if not re.search(r"^VERBOSITY\s*\??=", read(p.dir / "Makefile"), re.M):
            raise Stop("this Makefile has no VERBOSITY setting")
        extra.append("VERBOSITY=UVM_" + a.verbosity.upper().replace("UVM_", ""))
    if what == "assert" and "assert" not in p.targets:
        return flow_assert(p, rest[0] if rest else "", extra, not a.no_open, a.dry_run)
    make = tool("make")
    for step in flow_steps(p, what, rest[0] if rest else "", extra):
        say("== make %s" % " ".join('"%s"' % s if " " in s else s for s in step))
        if a.dry_run:
            continue
        code = subprocess.call([make, "--no-print-directory", "-C", str(p.dir)] + step)
        if code:
            if what == "wave" and step[0] != "waves" and not step[0].startswith("view_wave"):
                say("flow: the test failed (see above). If a waveform was written, open it with: make -C %s %s"
                    % (p.dir.as_posix(), "waves" if p.kind == "template" else "help"))
            return FAILED
    if a.dry_run:
        return OK
    if what == "wave" and p.kind == "simple":
        if (p.dir / "waves.vcd").is_file():
            open_file(p.dir / "waves.vcd")
        else:
            say("No waves.vcd was written.")
            return FAILED
    return OK


def main(name, argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if name == "flow":
            return run_flow(argv)
        if not argv:
            say(parser(name).format_help())
            return USAGE
        return run_files(name, argv)
    except Stop as e:
        say("%s: %s" % (name, e))
        return e.code
    except KeyboardInterrupt:
        say("\n%s: stopped" % name)
        return STOPPED
    except Closed:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())      # or Python complains when it ends
        return FAILED
    except OSError as e:                        # e.g. a file that is open in another program, a full disk
        say("%s: %s" % (name, e))
        return FAILED
