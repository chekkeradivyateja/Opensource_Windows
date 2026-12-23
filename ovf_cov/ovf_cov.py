#!/usr/bin/env python3
"""ovf_cov.py - coverage report with every covered and uncovered bin (Verilator 5.054 coverage files).

  ovf_cov.py report [files]      report in the terminal: covergroups, coverpoints, bins, conditions, code
  ovf_cov.py report --missed     only what is not covered yet
  ovf_cov.py html   [files]      one HTML page to browse everything (works without internet)
  ovf_cov.py assert [files]      assertion table: PASS, FAIL or NOT TRIGGERED
  ovf_cov.py open                open the HTML page in the browser
  ovf_cov.py prepare [--out DIR] <source files>
                                 copies with counters for assertions and state machines; prints the new file list
                                 (compile these instead, with --assert --coverage)

files = Verilator coverage files, one per test (default: cov/*.dat, else coverage.dat).
Run it in the folder where the design was compiled (sim/), so that the source files are found.
Needs Python 3.8 or later only. It reads the coverage and log files and writes only its own report.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys
import webbrowser
from pathlib import Path
from urllib.parse import unquote

CODE_TYPES = ("line", "branch", "expr", "toggle", "fsm_state", "fsm_arc")
LABEL = {"line": "Line", "branch": "Branch", "expr": "Condition", "toggle": "Toggle",
         "fsm_state": "FSM state", "fsm_arc": "FSM transition"}
TB_DIRS = {"tb", "sva", "verif", "test", "tests", "testbench", "env", "sim"}
RTL_DIRS = {"rtl", "design", "src", "hdl"}


def stop(text):
    sys.exit("ovf_cov: " + text)


def percent(hit, total):
    """100.0 only when everything is hit; None when there is nothing to count."""
    if not total:
        return None
    value = 100.0 * hit / total
    return min(value, 99.9) if hit < total else 100.0


TIME_UNITS = (("s", 0), ("ms", -3), ("us", -6), ("ns", -9), ("ps", -12), ("fs", -15))


def show_time(ticks, exponent):
    """75000 ticks of 1e-12 s -> '75 ns'"""
    for unit, size in TIME_UNITS:
        value = ticks * 10.0 ** (exponent - size)
        if value >= 1 or unit == "fs":
            return "{:g} {}".format(round(value, 6), unit) if ticks else "0 ns"


def show(value):
    return "    -" if value is None else "{:5.1f}%".format(min(value, 99.9) if value < 100 else value)


# ------------------------------------------------------------------ reading
def read_dat(path):
    """{record key: count} of one Verilator coverage file."""
    out = {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        first = handle.readline()
        if "SystemC::Coverage" not in first:
            stop("{} is not a Verilator coverage file".format(path))
        text = "\n"
        for text in handle:
            match = re.match(r"C '(.*)' (\d+)\s*$", text)
            if match and "verilated_std.sv" not in match.group(1):
                out[match.group(1)] = out.get(match.group(1), 0) + int(match.group(2))
    if not text.endswith("\n"):
        stop("{} is not complete (disk full, or the simulation was stopped while it was written): run the test again".format(path))
    return out


def fields(key):
    out = {}
    for part in key.split("\x01"):
        if "\x02" in part:
            name, value = part.split("\x02", 1)
            out[name] = unquote(value) if "%" in value else value
    return out


class Sources:
    """Source files named in the coverage records."""

    def __init__(self, rtl_dirs):
        self.index, self.files = {}, []
        self.rtl = [os.path.normcase(os.path.abspath(d)) for d in rtl_dirs]

    def add(self, name):
        path = os.path.normpath(name.replace("\\", "/"))
        key = os.path.normcase(os.path.abspath(path))
        if key not in self.index:
            try:
                lines = Path(path).read_text(encoding="utf-8", errors="replace").split("\n")
            except OSError:
                lines = None
            self.index[key] = len(self.files)
            self.files.append({"name": path.replace("\\", "/"), "kind": self.kind(key, path), "src": lines})
        return self.index[key]

    def kind(self, key, path):
        if self.rtl:
            return "design" if any(key.startswith(d + os.sep) for d in self.rtl) else "testbench"
        parts = [p.lower() for p in Path(path).parts[:-1]]
        for part in reversed(parts):
            if part in RTL_DIRS:
                return "design"
            if part in TB_DIRS:
                return "testbench"
        base = Path(path).stem.lower()
        return "testbench" if re.search(r"(^|_)(tb|test|testbench|pkg|if|sva)($|_)", base) else "design"

    def line(self, file_id, number):
        src = self.files[file_id]["src"]
        return src[number - 1] if src and 0 < number <= len(src) else ""

    def statement(self, file_id, number, column):
        """Text from line:column up to ';' (bin definitions), at most 6 lines."""
        src = self.files[file_id]["src"]
        if not src or not 0 < number <= len(src):
            return ""
        text = src[number - 1][max(column - 1, 0):]
        for extra in src[number:number + 5]:
            if ";" in text:
                break
            text += " " + extra.strip()
        return re.sub(r"\s+", " ", text.split(";")[0]).strip()

    def declaration(self, file_id, number, name):
        """Line number and expression of 'name: coverpoint <expr>' or 'name: cross <list>'."""
        src = self.files[file_id]["src"]
        if not src:
            return number, ""
        want = re.compile(r"(?<![\w$]){}\s*:\s*(coverpoint|cross)\b\s*(.*)".format(re.escape(name)))
        for at in range(min(number, len(src)), max(0, number - 400), -1):
            match = want.search(src[at - 1])
            if match:
                text = match.group(2)
                for extra in src[at:at + 4]:
                    if ";" in text or text.count("{") > text.count("}"):
                        break
                    text += " " + extra.strip()
                return at, first_expression(text)
        return number, ""


def first_expression(text):
    """'x { bins ...' -> 'x';  '{a,b} { bins' -> '{a,b}';  'x iff (en) {' -> 'x iff (en)'"""
    depth, out = 0, ""
    for char in text:
        if depth == 0 and (char == ";" or (char == "{" and out.strip())):
            break
        depth += char in "({["
        depth -= char in ")}]"
        out += char
    return re.sub(r"\s+", " ", out).strip()


def number_of(text):
    text = text.strip().replace("_", "")
    match = re.fullmatch(r"(?:\d*'s?([bdho]))?([0-9a-f]+)", text, re.I)
    if not match:
        return None
    try:
        return int(match.group(2), {"b": 2, "o": 8, "h": 16}.get((match.group(1) or "d").lower(), 10))
    except ValueError:
        return None


def bin_values(definition):
    """Values of 'mid[] = {[4:6], 9}' in order, or [] when they are not plain numbers."""
    match = re.search(r"\[\s*\]\s*=\s*\{(.*)\}", definition)
    out = []
    for item in (match.group(1).split(",") if match else []):
        pair = re.fullmatch(r"\s*\[(.+):(.+)\]\s*", item)
        low, high = (number_of(pair.group(1)), number_of(pair.group(2))) if pair else (number_of(item),) * 2
        if low is None or high is None or high - low > 4096:
            return []
        out += range(low, high + 1)
    return out


def line_set(record):
    """Source lines of a record: S=12-14,17 (or only l=12)."""
    out = []
    for part in (record.get("S") or record["l"]).split(","):
        low, _, high = part.partition("-")
        if low.isdigit():
            out += range(int(low), int(high or low) + 1)
    return out


def condition_row(text):
    """'(a==0 && c==1) => 0' -> ([['a', '0'], ['c', '1']], '0')"""
    left, _, result = text.rpartition(" => ")
    left = left.strip()
    if left.startswith("(") and left.endswith(")"):
        left = left[1:-1]
    terms, depth, start, at = [], 0, 0, 0
    while at < len(left):
        depth += left[at] in "([{"
        depth -= left[at] in ")]}"
        if depth == 0 and left.startswith(" && ", at):
            terms.append(left[start:at])
            at += 4
            start = at
            continue
        at += 1
    terms.append(left[start:])
    out = []
    for term in terms:
        name, _, value = term.rpartition("==")
        name = name.strip()
        if name.startswith("(") and name.endswith(")"):
            name = name[1:-1]
        out.append([name, value.strip()])
    return out, result.strip()


def nice(name):
    return re.sub(r"__Tz[0-9a-f]+", "#(..)", name).replace("__Vclpkg", "").replace("__BRA__", "[").replace("__KET__", "]")


def plain(name):
    """Verilator writes special characters as __0XX (hex) and dots inside blocks as __DOT__."""
    return re.sub(r"__0([0-9A-F]{2})", lambda m: chr(int(m.group(1), 16)), name.replace("__DOT__", "."))


def log_of(test, log_dir):
    """logs/<test>.log, or TC1.log for TC1_cov.dat (basic Makefile)."""
    path = Path(log_dir, test + ".log")
    return path if path.is_file() else Path(log_dir, re.sub(r"_cov$", "", test) + ".log")


def first_failures(paths, log_dir):
    """{(source file, line): [(time, scope, test, unit)]} from the message that the counters print at the first failure."""
    out = {}
    for path in paths:
        log = log_of(Path(path).stem, log_dir)
        if log.is_file():
            for match in re.finditer(r"ovf_assert FAIL (.+):(\d+) (\S+) at\s+(\d+)(?: \(unit 1e(-?\d+) s\))?", log.read_text(encoding="utf-8", errors="replace")):
                key = (os.path.normcase(os.path.abspath(match.group(1))), int(match.group(2)))
                out.setdefault(key, []).append((int(match.group(4)), match.group(3), Path(path).stem, int(match.group(5) or -12)))
    return out


def log_result(name, log_dir):
    """PASS/FAIL from logs/<test>.log with the rules of the Makefile templates; '' without a log."""
    path = log_of(name, log_dir)
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    bad = re.search(r"%Error|\$stop, ignored|TEST FAILED|^\s*FAIL", text, re.M) or any(int(n) for n in re.findall(r"UVM_(?:ERROR|FATAL) :\s*(\d+)", text))
    # the simple template (log next to the Makefile) does not ask for a PASS line: a normal end without an error is enough
    good = re.search(r"TEST PASSED|^\s*PASS\b" + (r"|Verilog \$finish|^- Verilator: end at " if Path(log_dir) == Path(".") else ""), text, re.M)
    return "PASS" if good and not bad else "FAIL"


# ------------------------------------------------------------------ the model shown by all reports
def build(paths, rtl_dirs, log_dir, sva_file="ovf_src/ovf_assert.json"):
    per_test = [read_dat(p) for p in paths]
    src = Sources(rtl_dirs)
    total, by_test = {}, {}
    for number, data in enumerate(per_test):
        for key, count in data.items():
            total[key] = total.get(key, 0) + count
            if count:
                by_test.setdefault(key, []).append([number, count])
    if not total:
        stop("the coverage files have no records: was the design compiled with --coverage ?")

    groups, scopes, covers, checks, machines = {}, {}, [], {}, {}
    unique = [0] * len(paths)
    reached = [0] * len(paths)

    def scope_of(record, file_id):
        name = nice(record.get("h", ""))
        kind = src.files[file_id]["kind"]
        key = (name, kind)
        if key not in scopes:
            scopes[key] = {"name": name, "module": "", "kind": kind, "line": [], "branch": [], "expr": {},
                           "toggle": {}, "fsm": {}}
        page = record.get("page", "").partition("/")[2]
        scopes[key]["module"] = scopes[key]["module"] or nice(page)
        return scopes[key]

    for key, count in total.items():
        rec = fields(key)
        kind = rec.get("t", "")
        if kind not in CODE_TYPES + ("covergroup", "user"):
            continue
        file_id = src.add(rec.get("f", ""))
        line = int(rec.get("l", 0) or 0)
        tests = by_test.get(key, [])
        need = int(rec.get("s", 1) or 1) if kind == "covergroup" else 1
        for number, own in tests:
            reached[number] += 1
            if count >= need > count - own:
                unique[number] += 1

        if kind == "covergroup":
            name = rec.get("page", "").partition("/")[2]
            group = groups.setdefault(name, {"name": nice(name), "file": file_id, "line": line, "points": {}})
            label = rec.get("B", "")
            point_name = rec.get("h", "")[len(name) + 1:]
            point_name = point_name[:-len(label) - 1] if label and point_name.endswith("." + label) else point_name
            point = group["points"].setdefault(point_name, {
                "name": point_name, "cross": "C" in rec, "weight": int(rec.get("w", 1) or 0), "line": line, "bins": []})
            column = int(rec.get("n", 0) or 0)
            definition = ""
            if not point["cross"] and not re.fullmatch(r"auto_\d+", label):
                definition = src.statement(file_id, line, column)
                if not definition.startswith(label.split("[")[0]):
                    definition = ""
            point["bins"].append({"name": label, "count": count, "need": need, "type": rec.get("Bt", ""),
                                  "parts": rec["Cb"].split(",") if rec.get("Cb") else [], "def": definition,
                                  "tests": tests})
        elif kind == "user" and plain(rec.get("o", "")).startswith("ovf_"):
            own = re.match(r"ovf_([aif])([a-z])_(.*)", plain(rec["o"]))
            scope = plain(nice(rec.get("h", "")))
            scope = scope[:-len(plain(rec["o"])) - 1]
            if own.group(1) == "f":                                # state machine counters of 'prepare'
                names = own.group(3).split("_ovf_")
                item = machines.setdefault((scope, names[0]), {
                    "name": scope + "." + names[0], "file": file_id, "line": line, "states": [], "arcs": [], "own": True})
                item["states" if own.group(2) == "s" else "arcs"].append(
                    {"count": count, "to": names[-1], "from": names[1] if own.group(2) == "t" else "", "type": "", "tests": tests})
            else:
                name = re.sub(r"_n\d+$", "", own.group(3))
                scope = re.sub(r"(\.unnamedblk\d+)+$", "", scope)
                scope = scope[:-len(name) - 1] if scope.endswith("." + name) else scope
                scope = re.sub(r"\.assert_line\d+(_n\d+)?$", "", scope)
                nth = re.search(r"^L\d+_n(\d+)$", own.group(3))
                item = checks.setdefault((file_id, line if own.group(2) != "f" else -1, own.group(3), scope), {
                    "name": "" if re.fullmatch(r"L\d+", name) else name, "scope": scope, "file": file_id, "line": line,
                    "nth": " ({})".format(nth.group(1)) if nth else "", "concurrent": own.group(1) == "a", "pass": 0, "fail": 0, "trig": None, "tests": [], "failed": []})
                if own.group(2) == "p":
                    item["pass"], item["tests"] = count, tests
                elif own.group(2) == "f":
                    item["fail"], item["failed"] = count, tests
                else:
                    item["trig"] = count
        elif kind == "user":
            covers.append({"name": nice(rec.get("h", "")) or rec.get("o", ""), "file": file_id, "line": line,
                           "count": count, "tests": tests, "src": src.statement(file_id, line, 1)})
        else:
            scope = scope_of(rec, file_id)
            if kind in ("line", "branch"):
                scope[kind].append({"file": file_id, "line": line, "what": rec.get("o", ""), "lines": line_set(rec),
                                    "body": "S" in rec, "count": count, "tests": tests, "col": int(rec.get("n", 0) or 0)})
            elif kind == "expr":
                item = scope["expr"].setdefault((file_id, line, rec.get("n", "")), {
                    "file": file_id, "line": line, "src": src.line(file_id, line).strip(), "rows": []})
                terms, result = condition_row(rec.get("o", ""))
                item["rows"].append({"terms": terms, "result": result, "count": count, "tests": tests})
            elif kind == "toggle":
                signal, _, edge = rec.get("o", "").rpartition(":")
                match = re.match(r"(.*?)((?:\[\d+\])?)$", signal)
                item = scope["toggle"].setdefault((file_id, match.group(1), line), {
                    "file": file_id, "line": line, "name": match.group(1), "bits": {}})
                bit = item["bits"].setdefault(match.group(2), [None, None])
                bit[0 if edge == "0->1" else 1] = count
            else:
                item = scope["fsm"].setdefault(rec.get("Fv", "?"), {
                    "name": rec.get("Fv", "?"), "file": file_id, "line": line, "states": [], "arcs": []})
                row = {"count": count, "to": rec.get("Ft", ""), "from": rec.get("Ff", ""), "type": rec.get("Fg", ""),
                       "tests": tests}
                item["states" if kind == "fsm_state" else "arcs"].append(row)

    model = {"title": Path.cwd().resolve().parent.name if Path.cwd().name == "sim" else Path.cwd().name,
             "made": datetime.datetime.now().strftime("%d %b %Y, %H:%M"),
             "tests": [{"name": Path(p).stem, "file": str(p).replace("\\", "/"), "result": log_result(Path(p).stem, log_dir),
                        "reached": reached[i], "unique": unique[i]} for i, p in enumerate(paths)]}
    model["groups"] = finish_groups(groups, src)
    for (name, _), item in machines.items():
        scope = scope_of({"h": name}, item["file"])
        scope["fsm"] = {k: v for k, v in scope["fsm"].items() if k != item["name"]}        # ours replaces Verilator's
        scope["fsm"][item["name"]] = item
    model["scopes"] = finish_scopes(scopes)
    model["has_sva"] = Path(sva_file).is_file()
    off = Path(sva_file).with_name("counters_off")
    model["sva_off"] = (off.read_text(encoding="utf-8", errors="replace").strip() or "unknown reason") if off.is_file() else ""
    model["asserts"], model["uncounted"] = finish_asserts(checks, src, first_failures(paths, log_dir), sva_file)
    model["covers"] = sorted(covers, key=lambda c: c["name"])
    model["files"] = src.files
    model["summary"] = summary(model)
    model["warnings"], model["no_asserts"] = warnings(model, paths, src), no_asserts(model)
    return model


def warnings(model, paths, src):
    """Things the reader must know before trusting the numbers."""
    out, oldest = [], min(os.path.getmtime(p) for p in paths)
    changed = [f["name"] for f in src.files if f["src"] and os.path.getmtime(f["name"]) > oldest + 2]
    if changed:
        out.append("Changed after the tests ran: {}. Line numbers and source text may not fit; run the tests again.".format(
            ", ".join(changed[:4]) + (" and {} more".format(len(changed) - 4) if len(changed) > 4 else "")))
    failed = [t["name"] for t in model["tests"] if t["result"] == "FAIL"]
    if failed:
        out.append("Failed tests are included in the numbers: {}.".format(", ".join(failed)))
    if model["sva_off"]:
        out.append("No assertion results: the counters could not be added to this code ({}).".format(model["sva_off"][:160]))
    return out


def no_asserts(model):
    if model["sva_off"]:
        return "No assertion results: the counters could not be added to this code. Reason: " + model["sva_off"]
    if model["uncounted"]:
        return "No assertion could be counted, see the list."
    if model["has_sva"]:
        return "No assertions in the compiled files."
    return "No assertion results: they need a compile with coverage and the ovf_cov tools ('make run' or 'make cov' with the Makefile templates)."


def finish_asserts(checks, src, failures, sva_file):
    """Pass, fail and not triggered for every counted assertion, and the list of assertions without counters."""
    try:
        listed = json.loads(Path(sva_file).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        listed = []
    info = {}
    for entry in listed:
        info.setdefault(os.path.normcase(os.path.abspath(entry["file"])), []).append(entry)
    merged = {}
    for (file_id, _, short, scope), item in checks.items():       # the fail counter can be on a later line than the assertion
        old = merged.get((file_id, short, scope))
        if not old:
            merged[file_id, short, scope] = item
            continue
        for key in ("pass", "fail"):
            old[key] += item[key]
        old["trig"] = item["trig"] if old["trig"] is None else old["trig"]
        old["tests"], old["failed"], old["line"] = old["tests"] or item["tests"], old["failed"] or item["failed"], min(old["line"], item["line"])
    out = []
    for item in merged.values():
        path = os.path.normcase(os.path.abspath(src.files[item["file"]]["name"]))
        # an assertion can be written over several lines: take the last one that starts at or before the counter
        entry = max((e for e in info.get(path, []) if e["line"] <= item["line"] and e["name"] == item["name"]),
                    key=lambda e: e["line"], default={})
        item["line"] = entry.get("line") or max((n for f, n in failures if f == path and n <= item["line"]), default=item["line"])
        if item["trig"] is not None:
            item["pass"] = min(item["pass"], max(item["trig"] - item["fail"], 0))
        item["unsure"] = entry.get("trigger") == "unknown"
        item["status"] = "FAIL" if item["fail"] else "PASS" if item["pass"] else "NOT TRIGGERED" if not item["trig"] else "NOT FINISHED"
        seen = [f for f in failures.get((path, item["line"]), []) if f[1].startswith(item["scope"].replace("$unit::", "$unit."))]
        seen = min(seen or failures.get((path, item["line"]), []) or [None]) if item["fail"] else None
        item["first"] = {"time": show_time(seen[0], seen[3]), "test": seen[2]} if seen else None
        item["src"] = src.line(item["file"], item["line"]).strip()
        item["name"] = item["name"] or "line {}{}".format(item["line"], item["nth"])
        out.append(item)
    order = {"FAIL": 0, "NOT TRIGGERED": 1, "NOT FINISHED": 2, "PASS": 3}
    return sorted(out, key=lambda a: (order[a["status"]], a["scope"], a["line"])), [e for e in listed if not e["counted"]]


def natural(text):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", text)]


def finish_groups(groups, src):
    out = []
    for group in groups.values():
        points = []
        for point in group["points"].values():
            point["bins"].sort(key=lambda b: natural(b["name"]))
            point["line"], point["expr"] = src.declaration(group["file"], max(point["line"], 1), point["name"])
            counted = [b for b in point["bins"] if not b["type"]]
            for item in counted:
                item["hit"] = item["count"] >= item["need"]
            point["hit"], point["total"] = sum(b["hit"] for b in counted), len(counted)
            point["pct"] = percent(point["hit"], point["total"])
            describe_bins(point, "auto_bin_max" in "\n".join(src.files[group["file"]]["src"] or []))
            points.append(point)
        points.sort(key=lambda p: (p["cross"], p["line"]))
        names = {p["name"]: i for i, p in enumerate(points)}
        for point in points:
            members = re.split(r"\s*,\s*", re.split(r"\biff\b", point["expr"])[0].strip()) if point["cross"] else []
            point["members"] = [names[m] for m in members if m in names]
        # SystemVerilog LRM: covergroup coverage = weighted average of its coverpoints and crosses
        used = [p for p in points if p["total"] and p["weight"]]
        weight = sum(p["weight"] for p in used)
        group["pct"] = sum(p["weight"] * 100.0 * p["hit"] / p["total"] for p in used) / weight if weight else None
        group["hit"], group["total"] = sum(p["hit"] for p in points), sum(p["total"] for p in points)
        group["line"] = min([p["line"] for p in points] or [group["line"]])
        group["points"] = points
        out.append(group)
    return sorted(out, key=lambda g: g["name"])


def describe_bins(point, own_limit):
    """Say which value an automatic bin or an array bin stands for, when that is certain."""
    names = [b["name"] for b in point["bins"]]
    size = len(names)
    if not point["cross"] and size >= 2 and size < 64 and size & (size - 1) == 0 \
            and names == ["auto_{}".format(i) for i in range(size)]:
        if own_limit:                       # option.auto_bin_max: one bin can stand for several values
            return
        width = size.bit_length() - 1
        for value, item in enumerate(point["bins"]):
            item["def"] = "value {} ({}'b{:0{}b})".format(value, width, value, width)
        return
    for item in point["bins"]:
        match = re.fullmatch(r".+\[(\d+)\]", item["name"])
        values = bin_values(item["def"]) if match else []
        if match and int(match.group(1)) < len(values):
            item["def"] = "value {}   ({})".format(values[int(match.group(1))], item["def"])


def finish_scopes(scopes):
    out = []
    for scope in scopes.values():
        for kind in ("line", "branch"):
            scope[kind].sort(key=lambda r: (r["file"], r["line"], r["col"]))
        scope["expr"] = sorted(scope["expr"].values(), key=lambda e: (e["file"], e["line"]))
        ran = {}        # (file, line) -> True when a statement or branch on that line was executed
        for row in scope["line"] + [r for r in scope["branch"] if r["body"]]:
            for number in row["lines"]:
                ran[row["file"], number] = ran.get((row["file"], number), False) or row["count"] > 0
        for item in scope["expr"]:
            # Verilator counts condition rows even when the code around the condition is never executed
            item["idle"] = not ran.get((item["file"], item["line"]), True)
            item["hit"], item["total"] = sum(r["count"] > 0 for r in item["rows"]), len(item["rows"])
        signals = []
        for item in scope["toggle"].values():
            item["bits"] = [[bit] + edges for bit, edges in sorted(item["bits"].items(), key=lambda b: natural(b[0]))]
            edges = [e for bit in item["bits"] for e in bit[1:] if e is not None]
            item["hit"], item["total"] = sum(e > 0 for e in edges), len(edges)
            signals.append(item)
        scope["toggle"] = sorted(signals, key=lambda s: (s["line"], s["name"]))
        scope["fsm"] = sorted(scope["fsm"].values(), key=lambda f: f["name"])
        scope["score"] = scores(scope)
        out.append(scope)
    return sorted(out, key=lambda s: (s["kind"], natural(s["name"])))


def scores(scope):
    """{type: [hit, total]} of one module instance or class."""
    out = {}
    for kind in ("line", "branch"):
        out[kind] = [sum(r["count"] > 0 for r in scope[kind]), len(scope[kind])]
    for kind in ("expr", "toggle"):
        out[kind] = [sum(i["hit"] for i in scope[kind]), sum(i["total"] for i in scope[kind])]
    states = [s for f in scope["fsm"] for s in f["states"]]
    # transitions that exist only because of reset are not counted (same rule as verilator_coverage)
    arcs = [a for f in scope["fsm"] for a in f["arcs"] if not a["type"].startswith("reset")]
    out["fsm_state"] = [sum(s["count"] > 0 for s in states), len(states)]
    out["fsm_arc"] = [sum(a["count"] > 0 for a in arcs), len(arcs)]
    return {k: v for k, v in out.items() if v[1]}


def summary(model):
    out = {}
    for part in ("design", "testbench"):
        sums = {}
        for scope in model["scopes"]:
            if scope["kind"] == part:
                for kind, (hit, total) in scope["score"].items():
                    old = sums.get(kind, [0, 0])
                    sums[kind] = [old[0] + hit, old[1] + total]
        out[part] = {k: sums[k] for k in CODE_TYPES if k in sums}
    used = [g for g in model["groups"] if g["pct"] is not None]
    out["functional"] = {"pct": sum(g["pct"] for g in used) / len(used) if used else None,
                         "hit": sum(g["hit"] for g in used), "total": sum(g["total"] for g in used)}
    out["asserts"] = {s: sum(a["status"] == s for a in model["asserts"]) for s in ("PASS", "FAIL", "NOT TRIGGERED", "NOT FINISHED")}
    out["covers"] = [sum(c["count"] > 0 for c in model["covers"]), len(model["covers"])]
    return out


# ------------------------------------------------------------------ terminal report
class Text:
    def __init__(self, color):
        self.color, self.rows = color, []

    def add(self, text="", mark=""):
        code = {"hit": "32", "miss": "31", "head": "1", "soft": "2"}.get(mark)
        self.rows.append("\033[{}m{}\033[0m".format(code, text) if self.color and code else text)

    def head(self, text):
        self.add()
        self.add(text, "head")
        self.add("=" * len(text), "head")
        self.mark = len(self.rows)

    def nothing(self, text):
        """Under a heading without any row."""
        if len(self.rows) == self.mark:
            self.add("  " + text, "hit")


def ranges(numbers):
    out, numbers = [], sorted(set(numbers))
    for number in numbers:
        if out and number == out[-1][1] + 1:
            out[-1][1] = number
        else:
            out.append([number, number])
    return ", ".join(str(a) if a == b else "{}-{}".format(a, b) for a, b in out)


def text_report(model, only, missed, part, limit, color):
    t = Text(color)
    total = model["summary"]
    parts = ["design", "testbench"] if part == "all" else [part]
    t.add("Coverage report: {}   ({})".format(model["title"], model["made"]), "head")
    t.add("Tests merged: " + ", ".join(x["name"] + (" (" + x["result"] + ")" if x["result"] else "") for x in model["tests"]))

    for text in model["warnings"]:
        t.add("Note: " + text, "miss")

    if "summary" in only:
        t.head("Summary")
        for name in ("design", "testbench"):
            for kind, (hit, count) in total[name].items():
                t.add("  {:<10} {:<15} {}   {} of {}".format(name, LABEL[kind], show(percent(hit, count)), hit, count))
        f = total["functional"]
        if f["total"]:
            t.add("  {:<10} {:<15} {}   {} of {} bins".format("functional", "Covergroups", show(f["pct"]), f["hit"], f["total"]))
        if model["asserts"]:
            t.add("  {:<10} {:<15} {}".format("assertion", "Assert", ", ".join(
                "{} {}".format(n, s) for s, n in total["asserts"].items() if n)), "miss" if total["asserts"]["FAIL"] else "")
        if total["covers"][1]:
            hit, count = total["covers"]
            t.add("  {:<10} {:<15} {}   {} of {}".format("assertion", "Cover property", show(percent(hit, count)), hit, count))

    if "functional" in only:
        t.head("Functional coverage: covergroups, coverpoints and bins")
        if not model["groups"]:
            t.add("  No covergroups found.")
        for group in model["groups"]:
            if missed and group["hit"] == group["total"]:
                continue
            t.add("Covergroup {}   {}   {} of {} bins".format(group["name"], show(group["pct"]).strip(), group["hit"], group["total"]), "head")
            for point in group["points"]:
                if missed and point["hit"] == point["total"]:
                    continue
                t.add("  {} {}   {}   {} of {} bins{}".format(
                    "Cross     " if point["cross"] else "Coverpoint", point["name"], show(point["pct"]).strip(), point["hit"],
                    point["total"], "" if point["weight"] == 1 else "   weight {}".format(point["weight"])))
                rows = [b for b in point["bins"] if not missed or not b.get("hit", True)]
                rows.sort(key=lambda b: (bool(b["type"]), b.get("hit", False)))
                width = min(max([len(b["name"]) for b in rows] or [0]), 34)
                for item in rows[:limit]:
                    if item["type"]:
                        bad = item["type"] == "illegal" and item["count"]
                        t.add("    {:<7} {:<{}} {:>8} hits   {}".format(
                            "ILLEGAL" if bad else "  -", item["name"], width, item["count"], item["type"] + " bin, not counted"),
                            "miss" if bad else "soft")
                    else:
                        note = "   needs {}".format(item["need"]) if item["need"] > 1 else ""
                        t.add("    {:<7} {:<{}} {:>8} hits{}{}".format(
                            "HIT" if item["hit"] else "MISS", item["name"], width, item["count"], note,
                            "   " + item["def"] if item["def"] else ""), "hit" if item["hit"] else "miss")
                if len(rows) > limit:
                    t.add("    ... {} more bins (use --full, or the HTML report)".format(len(rows) - limit), "soft")
            t.add()
        t.nothing("Nothing missed: every bin is hit.")

    def place(item):
        return "{}:{}".format(model["files"][item["file"]]["name"], item["line"])

    if "condition" in only:
        t.head("Condition coverage")
        if any(s["expr"] and s["kind"] in parts for s in model["scopes"]):
            t.add("Each row shows input values that decide the result. Coverage = rows hit / all rows.", "soft")
            t.mark += 1
        for scope in model["scopes"]:
            for item in scope["expr"]:
                if scope["kind"] not in parts or (missed and item["hit"] == item["total"]):
                    continue
                t.add()
                t.add("{}   {}   {}   {} of {} rows".format(scope["name"], place(item), show(percent(item["hit"], item["total"])).strip(),
                                                          item["hit"], item["total"]), "head")
                t.add("  " + item["src"])
                if item["idle"]:
                    t.add("    Note: this line was never executed; Verilator counts the input values anyway.", "miss")
                for row in item["rows"]:
                    if missed and row["count"]:
                        continue
                    t.add("    {:<5} {:>8} hits   {} => {}".format("HIT" if row["count"] else "MISS", row["count"], ", ".join(
                        ("({})={}" if " " in term[0] else "{}={}").format(*term) for term in row["terms"]), row["result"]), "hit" if row["count"] else "miss")

        t.nothing("Nothing missed: every row is hit." if any(s["expr"] and s["kind"] in parts for s in model["scopes"]) else "No conditions with more than one input.")

    if "code" in only:
        t.head("Code coverage: what is not covered")
        for scope in model["scopes"]:
            if scope["kind"] not in parts or all(h == n for h, n in scope["score"].values()):
                continue
            t.add()
            t.add("{} ({})   {}".format(scope["name"], scope["kind"], "   ".join(
                "{} {}".format(LABEL[k], show(percent(*v)).strip()) for k, v in scope["score"].items())), "head")
            lines = {}
            for row in scope["line"]:
                if not row["count"]:
                    lines.setdefault(row["file"], []).extend(row["lines"])
            for file_id, numbers in lines.items():
                t.add("  MISS  lines {}   {}".format(ranges(numbers), model["files"][file_id]["name"]), "miss")
            for row in scope["branch"]:
                if not row["count"]:
                    t.add("  MISS  branch '{}' at {}   {}".format(row["what"], place(row), source_line(model, row)), "miss")
            for item in scope["toggle"]:
                if item["hit"] < item["total"]:
                    never = [(item["name"] if item["bits"][0][0] else "") + b[0] + " " + e for b in item["bits"]
                             for e, n in (("0->1", b[1]), ("1->0", b[2])) if n == 0]
                    t.add("  MISS  toggle {}   {}".format(item["name"], ", ".join(n.replace(item["name"], "").strip() for n in never[:12])
                                                         + (" ..." if len(never) > 12 else "")), "miss")
            for item in scope["fsm"]:
                for row in item["states"] + item["arcs"]:
                    if not row["count"] and not row["type"].startswith("reset"):
                        t.add("  MISS  FSM {}   {}".format(item["name"], (row["from"] + " -> " if row["from"] else "state ") + row["to"]), "miss")

        t.nothing("Nothing missed.")

    if "assert" in only:
        t.head("Assertions")
        if not model["asserts"]:
            t.add("  " + no_asserts(model))
        for item in model["asserts"]:
            if missed and item["status"] == "PASS":
                continue
            t.add("  {:<14} {}.{}   {}".format(item["status"], item["scope"], item["name"], place(item)), {"PASS": "hit", "FAIL": "miss"}.get(item["status"], "head"))
            t.add("                 {}{} passed, {} failed{}".format("" if item["trig"] is None else "{} triggered, ".format(item["trig"]),
                  item["pass"], item["fail"], ", first at {first[time]} in test {first[test]}".format(**item) if item["first"] else ""))
            if item["unsure"]:
                t.add("                 Note: passes can include cycles in which the condition did not happen.", "soft")
        for item in model["uncounted"]:
            t.add("  NOT COUNTED    {}   {}:{}   {}".format(item["name"] or "(no name)", item["file"], item["line"], item["why"]), "soft")

        t.nothing("Nothing missed: every assertion was triggered and passed.")

    if "cover" in only and model["covers"]:
        t.head("Cover properties")
        for item in model["covers"]:
            if not missed or not item["count"]:
                t.add("    {:<5} {:>8} hits   {}   {}".format("HIT" if item["count"] else "MISS", item["count"], item["name"], place(item)),
                      "hit" if item["count"] else "miss")
        t.nothing("Nothing missed.")
    return "\n".join(t.rows) + "\n"


def source_line(model, row):
    src = model["files"][row["file"]]["src"]
    return src[row["line"] - 1].strip() if src and 0 < row["line"] <= len(src) else ""


# ------------------------------------------------------------------ HTML report
def html_report(model, out_dir):
    page = Path(__file__).resolve().with_name("report_page.html")
    if not page.is_file():
        stop("report_page.html is missing next to ovf_cov.py")
    data = json.dumps(model, separators=(",", ":"), ensure_ascii=True).replace("</", "<\\/").replace("<!--", "<\\u0021--")
    out = Path(out_dir)
    if out.exists() and not out.is_dir():
        stop("{} is a file; give a folder name with -o".format(out))
    out.mkdir(parents=True, exist_ok=True)
    target = out / "index.html"
    if target.is_file() and not re.search(r"<title>[^<]*[Cc]overage", target.read_text(encoding="utf-8", errors="replace")[:4000]):
        stop("{} is not a coverage report, so it is not replaced. Give another folder with -o".format(target))
    target.write_text(page.read_text(encoding="utf-8").replace("@@DATA@@", data), encoding="utf-8")
    return target


SECTIONS = ("summary", "functional", "condition", "code", "assert", "cover")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("report", "report in the terminal"), ("html", "HTML report"),
                       ("assert", "assertion table")):
        p = sub.add_parser(name, help=text)
        p.add_argument("files", nargs="*", help="coverage files, one per test (default: cov/*.dat)")
        p.add_argument("--rtl", action="append", default=[], metavar="DIR", help="design folder; everything else counts as testbench")
        p.add_argument("--logs", default="logs", metavar="DIR", help="folder with <test>.log (default: logs)")
        p.add_argument("--title", help="project name in the report")
        p.add_argument("--sva", default="ovf_src/ovf_assert.json", metavar="FILE", help="assertion list written by 'prepare'")
        if name == "assert":
            p.add_argument("--missed", action="store_true", help="only failed and not triggered assertions")
            continue
        if name == "report":
            p.add_argument("--missed", action="store_true", help="only what is not covered")
            p.add_argument("--only", help="sections, comma separated: " + ", ".join(SECTIONS))
            p.add_argument("--part", choices=("design", "testbench", "all"), default="design",
                           help="code and condition details of the design (default), the testbench, or all")
            p.add_argument("--full", action="store_true", help="all bins of large crosses (default: 40 per coverpoint)")
            p.add_argument("-o", "--out", metavar="FILE", help="also save the complete report in this file")
        else:
            p.add_argument("-o", "--out", default="cov_report", metavar="DIR", help="output folder (default: cov_report)")
    p = sub.add_parser("open", help="open the HTML report in the browser")
    p.add_argument("out", nargs="?", default="cov_report", metavar="DIR")
    p = sub.add_parser("prepare", help="copies of the sources with counters for assertions and state machines")
    p.add_argument("--out", default="ovf_src", metavar="DIR", help="folder for the copies (default: ovf_src)")
    p.add_argument("--lines", action="store_true", help="print one file per line")
    p.add_argument("--no-fsm", action="store_true", help="no state machine counters")
    p.add_argument("--results", action="store_true", help="also a signal ASSERT_<name> (INACTIVE, PASS, FAIL) for the waveform")
    args, rest = parser.parse_known_args()
    if args.command == "prepare":
        from ovf_prepare import prepare
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="surrogateescape")      # file names such as größe.sv
        files, notes = prepare(rest, args.out, not args.no_fsm, args.results)
        print(("\n" if args.lines else " ").join(files))
        print("\n".join("ovf_cov: " + n for n in notes), file=sys.stderr)
        return
    if rest:
        parser.error("unknown option: " + " ".join(rest))

    if args.command == "open":
        page = Path(args.out, "index.html").resolve()
        if not page.is_file():
            stop("{} not found: run 'ovf_cov.py html' first".format(page))
        print("Opening", page)
        if os.name == "posix" and sys.platform != "darwin" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            stop("no screen in this terminal (SSH or Docker?). Open the file on your desktop, or read cov_details.txt here")
        if not webbrowser.open(page.as_uri()):
            stop("no browser found; open the file yourself")
        return

    files = [f for a in args.files for f in (sorted(glob.glob(a)) or [a])] or sorted(glob.glob("cov/*.dat")) or sorted(glob.glob("coverage.dat"))
    if not files:
        stop("no coverage files: run the tests with coverage first (make cov), or name the .dat files")
    for name in files:
        if not Path(name).is_file():
            stop("file not found: " + name)
    if args.command == "report" and args.out and Path(args.out).is_file():
        with open(args.out, encoding="utf-8", errors="replace") as old:
            if not old.readline().startswith("Coverage report"):
                stop("{} is not a coverage report, so it is not replaced. Give another name with -o".format(args.out))
    model = build(files, args.rtl, args.logs, args.sva)
    if args.title:
        model["title"] = args.title

    if args.command == "html":
        target = html_report(model, args.out)
        print("HTML report: {}   (open with: ovf_cov.py open{})".format(target.as_posix(), "" if args.out == "cov_report" else " " + args.out))
        return
    if args.command == "assert":
        args.only, args.part, args.full, args.out = "assert,cover", "all", True, None
    only = [s.strip() for s in args.only.split(",")] if args.only else list(SECTIONS)
    for name in only:
        if name not in SECTIONS:
            stop("unknown section '{}' (use: {})".format(name, ", ".join(SECTIONS)))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    try:
        sys.stdout.write(text_report(model, only, args.missed, args.part, 10 ** 9 if args.full else 40, color))
        sys.stdout.flush()
    except OSError:                                        # '| head' or 'q' in less closed the pipe (on Windows: error 22)
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    if args.out:
        Path(args.out).write_text(text_report(model, SECTIONS, False, "all", 10 ** 9, False), encoding="utf-8")


if __name__ == "__main__":
    main()
