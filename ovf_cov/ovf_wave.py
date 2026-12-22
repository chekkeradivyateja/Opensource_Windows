#!/usr/bin/env python3
"""ovf_wave.py - waveforms without editing the testbench, and a ready signal view for the viewer.

  ovf_wave.py module --top tb_top [-o FILE]   SystemVerilog file that saves the waveform (compile it with your files)
  ovf_wave.py args --file waves.fst [--scope tb_top.dut] [--depth 1] [--from 100ns] [--to 2us]
                                              run options for the simulation; no new compile is needed to change them
  ovf_wave.py view waves.fst                  open the waveform with the important signals already shown
         --fail [--log logs/test.log]         go to the first failure in the log and show the signals around it
         --log logs/test.log                  the same, but only if the log has a failure and you saved no own view
         --at 250ns                           go to this time
         --scope tb_top.dut.u1                show the signals of this instance only (comma for more)
         --rows rows.json                     one group for every assertion: its signals and its result ('svrun -a')
         --add "state,*valid*"                show also these signals, from any instance
         --viewer surfer|gtkwave  --no-open   other viewer / only write the view file
  ovf_wave.py rows raw.vcd --list ovf_assert.json -o waves.vcd --rows rows.json
                                              results of assertions as lines: PASS high, FAIL low, INACTIVE in the middle
  ovf_wave.py info waves.fst                  length, number of signals and the instances in the file

Times: 250ns, 1.5us, or a plain number as printed in the simulation log. Reads the VCD and FST files of Verilator.
"""
import argparse
import fnmatch
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

UNITS = {"s": 0, "ms": -3, "us": -6, "ns": -9, "ps": -12, "fs": -15}
CLOCK = re.compile(r"(clk|clock|ck)\d*$|^(clk|clock)", re.I)
RESET = re.compile(r"(rst|reset|areset)(_?n|_?ni|_?b)?$|^(rst|reset)", re.I)
GROUP_MAX, VIEW_MAX = 24, 80

MODULE = """// made by ovf_wave.py: saves the waveform of '@TOP@' when the simulation runs with +OVF_WAVE=<file>
// Options: +OVF_SCOPE=<instance,instance> +OVF_DEPTH=<levels> +OVF_FROM=<time> +OVF_TO=<time>
/*verilator lint_off TIMESCALEMOD*/
module ovf_waves;
  /*verilator coverage_off*/
  /*verilator lint_off ZERODLY*/
  bit recording /*verilator public_flat_rd*/ = 0;   // always in the file, so a wrong instance name cannot give a file without signals
  /*verilator tracing_off*/
  string file, scope;
  int depth, unit;
  real from, to;
  function automatic real delay(real value, int exponent);
    return value * (10.0 ** (exponent + 9)) * 1ns;
  endfunction
  initial if ($value$plusargs("OVF_WAVE=%s", file)) begin
    if (!$value$plusargs("OVF_SCOPE=%s", scope)) scope = "";
    if (!$value$plusargs("OVF_DEPTH=%d", depth)) depth = 0;
    if (!$value$plusargs("OVF_FROM=%f", from)) from = 0;
    if (!$value$plusargs("OVF_TO=%f", to)) to = 0;
    if (!$value$plusargs("OVF_UNIT=%d", unit)) unit = $c32("vlSymsp->_vm_contextp__->timeprecision()");
    if (from > 0) #(delay(from, unit));
    // The arguments of $dumpvars are ignored by Verilator; its C++ trace class can select instances and levels
    $c("{ const std::string f = ", file, "; const std::string s = ", scope, "; const int d = ", depth, ";",
       "if (vlSymsp->__Vm_dumperp) vlSymsp->_traceDumpClose();",
       "auto* const p = new typename std::remove_pointer<decltype(vlSymsp->__Vm_dumperp)>::type;",
       "vlSymsp->__Vm_dumperp = p; vlSymsp->__Vm_modelp->trace(p, 0, 0);",
       "if (s.empty() && d) p->dumpvars(d, \\"@TOP@\\");",
       "for (size_t i = 0; i < s.size();) { size_t e = s.find(',', i); if (e == std::string::npos) e = s.size();",
       "p->dumpvars(d ? d : 999, s.substr(i, e - i)); i = e + 1; }",
       "if (!s.empty()) p->dumpvars(1, \\"@TOP@.ovf_waves_i\\");",
       "p->open(f.c_str()); vlSymsp->__Vm_dumping = p->isOpen(); }");
    recording = 1;
    if (to > from) begin
      #(delay(to - from, unit));
      $c("if (vlSymsp->__Vm_dumperp) vlSymsp->_traceDumpClose();");
    end
  end
  initial if ($test$plusargs("OVF_NEVER_USED")) $dumpvars;   // makes Verilator add the waveform code
endmodule
/*verilator tracing_on*/ /*verilator lint_on TIMESCALEMOD*/
bind @TOP@ ovf_waves ovf_waves_i ();
"""


def stop(text):
    raise SystemExit("ovf_wave: " + text)


def parse_time(text):
    """'250ns' -> (250.0, -9); '250' -> (250.0, None)"""
    match = re.fullmatch(r"\s*([0-9][0-9_]*(?:\.[0-9]+)?)\s*(s|ms|us|ns|ps|fs)?\s*", text)
    if not match:
        stop("time not understood: {} (examples: 250ns, 1.5us, 85000)".format(text))
    return float(match.group(1).replace("_", "")), UNITS.get(match.group(2))


def show_time(ticks, scale):
    """Time with a readable unit: 85000 ticks of 1 ps -> '85 ns'."""
    if not ticks:
        return "0 ns"
    for unit, exponent in UNITS.items():
        value = ticks * 10.0 ** (scale - exponent)
        if value >= 1 or unit == "fs":
            return "{:g} {}".format(round(value, 6), unit)


# ------------------------------------------------------------------ signal list of a wave file
def uvarint(data, at):
    value, shift = 0, 0
    while True:
        byte = data[at]
        at += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, at


def lz4(src, size):
    out, i = bytearray(), 0
    while i < len(src):
        token = src[i]
        i += 1

        def length(value, i):
            while value >= 15:
                value += src[i]
                i += 1
                if src[i - 1] != 255:
                    break
            return value, i
        count, i = length(token >> 4, i)
        out += src[i:i + count]
        i += count
        if i >= len(src):
            break
        start = len(out) - (src[i] | src[i + 1] << 8)
        count, i = length(token & 15, i + 2)
        for k in range(count + 4):
            out.append(out[start + k])
    if len(out) != size:
        stop("the signal list in the waveform file cannot be read")
    return bytes(out)


class Wave:
    """Names only: signals = [(scope tuple, name, range text, width, direction, id)], scopes = {scope tuple: kind}."""

    def __init__(self, path):
        self.path, self.signals, self.scopes = Path(path), [], {}
        self.scale, self.start, self.end, self.steps = -12, 0, 0, 0
        if not self.path.is_file():
            stop("no waveform file {}: run the test with waveform first".format(path))
        if self.path.stat().st_size == 0:
            stop("{} is empty".format(path))
        with self.path.open("rb") as handle:
            head = handle.read(1)
            handle.seek(0)
            (self.read_fst if head == b"\0" else self.read_vcd)(handle)
        mine = next((s for s in self.scopes if s[-1] == "ovf_waves_i"), None)
        self.top = mine[:-1] if mine else None
        self.signals = [s for s in self.signals if "ovf_waves_i" not in s[0]]

    def add(self, scope, text, width, direction, ident):
        """direction: in, out, param or ''"""
        name, _, bits = text.partition(" ")
        if "[" in name and not bits and re.search(r"\[\d+:\d+\]$", name):
            at = name.rindex("[")
            name, bits = name[:at], name[at:]
        self.signals.append((scope, name, bits.strip(), width, direction, ident))

    def read_fst(self, handle):
        size, at, hier = self.path.stat().st_size, 0, None
        while at + 9 <= size:
            handle.seek(at)
            kind, length = struct.unpack(">BQ", handle.read(9))
            if length < 8 or at + 1 + length > size:
                break
            if kind == 0:
                body = handle.read(65)
                self.start, self.end = struct.unpack(">QQ", body[:16])
                self.scale = struct.unpack(">b", body[64:65])[0]
            elif kind in (1, 5, 8):
                handle.seek(at + 1 + length - 8)
                self.steps += struct.unpack(">Q", handle.read(8))[0]
            elif kind in (4, 6, 7):
                body = handle.read(length - 8)
                full = struct.unpack(">Q", body[:8])[0]
                if kind == 4:
                    hier = zlib.decompress(body[8:], 47)
                elif kind == 6:
                    hier = lz4(body[8:], full)
                else:
                    once, pos = uvarint(body, 8)
                    hier = lz4(lz4(body[pos:], once), full)
            at += 1 + length
        if hier is None:
            stop("{} has no signal list: the simulation is still running or was stopped".format(self.path))
        scope, at, count = (), 0, 0
        while at < len(hier):
            tag = hier[at]
            at += 1
            if tag == 254:
                kind, end = hier[at], hier.index(0, at + 1)
                scope += (hier[at + 1:end].decode(errors="replace"),)
                self.scopes[scope] = {0: "module", 3: "block", 5: "block", 9: "interface"}.get(kind, "other")
                at = hier.index(0, end + 1) + 1
            elif tag == 255:
                scope = scope[:-1]
            elif tag == 252:
                at = hier.index(0, at + 2) + 1
                _, at = uvarint(hier, at)
            elif tag != 253:
                direction, end = hier[at], hier.index(0, at + 1)
                name = hier[at + 1:end].decode(errors="replace")
                width, at = uvarint(hier, end + 1)
                alias, at = uvarint(hier, at)
                if not alias:
                    count += 1
                self.add(scope, name, width, "param" if tag in (2, 4) else {1: "in", 2: "out"}.get(direction, ""), alias or count)

    def read_vcd(self, handle):
        scope, text = (), b""
        for line in handle:
            words = line.decode(errors="replace").split()
            if not words:
                continue
            if words[0] == "$timescale":
                while "$end" not in words:
                    words += handle.readline().decode(errors="replace").split()
                match = re.search(r"(10*)\s*(s|ms|us|ns|ps|fs)", " ".join(words))
                if match:
                    self.scale = UNITS[match.group(2)] + len(match.group(1)) - 1
            elif words[0] == "$scope":
                scope += (words[2],)
                self.scopes[scope] = words[1] if words[1] in ("module", "interface") else "block" if words[1] in ("begin", "generate") else "other"
            elif words[0] == "$upscope":
                scope = scope[:-1]
            elif words[0] == "$var":
                self.add(scope, " ".join(words[4:-1]), int(words[2]), "param" if words[1] == "parameter" else "", words[3])
            elif words[0] == "$enddefinitions":
                break
        begin = handle.tell()
        text = handle.read(1 << 20)
        times = [int(t) for t in re.findall(rb"^#(\d+)", text, re.M)]
        handle.seek(max(begin, self.path.stat().st_size - (1 << 16)))
        last = [int(t) for t in re.findall(rb"^#(\d+)", handle.read(), re.M)]
        if times:
            self.start, self.end = times[0], max(last or times)
            step = (times[-1] - times[0]) / max(len(times) - 1, 1) or 1
            self.steps = int((self.end - self.start) / step) + 1

    def ticks(self, text):
        value, unit = parse_time(text)
        return int(round(value if unit is None else value * 10.0 ** (unit - self.scale)))

    def find_scope(self, name):
        wanted = tuple(name.split("."))
        if wanted in self.scopes:
            return wanted
        near = [s for s in self.scopes if s[-len(wanted):] == wanted]
        if len(near) == 1:
            return near[0]
        names = sorted(".".join(s) for s in (near or [s for s in self.scopes if self.scopes[s] != "other"]))
        stop("no instance '{}' in {}. Instances: {}{}".format(
            name, self.path, ", ".join(names[:20]), " ..." if len(names) > 20 else ""))


# ------------------------------------------------------------------ which signals to show
def log_time(number, unit, scale):
    """Ticks of a time in the log: '75000' (ticks) or '75.00 ns' (after $timeformat)."""
    return int(round(float(number) * (10.0 ** (UNITS[unit] - scale) if unit else 1)))


def first_failure(log, scale):
    """(time, text, scope) of the first failure in a simulation log, or None. Uses the times printed in the log."""
    if not Path(log).is_file():
        stop("no log file {}".format(log))
    found = []
    for line in Path(log).read_text(encoding="utf-8", errors="replace").splitlines():
        match = re.match(r"\[\s*([\d.]+)\s*([munpf]?s)?\] %(?:Error|Fatal)[^:]*: (.*)", line)
        if match:
            where = re.search(r"Assertion failed in ([\w.$\[\]]+)", line)
            found.append((log_time(match.group(1), match.group(2), scale), match.group(3), where.group(1) if where else ""))
        match = re.match(r"(?:# )?UVM_(?:ERROR|FATAL)\b.*? @\s*([\d.]+)\s*([munpf]?s)?: (.*)", line)
        if match:
            found.append((log_time(match.group(1), match.group(2), scale), match.group(3), ""))
        match = re.match(r"ovf_assert FAIL (\S+) (\S+) at\s+(\d+)", line)
        if match:
            found.append((int(match.group(3)), "{} {}".format(match.group(1), match.group(2)), match.group(2)))
    return min(found, key=lambda f: (f[0], not f[2])) if found else None


RESULT = {b"b0": b"-", b"b1": b"1", b"b10": b"l"}      # INACTIVE, PASS, FAIL as drawn by Surfer: middle, high, low
COLOURS = """# made by ovf_wave.py, only for the waveforms of 'svrun -a'
variable_default = "56c126"
variable_dontcare = "4f8cff"
variable_weak = "f44747"
"""


def rows(args):
    """Copy of a VCD file in which the 2-bit signals ASSERT_<name> are 1-bit signals <name>."""
    try:
        listed = json.loads(Path(args.list).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        listed = []
    uses = {}
    for entry in listed:
        if entry.get("signal"):
            uses.setdefault(entry["signal"], []).append(entry.get("uses", []))
    scope, names, changed, found = (), set(), {}, []
    with open(args.wave, "rb") as src, open(args.out, "wb") as out:
        for line in src:
            words = line.split()
            if words[:1] == [b"$scope"]:
                scope += (words[2].decode(errors="replace"),)
            elif words[:1] == [b"$upscope"]:
                scope = scope[:-1]
            elif words[:1] == [b"$var"]:
                name = words[4].decode(errors="replace")
                if name in uses and words[2] == b"2":
                    changed[words[3]] = True
                    found.append((scope, name))
                    line = line[:line.index(b"$var")] + b" ".join([b"$var", words[1], b"1", words[3], name[len("ASSERT_"):].encode(), b"$end\n"])
                else:
                    names.add(scope + (re.sub(r"\[.*", "", name),))
            out.write(line)
            if words[:1] == [b"$enddefinitions"]:
                break
        for line in src:
            if line[:1] == b"b":
                value, _, ident = line.strip().partition(b" ")
                if ident in changed:
                    value = value.replace(b"b0", b"b", 1) if len(value) == 3 and value[1:2] == b"0" else value
                    line = RESULT.get(value if value != b"b" else b"b0", b"x") + ident + b"\n"
            out.write(line)
    groups = []
    for scope, name in found:
        best = []
        for words in uses[name]:                              # the same name can be used in two modules: take the one that fits
            here = []
            for word in words:
                for at in range(len(scope), 0, -1):           # also signals of the module around it
                    path = scope[:at] + tuple(word.split("."))
                    if path in names:
                        here.append(list(path))
                        break
            best = max(best, here, key=len)
        groups.append({"row": list(scope) + [name[len("ASSERT_"):]], "signals": best})
    Path(args.rows).write_text(json.dumps(groups), encoding="utf-8")


def assertion_groups(wave, file):
    """[(name, [signals and then the result])] from the file that 'rows' wrote."""
    known = {}
    for s in wave.signals:
        known.setdefault(s[0] + (re.sub(r"\[.*", "", s[1]),), s)
    out, wanted = [], json.loads(Path(file).read_text(encoding="utf-8"))
    short = [g["row"][-1] for g in wanted]
    for g in wanted:
        signals = [known[tuple(p)] for p in g["signals"] + [g["row"]] if tuple(p) in known]
        out.append((g["row"][-1] if short.count(g["row"][-1]) == 1 else ".".join(g["row"][1:]), signals))
    return out


def colours(folder):
    """A folder with the colours for the assertion rows. Surfer reads it when it is started there; the user's own settings stay."""
    (folder / ".surfer" / "themes").mkdir(parents=True, exist_ok=True)
    (folder / ".surfer" / "config.toml").write_text('theme = "assertions"\n', encoding="utf-8")
    (folder / ".surfer" / "themes" / "assertions.toml").write_text(COLOURS, encoding="utf-8")
    return folder


def choose(wave, scopes, extra, fail_scope):
    """[(group title, [signals])]: clock and reset first, then each instance; no signal twice."""
    by_scope, shown, groups = {}, set(), []
    for signal in wave.signals:
        by_scope.setdefault(signal[0], []).append(signal)

    def take(title, signals, limit=GROUP_MAX):
        fresh = []
        for s in signals:
            if s[5] not in shown and len(fresh) < limit and s[3]:
                shown.add(s[5])
                fresh.append(s)
        if fresh:
            groups.append((title, fresh))

    def inner(scope):
        # a packed struct is a scope of kind 'other' below the instance
        own = [s for s in by_scope.get(scope, []) if s[4] != "param"]
        rank = {"in": 0, "out": 1}
        return sorted(own, key=lambda s: (rank.get(s[4], 2 if not re.search(r"state", s[1], re.I) else 1.5)))

    real = [s for s in wave.scopes if wave.scopes[s] != "other" and "ovf_waves_i" not in s]
    # packages and classes (names with :: or $unit, the UVM library) are not part of the design hierarchy
    if wave.top:
        real = [s for s in real if s[:len(wave.top)] == wave.top]
    else:
        real = [s for s in real if not re.search(r"::|\$unit|_pkg$", s[0])]
    if not real:
        stop("{} has no instances".format(wave.path))
    depth = min(len(s) for s in real)
    top = [s for s in real if len(s) == depth]
    wanted = [wave.find_scope(s) for s in scopes]
    near_fail = None
    if fail_scope:
        parts = tuple(re.sub(r"\.unnamedblk\d+", "", fail_scope).split("."))
        near_fail = next((parts[:n] for n in range(len(parts), 0, -1) if parts[:n] in wave.scopes and parts[:n] in by_scope), None)
    # the design under test first (modules directly below the top), then interfaces, the top itself and deeper instances
    place = lambda s: ((1 if wave.scopes[s] == "module" else 2) if len(s) == depth + 1 else 3 if len(s) == depth else len(s) + 3)
    order = ([near_fail] if near_fail else []) + (wanted or sorted(real, key=lambda s: (place(s), real.index(s))))
    control = [s for scope in (order if wanted or near_fail else top + real) for s in by_scope.get(scope, []) if s[3] == 1]
    take("clock_and_reset", [s for s in control if CLOCK.search(s[1])][:1] + [s for s in control if RESET.search(s[1])][:1])
    for pattern in extra:
        hits = [s for s in wave.signals if fnmatch.fnmatch(s[1].lower(), pattern.lower())
                or fnmatch.fnmatch(".".join(s[0] + (s[1],)).lower(), pattern.lower())]
        if not hits:
            print("ovf_wave: no signal matches '{}'".format(pattern), file=sys.stderr)
        take("added", hits)
    for scope in order:
        if sum(len(g[1]) for g in groups) < VIEW_MAX or scope in wanted:
            take(("failure_in_" if scope == near_fail else "") + ".".join(scope), inner(scope), 200 if scope in wanted else GROUP_MAX)
    return groups


# ------------------------------------------------------------------ view files
def path_of(signal):
    return ".".join(signal[0] + (signal[1],))


def surfer_view(wave, groups, at):
    lines = ["# made by ovf_wave.py"]
    for title, signals in groups:
        lines.append("divider_add " + re.sub(r"\W+", "__", title).strip("_"))     # Surfer takes only letters here
        lines += ["variable_add " + path_of(s[:1] + (s[1].replace("[", ".["),)) for s in signals]     # mem[0] is mem.[0] in Surfer
    lines.append("zoom_fit")
    if at is not None:
        step = (wave.end - wave.start) / max(wave.steps, 1)
        zooms = int(math.log2(max((wave.end - wave.start) / max(step * 60, 1), 1)))
        lines += ["zoom_in"] * zooms + ["cursor_set {}".format(at), "goto_time {}".format(at)]
    return "\n".join(lines) + "\n"


def gtkwave_view(wave, groups, at):
    lines = ["[*] made by ovf_wave.py", '[dumpfile] "{}"'.format(wave.path.resolve().as_posix())]
    step = (wave.end - wave.start) / max(wave.steps, 1)
    begin = max(int(at - step * 20), 0) if at is not None else wave.start
    span = step * 60 if at is not None else max(wave.end - wave.start, 1)
    lines += ["[timestart] {}".format(begin), "*-{:.6f} {}{}".format(math.log2(max(span / 1000, 1)), at if at is not None else -1, " -1" * 26)]
    for title, signals in groups:
        lines += ["@200", "-" + title]
        for s in signals:
            lines += ["@28" if s[3] == 1 else "@22", path_of(s) + s[2]]
    return "\n".join(lines) + "\n"


def find_viewer(name):
    home = [Path(p) for p in (os.environ.get("SURFER", ""),) if p]
    for path in home:
        if name == "surfer" and path.is_file():
            return str(path)
        if name == "surfer":
            print("Note: SURFER={} is not a file; the installed Surfer is used.".format(path))
    return shutil.which(name) or shutil.which(name + ".exe")


def view(args):
    wave, at, fail_scope = Wave(args.wave), None, ""
    if args.fail or (args.log and Path(args.log).is_file()):
        log = args.log or str(Path("logs") / (re.sub(r"^waves_", "", wave.path.stem) + ".log"))
        failure = first_failure(log, wave.scale)
        if failure:
            at, text, fail_scope = failure
            print("First failure at {}: {}".format(show_time(at, wave.scale), re.sub(r"\.unnamedblk\d+", "", text)))
        elif args.fail:
            print("No failure in {}: the whole waveform is shown.".format(log))
    if at is not None and wave.start < wave.end < at and not args.at:
        print("The simulation stopped at this failure; the view goes to the end of the waveform ({}).".format(show_time(wave.end, wave.scale)))
        at = wave.end
    if args.at:
        at = wave.ticks(args.at)
    if at is not None and not wave.start <= at <= wave.end:
        print("Note: the waveform has only {} to {}; this time is outside.".format(
            show_time(wave.start, wave.scale), show_time(wave.end, wave.scale)))
        at = None
    if not wave.signals:
        stop("{} has no signals. WAVE_SCOPE must be the full instance name, for example tb_top.dut.u1, "
             "and WAVE_FROM must be before the end of the test.".format(wave.path))
    split = lambda text: [t.strip() for t in (text or "").split(",") if t.strip()]
    groups = choose(wave, split(args.scope), split(args.add), fail_scope)
    if args.rows:
        groups = assertion_groups(wave, args.rows)
    viewer = args.viewer or ("surfer" if shutil.which("surfer") or os.environ.get("SURFER") else "gtkwave")
    base = wave.path.with_suffix("")
    mine = [p for p in (Path(str(base) + ".surf.ron"),) if p.is_file() and viewer == "surfer" and not (args.fail or args.at or args.add)]
    files = {"surfer": Path(str(base) + ".view.sucl"), "gtkwave": Path(str(base) + ".view.gtkw")}
    for name, make in (("surfer", surfer_view), ("gtkwave", gtkwave_view)):
        files[name].write_text(make(wave, groups, at), encoding="utf-8", newline="\n") if sys.version_info >= (3, 10) \
            else files[name].write_bytes(make(wave, groups, at).encode("utf-8"))
    print("{}: {} signals in {} groups".format(files[viewer], sum(len(g[1]) for g in groups), len(groups)))
    if args.no_open:
        return
    program = find_viewer(viewer)
    if not program:
        stop("{} is not installed or not on PATH".format(viewer))
    if os.name == "posix" and sys.platform != "darwin" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        stop("no screen in this terminal (SSH or Docker?), so {} cannot open. Copy {} to your desktop and open it there".format(viewer, wave.path))
    if mine:
        print("Using your saved view {}".format(mine[0]))
    command = [program, str(wave.path), "--state-file", str(mine[0])] if mine else [program, str(wave.path), "--command-file", str(files[viewer])] if viewer == "surfer" else [program, str(wave.path), str(files[viewer])]
    where = None
    if args.rows and viewer == "surfer":
        where = str(colours(Path(args.rows).resolve().parent / "view"))
        command = [str(Path(c).resolve()) if i in (1, 3) else c for i, c in enumerate(command)]
    subprocess.Popen(command, cwd=where, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     **({} if os.name == "nt" else {"start_new_session": True}))


def info(args):
    wave = Wave(args.wave)
    print("{}: {} to {}, {} signals, {:.1f} MB".format(wave.path, show_time(wave.start, wave.scale), show_time(wave.end, wave.scale),
                                                       len(wave.signals), wave.path.stat().st_size / 1e6))
    count = {}
    for signal in wave.signals:
        count[signal[0]] = count.get(signal[0], 0) + 1
    for scope, kind in wave.scopes.items():
        if kind != "other" and "ovf_waves_i" not in scope and (not wave.top or scope[:len(wave.top)] == wave.top):
            print("  {:<10} {:>5} signals  {}".format(kind, count.get(scope, 0), ".".join(scope)))


def run_options(args):
    out = ["+OVF_WAVE=" + args.file]
    if args.scope:
        out.append("+OVF_SCOPE=" + args.scope.replace(" ", ""))
    if args.depth:
        out.append("+OVF_DEPTH={}".format(args.depth))
    times = {k: parse_time(v) for k, v in (("FROM", args.start), ("TO", args.to)) if v}
    units = {u for _, u in times.values()}
    if None in units and len(units) > 1:
        stop("give both times with a unit, or both without")
    unit = min(units) if units and None not in units else None
    values = {k: v if u is None else v * 10.0 ** (u - unit) for k, (v, u) in times.items()}
    if len(values) == 2 and values["TO"] <= values["FROM"]:
        stop("--to must be later than --from")
    out += ["+OVF_{}={:.0f}".format(k, v) if v == int(v) else "+OVF_{}={}".format(k, v) for k, v in values.items()]
    if unit is not None:
        out.append("+OVF_UNIT={}".format(unit))
    print(" ".join(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("module", help="SystemVerilog file that saves the waveform")
    p.add_argument("--top", required=True)
    p.add_argument("-o", "--out", default="ovf_waves.sv")
    p = sub.add_parser("args", help="run options for the simulation")
    p.add_argument("--file", required=True)
    p.add_argument("--scope")
    p.add_argument("--depth", type=int)
    p.add_argument("--from", dest="start")
    p.add_argument("--to")
    p = sub.add_parser("view", help="open a waveform with the important signals")
    p.add_argument("wave")
    p.add_argument("--scope")
    p.add_argument("--add")
    p.add_argument("--rows")
    p.add_argument("--at")
    p.add_argument("--fail", action="store_true")
    p.add_argument("--log")
    p.add_argument("--viewer", choices=("surfer", "gtkwave"))
    p.add_argument("--no-open", action="store_true")
    p = sub.add_parser("rows", help="assertion results as lines in a waveform")
    p.add_argument("wave")
    p.add_argument("--list", required=True)
    p.add_argument("--rows", required=True)
    p.add_argument("-o", "--out", required=True)
    p = sub.add_parser("info", help="length, signals and instances of a waveform file")
    p.add_argument("wave")
    args = parser.parse_args()
    if args.command == "module":
        if not re.fullmatch(r"[A-Za-z_]\w*", args.top):
            stop("not a module name: " + args.top)
        text, path = MODULE.replace("@TOP@", args.top).encode(), Path(args.out)
        if path.is_file() and not path.read_bytes().startswith(b"// made by ovf_wave.py"):
            stop("{} was not made by this tool, so it is not replaced. Give another name with -o".format(path))
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_bytes() != text:
            path.write_bytes(text)
        print(path.as_posix())
    else:
        {"args": run_options, "view": view, "info": info, "rows": rows}[args.command](args)


if __name__ == "__main__":
    main()
