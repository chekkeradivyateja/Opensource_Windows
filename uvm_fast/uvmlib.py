"""uvmlib.py: splits Verilator's C++ into the UVM library (the same for every project) and the project's own part.

Verilator writes one program: UVM classes and testbench classes share one numbering and one data block. This module
  1. rewrites running numbers and orders, so that the same UVM source always gives the same C++ text;
  2. cuts the data block (class V..__Syms) in two: a base class with the UVM part, and a derived class with the rest.
The UVM part can then be compiled once per PC and linked into every project. Nothing is guessed: compiled files are found
again by a checksum of their complete text and of all headers they use.
"""
import collections
import hashlib
import re
from pathlib import Path

P = "Vsim"                                          # Verilator --prefix, the same for all projects
is_uvm = lambda n: n.startswith((P + "_uvm_pkg", P + "_std"))
family = lambda n: re.sub(r"(__\d+)?(__Slow)?\.(cpp|h)$", "", n)
B = P.encode()
TMP = re.compile(rb"(__V(?:func|task|inline)\w*?_|__Vtrigprevexpr_h|__VdynTrigger_h|__VCase_h|__VInside_h|__VrandBlock__|__VoldSize__|__Vintraval_h|__Vmode_h|__Vdeeptemp_h)"
                 rb"([0-9a-f]+__\d+|\d+)(?=\b|__DOT__)")
DYN = re.compile(rb"__VDynScope_(\d+)(?=\b|__V)")
DEBUG = re.compile(rb"^[ \t]*VL_DEBUG_IF\(VL_DBG_MSGF\(.*\n", re.M)
GUARD = re.compile(rb"^#(ifndef|define) VERILATED_%s\w*_H_\b.*$" % B.upper(), re.M)
RUN = re.compile(rb"(?:^class \w+;\n)+|(?:^#include \"%s_\w+\.h\"\n)+" % B, re.M)
DECL = re.compile(rb"^(?:virtual |static )*(?:void|VlCoroutine) __VnoInFunc_\w+\(.*\);\n", re.M)
HLINE = re.compile(rb"(?:^(?:const )?::[\w:<>, ]+(?:/\*[\d:]+\*/)? __V(?:task|func)\w*_n\d+;\n)+", re.M)        # members, in headers only
CLINE = re.compile(rb"(?:^VL_INPLACE_(?:CONSTRUCT|DESTRUCT)\([\w.>-]*__V(?:task|func)\w*_n\d+\);\n)+", re.M)
STRING = re.compile(rb'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
CONST = re.compile(rb"^extern (?:VL_\w+ )?const (\S.*?) (%s__ConstPool__CONS\w+?_)(\d+)\b(.*?;)$" % B, re.M | re.S)      # numbered constants
masked = lambda t: TMP.sub(rb"\1#", t)
in_order = lambda m: b"".join(sorted(m.group(0).splitlines(True)))


# With --coverage Verilator adds these functions to every class. For UVM they do nothing (its coverage is switched off),
# so they are taken out: one library then serves normal, waves and coverage builds.
COVER = re.compile(rb"::__vlCover(?:Toggle)?Insert\(|___configure_coverage\(%s\w+\* vlSelf, bool first\)|::__Vconfigure\(bool first\)" % B)
COVER_H = re.compile(rb"^(?:void __Vconfigure\(bool first\);|void __vlCover(?:Toggle)?Insert\([^;]*;|#include \"verilated_cov\.h\")\n", re.M)


def unused_cover(part):
    if not COVER.search(part.split(b"{", 1)[0]):
        return False
    if b"::__vlCover" in part.split(b"{", 1)[0] or b"{" not in part:
        return True
    body = re.sub(rb"\(void\)(?:first|vlSelf);.*|\w+___configure_coverage\(this, first\);|^.*VL_ATTR_UNUSED.*;$|auto& vlSelfRef.*|[{}\s]", b"", part.split(b"{", 1)[1], flags=re.M)
    return not body


def sort_cpp(text):
    head, parts, cur, depth = [], [], [], 0
    for line in text.splitlines(True):
        if not depth and line.startswith(b"#include"):
            head.append(line)
            continue
        if not depth and not cur and not line.strip():
            continue
        s = STRING.sub(b"", line)
        depth += s.count(b"{") - s.count(b"}")
        cur.append(line)
        if not depth and (b"}" in s or s.rstrip().endswith(b";")):
            parts.append(b"".join(cur))
            cur = []
    parts += [b"".join(cur)] if cur else []
    had = len(parts)
    parts = [p for p in parts if not unused_cover(p)]
    if had and not any(b"{" in p for p in parts):
        return b""
    body = sorted((p for p in parts if b"{" in p), key=masked)
    first = [b"\n".join(x for x in p.split(b"{", 1)[0].split(b"\n") if x.strip() and not x.startswith(b"//")).rstrip() for p in body]          # plain functions are declared first, so that any order compiles
    first = sorted({f + b";\n" for f in first if f.endswith(b")") and b"\n" not in f and b"::" not in f.split(b"(", 1)[0]})
    plain = [p for p in parts if b"{" not in p]
    return b"".join(head + sorted(p for p in plain if p.startswith(b"extern ")) + [p for p in plain if not p.startswith(b"extern ")] + first + body)


def sort_h(text):
    out, text = [], COVER_H.sub(b"", text)
    for part in re.split(rb"(?m)^(?=class )", text):
        d = sorted(DECL.findall(part), key=masked)
        if len(d) > 1:
            i = DECL.search(part).start()
            part = part[:i] + b"".join(d) + DECL.sub(b"", part[i:])
        out.append(part)
    return b"".join(out)


def normalise(folder, names):
    """{file name: text} of the generated files"""
    raw = {n: DEBUG.sub(b"", (Path(folder) / n).read_bytes().replace(b"\r\n", b"\n")) for n in names}
    new = {}                    # constants are numbered over the whole program: name them by their contents instead
    for n in names:
        if n.startswith(P + "__ConstPool") and n.endswith(".cpp"):
            for typ, name, num, body in CONST.findall(raw[n]):
                short = name + b"h" + hashlib.sha256(typ + body).hexdigest()[:12].encode()
                if short not in new.values() and b"ConstPool" not in body:
                    new[name + num] = short
    if new:
        raw = {n: re.sub(rb"\b%s__ConstPool__CONS\w+?_\d+\b" % B, lambda m: new.get(m.group(0), m.group(0)), t) for n, t in raw.items()}
    # Verilator writes a package variable as __PVT__x, but as x if a module uses it: always write __PVT__x
    pkg = P + "_uvm_pkg"
    seen = set(re.findall(rb"^::.* ([A-Za-z]\w*);$", raw.get(pkg + ".h", b""), re.M))
    seen = b"|".join(sorted(seen))
    if seen:
        raw = {n: re.sub(rb"(\bTOP__uvm_pkg\.(?:__Vnontrivs\.)?)(%s)\b" % seen, rb"\1__PVT__\2", t) if family(n) != pkg
               else re.sub(rb"(?<!\")\b(%s)\b(?!\")" % seen, rb"__PVT__\1", t) for n, t in raw.items()}
    owner, count, ren = {}, collections.Counter(), {}
    for n in sorted(raw):
        for m in re.finditer(rb"VL_NEW\(\w+?__VDynScope_(\d+),", raw[n]):
            owner.setdefault(int(m.group(1)), family(n))
    for k in sorted(owner):
        o = owner[k]
        count[o] += 1
        ren[b"%d" % k] = ("%s_%d" % (re.sub(r"^%s_|__Vclpkg$" % P, "", o), count[o])).encode()
    name = lambda m: b"__VDynScope_" + ren.get(m.group(1), m.group(1))
    groups = collections.defaultdict(dict)
    for n in raw:
        n2 = DYN.sub(name, n.encode()).decode()
        t = DYN.sub(name, raw[n])
        if n.endswith(".h"):
            t = GUARD.sub(lambda m: b"#" + m.group(1) + b" G_" + re.sub(r"\W", "_", n2).encode(), t)
        groups[family(n2)][n2] = t
    out = {}
    for c, files in groups.items():
        if not is_uvm(c):
            out.update(files)
            continue
        seen = {}
        number = lambda m: m.group(1) + b"n%d" % seen.setdefault(m.group(0), len(seen))
        for n in sorted(files, key=lambda n: (n.endswith(".h"), n)):
            t = RUN.sub(in_order, sort_h(files[n]) if n.endswith(".h") else sort_cpp(files[n]))
            if not t:           # nothing but unused functions
                continue
            out[n] = re.sub(rb"\n\n+", b"\n", (HLINE if n.endswith(".h") else CLINE).sub(in_order, TMP.sub(number, t)))
    return out


ROOTREF = re.compile(rb"\b(\w*ymsp)->vlInst\.TOP\.(?:__Vnontrivs\.)?(\w+)")
MEMBER = re.compile(r"^(%s\w+)\s+(TOP\w*);$" % P, re.M)
SCOPE = re.compile(r"^::VerilatedScope\* (__Vscopep_\w+);$", re.M)


def manifest(files):
    """what belongs to the shared library: made from an empty testbench"""
    syms = files[P + "__Syms.h"].decode()
    lib = {n for n in files if is_uvm(n) and not re.search(r"__VDynScope_\d+(__V|$)", n) and not n.startswith(P + "_uvm_pkg__03a__03auvm_void__Vclpkg__0.cpp")
           and not (n.endswith(".cpp") and "uvm_anchor_cov" in n)}      # these two differ a little: compiled with the project
    used = {m.group(2).decode() for n in lib if n.endswith(".cpp") for m in ROOTREF.finditer(files[n])}
    root = files[P + "___024root.h"].decode()
    types = {u: re.search(r"^(::\w+(?:/\*[\d:]+\*/)?) %s;$" % u, root, re.M).group(1) for u in used}
    return {"files": sorted(lib), "root": types, "scopes": SCOPE.findall(syms),
            "members": [list(m) for m in MEMBER.findall(syms) if m[0] + ".h" in lib]}


def fit(files, man):
    """files of the shared library that this project really has, and that use nothing of the project itself"""
    lib = set(man["files"]) & set(files)
    lib = {n for n in lib if n.endswith(".h") or family(n) + ".h" in lib or not is_class(n)}
    words = {n: {(b"%s_" % B + m.group(1)).decode() for m in re.finditer(rb"\b(?:TOP__|%s_)(\w+)" % B, files[n])} for n in lib}
    keep = {P + "___024root", P + "__Syms", P + "__pch"}
    while True:
        own = {re.sub(r"__Vclpkg$", "", family(n)) for n in files if n.endswith(".h") and n not in lib}
        bad = {n for n in lib if any(w.split("__Vclpkg")[0] in own for w in words[n] if w not in keep)}
        bad |= {n for n in lib if n.endswith(".cpp") and is_class(n) and family(n) + ".h" in files and family(n) + ".h" not in lib | bad}
        if not bad & lib:
            return lib
        lib -= bad


is_class = lambda n: "__Vclpkg" in n


def split(files, man):
    """(library headers, library .cpp, project headers, project .cpp), or None if the project does not fit the manifest"""
    syms, root = files[P + "__Syms.h"].decode(), files[P + "___024root.h"].decode()
    members, scopes = MEMBER.findall(syms), SCOPE.findall(syms)
    lib = fit(files, man)
    lm, ls = [m for m in map(tuple, man["members"]) if m in set(members) and m[0] + ".h" in lib], [x for x in man["scopes"] if x in set(scopes)]
    if len(lib) < len(man["files"]) // 2:
        return None
    place = {}
    for u, t in man["root"].items():
        m = re.search(r"^%s %s;$" % (re.escape(t), u), root, re.M)
        if not m:
            return None
        place[u] = "TOP." + ("__Vnontrivs." if re.search(rb"TOP\.__Vnontrivs\.%s\b" % u.encode(), b"".join(files[n] for n in lib if n.endswith(".cpp"))) else "") + u
    libname = {m[1].encode() for m in lm}
    libscope = {s.encode() for s in ls}

    def lib_text(t):
        t = ROOTREF.sub(rb"(*\1->__Vr_\2)", t)
        return re.sub(rb"&(\w*ymsp)->vlInst\.TOP\b(?!_)", rb"\1->__Vr_TOP", t)
    own = lambda m: m.group(0) if m.group(2) in libname else b"%s_OWN(%s)->vlOwn.%s" % (B, m.group(1), m.group(2))
    own2 = lambda m: m.group(0) if m.group(2) in libscope else b"%s_OWN(%s)->%s" % (B, m.group(1), m.group(2))
    # waveform, coverage and VPI builds: a few more data members and functions; they belong to the project
    known = "__Vm_modelp|__Vm_isRoot|__Vm_topNames|__Vm_triggeredEvents|__Vm_deleter|__Vm_didInit"
    state = re.search(r"^// INTERNAL STATE\n(.*?)^// CONSTRUCTORS", syms, re.S | re.M).group(1)
    state = re.sub(r"^union \{\n?.*?^\} vlInst;\n\};\n", "", state, flags=re.S | re.M)
    state = [x for x in state.split("\n") if x.strip() and not x.startswith(("//", "::VerilatedScope*")) and not re.search(r"\b(%s)\b" % known, x)]
    calls = re.findall(r"^void _\w+\(\);$", syms, re.M)
    extra = "|".join(re.findall(r"\b(__V\w+)(?= VL_GUARDED|;| = |\[)", "\n".join(state)) + re.findall(r"\b(_\w+)\(", "\n".join(calls)))

    def own_text(t):
        t = re.sub(rb"\b(\w*ymsp)->vlInst\.(TOP\w*)", own, t)
        t = re.sub(rb"\b(\w*ymsp)->(__Vscopep_\w+)", own2, t)
        if extra:
            t = re.sub(rb"\b(\w*ymsp)->(%s)\b" % extra.encode(), rb"%s_OWN(\1)->\2" % B, t)
        return re.sub(rb'^#include "%s__(?:pch|Syms)\.h"\n' % B, b"", t, flags=re.M)

    LH, LC, OH, OC = {}, {}, {}, {}
    for n, t in files.items():
        t = re.sub(rb'^#include "%s__(?:pch|Syms)\.h"\n' % B, b"", t, flags=re.M)
        if n in lib:
            (LH if n.endswith(".h") else LC)[n] = lib_text(t)
        elif n in (P + "__pch.h", P + "__Syms.h"):
            pass
        elif n.endswith(".h"):
            OH[n] = t.replace(b"friend class %s__Syms;" % B, b"friend class %s__Syms; friend class %s__Own;" % (B, B))
        else:
            OC[n] = own_text(t)
    for n in OC:
        if n.startswith(P + "__Syms"):      # the calls of the functions taken out above
            OC[n] = re.sub(rb"^[^\n]*\bTOP__(?:uvm_pkg|std)\w*\.__Vconfigure\(\w+\);\n", b"", OC[n], flags=re.M)
    order = re.findall(r'^#include "(%s\w+\.h)"$' % P, syms, re.M)
    dpi = "".join(x + "\n" for x in re.findall(r"^using %s__Vcb_.*;$" % P, syms, re.M))
    # ---- library: base class
    LH[P + "_lib.h"] = ("""// UVM library part of the model
#ifndef %(P)s_LIB_H
#define %(P)s_LIB_H
#include "verilated.h"
#include "verilated_dpi.h"
class %(P)s; class %(P)s___024root; class %(P)s__Syms;
%(inc)s
class alignas(VL_CACHE_LINE_BYTES) %(P)s__Syms VL_NOT_FINAL : public VerilatedSyms {
public:
%(P)s* const __Vm_modelp;
const bool __Vm_isRoot;
std::string* const __Vm_topNames;
std::vector<VlAssignableEvent> __Vm_triggeredEvents;
VlDeleter __Vm_deleter;
bool& __Vm_didInit;
%(P)s___024root* __Vr_TOP;
%(root)s
%(scopes)s
union { struct {
%(members)s
} vlInst; };
%(P)s__Syms(VerilatedContext* contextp, %(P)s* modelp, bool isRoot, std::string* names, bool& didInit)
    : VerilatedSyms{contextp}, __Vm_modelp{modelp}, __Vm_isRoot{isRoot}, __Vm_topNames{names}, __Vm_didInit{didInit} {}
~%(P)s__Syms() {}
const char* name() const;
void fireEvent(VlAssignableEvent& event) {
if (VL_LIKELY(!event.isTriggered())) __Vm_triggeredEvents.push_back(event);
event.fire();
}
void clearTriggeredEvents() {
for (auto& event : __Vm_triggeredEvents) event.clearTriggered();
__Vm_triggeredEvents.clear();
}
};
#endif
""" % {"P": P, "inc": "\n".join('#include "%s"' % h for h in sorted(set(order) & lib)), "scopes": "\n".join("::VerilatedScope* %s;" % s for s in ls),
       "root": "\n".join("%s* __Vr_%s;" % (t, u) for u, t in sorted(man["root"].items())),
       "members": "\n".join("%s %s;" % m for m in lm)}).encode()
    # ---- project: derived class
    names = re.search(r"__Vm_topNames\[(\d+)\];", syms).group(1)
    OH[P + "_own.h"] = ("""#ifndef %(P)s_OWN_H
#define %(P)s_OWN_H
#include "%(P)s.h"
%(inc)s
%(dpi)s
struct %(P)s__Names { std::string __Vn[%(n)s]; };
class alignas(VL_CACHE_LINE_BYTES) %(P)s__Own final : private %(P)s__Names, public %(P)s__Syms {
public:
%(state)s
%(scopes)s
union { struct {
%(members)s
} vlOwn; };
%(P)s__Own(VerilatedContext* contextp, %(P)s* modelp, const char* namep, bool isRoot);
~%(P)s__Own();
};
#define %(P)s_OWN(p) (static_cast<%(P)s__Own*>(p))
#endif
""" % {"P": P, "n": names, "dpi": dpi, "inc": "\n".join(re.findall(r'^#include "verilated_\w+\.h"$', syms, re.M) + ['#include "%s"' % h for h in order if h not in lib and h != P + ".h"]),
       "state": "\n".join(state + calls),
       "scopes": "\n".join("::VerilatedScope* %s;" % s for s in scopes if s not in set(ls)),
       "members": "\n".join("%s %s;" % m for m in members if m not in set(lm))}).encode()
    # ---- the constructor, and the place where the model makes it
    for n in OC:
        t = OC[n].decode()
        if n.startswith(P + "__Syms"):
            t = re.sub(r"^%s__Syms::%s__Syms\(.*?^\{\n" % (P, P), lambda m: """%(P)s__Own::%(P)s__Own(VerilatedContext* contextp, %(P)s* modelp, const char* namep, bool isRoot)
    : %(P)s__Syms{contextp, modelp, isRoot, __Vn, modelp->m_didInit}
{
__Vr_TOP = &vlOwn.TOP;
%(set)s
""" % {"P": P, "set": "\n".join("__Vr_%s = &vlOwn.%s;" % x for x in sorted(place.items()))}, t, flags=re.S | re.M)
            t = t.replace("%s__Syms::~%s__Syms()" % (P, P), "const char* %s__Syms::name() const { return __Vr_TOP->vlNamep; }\n%s__Own::~%s__Own()" % (P, P, P))
            for f in re.findall(r"\b(_\w+)\(", "\n".join(calls)):
                t = t.replace("%s__Syms::%s(" % (P, f), "%s__Own::%s(" % (P, f))
            t = re.sub(r"offsetof\(%s__Syms, (__Vscopep_\w+)\)" % P, lambda m: "%s_OFF(%s)" % (P, m.group(1)), t)
            t = "#define %s_OFF(m) (size_t)((char*)&((%s__Own*)4096)->m - (char*)(%s__Syms*)((%s__Own*)4096))\n" % (P, P, P, P) + t
        t = t.replace("new %s__Syms(" % P, "new %s__Own(" % P)
        t = re.sub(r"\bdelete (\w*ymsp);", r"delete %s_OWN(\1);" % P, t)
        OC[n] = t.encode()
    return LH, LC, OH, OC
