#!/usr/bin/env python3
"""uvmfast.py - quick UVM compile with Verilator (Windows bundle and Ubuntu, same file).

  python3 uvmfast.py --top tb_top --out obj_fast/run [options] <Verilator arguments and source files>
  python3 uvmfast.py --prepare           compile the UVM library now (the Ubuntu installer does this once)
  python3 uvmfast.py --prepare --export DIR   the same, and copy the ready files to DIR (for the Windows bundle)

Options:
  --top NAME         testbench top module (left out: Verilator finds it)
  --out DIR          build folder; the simulation program is DIR/V<top>, or DIR/NAME with --name NAME
  --waves vcd|fst    build with waveform support          --cov      build with coverage
  --jobs auto|N      C++ compile jobs (auto: from free RAM and processor)
  --opt "-O0"        C++ optimization of your own classes (-O0 compiles fastest)
  --full             keep every part of UVM and use the unchanged UVM library (slow)
  --cflags "..."  --ldflags "..."   extra options for your own C/C++ (DPI) files and the link
Everything else (+incdir+, +define+, -f, *.sv, *.v, *.vlt, *.c, *.cpp, *.a ...) is used as usual.
UVM_HOME must point to the UVM src folder; do not list uvm_pkg.sv yourself.

Why it is quicker than 'verilator --binary':
  1. the UVM library is compiled once per PC, with optimization, and shared by all projects and by the run, waves
     and coverage builds (uvmlib.py); after that only your own classes are compiled
  2. uvm_overlay/ replaces some UVM files by versions that make much less C++ (same behaviour)
  3. UVM parts your files never name (register model, its ready-made sequences, TLM2) are left out;
     if Verilator then misses something, it is repeated with the complete library
  4. simple constraints are solved inside the simulator instead of by the external program z3 (uvm_rand.inc)
The shared files are kept in ~/.cache/uvm_fast (or $UVM_FAST_CACHE). They are only a copy that can be made again.
Files that are already in the folder "shared" next to this script are used from there and not compiled.
If a project does not fit the shared library, everything is compiled for this project alone, as in earlier versions.
"""
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import uvmlib

WIN = os.name == "nt"
HERE = Path(__file__).resolve().parent
OVERLAY = (HERE / "uvm_overlay").as_posix()
READY = HERE / "shared"              # library files compiled in advance (Windows bundle)
UNIT_BYTES = 600000                  # size of one C++ file of a project
LIB_UNITS = 10                       # C++ files of the shared UVM library
UVM_UNITS, TB_UNITS = 14, 3          # if nothing is shared: C++ files for UVM, for design + testbench
LIB_OPT, RUNTIME_OPT = "-O1", "-O2"  # compiled once per PC, so optimization is worth it
SV, CC, OBJ = (".sv", ".v", ".svh", ".vh"), (".c", ".cc", ".cpp", ".cxx"), (".o", ".a", ".so", ".dll")
T0, TIMES = time.time(), []


def stop(msg):
    print("uvmfast: " + msg, flush=True)
    sys.exit(1)


def sha(*parts):
    h = hashlib.sha256()
    for p in parts:
        p = p if isinstance(p, bytes) else str(p).encode()
        h.update(b"%d:" % len(p) + p)
    return h.hexdigest()[:20]


def lap(name, t):
    TIMES.append("%s %.1f" % (name, time.time() - t))


def arguments(argv):
    o = {"top": "", "name": "", "out": "", "waves": "", "cov": False, "jobs": "auto", "opt": "-O0", "full": False, "prepare": False, "export": "", "cflags": "", "ldflags": ""}
    vl, csrc, objs, i = [], [], [], 0
    while i < len(argv):
        a = argv[i]
        i += 1
        if a in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        if a in ("--cov", "--full", "--prepare"):
            o[a[2:]] = True
        elif a.startswith("--") and a[2:] in o:
            if i >= len(argv):
                stop("%s needs a value" % a)
            o[a[2:]] = argv[i]
            i += 1
        elif a.lower().endswith(CC) and not a.startswith(("+", "-")):
            csrc.append(Path(a))
        elif a.lower().endswith(OBJ) and not a.startswith(("+", "-")):
            objs.append(Path(a).resolve().as_posix())
        else:
            vl.append(a)
    if not o["out"] and not o["prepare"]:
        stop("--out is needed (see: uvmfast.py --help)")
    if o["waves"] not in ("", "vcd", "fst"):
        stop("--waves must be vcd or fst")
    return o, vl, csrc, objs


def free_ram_gb():
    try:
        if WIN:
            class Mem(ctypes.Structure):
                _fields_ = [("n", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [(x, ctypes.c_uint64) for x in "abcdefg"]
            m = Mem(n=64)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.b / 2**30
        return int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text()).group(1)) / 2**20
    except (OSError, AttributeError):
        return 2.5


def job_count(text, header=0):
    """Number of C++ jobs. Measured: one job needs about 2.4 times the size of the compiled header in RAM."""
    if text != "auto":
        return max(1, int(text))
    each = max(0.3, header * 2.4 / 2**30)
    return max(1, min(8, (os.cpu_count() or 2) * 3 // 8, int((free_ram_gb() - 0.6) / each)))


# ------------------------------------------------------------------ which parts of UVM are used
def user_text(args, uvm):
    """Text of all files the testbench can reach: listed files, file lists, include folders, `include lines."""
    files, dirs, todo = [], [Path(".")], list(args)
    while todo:
        a = todo.pop(0)
        if a in ("-f", "-F") and todo:
            f = Path(todo.pop(0))
            if f.is_file():
                words = re.sub(r"//.*|#.*", "", f.read_text(errors="replace")).split()
                base = f.parent
                for w in words:
                    files.append(base / w)
                    if w.startswith("+incdir+"):
                        dirs += [base / d for d in w.split("+")[2:] if d]
                todo = words + todo
        elif a == "-y" and todo:
            dirs.append(Path(todo.pop(0)))
        elif a.startswith("+incdir+"):
            dirs += [Path(d) for d in a.split("+")[2:] if d]
        elif a.startswith("-I"):
            dirs.append(Path(a[2:]))
        elif a.lower().endswith(SV):
            files.append(Path(a))
            dirs.append(Path(a).parent)
    lib = os.path.normcase(os.path.abspath(uvm))        # the UVM library itself does not count as use
    dirs = [d for d in dirs if not os.path.normcase(os.path.abspath(d)).startswith(lib)]
    for d in dirs:
        if d.is_dir():
            files += [p for p in d.iterdir() if p.suffix.lower() in SV]
    seen, text = set(), []
    while files:
        f = files.pop()
        key = os.path.normcase(os.path.abspath(f))
        if key in seen or not f.is_file() or f.suffix.lower() not in SV:
            continue
        seen.add(key)
        s = f.read_text(errors="replace")
        text.append(s)
        for inc in re.findall(r'`include\s+"([^"]+)"', s):
            files += [d / inc for d in dirs + [f.parent]]
    return "\n".join(text)


def unused_parts(text, uvm):
    words, off = set(re.findall(r"\buvm_\w+", text)), []
    seqs = set()
    for p in Path(uvm, "reg", "sequences").glob("*.svh"):
        seqs |= set(re.findall(r"class (uvm_\w+)", p.read_text(errors="replace")))
    if not any(w.startswith(("uvm_reg", "uvm_mem", "uvm_vreg")) and not w.startswith("uvm_registry") for w in words):
        off.append("UVM_NO_REG")
    elif not words & seqs:
        off.append("UVM_NO_REG_SEQS")
    if not re.search(r"\buvm_(tlm_(gp|generic_payload|time|extension|phase_e|sync_e|b_|nb_\w*(transport_(fw|bw)|socket|initiator|target))"
                     r"|reg_tlm_adapter)|UVM_TLM_", text):
        off.append("UVM_NO_TLM2")
    return off


def random_cpp(root, folder):
    """Verilator's verilated_random.cpp with uvm_rand.inc added; the unchanged file if this Verilator is different"""
    src, inc = Path(root, "include", "verilated_random.cpp"), HERE / "uvm_rand.inc"
    text = src.read_text(encoding="utf-8").replace("\r\n", "\n")
    head = "bool VlRandomizer::nextRandomize(VlRNGReseeds& rngr, bool checkOnly) {\n"
    at = "    // Pinned vars make phase ordering moot; skip phased path in check-only.\n    bool result;\n"
    if not inc.is_file() or text.count(head) != 1 or text.count(at) != 1:
        return src
    text = text.replace(head, inc.read_text(encoding="utf-8") + "\n" + head).replace(at, """\
    if (!m_checkOnly && !solverSamples() && (m_randcVarNames.empty() || !hasFrozenVar())) {
        std::vector<std::vector<std::string>> layers;
        const auto frozen = [this](const std::string& n, const VlRandomVar& v) { return isFrozenVar(n, v); };
        if ((m_solveBefore.empty() || buildSolveLayers(layers))
            && uvm_rand::randomize(rngr, m_vars, m_arr_vars, frozen, m_constraints, uniqueExprs, m_softConstraints,
                                   m_randcVarNames, m_randcUsedValues, layers)) {
            recordRandcValues();
            m_ug2.rngReseeds = rngr.reseeds();
            m_checkOnly = false;
            return true;
        }
    }

""" + at)
    out = folder / "verilated_random_fast.cpp"
    tmp = folder / ("verilated_random_fast.%d.tmp" % os.getpid())
    tmp.write_bytes(text.encode())
    os.replace(tmp, out)
    return out


EMPTY = "module uvm_empty_tb; import uvm_pkg::*; initial run_test(); endmodule\n"


def main():
    o, vl, csrc, objs = arguments(sys.argv[1:])
    uvm = os.environ.get("UVM_HOME", "").replace("\\", "/").rstrip("/")
    if not Path(uvm, "uvm_pkg.sv").is_file():
        stop("UVM_HOME is not set to a UVM src folder")
    verilator, gxx = shutil.which("verilator_bin"), shutil.which(os.environ.get("CXX") or "g++")
    if not verilator or not gxx:
        stop("verilator_bin or g++ is not on PATH (open the Verification Terminal / a new terminal)")
    # Verilator's folder: next to its program. (The Windows build reports "/ucrt64/..." without a drive letter,
    # so only complete paths count.)
    here = Path(verilator).resolve().parent.parent
    reported = subprocess.run([verilator, "--getenv", "VERILATOR_ROOT"], stdout=subprocess.PIPE, text=True).stdout.strip()
    folders = [os.environ.get("VERILATOR_ROOT", ""), here / "share" / "verilator", here, reported]
    root = next((Path(p).as_posix() for p in folders if Path(p).is_absolute() and Path(p, "include", "verilated.mk").is_file()), "")
    if not root:
        stop("Verilator's include folder was not found next to %s" % verilator)
    mk = Path(root, "include", "verilated.mk").read_text()
    cfg = lambda name: (re.search(r"^%s = ?(.*)$" % name, mk, re.M) or [0, ""])[1].split()
    env = dict(os.environ, VERILATOR_ROOT=root)
    try:
        cache = Path(os.environ.get("UVM_FAST_CACHE") or Path.home() / ".cache" / "uvm_fast").resolve()
        cache.mkdir(parents=True, exist_ok=True)
    except (RuntimeError, OSError):         # no home folder, or not writable: keep the shared files in the build folder
        if o["prepare"]:
            stop("the folder for the shared files cannot be written; set UVM_FAST_CACHE to a folder")
        cache = Path(o["out"]).resolve() / "shared"
    out, top = Path(o["out"] or cache / "prepare"), uvmlib.P
    obj = out / "cpp"
    obj.mkdir(parents=True, exist_ok=True)
    log = open(out / "build.log", "w", encoding="utf-8")
    state_file = out / "state.json"
    try:
        state = json.loads(state_file.read_text())
    except (OSError, ValueError):
        state = {}
    if state.get("format") != 2:
        state = {"format": 2, "level": 0}
    for k in ("head", "map", "key", "head1", "map1", "key1"):
        state.setdefault(k, "" if k.startswith("head") else {})
    save = lambda: state_file.write_text(json.dumps(state))

    def run(cmd, cwd=".", check=True):
        p = subprocess.run([str(c) for c in cmd], cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, errors="replace")
        log.write("$ " + " ".join(map(str, cmd)) + "\n" + p.stdout)
        log.flush()
        if check and p.returncode:
            save()
            print(p.stdout[-4000:])
            stop("C++ COMPILE FAILED (full output: %s)\nuvmfast: to use the plain Verilator build instead, add FAST=0 to the make command"
                 % (out / "build.log").as_posix())
        return p

    # ---------------------------------------------------------------- 1. Verilator: SystemVerilog -> C++
    parts_off = [] if o["full"] else unused_parts(user_text(vl, uvm), uvm)
    tries = [(OVERLAY, parts_off), (OVERLAY, []), (None, [])]
    quiet = out / "uvm_quiet.vlt"           # no coverage points and no waveform signals inside UVM itself
    quiet.write_text("`verilator_config\n" + "".join('%s_off -file "%s"\n' % (k, d) for k in ("coverage", "tracing")
                                                     for d in (OVERLAY + "/*", uvm + "/*", "*/verilated_std.sv")))
    # Verilator 5.054 skips the compile when a file was saved less than about 20 s after the version it compiled, or
    # when an older file was copied back. So compare size and time here; if one differs, its record is moved aside.
    record = obj / (top + "__verFiles.dat")
    exe = (out / ((o["name"] or "V" + (o["top"] or "sim")) + (".exe" if WIN else ""))).resolve()

    def inputs():
        """checksum of everything the program was made from; empty if that is not known"""
        try:
            files = [Path(x.replace("\\", "/") if WIN else x) for x in re.findall(r'^S .*"(.*)"$', record.read_text(errors="replace"), re.M)]
            files += [p for d in sorted({c.resolve().parent for c in csrc}) for p in sorted(d.iterdir()) if p.suffix in CC + (".h", ".hpp", ".hh")]
            files += [p for p in sorted(HERE.glob("uvm*")) if p.is_file()] + [Path(x) for x in objs]
            tools = [x for p in (verilator, gxx) for x in (str(p), str(os.stat(p).st_size), str(os.stat(p).st_mtime))]
            return sha(json.dumps([o, vl, uvm, root, str(OVERLAY)], default=str), *tools, *map(str, csrc),
                       *[x for p in files for x in (p.as_posix(), b"" if p.name == "verilator_bin" + p.suffix else p.read_bytes())])
        except OSError:
            return ""

    if not o["prepare"] and exe.is_file() and state.get("done") and state["done"] == inputs():
        print("== nothing changed, no compile needed (%.1f s)" % (time.time() - T0))
        return
    state["done"] = ""
    save()
    if record.is_file():
        for m in re.finditer(r'^S\s+(\d+)\s+\d+\s+\d+\s+\d+\s+(\d+)\s+\d+\s+"[^"]*"\s+"(.*)"', record.read_text(errors="replace"), re.M):
            try:
                st = os.stat(m.group(3).replace("\\", "/") if WIN else m.group(3))
                same = (st.st_size, int(st.st_mtime)) == (int(m.group(1)), int(m.group(2)))
            except OSError:
                same = False
            if not same:
                os.replace(record, str(record) + ".old")
                break

    def generate(over, off, mdir, topmod, files, extra=()):
        return run([verilator, "--cc", "--exe", "--main", "--timing", "--assert", "--no-decoration", "--output-groups", "0",
                    "-Wno-fatal", "-Wno-lint", "-Wno-style", *extra, "+incdir+" + (over or uvm), "+incdir+" + uvm]
                   + ["+define+" + d for d in off] + (["--top-module", topmod] if topmod else [])
                   + ["--prefix", top, "--Mdir", Path(mdir).as_posix(), quiet.as_posix(), (over or uvm) + "/uvm_pkg.sv"] + files, check=False)

    # options that change the UVM library itself
    uvm_args = sorted({a for a in vl if a == "--vpi" or re.match(r"(\+define\+|-D)(.*\+)?UVM", a)})
    for k, a in enumerate(vl[:-1]):
        if a in ("--timescale", "--timescale-override"):
            uvm_args += [a, vl[k + 1]]

    places = [(b'"' + p.encode(), b'"' + n) for p, n in ((OVERLAY, b"uvm_overlay"), (uvm, b"$UVM_HOME"), (root, b"$VERILATOR_ROOT"))]

    def texts(folder):
        """the generated C++; folders of UVM files (used in messages) are written as $UVM_HOME, so the library fits everywhere"""
        rec = (Path(folder) / (top + "__verFiles.dat")).read_text(errors="replace")
        names = sorted({re.split(r"[\\/]", x)[-1] for x in re.findall(r'^T.*"([^"]+\.(?:cpp|h))"$', rec, re.M)})
        files = uvmlib.normalise(folder, names)
        for old, new in places:
            files = {n: t.replace(old, new) for n, t in files.items()}
        return files

    # compiler and Verilator version: part of the name of every shared file
    version = sha(run([gxx, "--version"]).stdout.splitlines()[0].split(" ", 1)[-1], *[x for f in sorted(Path(root, "include").glob("verilated*")) if f.is_file()
                                                                   for x in (f.name, f.read_bytes())])

    def library_list(over, off):
        """the files of the UVM library, found with an empty testbench; once per PC and choice of UVM parts"""
        key = sha(version, *off, *uvm_args, Path(uvmlib.__file__).read_bytes(),
                  *[y for d in (over, uvm) for x in sorted(Path(d).rglob("*.sv*")) for y in (x.relative_to(d).as_posix(), x.read_bytes())])
        file = cache / ("list_%s.json" % key)
        for f in (READY / file.name, file):
            try:
                return json.loads(f.read_text()), None
            except (OSError, ValueError):
                pass
        t = time.time()
        em = out / ("uvm_only_" + key[:6])
        em.mkdir(exist_ok=True)
        (em / "empty.sv").write_text(EMPTY)
        if generate(over, off, em, "uvm_empty_tb", uvm_args + [(em / "empty.sv").as_posix()]).returncode:
            return None, None
        files = texts(em)
        man = uvmlib.manifest(files)
        put(file, json.dumps(man).encode())
        lap("list of UVM files (once per PC)", t)
        return man, files

    def put(path, data):
        if not path.exists() or path.read_bytes() != data:
            tmp = Path("%s.%d.tmp" % (path, os.getpid()))
            tmp.write_bytes(data)
            os.replace(tmp, path)

    # ---------------------------------------------------------------- C++ compile settings
    # The same switches for all kinds of build, so that the shared files fit everywhere.
    common = (["-std=gnu++17", "-pipe", "-w"] + cfg("CFG_CXXFLAGS_COROUTINES") + [f for f in cfg("CFG_CXXFLAGS_NO_UNUSED") if f.startswith("-f")]
              + ["-DVERILATOR=1", "-DVL_TIME_CONTEXT", "-DVM_COVERAGE=1", "-DVM_TIMING=1"]
              + ["-D%s=0" % n for n in ("VM_SC", "VM_TRACE", "VM_TRACE_FST", "VM_TRACE_VCD", "VM_TRACE_SAIF")])
    inc = ["-I" + root + "/include", "-I" + root + "/include/vltstd", "-I."]
    novpi = ["-DVM_VPI=0"]                  # only Verilator's own files look at this switch
    small = ["-fno-exceptions", "-fno-asynchronous-unwind-tables", "-fno-unwind-tables"]   # Verilator models throw nothing
    pool = ThreadPoolExecutor(job_count(o["jobs"]))

    def compile_cpp(src, dst, flags, cwd):
        tmp = "%s.%d.tmp" % (dst, os.getpid())
        run([gxx] + flags + ["-c", src, "-o", tmp], cwd)
        os.replace(tmp, dst)

    def runtime(names, vpi):
        """Verilator's own C++ files: compiled once per PC"""
        t, flags = time.time(), [RUNTIME_OPT] + common + ["-DVM_VPI=" + vpi]
        rand = b"" if o["full"] else (HERE / "uvm_rand.inc").read_bytes()
        rt = cache / ("runtime_" + sha(version, rand, *flags))
        rt.mkdir(parents=True, exist_ok=True)
        ready = lambda n: next((f for f in (READY / rt.name / (n + ".o"), rt / (n + ".o")) if f.exists()), None)
        source = lambda n: random_cpp(root, rt).as_posix() if rand and n == "verilated_random" else "%s/include/%s.cpp" % (root, n)
        need = [n for n in names if not ready(n)]
        for f in [pool.submit(compile_cpp, source(n), rt / (n + ".o"), flags + inc, rt) for n in need]:
            f.result()
        if need:
            lap("Verilator runtime (once per PC)", t)
        return [ready(n).as_posix() for n in names]

    def library(LH, LC):
        """headers and objects of the UVM library, found again by the checksum of their complete text"""
        t = time.time()
        flags = lambda opt: opt + common + novpi + small + inc
        ld = cache / ("lib_" + sha(version, *common, *novpi, *small, *[x for h in sorted(LH) for x in (h, LH[h])]))
        (ld / "h").mkdir(parents=True, exist_ok=True)
        for h in LH:
            put(ld / "h" / h, LH[h])
        lh = top + "_lib.h"

        def pch(opt):                       # one precompiled header fits all -O levels
            opt = [x for x in opt if not re.fullmatch(r"-O\w*", x)]
            d = ld / ("pch" + sha(*opt)[:6] if opt else "pch")
            d.mkdir(exist_ok=True)
            g = d / (lh + ".gch")
            if not g.exists():
                compile_cpp(lh, g, flags(["-O0"] + opt) + ["-x", "c++-header"], ld / "h")
            return d, g
        size, where, todo, link = [0] * LIB_UNITS, [[] for _ in range(LIB_UNITS)], [], []
        for n in sorted(LC, key=lambda n: (-(len(LC[n]) // 4096), n)):
            u = min(range(LIB_UNITS), key=lambda u: size[u])
            where[u].append(n)
            size[u] += len(LC[n]) // 4096 * 4096 + 2600
        for names in where:
            text = b"".join(b"// %s\n" % n.encode() + LC[n] for n in sorted(names))
            ob = ld / (sha(LIB_OPT, text) + ".o")
            if (READY / ld.name / ob.name).exists():
                ob = READY / ld.name / ob.name
            link.append(ob.as_posix())
            if not ob.exists():
                todo.append((ob, text))
        own_pch, g = pch(o["opt"].split())
        if todo:
            print("uvmfast: compiling the UVM library, once for this PC and this set of UVM options (1 to 5 minutes) ...", flush=True)
            d = pch([])[0]
            workers = ThreadPoolExecutor(job_count(o["jobs"], g.stat().st_size))
            jobs = []
            for ob, text in todo:
                put(ob.with_suffix(".cpp"), text)
                jobs.append(workers.submit(compile_cpp, ob.stem + ".cpp", ob, ["-I" + d.name, "-Ih", "-include", lh] + flags(LIB_OPT.split()), ld))
            for f in jobs:
                f.result()
            lap("UVM library (once per PC)", t)
        return ld, own_pch, g.stat().st_size, link

    # ---------------------------------------------------------------- only prepare the shared files
    if o["prepare"]:
        for off in (["UVM_NO_REG", "UVM_NO_TLM2"], ["UVM_NO_REG_SEQS", "UVM_NO_TLM2"], ["UVM_NO_TLM2"]):
            uvm_args[:] = (["+define+UVM_NO_DPI"] if WIN else ["--vpi"]) + ["--timescale", "1ns/1ps"]      # as in the Makefiles
            man, files = library_list(OVERLAY, off)
            if files is None and man:       # the list is known: the C++ text is needed once more
                em = out / "uvm_only_again"
                em.mkdir(exist_ok=True)
                (em / "empty.sv").write_text(EMPTY)
                files = None if generate(OVERLAY, off, em, "uvm_empty_tb", uvm_args + [(em / "empty.sv").as_posix()]).returncode else texts(em)
            parts = files and uvmlib.split(files, man)
            if not parts:
                stop("the UVM library could not be prepared (see %s); it will be tried again with the first project" % (out / "build.log").as_posix())
            library(parts[0], parts[1])
        names = ["verilated", "verilated_covergroup", "verilated_dpi", "verilated_cov", "verilated_random", "verilated_timing", "verilated_threads",
                 "verilated_vcd_c", "verilated_fst_c"]
        runtime(names if WIN else names + ["verilated_vpi"], "0" if WIN else "1")
        if o["export"]:
            for f in [*cache.glob("list_*.json"), *cache.glob("lib_*/*.o"), *cache.glob("runtime_*/*.o")]:
                to = Path(o["export"]) / f.relative_to(cache)
                to.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, to)
        print("== shared UVM files are ready in %s (%.0f s)" % (cache.as_posix(), time.time() - T0))
        return

    # ---------------------------------------------------------------- the project
    t = time.time()
    level = 2 if o["full"] else max(state["level"], 0 if parts_off else 1)
    extra = (["--trace-fst"] if o["waves"] == "fst" else ["--trace"] if o["waves"] else []) + (["--coverage"] if o["cov"] else [])
    while True:
        over, off = tries[level]
        p = generate(over, off, obj, o["top"], vl, extra)
        if p.returncode == 0:
            break
        # a name that belongs to a left-out or rewritten part of UVM: repeat with more of the library
        if level < 2 and re.search(r"%Error.*uvm_", p.stdout, re.I):
            level += 1
            continue
        print(p.stdout[-6000:])
        stop("COMPILE FAILED: fix the %Error lines above (file:line:column)")
    state["level"] = 0 if o["full"] else level
    shown = [x for x in p.stdout.splitlines() if x.strip() and not x.startswith("- ")]
    print("\n".join(shown[:60]) + ("\n" if shown else ""), end="")
    lap("verilator", t)
    mkvars = (obj / (top + "_classes.mk")).read_text()
    var = dict(re.findall(r"^(VM_\w+) = (\d+)", mkvars, re.M))
    group = lambda kind: re.findall(r"^\s+(\S+) \\$", "\n".join(re.findall(r"^VM_%s\w* \+= \\\n((?:\s+\S+ \\\n)*)" % kind, mkvars, re.M)), re.M)
    rt_objects = runtime(sorted(set(group("GLOBAL")) | {"verilated_cov"}), var.get("VM_VPI", "0"))
    pre = ["-DVM_PREFIX_INCLUDE=<%s.h>" % top, "-DVM_PREFIX_INCLUDE_DPI=<%s__Dpi.h>" % top, "-I."]
    if o["top"] and o["top"] != top:        # your C files may include the header under Verilator's usual name
        (obj / ("V%s__Dpi.h" % o["top"])).write_text('#include "%s__Dpi.h"\n' % top)

    parts = None
    if over:
        man = library_list(over, off)[0]
        parts = man and uvmlib.split(texts(obj), man)
        log.write("== %s\n" % ("shared UVM library" if parts else "this project does not fit the shared UVM library"))
    work, link = [], []
    if parts:
        # ------------------------------------------------------------ 2. shared UVM library + the project's own classes
        LH, LC, OH, OC = parts
        ld, pch_dir, pch_size, link = library(LH, LC)
        t = time.time()
        jobs = job_count(o["jobs"], pch_size)
        workers = ThreadPoolExecutor(jobs)
        own = obj / "own"
        own.mkdir(exist_ok=True)
        for h in OH:
            put(own / h, OH[h])
        head = sha(ld.name, *o["opt"].split(), *[x for h in sorted(OH) for x in (h, OH[h])])
        if state["head"] != head:
            state["key"], state["head"] = {}, head
        # three groups, so that an edit of a class compiles few files: 1 = tables and constructors, 2 = UVM templates
        # made for the project's types, 3 = the project's own classes and modules
        kind = lambda n: 2 if uvmlib.is_uvm(n) else 1 if n.startswith((top + "__", top + "___024root", top + ".")) else 3
        size, where = {}, {n: u for n, u in state["map"].items() if n in OC}
        for n, u in where.items():
            size[u] = size.get(u, 0) + len(OC[n]) + 600
        for k in (1, 2, 3):
            new = sorted(n for n in OC if n not in where and kind(n) == k)
            if not new:
                continue
            have = [u for u in size if u.startswith("%d_" % k)]
            want = min(16, -(-(sum(size[u] for u in have) + sum(len(OC[n]) + 600 for n in new)) // UNIT_BYTES))
            units = ["%d_%02d" % (k, i) for i in range(max(want, len(have)))]
            for n in sorted(new, key=lambda n: (-len(OC[n]), n)):
                u = min(units, key=lambda u: size.get(u, 0))
                where[n] = u
                size[u] = size.get(u, 0) + len(OC[n]) + 600
        state["map"], units = where, sorted(set(where.values()))
        flags = (["-I" + pch_dir.as_posix(), "-I" + own.resolve().as_posix(), "-I" + (ld / "h").as_posix(), "-include", top + "_lib.h"]
                 + o["opt"].split() + common + novpi + small + inc)
        for u in units:
            text = b'#include "%s_own.h"\n' % top.encode() + b"".join(b"// %s\n" % n.encode() + OC[n] for n in sorted(OC) if where[n] == u)
            key, ob = sha(text), obj / ("own_%s.o" % u)
            link.append(ob.name)
            if state["key"].get(u) == key and ob.exists():
                continue
            state["key"][u] = ""
            (own / ("own_%s.cpp" % u)).write_bytes(text)
            work.append((state["key"], u, key, workers.submit(compile_cpp, "own_%s.cpp" % u, ob.resolve(), flags, own)))
        total = len(units)
    else:
        # ------------------------------------------------------------ 2. everything for this project alone
        t = time.time()
        model = o["opt"].split() + common + novpi + small + inc
        heads = sorted(obj.glob("*.h"))
        head = sha(version, *model, *[x for h in heads for x in (h.name, h.read_bytes())])
        gch = obj / (top + "__pch.h.gch")
        if state["head1"] != head or not gch.exists():
            state["key1"], state["head1"] = {}, ""
            compile_cpp(top + "__pch.h", gch.resolve(), model + pre + ["-x", "c++-header"], obj)
            state["head1"] = head
            lap("header", t)
        jobs = job_count(o["jobs"], gch.stat().st_size)
        workers = ThreadPoolExecutor(jobs)
        t = time.time()
        cpps = {n + ".cpp": (obj / (n + ".cpp")).read_bytes() for n in sorted(set(group("CLASSES") + group("SUPPORT")))}
        is_lib = lambda n: uvmlib.is_uvm(n) or n.startswith(top + "__Syms")
        total = UVM_UNITS + TB_UNITS
        size, where = [0] * total, {n: u for n, u in state["map1"].items() if n in cpps and u < total and (u < UVM_UNITS) == is_lib(n)}
        for n, u in where.items():
            size[u] += len(cpps[n]) + 600
        for n in sorted(set(cpps) - set(where), key=lambda n: (-len(cpps[n]), n)):
            u = min(range(UVM_UNITS) if is_lib(n) else range(UVM_UNITS, total), key=lambda u: size[u])
            where[n] = u
            size[u] += len(cpps[n]) + 600
        state["map1"] = where
        for u in range(total):
            names = sorted(n for n, x in where.items() if x == u)
            if not names:
                continue
            ob = obj / ("unit_%02d.o" % u)
            link.append(ob.name)
            key = sha(*[x for n in names for x in (n, cpps[n])])
            if state["key1"].get(str(u)) == key and ob.exists():
                continue
            state["key1"][str(u)] = ""
            (obj / ("unit_%02d.cpp" % u)).write_text("".join('#include "%s"\n' % n for n in names))
            work.append((state["key1"], str(u), key, workers.submit(compile_cpp, "unit_%02d.cpp" % u, ob.resolve(),
                                                                    model + pre + ["-include", top + "__pch.h"], obj)))
    for keys, u, key, f in work:
        f.result()
        keys[u] = key
    # your own C/C++ files (DPI)
    user = inc + [f for f in common if not f.startswith("-DVM_")] + ["-D%s=%s" % (n, var.get(n, "0")) for n in (
        "VM_COVERAGE", "VM_SC", "VM_TIMING", "VM_TRACE", "VM_TRACE_FST", "VM_TRACE_VCD", "VM_TRACE_SAIF", "VM_VPI")]
    for c in csrc:
        if not c.is_file():
            stop("file not found: %s" % c)
        near = sorted(p for p in c.resolve().parent.iterdir() if p.suffix in CC + (".h", ".hpp", ".hh"))
        dpi = obj / (top + "__Dpi.h")
        key = sha(version, o["cflags"], *user, *[p.read_bytes() for p in near + ([dpi] if dpi.exists() else [])])
        ob = obj / ("user_%s.o" % sha(c.resolve().as_posix()))
        link.append(ob.name)
        if state["key"].get(ob.name) != key or not ob.exists():
            # Verilator compiles .c files as C++: without extern "C" the simulator would not find the functions
            plain_c = c.suffix == ".c" and dpi.exists() and not re.search(rb'extern\s*"C"', c.read_bytes())
            compile_cpp(c.resolve().as_posix(), ob.resolve(), ["-O1"] + user + pre
                        + (["-fpermissive", "-include", dpi.name] if plain_c else []) + o["cflags"].split(), obj)
            state["key"][ob.name] = key
    save()
    lap("C++ (%d of %d files)" % (len(work), total), t)

    # ---------------------------------------------------------------- 3. link
    t = time.time()
    libs = cfg("CFG_LDLIBS_THREADS") + (["-llz4", "-lz"] if var.get("VM_TRACE_FST") == "1" else [])
    if not WIN and var.get("VM_VPI") == "1":
        libs += cfg("CFG_LDFLAGS_DYNAMIC") + cfg("CFG_LDLIBS_DYNAMIC")
    run([gxx] + link + rt_objects + objs + o["ldflags"].split() + libs + ["-o", exe.as_posix()], obj)
    lap("link", t)
    state["done"] = inputs()
    save()
    kept = ["complete UVM", "unchanged UVM library"][level - 1] if level else "left out: " + " ".join(off)
    print("== compiled in %.1f s (%s) | %d job%s | %s%s" % (time.time() - T0, ", ".join(TIMES), jobs, "s" if jobs > 1 else "", kept,
                                                           "" if parts else " | UVM compiled for this project alone"))


if __name__ == "__main__":
    main()
