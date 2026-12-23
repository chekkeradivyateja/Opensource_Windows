"""ovf_prepare.py - counters for assertion pass/fail and state machines (used by 'ovf_cov.py prepare').

Verilator's coverage file has no assertion results, and its FSM coverage does not find state machines with
'negedge rst_n'. This module writes COPIES of the source files with small counters added; the copies are compiled
only for the coverage build. Your own files are never changed. The counters use 'cover', so the results are in the
normal coverage file. `line directives keep the file names and line numbers of the originals in all messages.

  a: assert property (p) else $error("x");
becomes (on the same line)
  a: assert property (p) begin ovf_ap_a: cover (1); end else begin ovf_af_a: cover (1); $error("x"); end
"""
import json
import re
from pathlib import Path

WORD = re.compile(r"[A-Za-z_]\w*")
MESSAGE = "ovf_assert FAIL"
STOP = re.compile(r"\$stop\b([ \t]*\([ \t]*\d*[ \t]*\))?")
UNIT = re.compile(r"\bvirtual\s+interface\b|\b(module|macromodule|interface|program|checker)\b.*?\bend(?:module|interface|program|checker)\b", re.S)
DIRECTIVES = {"ifdef", "ifndef", "elsif", "else", "endif", "include", "define", "undef", "line", "timescale"}


class Skip(Exception):
    """This construct is left as it is."""


def mask(text, defines=True):
    """Same length as text, with comments, strings and (defines=True) `define lines blanked."""
    pattern = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"' + (r'|`define\b(?:\\\r?\n|[^\n])*' if defines else ""), re.S)
    return pattern.sub(lambda m: re.sub(r"[^\n]", " ", m.group()) if m.group()[0] != '"'
                       else '"' + re.sub(r"[^\n]", "_", m.group()[1:-1]) + '"', text)


def real_stop(text):
    for match in reversed(list(STOP.finditer(mask(text, False)))):
        text = text[:match.start()] + '$fatal(1, "$stop")' + text[match.end():]
    return text


def units(code):
    """[(start, end)] of every module, interface, program and checker."""
    return [match.span() for match in UNIT.finditer(code) if match.group(1)]


def outside(code):
    """code with all modules and interfaces blanked: packages, classes, included files."""
    out, at = [], 0
    for start, end in units(code):
        out += [code[at:start], newlines(code[start:end])]
        at = end
    return "".join(out) + code[at:]


def newlines(text):
    return "\n" * text.count("\n")


def space(code, at):
    while at < len(code) and code[at].isspace():
        at += 1
    return at


def closing(code, at):
    """Position after the bracket that closes the one at 'at'."""
    depth = 0
    for pos in range(at, len(code)):
        depth += code[pos] in "([{"
        depth -= code[pos] in ")]}"
        if depth == 0:
            return pos + 1
    raise Skip("brackets do not match")


def word_at(code, at):
    match = WORD.match(code, at)
    return match.group() if match else ""


def statement_end(code, at):
    """Position after the statement that starts at 'at'."""
    at = space(code, at)
    word = word_at(code, at)
    label = re.compile(r"[A-Za-z_]\w*\s*:(?!:)\s*").match(code, at)
    if label and word not in ("begin", "fork", "default"):
        return statement_end(code, label.end())
    if word in ("begin", "fork", "case", "casez", "casex", "randcase"):
        depth = 0
        for match in re.compile(r"\b(begin|end|fork|join(?:_any|_none)?|case[zx]?|randcase|endcase)\b").finditer(code, at):
            opens = match.group() in ("begin", "fork", "case", "casez", "casex", "randcase")
            depth += 1 if opens else -1
            if depth == 0:
                name = re.compile(r"\s*:\s*[A-Za-z_]\w*").match(code, match.end())
                return name.end() if name else match.end()
        raise Skip("begin without end")
    if word in ("unique", "unique0", "priority"):
        return statement_end(code, at + len(word))
    if word in ("if", "for", "foreach", "while", "repeat", "wait"):
        at = statement_end(code, closing(code, space(code, at + len(word))))
        if word == "if":
            after = space(code, at)
            if word_at(code, after) == "else":
                return statement_end(code, after + 4)
        return at
    if word in ("forever", "do"):
        raise Skip("loop in the action")
    if code.startswith("`", at):                                  # macro call such as `uvm_error("ID", "text")
        end = at + 1 + len(word_at(code, at + 1))
        if word_at(code, at + 1) in DIRECTIVES:
            raise Skip("`{} inside the assertion".format(word_at(code, at + 1)))
        after = space(code, end)
        end = closing(code, after) if code.startswith("(", after) else end
        after = space(code, end)
        return after + 1 if code.startswith(";", after) else end
    while at < len(code):
        if code[at] in "([{":
            at = closing(code, at)
            continue
        if code[at] == ";":
            return at + 1
        at += 1
    raise Skip("statement without ;")


# ------------------------------------------------------------------ assertions
def strip_clock(spec):
    """'@(posedge clk) disable iff (r) body' -> ('@(posedge clk) disable iff (r)', 'body')"""
    at = space(spec, 0)
    start = at
    if spec.startswith("@", at):
        after = space(spec, at + 1)
        at = closing(spec, after) if spec.startswith("(", after) else after + len(word_at(spec, after))
    after = space(spec, at)
    match = re.compile(r"disable\s+iff\s*").match(spec, after)
    if match:
        at = closing(spec, match.end())
    return spec[start:at].strip(), spec[at:].strip()


def antecedent(body):
    """Text before a top-level |-> or |=> ; '' when the property has none."""
    body = body.strip()
    while body.startswith("(") and closing(body, 0) == len(body):
        body = body[1:-1].strip()
    if re.match(r"(not|if|case|always|s_always|nexttime|s_nexttime|s_eventually|eventually)\b", body):
        return ""
    depth = 0
    for at, char in enumerate(body):
        depth += char in "([{"
        depth -= char in ")]}"
        if depth == 0 and body[at:at + 3] in ("|->", "|=>"):
            return body[:at].strip()
    return ""


def trigger(spec, properties):
    """cover property text that counts how often the assertion was triggered, or ''."""
    head, body = strip_clock(spec)
    call = re.fullmatch(r"([A-Za-z_]\w*)\s*(\(.*\))?", body, re.S)
    if call:
        if call.group(1) not in properties:
            return ""
        formals, text = properties[call.group(1)]
        if text is None:
            return ""
        values = split_list(call.group(2)[1:-1]) if call.group(2) else []
        if len(values) != len(formals) or any(v.startswith(".") for v in values):
            return ""
        value_of = dict(zip(formals, values))
        if formals:
            text = re.sub(r"(?<![\w.$])({})\b".format("|".join(map(re.escape, formals))), lambda m: "(" + value_of[m.group(1)] + " )", text)
        inner, body = strip_clock(text)
        if inner and head:
            return ""
        head = head or inner
    left = antecedent(body)
    if not left or "$]" in left.replace(" ", ""):
        return ""
    return re.sub(r"\s+", " ", "{} ({} )".format(head, left)).strip()


def has_trigger(spec, properties):
    """True when the property is (or may be) an implication."""
    body = strip_clock(spec)[1]
    call = re.fullmatch(r"([A-Za-z_]\w*)\s*(\(.*\))?", body, re.S)
    if call:
        body = (properties.get(call.group(1), ((), None))[1] or "|->") if call.group(1) in properties or call.group(2) else ""
    return "|->" in body or "|=>" in body


def split_list(text):
    out, depth, start = [], 0, 0
    for at, char in enumerate(text):
        depth += char in "([{"
        depth -= char in ")]}"
        if char == "," and depth == 0:
            out.append(text[start:at].strip())
            start = at + 1
    last = text[start:].strip()
    return out + [last] if last or out else []


def find_properties(code):
    """{name: (formal names, body)}; body is None when it uses local variables."""
    out = {}
    for match in re.finditer(r"\bproperty\s+([A-Za-z_]\w*)\s*", code):
        end = code.find("endproperty", match.end())
        if end < 0:
            continue
        at, formals = match.end(), []
        try:
            if code.startswith("(", at):
                after = closing(code, at)
                formals = [re.split(r"=", f)[0].split()[-1] for f in split_list(code[at + 1:after - 1]) if f.split()]
                at = after
        except Skip:
            continue
        body = code[code.find(";", at) + 1:end].strip().rstrip(";")
        item = (formals, None if ";" in body else body)
        # the same name twice (generate blocks, two packages): not known which one is meant
        out[match.group(1)] = item if out.get(match.group(1), item) == item else (formals, None)
    return out


def with_if(spec, properties):
    """True for 'if (a) p1 else p2' and 'case' in a property: Verilator allows no pass action there."""
    body = strip_clock(spec)[1]
    call = re.match(r"([A-Za-z_]\w*)\s*(\(.*\))?$", body, re.S)
    if call and call.group(1) in properties:
        body = properties[call.group(1)][1] or ""
    return bool(re.search(r"\b(if|case)\b", body))


def procedural_head(code, at):
    """True when the assertion is the body of 'always @(...)', 'if (...)' or 'else': no second statement may follow."""
    while True:
        while at and code[at - 1].isspace():
            at -= 1
        start = code.rfind("\n", 0, at) + 1
        if not code[start:at].lstrip().startswith("`"):
            break
        at = start                                                     # skip `include, `ifdef and macro lines
    before = code[max(at - 300, 0):at]
    if not before or before.endswith((";", "end", "begin")):
        return False
    return not re.search(r"(\bend\w+|\bbegin\s*:\s*\w+|\bend\w*\s*:\s*\w+)$", before)


def header_end(code, start):
    """Position after the ';' that ends the header of the module or interface at 'start'."""
    at = code.index(word_at(code, start), start)
    while at < len(code):
        if code[at] in "([{":
            at = closing(code, at)
            continue
        if word_at(code, at) == "import" and not (code[at - 1].isalnum() or code[at - 1] == "_"):
            at = code.index(";", at)                          # module m import p::*; (input a);
            after = space(code, at + 1)
            if code[after] not in "(#" and word_at(code, after) != "import":
                return at + 1
        elif code[at] == ";":
            return at + 1
        at += 1
    raise Skip("module header not known")


def clock_of(spec, code, unit):
    """'@(posedge clk)' of a property, or '' when it is not known. unit = text of its module, code = other places to look."""
    event = re.compile(r"@\s*(\(|[A-Za-z_][\w.]*)")

    def first(text):
        match = event.search(text)
        if not match:
            return ""
        return text[match.start():closing(text, match.start(1)) if match.group(1) == "(" else match.end()]
    found = first(spec)
    call = re.match(r"\s*(?:disable\s+iff\s*\([^()]*\)\s*)?([A-Za-z_]\w*)\s*(\(.*\))?\s*$", spec, re.S)
    if not found and call:
        body = next((m for text in (unit, code) for m in re.finditer(
            r"\bproperty\s+{}\s*(\([^;]*\))?\s*;(.*?)\bendproperty\b".format(call.group(1)), text, re.S)), None)
        if body:
            found = first(body.group(2))
            formals = [re.split(r"=", f)[0].split()[-1] for f in split_list((body.group(1) or "()")[1:-1]) if f.split()]
            values = split_list(call.group(2)[1:-1]) if call.group(2) else []
            if any(re.search(r"\b{}\b".format(f), found) for f in formals):
                if len(values) != len(formals) or any(v.startswith(".") for v in values):
                    return ""
                value_of = dict(zip(formals, values))
                found = WORD.sub(lambda m: value_of.get(m.group(), m.group()), found)
    if not found:
        default = re.search(r"\bdefault\s+clocking\b[^@;]*", unit)
        found = first(unit[default.end():]) if default and unit.startswith("@", default.end()) else ""
    return "" if "[" in found else re.sub(r"\s+", " ", found)        # clk[i] of a generate loop is not known at the end of the module


LATER = r"##|\[\s*(\*|=|->)|\|->|\|=>|#-#|#=#|\b(s_)?(until|until_with|nexttime|eventually|always)\b|\b(within|throughout|intersect|first_match)\b"


def with_sequences(text, code):
    """The text with each named sequence of one clock (no arguments, clock or delay in it) written out."""
    plain = {}
    for match in re.finditer(r"\bsequence\s+([A-Za-z_]\w*)\s*(\(\s*\)\s*)?;(.*?)\bendsequence\b", code, re.S):
        body = re.sub(r"\s+", " ", match.group(3)).strip().rstrip(";").strip()
        good = body and not re.search(LATER + r"|[;@]", body) and plain.get(match.group(1), body) == body
        plain[match.group(1)] = body if good else ""            # "": not one clock, or two sequences with this name
    for name in re.findall(r"\bsequence\s+([A-Za-z_]\w*)", code):
        plain.setdefault(name, "")
    for _ in range(4):                                          # a sequence may use another one
        text = re.sub(r"(?<![\w$.'`])([A-Za-z_]\w*)\b(?!\s*\()", lambda m: "({} )".format(plain[m.group(1)]) if plain.get(m.group(1)) else m.group(), text)
    return text


def result_delay(spec, properties, code):
    """When does an implication have its result? (True, clocks after the trigger), (True, None) = not a fixed number,
    (False, None) = no implication. Verilator also counts a pass when some implications were not triggered at all."""
    body = strip_clock(spec)[1]
    call = re.fullmatch(r"([A-Za-z_]\w*)\s*(\(.*\))?", body, re.S)
    if call and properties.get(call.group(1), ((), None))[1]:
        body = strip_clock(properties[call.group(1)][1])[1]
        call = re.fullmatch(r"([A-Za-z_]\w*)\s*(\(.*\))?", body, re.S)
    body = with_sequences(body, code)
    while body.startswith("(") and closing(body, 0) == len(body):
        body = body[1:-1].strip()
    left = antecedent(body)
    if not left:
        # an implication inside 'not (...)' and similar, or a property whose text is not known
        unknown = call and call.group(1) not in ("not", "always", "s_always", "strong", "weak") and (call.group(1) in properties or call.group(2))
        return bool("|->" in body or "|=>" in body or unknown), None
    right = body[body.index(left) + len(left):].strip()
    delay, right = 1 if right.startswith("|=>") else 0, right[3:].strip()
    named = set(re.findall(r"\b(?:sequence|property)\s+([A-Za-z_]\w*)", code))
    uses = lambda text: named & set(re.findall(r"(?<![\w$.'`])[A-Za-z_]\w*", re.sub(r"\s*\.\s*", ".", text)))      # not x.name, a signal
    match = re.match(r"##\s*(\d+)\b", right)
    if match:
        delay, right = delay + int(match.group(1)), right[match.end():]
    if not re.search(LATER, right) and not uses(right):
        return True, delay
    # a condition of one clock with a longer check: Verilator itself counts no pass without the trigger
    return (False, None) if not re.search(LATER, left) and not uses(left) else (True, None)


def used_signals(spec, clock, code):
    """Names in the assertion in the order they are written; properties and sequences are followed to the signals in them."""
    name = re.compile(r"(?<![\w$.'`])[A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*)*")
    out = []

    def add(text, value_of, depth):
        for match in name.finditer(text):
            word = re.sub(r"\s", "", match.group())
            first, _, rest = word.partition(".")
            if first in value_of:
                actual, outer = value_of[first]
                if rest:
                    add(actual.strip() + "." + rest, outer, depth)
                else:
                    add(actual, outer, depth)
                continue
            body = depth < 8 and not rest and re.search(
                r"\b(property|sequence)\s+{}\s*(\([^;]*\))?\s*;(.*?)\bend\1\b".format(word), code, re.S)
            if body:
                formals = [re.split(r"=", f)[0].split()[-1] for f in split_list((body.group(2) or "()")[1:-1]) if f.split()]
                after = space(text, match.end())
                values = split_list(text[after + 1:closing(text, after) - 1]) if text.startswith("(", after) else []
                add(body.group(3), {f: (v, value_of) for f, v in zip(formals, values)}, depth + 1)
            elif word not in out:
                out.append(word)
    add(clock + " " + spec, {}, 0)
    return out


RESULTS = """// made by ovf_prepare.py: the values of the ASSERT_... rows in the waveform
/*verilator lint_off TIMESCALEMOD*/
package ovf_results;
  typedef enum logic [1:0] {INACTIVE = 0, PASS = 1, FAIL = 2} result_t;
endpackage
/*verilator lint_on TIMESCALEMOD*/
"""


def dump_calls(text, taken):
    """The testbench's own $dumpfile, $dumpvars, ... are left out: the assertion waveform has its own file."""
    code, out = mask(text, False), []
    for match in re.finditer(r"\$dump(file|vars|on|off|all|flush|limit|ports\w*)\b", code):
        end = space(code, match.end())
        end = closing(code, end) if code.startswith("(", end) else match.end()
        if not any(s <= match.start() < e for s, e, _ in taken):
            out.append((match.start(), end, newlines(text[match.start():end])))
    return out


def count_assertions(text, code, name, shared, found, results=None):
    """[(start, end, new text)] for all assertions of one file. shared = properties of packages and included files.
    results: None, or the code of the packages; then every assertion in a module gets the signal ASSERT_<name>."""
    edits, used, done = [], {}, 0
    status = {}                                               # {start of the module: [(name, clock)]}
    own = [(start, end, dict(shared, **find_properties(code[start:end]))) for start, end in units(code)]
    for match in re.finditer(r"`define\s+(\w+)((?:\\\n|[^\n])*)", mask(text, False)):
        if re.search(r"\b(assert|assume)\b", match.group(2)):
            found.append({"file": name, "line": text.count("\n", 0, match.start()) + 1, "name": "`" + match.group(1), "counted": False,
                          "why": "assertion made by a macro", "trigger": "none"})
    calls = []                                                # macro calls: no `line is possible inside their arguments
    for match in re.finditer(r"`\w+\s*\(", code):
        try:
            calls.append((match.start(), closing(code, match.end() - 1)))
        except (Skip, IndexError):
            pass
    for match in re.finditer(r"\b(assert|assume)\b", code):
        at = space(code, match.end())
        line = code.count("\n", 0, match.start()) + 1
        first = max(match.start() - 300, 0)
        before = re.search(r"(?<![\w'$.])([A-Za-z_]\w*)\s*:\s*$", code[first:match.start()])
        label = before.group(1) if before else ""
        entry = {"file": name, "line": line, "name": label, "counted": True, "why": "", "trigger": "none"}
        concurrent = word_at(code, at) == "property"
        if not concurrent and not code.startswith("(", at):
            if word_at(code, at) == "final" or code.startswith("#", at):
                entry.update(counted=False, why="deferred assertion (assert final / assert #0)")
                found.append(entry)
            continue
        found.append(entry)
        properties = next((p for start, end, p in own if start <= match.start() < end), shared)
        try:
            if match.start() < done:
                raise Skip("inside the action of another assertion")
            open_at = space(code, at + 8) if concurrent else at
            if not code.startswith("(", open_at):
                raise Skip("form not known")
            close = closing(code, open_at)
            if concurrent and with_if(code[open_at + 1:close - 1], properties):
                raise Skip("property with if or case")
            short = re.sub(r"\W", "_", label) or "L{}".format(line)
            used[short] = used.get(short, 0) + 1
            if used[short] > 1:
                short += "_n{}".format(used[short])
            row = re.sub(r"^L(?=\d+$)", "line", short) if not label else short      # name of its row in the waveform
            kind = "a" if concurrent else "i"
            passed = "ovf_{}p_{}: cover (1);".format(kind, short)
            unit = next(((start, end) for start, end, p in own if start <= match.start() < end), None)
            mark = ""
            if results is not None and unit:
                spec = code[open_at + 1:close - 1]
                clock = clock_of(spec, results, code[unit[0]:unit[1]]) if concurrent and word_at(code, unit[0]) != "program" else ""
                gate, delay = result_delay(spec, properties, code + results) if concurrent else (False, None)
                follow = trigger(spec, properties) if gate and not procedural_head(code, first + before.start() if before else match.start()) else ""
                if gate and (delay is None or not follow or '"' in follow):
                    entry["no_row"] = "it is not certain when it was triggered"
                else:
                    mark = ("/*verilator coverage_off*/ if ({1}ovf_t_{0} != $realtime || ASSERT_{0} != ovf_results::FAIL) ASSERT_{0} = ovf_results::{2}; "
                            "ovf_t_{0} = $realtime; /*verilator coverage_on*/ ")
                if mark and gate:                                 # a pass counts only together with its trigger; either may run first
                    both = ("/*verilator coverage_off*/ ovf_{1}_{0} = $realtime; if (ovf_{2}_{0} == $realtime && (ovf_t_{0} != $realtime || "
                            "ASSERT_{0} != ovf_results::FAIL)) begin ASSERT_{0} = ovf_results::PASS; ovf_t_{0} = $realtime; end /*verilator coverage_on*/ ")
                    passed += " " + both.format(row, "p", "g")
                elif mark:
                    passed += " " + mark.format(row, "", "PASS")
            failed = ('ovf_{0}f_{1}: cover (1); begin static bit _ovf_seen = 0; /*verilator coverage_off*/ if (!_ovf_seen) begin '
                      '_ovf_seen = 1; $display("{2} {3}:{4} %m at %0d (unit 1e%0d s)", '
                      '$c64("vlSymsp->_vm_contextp__->time()"), $signed($c32("vlSymsp->_vm_contextp__->timeprecision()"))); end /*verilator coverage_on*/ end').format(
                          kind, short, MESSAGE, name, line)
            if mark:
                failed += " " + mark.format(row, "1 || ", "FAIL")
            # Verilator takes no coverage of a block with $error in it, so the added $error needs its own 'if'
            default = "/*verilator coverage_off*/ if (1) $error(\"'{}' failed.\"); /*verilator coverage_on*/".format(match.group(1))
            start = space(code, close)
            end, gap = start, newlines(text[close:start])
            if line != text.count("\n", 0, start) + 1 and not any(a < match.start() < b for a, b in calls):          # the message names the first line of the assertion
                default = '\n`line {} "{}" 0\n{}\n`line @LAST@ "{}" 0\n'.format(line, name, default, name)
            if code.startswith(";", start):
                end = start + 1
                new = "{}begin {} end else begin {} {} end".format(gap, passed, failed, default)
            else:
                action = ""
                if word_at(code, start) != "else":
                    end = statement_end(code, start)
                    action = text[start:end]
                after = space(code, end)
                if word_at(code, after) == "else":
                    between = newlines(text[end:after]) if action else ""
                    end = statement_end(code, after + 4)
                    new = "{}begin {} {} end{} else begin {} {} end".format(gap, passed, action, between, failed, text[after + 4:end])
                else:
                    new = "{}begin {} {} end else begin {} {} end".format(gap, passed, action, failed, default)
            new = new.replace("@LAST@", str(text.count("\n", 0, end) + 1))
            if concurrent and not procedural_head(code, first + before.start() if before else match.start()):
                spec = trigger(code[open_at + 1:close - 1], properties)
                if spec and '"' not in spec:
                    entry["trigger"] = "counted"
                    new += " ovf_at_{}: cover property ({}){}".format(short, spec, ";")
            if concurrent and entry["trigger"] == "none" and has_trigger(code[open_at + 1:close - 1], properties):
                entry["trigger"] = "unknown"
            if mark and gate:
                new += " ovf_ag_{}: cover property ({}{}) begin {} end".format(
                    short, follow, " ##{} 1'b1".format(delay) if delay else "", both.format(row, "g", "p"))
            if "\n`line" not in new and new.count("\n") != text[close:end].count("\n"):      # line numbers must stay the same
                raise Skip("line breaks")
            edits.append((close, end, " " + new))
            done = end
            if mark:
                status.setdefault(unit, []).append((row, clock))
                entry["signal"] = "ASSERT_" + row
                entry["uses"] = used_signals(code[open_at + 1:close - 1], clock, code + results)
            if concurrent and not label:              # Verilator copies the action of |=>, which needs a named scope
                edits.append((match.start(), match.start(), "assert_{}: ".format(short.replace("L", "line", 1))))
        except (Skip, IndexError) as why:
            entry.update(counted=False, why=str(why) or "form not known")
    for (start, end), items in status.items():
        at = header_end(code, start)
        edits.append((at, at, "".join(" ovf_results::result_t ASSERT_{0} = ovf_results::INACTIVE; /*verilator tracing_off*/ real ovf_t_{0} = -1, ovf_p_{0} = -1, ovf_g_{0} = -1; "
                                      "/*verilator tracing_on*/".format(n) for n, _ in items)))
        # back to INACTIVE at the next clock; right in either order with the assertion itself, which runs at the same time
        back = "".join(" always {1} if (ovf_t_{0} != $realtime) ASSERT_{0} = ovf_results::INACTIVE;".format(n, c) for n, c in items if c)
        if back:
            last = code.rindex("end", start, end)
            last = code.rindex(word_at(code, last), start, end)
            edits.append((last, last, " /*verilator coverage_off*/{} /*verilator coverage_on*/ ".format(back)))
    return edits


# ------------------------------------------------------------------ state machines
def find_enums(code):
    """{"type": {type name: [state names]}, "var": the same for 'enum {...} var' declarations}; None = two different ones."""
    enums = {"type": {}, "var": {}}
    for match in re.finditer(r"\benum\b[^{;]*\{([^}]*)\}\s*([^;]*);", code):
        names = [WORD.match(i.strip()).group() for i in split_list(match.group(1)) if WORD.match(i.strip())]
        typed = re.search(r"\btypedef\s*$", code[:match.start()])
        for word in WORD.findall(match.group(2)):
            table = enums["type" if typed else "var"]
            table[word] = names if table.get(word, names) == names else None
    return enums


def count_fsms(code, types):
    """[(position of endmodule, line of the case, verilog text)] for state machines that can be recognised."""
    out = []
    for module in re.finditer(r"\bmodule\b.*?\bendmodule\b", code, re.S):
        body, base = module.group(), module.start()
        own = find_enums(body)
        known = dict(types, **own["type"])
        params = set(re.findall(r"\b(\w+)\s*=", " ".join(re.findall(r"\b(?:localparam|parameter)\b[^;)]*", body))))
        blocks = []
        for match in re.finditer(r"\balways(?:_ff)?\s*@\s*\(([^()]*)\)", body):
            edges = [re.fullmatch(r"\s*(posedge|negedge)\s+([A-Za-z_][\w.]*(?:\[\w+\])?)\s*", e)
                     for e in re.split(r",|\bor\b", match.group(1))]
            if all(edges):                                    # other clocks (expressions, iff) are not followed
                edges = [e.groups() for e in edges]
                try:
                    blocks.append((edges, body[match.end():statement_end(body, match.end())]))
                except Skip:
                    pass
        done = set()
        for match in re.finditer(r"\bcase[zx]?\s*\(\s*([A-Za-z_]\w*)\s*\)", body):
            var = match.group(1)
            block = next((b for b in blocks if re.search(r"\b{}\s*<=".format(var), b[1])), None)
            first = re.search(r"\b{}\b".format(var), body).start()
            local = len(re.findall(r"\bbegin\b", body[:first])) > len(re.findall(r"\bend\b", body[:first]))
            if var in done or not block or local:             # declared inside a generate block: not known at endmodule
                continue
            states = own["var"].get(var)
            for type_name, names in known.items():
                if re.search(r"\b{}\s+[^;()]*\b{}\b".format(type_name, var), body):
                    states = names
            allowed = set(states) if states else params
            if not allowed:
                continue
            target = {var} | {n for n in re.findall(r"\b{}\s*<=\s*(?:#\S+\s*)?(\w+)\s*;".format(var), block[1]) if n not in allowed}
            try:
                arcs, labels = case_arcs(body, match.end(), allowed, target)
            except Skip:
                continue
            states = states or labels
            if len(states) < 2 or not arcs or len(states) > 64:
                continue
            done.add(var)
            clock, reset = "@({} {})".format(*block[0][0]), reset_of(block, var, allowed)
            head = clock + (" disable iff ({})".format(reset) if reset else "")
            covers = ["ovf_fs_{0}_ovf_{1}: cover property ({2} {0} == {1});".format(var, s, head) for s in states]
            covers += ["ovf_ft_{0}_ovf_{1}_ovf_{2}: cover property ({3} ({0} == {1}) ##1 ({0} == {2}));".format(var, a, b, head)
                       for a, b in arcs]
            line = code.count("\n", 0, base + match.start()) + 1
            out.append((module.end() - len("endmodule"), line, "\n".join(covers)))
    return out


def reset_of(block, var, allowed):
    """Condition of the first 'if' of the clocked block when it sets the state to a constant."""
    match = re.match(r"\s*(?:begin\b\s*(?::\s*\w+)?)?\s*if\s*", block[1])
    if not match or not block[1].startswith("(", match.end()):
        return ""
    end = closing(block[1], match.end())
    text = block[1][end:statement_end(block[1], end)].split("else")[0]
    value = re.search(r"\b{}\s*<=\s*(?:#\S+\s*)?(\w+)\s*;".format(var), text)
    return re.sub(r"\s+", " ", block[1][match.end() + 1:end - 1]).strip() if value and value.group(1) in allowed else ""


def case_arcs(body, at, allowed, target):
    arcs, labels = [], []
    while True:
        at = space(body, at)
        if word_at(body, at) == "endcase":
            return arcs, labels
        match = re.compile(r"([^:;]+?)\s*:(?!:)").match(body, at)
        if word_at(body, at) == "default" or not match:
            match = re.compile(r"default\s*:?").match(body, at)
            if not match:
                raise Skip("case form not known")
            at = statement_end(body, match.end())
            continue
        names = [n.strip() for n in match.group(1).split(",")]
        names = [n for n in names if not re.fullmatch(r"(\d*'\w+|\d+)", n)]          # unused codes such as 2'd3
        if any(n not in allowed for n in names):
            raise Skip("case labels are not state names")
        labels += [n for n in names if n not in labels]
        start = at = space(body, match.end())
        at = at + 1 if body.startswith(";", at) else statement_end(body, at)
        for goal in re.finditer(r"\b({})\s*<?=(?!=)([^;]*);".format("|".join(sorted(target))), body[start:at]):
            for name in WORD.findall(re.sub(r"^[^?]*\?", "", goal.group(2))):
                for source in names:
                    if name in allowed and name != source and (source, name) not in arcs:
                        arcs.append((source, name))


# ------------------------------------------------------------------ files
def included(files, read, folders):
    """{name as written in `include: path} for all included files, except the UVM library."""
    folders = [f for f in folders if not Path(f, "uvm_pkg.sv").is_file()]
    out, todo = {}, list(files)
    while todo:
        path = todo.pop(0)
        for name in re.findall(r'^[ \t]*`include\s+"([^"\n]+)"', read(path), re.M):
            found = next((Path(f, name) for f in folders + [str(Path(path).parent)] if Path(f, name).is_file()), None)
            if found and name not in out and not name.startswith(("/", "..")) and ":" not in name:
                out[name] = found.as_posix()
                todo.append(out[name])
    return out


def save(target, name, text):
    """Write a copy. Only files made by this script are replaced, and unchanged copies keep their date (quicker builds)."""
    data = ('`line 1 "{}" 0\n'.format(name) + text).encode("utf-8", errors="surrogateescape")
    old = target.read_bytes() if target.is_file() else None
    same = data.split(b"\n", 1)[1]                             # older versions wrote some copies without `line
    if old and not old.startswith(b"`line 1 ") and old.replace(b"\r\n", b"\n") != same:
        raise SystemExit("ovf_cov: {} is not a copy made by this tool, so it is not replaced. "
                         "Move it away or run 'make clean', or use another --out folder.".format(target))
    if old != data:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def prepare(args, out_dir, fsm=True, results=False):
    """Returns (arguments for verilator, notes). args = source files and other verilator arguments.
    results: add a signal ASSERT_<name> with the values INACTIVE, PASS, FAIL for every assertion."""
    texts = {}

    def read(name):
        if name not in texts:
            texts[name] = Path(name).read_bytes().decode("utf-8", errors="surrogateescape").replace("\r\n", "\n")
        return texts[name]

    files = [a for a in args if Path(a).suffix.lower() in (".sv", ".v", ".svh", ".vh") and Path(a).is_file()]
    for arg in files:
        read(arg)
    includes = included(files, read, [f for a in args if a.startswith("+incdir+") for f in a[8:].split("+") if f])
    masks = {name: mask(text) for name, text in texts.items()}
    common = "\n".join(outside(code) for code in masks.values())
    properties, types = find_properties(common), find_enums(common)["type"]
    out_dir = Path(out_dir)
    new_args, folders, found, machines, own_includes = [], [], [], 0, False
    for arg, inc in [(a, "") for a in args] + [(path, name) for name, path in includes.items()]:
        if not inc and arg not in files:
            new_args.append(arg)
            continue
        text, code, name = texts[arg], masks[arg], arg.replace("\\", "/")
        edits = count_assertions(text, code, name, properties, found, common if results else None)
        edits += dump_calls(text, edits) if results else []
        # These copies run with an error limit, which makes Verilator ignore $stop. $fatal always ends the run.
        edits = [(start, end, real_stop(new)) for start, end, new in edits]
        edits += [(m.start(), m.end(), '$fatal(1, "$stop")') for m in STOP.finditer(mask(text, False))
                  if not any(e[0] <= m.start() < e[1] for e in edits)]
        for end, line, covers in count_fsms(code, types) if fsm else []:
            here = code.count("\n", 0, end) + 1
            edits.append((end, end, '\n`line {0} "{1}" 0\n{2}\n`line {3} "{1}" 0\n'.format(
                line, name, "\n".join(covers.split("\n")).replace("\n", " "), here)))
            machines += 1
        if not edits:
            old = out_dir / "include" / inc
            if inc and old.is_file():                                    # had assertions in an earlier run
                save(old, name, text)
            new_args += [] if inc else [arg]
            continue
        if any("ovf_a" in e[2] for e in edits) and "$assertvacuous" not in code:
            # passes without a trigger do not count as a pass
            for start, end in units(code):
                if re.search(r"\bassert\s+property\b", code[start:end]):
                    at = code.rindex("end", start, end)
                    edits.append((at, at, " /*verilator coverage_off*/ initial $assertvacuousoff; /*verilator coverage_on*/ "))
        for start, end, new in sorted(edits, reverse=True):
            text = text[:start] + new + text[end:]
        target = out_dir / "include" / inc if inc else out_dir / "{}_{}".format(len(new_args), Path(arg).name)
        save(target, name, text)
        if inc:
            own_includes = True
        else:
            new_args.append(target.as_posix())
        folder = str(Path(arg).parent).replace("\\", "/")
        if folder not in folders:
            folders.append(folder)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ovf_assert.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
    skipped = [f for f in found if not f["counted"]]
    note = "{} assertions counted, {} not counted, {} state machines".format(len(found) - len(skipped), len(skipped), machines)
    if results:
        save(out_dir / "ovf_results.sv", "ovf_results.sv", RESULTS)
        new_args.insert(0, (out_dir / "ovf_results.sv").as_posix())
    if own_includes:
        new_args.insert(0, "+incdir+" + (out_dir / "include").as_posix())
    return new_args + ["+incdir+" + f for f in folders], [note] + [
        "not counted: {}:{} {} ({})".format(f["file"], f["line"], f["name"], f["why"]) for f in skipped]
