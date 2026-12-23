"""Tests of vrun, svrun, uvmrun and flow.  python3 test_flow_tool.py [-v] [ClassName ...]   (UVM=1: also UVM, slower)

Every test works in its own new temporary folder and calls the commands as a user does.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import flow_tool as F                                                                                   # noqa: E402

HELLO = 'module %s; initial begin $display("%s"); $finish; end endmodule\n'
UVM_TB = """`include "uvm_macros.svh"
import uvm_pkg::*;
class good extends uvm_test;
  `uvm_component_utils(good)
  function new(string n, uvm_component p); super.new(n, p); endfunction
endclass
class slow extends uvm_test;
  `uvm_component_utils(slow)
  function new(string n, uvm_component p); super.new(n, p); endfunction
  task run_phase(uvm_phase phase); phase.raise_objection(this); #200; phase.drop_objection(this); endtask
endclass
class bad extends uvm_test;
  `uvm_component_utils(bad)
  function new(string n, uvm_component p); super.new(n, p); endfunction
  task run_phase(uvm_phase phase); `uvm_error("SB",
`include "text.svh"
  ) endtask
endclass
module top; initial run_test(); endmodule
"""


SHAPES = r"""module shapes;
  logic clk = 0, a = 0, b = 0, c = 0, d = 0;
  always #5 clk = ~clk;
  sequence s_bc; b ##1 c; endsequence
  property p_named(x, y); @(posedge clk) x |-> y; endproperty
  sequence s_ab; (a && b); endsequence
  sequence s_cd; c || d;
  endsequence
  sequence s_both; s_ab; endsequence
  property p_ab; @(posedge clk) disable iff (d) (s_both) |=> (s_cd); endproperty
  property p_ac; @(posedge clk) (a || c); endproperty
  struct packed {logic p_mem;} m;
  assign m.p_mem = c;
  property p_mem; @(posedge clk) a ##0 b[*2] |=> (m.p_mem); endproperty
  property p_two; @(posedge clk) a ##1 b |=> (s_cd); endproperty
  property p_dis; @(posedge clk) disable iff (d) a |=> b; endproperty
  p1:  assert property (@(posedge clk) a |-> b) else $warning("x");
  p2:  assert property (@(posedge clk) a |=> b) else $warning("x");
  p3:  assert property (@(posedge clk) a |-> ##1 b) else $warning("x");
  p4:  assert property (@(posedge clk) a ##1 b |-> c) else $warning("x");
  p5:  assert property (@(posedge clk) a ##1 b |=> c) else $warning("x");
  p6:  assert property (@(posedge clk) a |-> b ##1 c) else $warning("x");
  p7:  assert property (@(posedge clk) a |-> ##[1:3] b) else $warning("x");
  p8:  assert property (@(posedge clk) a || b) else $warning("x");
  p9:  assert property (@(posedge clk) $rose(a) |-> b) else $warning("x");
  p10: assert property (p_named(a, c)) else $warning("x");
  p11: assert property (p_dis) else $warning("x");
  p12: assert property (@(posedge clk) a |-> s_bc) else $warning("x");
  p13: assert property (@(posedge clk) a |-> b[*2]) else $warning("x");
  p14: assert property (@(posedge clk) disable iff (d) (a |-> c)) else $warning("x");
  always @(posedge clk) p23: assert (a || b || c) else $warning("x");
  p15: assert property (@(posedge clk) (a && b) |-> (c || d)) else $warning("x");
  p16: assert property (@(posedge clk) a ##1 b |-> ##[1:3] c) else $warning("x");
  p17: assert property (@(posedge clk) a ##1 b |=> ##1 c) else $warning("x");
  p18: assert property (@(posedge clk) a[*2] |=> b) else $warning("x");
  p19: assert property (@(posedge clk) a |-> ##2 (b && c)) else $warning("x");
  p20: assert property (@(posedge clk) not (a ##1 b)) else $warning("x");
  p21: assert property (@(posedge clk) s_bc |-> a) else $warning("x");
  p22: assert property (@(posedge clk) a |=> b ##1 c) else $warning("x");
  p24: assert property (p_ab) else $warning("x");
  p25: assert property (p_ac) else $warning("x");
  p26: assert property (p_two) else $warning("x");
  p27: assert property (p_mem) else $warning("x");
  logic sa, sb, sc, sd;
  always @(posedge clk) begin sa = $sampled(a); sb = $sampled(b); sc = $sampled(c); sd = $sampled(d); end
  always @(posedge clk) #1 $display("R %b %b %b %b %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", sa, sb, sc, sd,
    ASSERT_p1, ASSERT_p2, ASSERT_p3, ASSERT_p4, ASSERT_p5, ASSERT_p6, ASSERT_p7, ASSERT_p8, ASSERT_p9, ASSERT_p10, ASSERT_p11, ASSERT_p12, ASSERT_p13, ASSERT_p14, ASSERT_p15, 9, ASSERT_p17, ASSERT_p18, ASSERT_p19, ASSERT_p20, ASSERT_p21, ASSERT_p22, ASSERT_p23, ASSERT_p24, ASSERT_p25, ASSERT_p26, ASSERT_p27);
  initial begin repeat (400) @(negedge clk) begin a = $urandom_range(2) == 0; b = $urandom_range(1); c = $urandom_range(1); d = $urandom_range(5) == 0; end $finish; end
endmodule
"""
PLACES = r"""interface bus_if #(parameter W = 4) (input logic clk);
  logic v; logic [W-1:0] d;
  default clocking cb @(posedge clk); endclocking
  a_known: assert property (v |-> d != 0) else $warning("zero");
endinterface
module chk import p::*; (input logic clk, input logic [1:0] r, g);
  for (genvar i = 0; i < 2; i++) begin : lane
    a_gnt: assert property (@(posedge clk) r[i] |=> g[i]) else $warning("no grant");
  end
endmodule
program tst(input logic clk);
  initial begin a_prog: assert (1); end
endprogram
module dut(input logic clk, input logic [1:0] r, output logic [1:0] g); always_ff @(posedge clk) g <= r; endmodule
bind dut chk u_chk (.*);
class k; function void f(); assert (1); endfunction endclass
module top;
  import p::*;
  logic clk = 0; logic [1:0] r = 0, g;
  always #5 clk = ~clk;
  bus_if #(4) b0 (clk); bus_if #(8) b1 (clk);
  dut d(.*); tst t(.*);
  final a_fin: assert (1);
  initial begin $dumpfile("mine.vcd"); $dumpvars; $display("clocks in signals"); end
  initial begin k o = new(); o.f(); b0.v = 0; b1.v = 0; b0.d = 1; b1.d = 0; repeat (6) begin @(negedge clk); r = r + 1; b1.v = ~b1.v; end $finish; end
endmodule
"""


class Base(unittest.TestCase):
    prefix = "flow tool "               # the space is part of the test

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix=self.prefix))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        return p

    def call(self, name, *args, cwd=None, **env):
        p = subprocess.run([sys.executable, str(HERE / name), *args], cwd=cwd or self.dir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env={**os.environ, "FLOW_NO_OPEN": "1", **env}, timeout=900)
        return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n")

    def expect(self, code, words, name, *args, without=(), **kw):
        got, out = self.call(name, *args, **kw)
        self.assertEqual(got, code, out)
        for w in [words] if isinstance(words, str) else words:
            self.assertIn(w, out)
        for w in without:
            self.assertNotIn(w, out)
        return out


class Verdict(unittest.TestCase):
    """What counts as a failed simulation."""

    def bad(self, text, code=0):
        self.assertTrue(F.verdict(text, code), text)

    def good(self, text, code=0):
        self.assertEqual(F.verdict(text, code), "", text)

    def test_uvm(self):
        self.bad("UVM_ERROR tb.sv(8) @ 10000: uvm_test_top [SB] data mismatch\n")
        self.bad("UVM_ERROR @ 0: reporter [X] y\n")
        self.bad("UVM_ERROR :    1\nUVM_FATAL :    0\n")
        self.bad("UVM_ERROR :    0\nUVM_FATAL :    1\n")
        self.good("UVM_INFO a.sv(1) @ 0: reporter [X] UVM_ERROR @ is only text here\nUVM_ERROR :    0\nUVM_FATAL :    0\n")

    def test_others(self):
        self.bad("[0] %Error: e.sv:1: Assertion failed in e: wrong\n")
        self.bad("ERROR: f.v:1: bad\n")
        self.bad("fine\n", 3)
        self.bad("TEST FAILED\n")
        self.bad("FAIL: expected 3\n")
        self.good("PASS: 10, FAIL: 0\n")
        self.good("0 FAILED\n")
        self.good("no FAIL\n")
        self.good("all good, failsafe on\n")


class Sources(Base):
    """Compile order, top module, file lists."""

    def test_order(self):
        self.write("a_top.sv", "module a_top; my_if i(); import p2::*; endmodule\n")
        self.write("b_pkg.sv", "package p2; import p1::*; `include \"cls.sv\"\n endpackage\n")
        self.write("c_pkg.sv", "package p1; endpackage // p2::x is only a comment\n")
        self.write("z_if.sv", "interface my_if; endinterface\n")
        self.write("cls.sv", "class c; endclass\n")
        self.assertEqual([p.name for p in F.folder_files(self.dir)], ["z_if.sv", "c_pkg.sv", "b_pkg.sv", "a_top.sv"])

    def test_folders_together(self):
        """A package in a later folder is compiled first; the folders are also include folders."""
        for name, text in (("rtl/a.sv", "module a import p::*; (); `include \"x.svh\"\nendmodule\n"), ("tb/p.sv", "package p; endpackage\n"),
                           ("tb/t.sv", "module t; a u(); endmodule\n"), ("inc/x.svh", "\n")):
            (self.dir / name).parent.mkdir(exist_ok=True)
            self.write(name, text)
        old = os.getcwd()
        os.chdir(str(self.dir))
        try:
            a = F.options("svrun", ["rtl", "tb", "-I", "inc"])
        finally:
            os.chdir(old)
        self.assertEqual([str(f).replace("\\", "/") for f in a.src], ["tb/p.sv", "rtl/a.sv", "tb/t.sv"])
        self.assertEqual(sorted(a.inc), ["inc", "rtl", "tb"])

    def test_top(self):
        d = self.write("d.v", "module dut(input a); endmodule\nmodule sub #(parameter N=1)(input a); endmodule\n")
        t = self.write("t.v", "// dut old(x);\nmodule tb; reg a; dut u1(a); sub #(.N(2)) u2 (a); initial $display(\"tb t(\"); endmodule : tb\n")
        self.assertEqual(F.top_module([d, t]), "tb")
        u = self.write("u.v", "module other; endmodule\n")
        self.assertIsNone(F.top_module([d, t, u]))

    def test_file_list(self):
        self.write("one.f", "// comment\n-f two.f   # more\n+define+A=1\n/* old.sv\n*/ \"my file.sv\"\n")
        self.write("two.f", "x.sv -DB\n")
        old = os.getcwd()
        os.chdir(self.dir)
        try:
            self.assertEqual(F.file_list("one.f"), ["x.sv", "-DB", "+define+A=1", "my file.sv"])
            self.write("loop.f", "-f loop.f\n")
            self.assertRaises(F.Stop, F.file_list, "loop.f")
        finally:
            os.chdir(old)


class CoveragePage(Base):
    def test_found_without_py_in_pathext(self):
        self.write("tools/ovf_cov.py", "")
        old = dict(os.environ)
        try:
            os.environ.update(PATH=str(self.dir / "tools"), PATHEXT=".EXE")
            self.assertIsNotNone(F.coverage_page_tool())
        finally:
            os.environ.clear()
            os.environ.update(old)


class Mistakes(Base):
    """A wrong command gives a clear message and exit code 2, and never a simulation."""

    def test_messages(self):
        self.write("a.sv", HELLO % ("a", "hi"))
        for tool in ("svrun", "vrun", "uvmrun"):
            self.expect(2, "file not found: no.sv", tool, "no.sv", without=["RESULT"])
            self.expect(2, "unrecognized arguments", tool, "a.sv", "--wavess", without=["RESULT"])
            self.expect(2, "examples:", tool)
        self.expect(2, "expected one argument", "svrun", "a.sv", "--top")
        self.expect(2, "not allowed with", "svrun", "a.sv", "-c", "-s")
        self.expect(2, "none of these files uses UVM", "svrun", "a.sv", "-t", "x")
        self.expect(2, "from 1 to", "svrun", "a.sv", "--seed", "0")
        self.expect(1, "Not compiled yet", "svrun", "a.sv", "-s")
        self.expect(1, "Not compiled yet", "vrun", "a.sv", "-s")
        self.expect(2, "include folder not found", "svrun", "a.sv", "-I", "nothere")
        empty = self.dir / "empty"
        empty.mkdir()
        self.expect(2, "no .v or .sv file", "svrun", "empty")


class Icarus(Base):
    def test_closed_output(self):
        self.write("t.v", 'module t; initial begin repeat (20000) $display("a long line of text to fill the pipe"); $finish; end endmodule\n')
        p = subprocess.Popen([sys.executable, str(HERE / "vrun"), "t.v"], cwd=self.dir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE)
        self.assertIn(b"compiling", p.stdout.readline())
        p.stdout.close()                                                # like: vrun t.v | head -1
        errors = p.stderr.read()
        p.stderr.close()
        self.assertEqual((p.wait(), errors), (1, b""))

    def test_log_cannot_be_written(self):
        self.write("t.v", HELLO % ("t", "hi"))
        (self.dir / "t.log").mkdir()
        self.expect(1, "vrun: ", "vrun", "t.v", without=["Traceback"])

    def test_run(self):
        self.write("d.v", "module d(input a, output y); assign y = a ^ `INV; endmodule\n")
        self.write("tb.v", "module tb; reg a; wire y; d u(a, y); integer n;\n initial begin a = 1; #1 $display(\"y=%b\", y);"
                           " if ($value$plusargs(\"N=%d\", n)) $display(\"n=%0d\", n); $finish; end endmodule\n")
        self.expect(0, ["y=1", "n=7", "RESULT: run finished"], "vrun", "tb.v", "d.v", "-DINV=0", "+N=7")
        self.expect(0, ["y=0", "COMPILE PASSED: tb.out"], "vrun", "tb.v", "d.v", "+define+INV=1", without=["nothing changed"])
        self.expect(0, ["nothing changed", "y=0"], "vrun", "tb.v", "d.v", "-DINV=1")
        self.expect(0, "Waveform: tb.vcd", "vrun", "tb.v", "d.v", "-DINV=1", "-w")
        self.assertIn("$enddefinitions", (self.dir / "tb.vcd").read_text())
        self.expect(1, "COMPILE FAILED", "vrun", "tb.v", "d.v")
        self.expect(1, "Not compiled yet", "vrun", "tb.v", "d.v", "-s")

    def test_failures(self):
        self.write("e.v", 'module e; initial begin $error("wrong"); $finish; end endmodule\n')
        self.write("f.v", 'module f; initial $fatal(1, "stop"); endmodule\n')
        self.write("only.v", "module only(input a); endmodule\n")
        self.expect(1, "RESULT: FAIL", "vrun", "e.v")
        self.expect(1, "RESULT: FAIL", "vrun", "f.v")
        self.expect(0, "NOTHING WAS PRINTED", "vrun", "only.v")

    def test_same_name_in_two_folders(self):
        self.write("x/t.v", HELLO % ("t", "from x"))
        self.write("y/t.v", HELLO % ("t", "from y"))
        self.expect(0, "from x", "vrun", "x/t.v")
        self.expect(0, "from y", "vrun", "y/t.v")


class Verilator(Base):
    prefix = "flow_tool_"               # GNU make cannot build in a folder with a space

    def test_folder_with_a_space(self):
        self.write("my lab/a.sv", HELLO % ("a", "from my lab"))
        self.expect(0, "from my lab", "svrun", "my lab/a.sv")           # only the source is there: works
        self.expect(2, "with a space in its name", "svrun", "a.sv", cwd=self.dir / "my lab", without=["COMPILE"])

    def test_old_program(self):
        a = self.write("a.sv", '`include "msg.svh"\nmodule a; initial begin $display(`MSG); $finish; end endmodule\n')
        self.write("msg.svh", '`define MSG "version 1"\n')
        self.expect(0, "COMPILE PASSED", "svrun", "a.sv", "--compile", without=["version 1"])
        self.expect(0, "version 1", "svrun", "a.sv", "--sim", without=["compiling", "NOTE"])
        self.write("msg.svh", '`define MSG "version 2"\n')             # saved at once: Verilator alone would miss this
        self.expect(0, ["OLD program", "msg.svh changed", "version 1"], "svrun", "a.sv", "-s")
        self.expect(0, "version 2", "svrun", "a.sv", without=["version 1", "OLD"])
        self.expect(0, ["nothing changed", "version 2"], "svrun", "a.sv")
        a.write_text("module a; initial begin oops end endmodule\n")
        self.expect(1, "COMPILE FAILED", "svrun", "a.sv", without=["RESULT"])
        self.expect(1, "Not compiled yet, or the last compile failed", "svrun", "a.sv", "-s", without=["version"])

    def test_waves_and_coverage(self):
        self.write("dut.sv", "module dut(input logic clk, output logic [3:0] q = 0); always_ff @(posedge clk) q <= q + 1; endmodule\n")
        self.write("tb.sv", "module tb; logic clk = 0; logic [3:0] q; dut u(.*); always #5 clk = ~clk;\n"
                            "  covergroup cg @(posedge clk); coverpoint q[1:0]; endgroup cg c = new();\n"
                            "  initial begin #100 $display(\"q=%0d\", q); $finish; end endmodule\n")
        self.write("coverage.dat", "my own file\n")
        self.expect(0, ["Waveform: dut.vcd", "Opening dut.vcd"], "svrun", ".", "-w", "-o")
        self.assertIn(" clk ", (self.dir / "dut.vcd").read_text())
        out = self.expect(0, ["Coverage report: dut_cov_report.txt", "covergroup"], "svrun", ".", "-C", "-o")
        self.assertRegex(out, r"(?m)^\s*line\s*:\s*[\d.]+%")            # the launcher reads this line
        self.assertEqual((self.dir / "coverage.dat").read_text(), "my own file\n")
        self.assertTrue((self.dir / "dut.coverage.dat").is_file())
        self.assertNotIn("flow_waves", (self.dir / "dut_cov_report.txt").read_text())

    def test_failures(self):
        self.write("e.sv", 'module e; initial begin #1 $error("wrong value"); #1 $finish; end endmodule\n')
        self.write("t.sv", 'module t; initial begin $display("TEST FAILED"); $finish; end endmodule\n')
        self.expect(1, ["RESULT: FAIL", "No coverage was saved"], "svrun", "e.sv", "-C")
        self.expect(1, "RESULT: FAIL - the testbench printed: TEST FAILED", "svrun", "t.sv")

    def test_c_file_without_extern(self):
        self.write("c.c", "int twice(int x) { return 2 * x; }\n")
        self.write("dpi.sv", 'import "DPI-C" function int twice(int x);\nmodule dpi; initial $display("%0d", twice(2)); endmodule\n')
        self.expect(1, ['Hint: C files are compiled as C++', "COMPILE FAILED"], "svrun", "dpi.sv", "c.c")

    def test_lint_c_files_seed(self):
        self.write("ok.sv", "module ok(input logic a, output logic y); assign y = a; endmodule\n")
        self.write("no.sv", "module no(input logic [3:0] a, output logic y); assign y = a; endmodule\n")
        self.expect(0, "LINT PASSED", "svrun", "ok.sv", "-l")
        self.expect(1, "LINT FAILED", "svrun", "no.sv", "--lint")
        self.write("c.c", '#ifdef __cplusplus\nextern "C"\n#endif\nint twice(int x) { return 2 * x; }\n')
        self.write("dpi.sv", 'import "DPI-C" function int twice(int x);\nmodule dpi; initial begin $display("r=%0d v=%0d", twice(21), $urandom); $finish; end endmodule\n')
        one = self.expect(0, "r=42", "svrun", "dpi.sv", "c.c", "--seed", "1")
        two = self.expect(0, "r=42", "svrun", "dpi.sv", "c.c", "--seed", "2")
        pick = lambda s: next(l for l in s.splitlines() if l.startswith("r="))
        self.assertNotEqual(pick(one), pick(two))


class Assertions(Base):
    """svrun -a: a line for every assertion in the waveform (PASS high, FAIL low, INACTIVE in the middle) and the table."""
    prefix = "flow_tool_"

    def test_rows_are_right(self):
        """Random signals: every row must agree with a separate model of the assertion, clock by clock."""
        self.write("shapes.sv", SHAPES)
        out = self.expect(0, ["p16   (it is not certain", "Waveform: shapes_assert.vcd"], "svrun", "shapes.sv", "-a", without=["%Error", "NOTE"])
        rows = [tuple(map(int, l.split()[1:])) for l in out.splitlines() if l.startswith("R ")]
        a, b, c, d = [[r[i] for r in rows] for i in range(4)]
        n, res = len(rows), {}
        self.assertEqual(n, 400)

        def put(k, t, ok):
            if t < n:
                res.setdefault((k, t), []).append(ok)
        for t in range(n - 6):                              # results of the check that starts at clock t
            put(8, t, a[t] | b[t])
            put(25, t, a[t] | c[t])
            put(20, t + a[t], not (a[t] and b[t + 1]))
            if b[t] and c[t + 1]:
                put(21, t + 1, a[t + 1])
            if not a[t]:
                continue
            put(1, t, b[t])
            put(10, t, c[t])
            put(2, t + 1, b[t + 1])
            put(3, t + 1, b[t + 1])
            put(19, t + 2, b[t + 2] & c[t + 2])
            put(22, t + 1 + b[t + 1], b[t + 1] & c[t + 2])
            put(6, t + b[t], b[t] & c[t + 1])
            if b[t] and b[t + 1]:
                put(27, t + 2, c[t + 2])
            put(12, t + b[t], b[t] & c[t + 1])
            put(13, t + b[t], b[t] & b[t + 1])
            first = next((i for i in (1, 2, 3) if b[t + i]), 0)
            put(7, t + (first or 3), first > 0)
            if t == 0 or not a[t - 1]:
                put(9, t, b[t])
            if not d[t]:
                put(14, t, c[t])
                if not d[t + 1]:
                    put(11, t + 1, b[t + 1])
            if b[t]:
                put(15, t, c[t] | d[t])
                if not d[t] and not d[t + 1]:
                    put(24, t + 1, c[t + 1] | d[t + 1])
            if a[t + 1]:
                put(18, t + 2, b[t + 2])
            if b[t + 1]:
                put(4, t + 1, c[t + 1])
                put(5, t + 2, c[t + 2])
                put(17, t + 3, c[t + 3])
                put(26, t + 2, c[t + 2] | d[t + 2])
        for k in [*range(1, 16), *range(17, 23), *range(24, 28)]:
            seen = [r[3 + k] for r in rows[4:n - 6]]
            right = [0 if (k, t) not in res else 1 if all(res[k, t]) else 2 for t in range(4, n - 6)]
            self.assertEqual(seen, right, "assertion p%d" % k)
            self.assertTrue({1, 2} <= set(seen), "assertion p%d was not really tested" % k)
            line = [0] + [r[3 + k] for r in rows]           # the same in the waveform (INACTIVE before the first clock)
            line = ["-1l"[v] for i, v in enumerate(line) if i == 0 or v != line[i - 1]]
            drawn = self.changes("shapes_assert.vcd", "p%d" % k)
            self.assertEqual(drawn[:len(line)], line, "waveform of p%d" % k)
            self.assertLessEqual(len(drawn), len(line) + 1)

    def changes(self, wave, name):
        """The values of a 1-bit signal in a VCD file, one for each change."""
        text = (self.dir / wave).read_text()
        ident = re.search(r"\$var wire 1 (\S+) %s \$end" % name, text).group(1)
        values = re.findall(r"^([^#])%s$" % re.escape(ident), text[text.index("$enddefinitions"):], re.M)
        return [v for i, v in enumerate(values) if i == 0 or v != values[i - 1]]

    def test_places(self):
        """Interfaces, bind, generate loops, programs, classes; the user's own $dumpfile and names."""
        self.write("p.sv", "package p; localparam PASS = 1; endpackage\n")
        self.write("g.sv", PLACES)
        out = self.expect(0, ["FAIL           top.b1.a_known", "NOT TRIGGERED  top.b0.a_known", "PASS           top.d.u_chk.lane[*].a_gnt",
                              "g.sv:16    (it is not in a module", "clocks in signals"], "svrun", ".", "-a", "-o", without=["%Error", "NOTE"])
        self.assertIn("RESULT: run finished", out)                      # 'else $warning' does not fail a run
        self.assertFalse((self.dir / "mine.vcd").exists())
        view = (self.dir / "p_assert.view.sucl").read_text()             # one group for each assertion: its signals, then the result
        for name, where, signals in (("b1__a_known", "top.b1", "clk v d a_known"), ("a_gnt", "top.d.u_chk", "clk r g a_gnt"), ("a_fin", "top", "a_fin")):
            self.assertIn("\n".join(["divider_add " + name] + ["variable_add %s.%s" % (where, n) for n in signals.split()]) + "\n", view)
        self.viewer_start("p_assert.vcd", self.dir / "svrun_p" / "assert" / "rows.json")

    def viewer_start(self, wave, rows):
        """Surfer must be started where it finds the colours, with paths that are right there (a small script stands in for it)."""
        seen = self.dir / "seen.txt"
        fake = self.dir / ("fake.cmd" if os.name == "nt" else "fake.sh")
        fake.write_text('@cd > "%s"\n@echo %%* >> "%s"\n' % (seen, seen) if os.name == "nt" else '#!/bin/sh\npwd > "%s"\necho "$@" >> "%s"\n' % (seen, seen))
        fake.chmod(0o755)
        env = dict(os.environ, SURFER=str(fake), DISPLAY=os.environ.get("DISPLAY") or ":0")
        tool = F.coverage_page_tool().with_name("ovf_wave.py")
        subprocess.run([sys.executable, str(tool), "view", wave, "--rows", str(rows)], cwd=str(self.dir), env=env, check=True, stdout=subprocess.DEVNULL)
        for _ in range(100):
            if seen.is_file() and seen.read_text().count("\n") >= 2:
                break
            time.sleep(0.1)
        folder, words = seen.read_text().splitlines()[:2]
        self.assertTrue(os.path.samefile(folder.strip(), str(rows.parent / "view")), folder)
        self.assertIn(str((self.dir / wave).resolve()), words)
        self.assertIn("p_assert.view.sucl", words)
        self.assertIn('theme = "assertions"', (Path(folder.strip()) / ".surfer" / "config.toml").read_text())
        colours = (Path(folder.strip()) / ".surfer" / "themes" / "assertions.toml").read_text()
        for name in ("variable_default", "variable_dontcare", "variable_weak"):
            self.assertRegex(colours, name + ' = "[0-9a-f]{6}"')

    def test_makefile_project(self):
        self.write("a.sv", "module a; logic clk = 0, x = 0; always #5 clk = ~clk; always @(posedge clk) x <= ~x;\n"
                           "  bad: assert property (@(posedge clk) x |=> x);\n  initial begin #60 $display(\"n=%0d\", $test$plusargs(\"N\")); $finish; end\nendmodule\n")
        self.write("Makefile", "made.sv:\n\techo 'module made; endmodule' > made.sv\nrun_test: made.sv\n\tverilator --binary --x-initial-edge --timescale 1ns/1ps "
                               "--top-module a a.sv made.sv\n\tobj_dir/Va +N +verilator+seed+4137323363\n")
        out = self.expect(1, ["FAIL           a.bad", "n=1", "Waveform: a_assert.vcd", "$timescale"[:0], "RESULT: FAIL"], "flow", "assert")
        self.assertIn("first at 15 ns", out)              # plain Verilator: 15 ns with --x-initial-edge, 25 ns without
        self.assertIn("divider_add bad\nvariable_add a.clk\nvariable_add a.x\nvariable_add a.bad\n", (self.dir / "a_assert.view.sucl").read_text())
        self.expect(1, "nothing changed", "flow", "assert")
        state = self.dir / "svrun_a" / "assert" / "flow_state.json"        # a build by another version of the flow is not used again
        text = state.read_text()
        old = re.sub(r'"[0-9a-f]{64}"(?=\s*\])', '"0"', text, count=1)
        self.assertNotEqual(old, text)
        state.write_text(old)
        self.expect(1, "FAIL           a.bad", "flow", "assert", without=["nothing changed"])

    def test_rows_not_possible(self):
        """Code that has our signal name already: a normal waveform and a note, not an error."""
        self.write("t.sv", "module t; logic clk = 0; int ASSERT_a; always #5 clk = ~clk;\n  a: assert property (@(posedge clk) 1);\n"
                           "  initial begin #50 $display(\"done %0d\", ASSERT_a); $finish; end endmodule\n")
        self.expect(0, ["done 0", "Waveform: t.vcd", "NOTE: no assertion rows"], "svrun", "t.sv", "-a")
        self.expect(2, "not both", "svrun", "t.sv", "-a", "-C")
        self.write("bad.sv", "module bad; initial oops; endmodule\n")
        self.expect(1, "COMPILE FAILED", "svrun", "bad.sv", "-a", without=["NOTE"])


@unittest.skipUnless(os.environ.get("UVM"), "set UVM=1 to run it")
class Uvm(Base):
    def test_uvm(self):
        self.write("tb.sv", UVM_TB)
        self.write("text.svh", '"data mismatch"\n')
        self.expect(0, ["UVM_ERROR :    0", "RESULT: run finished"], "uvmrun", ".", "-t", "good")
        self.expect(1, "RESULT: FAIL - 1 UVM_ERROR", "uvmrun", ".", "-s", "-t", "bad", without=["OLD"])
        self.expect(1, "UVM_FATAL", "uvmrun", ".", "-s", "-t", "typo")
        self.expect(0, "nothing changed", "uvmrun", ".", "-t", "good")
        self.write("text.svh", '"other text"\n')
        self.expect(1, ["OLD program", "text.svh changed", "data mismatch"], "uvmrun", ".", "-s", "-t", "bad")
        self.expect(1, "other text", "uvmrun", ".", "-t", "bad", without=["OLD"])

    def test_uvm_waves_and_coverage(self):
        self.write("tb.sv", UVM_TB)
        self.write("text.svh", '"data mismatch"\n')
        self.expect(0, "Waveform: tb.vcd", "uvmrun", "tb.sv", "-t", "good", "-w")
        self.expect(0, "Coverage page: tb_cov_html/index.html", "uvmrun", "tb.sv", "-t", "good", "-C")
        self.expect(0, "LINT PASSED", "uvmrun", "tb.sv", "-l")

    def test_uvm_assertions(self):
        self.write("text.svh", '"data mismatch"\n')
        self.write("tb.sv", UVM_TB.replace("module top;", "module top; bit clk; always #5 clk = ~clk; bit [3:0] n; always @(posedge clk) n++;\n"
                                           "a_low: assert property (@(posedge clk) n[0] |=> !n[0]); a_no: assert property (@(posedge clk) n > 9 |-> 0);\n"))
        self.expect(1, ["PASS           top.a_low", "FAIL           top.a_no", "Waveform: tb_assert.vcd", "RESULT: FAIL"],
                    "uvmrun", "tb.sv", "-t", "slow", "-a", "-o")


# ---------------------------------------------------------------- flow
UVM_MK = "TESTS := t1 t2\nSEED ?= 1\nVERBOSITY ?= UVM_LOW\nrun: build\n\t@echo run $(TEST) $(SEED) $(VERBOSITY) $(WAVES)\nbuild:\nregress:\n\t@exit 3\n" \
         "waves:\n\t@echo view $(TEST)\ncov: cov_run\ncov_run:\ncovhtml:\ncovopen:\nlint:\n\t@echo linted\nclean:\n"
LAB_MK = "SEED1 = 5\nhelp:\nsv_cmp:\nrun_test: sv_cmp\nrun_test1: ./simv\nregress: clean\nreport:\ncov:\nclean:\nview_wave1 view_wave2:\n# coverage\n"


class Flow(Base):
    def steps(self, *args):
        code, out = self.call("flow", *args, "-n")
        self.assertEqual(code, 0, out)
        return [l[8:] for l in out.splitlines() if l.startswith("== make ")]

    def test_uvm_template(self):
        self.write("p/sim/Makefile", UVM_MK)
        d = self.dir / "p"
        self.expect(0, "run t1 1 UVM_LOW", "flow", "run", cwd=d)
        self.expect(0, "run t2 9 UVM_HIGH", "flow", "run", "t2", "--seed", "9", "-v", "high", cwd=d)
        self.expect(0, ["run t2 1 UVM_LOW 1", "view t2"], "flow", "wave", "t2", cwd=d / "sim")
        self.expect(2, "no test 't3'. Tests: t1 t2", "flow", "run", "t3", cwd=d)
        self.expect(1, "== make regress", "flow", "all", cwd=d)          # a failure must stay a failure
        self.expect(0, "linted", "flow", "lint", cwd=d)
        self.expect(2, "has no 'synth'", "flow", "synth", cwd=d)
        self.expect(0, ["Tests:   t1  t2", "flow run"], "flow", cwd=d)

    def test_lab(self):
        self.write("Makefile", LAB_MK)
        self.assertEqual(self.steps("run"), ["run_test"])
        self.assertEqual(self.steps("run", "2"), ["run_test1"])
        self.assertEqual(self.steps("wave", "2"), ["run_test1", "view_wave2"])
        self.assertEqual(self.steps("all"), ["regress"])
        self.assertEqual(self.steps("cov"), ["regress"])
        self.assertEqual(self.steps("open"), ["cov"])
        self.assertEqual(self.steps("run", "--seed", "3"), ["run_test SEED1=3"])
        self.expect(2, "no test '7'", "flow", "run", "7")

    def test_small_labs(self):
        self.write("a/Makefile", "help:\nrun_sim:\nrun_class:\nclean:\n")
        self.expect(0, "== make run_class", "flow", "run", "2", "-n", cwd=self.dir / "a")
        self.expect(2, "no test '3'", "flow", "run", "3", cwd=self.dir / "a")
        self.expect(2, "makes no coverage", "flow", "cov", cwd=self.dir / "a")
        self.write("b/Makefile", "sv_cmp:\nrun_test: sv_cmp\nview_wave:\n")
        self.expect(0, ["== make run_test", "== make view_wave"], "flow", "wave", "-n", cwd=self.dir / "b")
        self.expect(2, "makes no coverage", "flow", "cov", cwd=self.dir / "b")

    def test_assert_command(self):
        """'flow assert' reads the files and options from the Makefile and runs nothing of it."""
        for name in ("duv/a.sv", "duv/b.v", "tb/t.sv", "inc/x.svh"):
            (self.dir / name).parent.mkdir(exist_ok=True)
            self.write(name, "\n")
        self.write("sim/Makefile", "SEED = 4\nOPT = +incdir+../inc+../none +define+A=1+B -DC --top-module t --timescale 1ns/1ps --Mdir o.v\n"
                                   "report:\n\t$(MAKE) other > made.txt\nsv_cmp:\n\tverilator --binary $(OPT) \\\n\t  ../duv/*.sv ../duv/b.v ../tb/t.sv oss_waves.sv > c.log 2>&1; cat c.log\n"
                                   "run_test:\n\techo run > ran.txt\n\t$(MAKE) sv_cmp\n\t@s=$(SEED); ./simv +N=5 +verilator+seed+$$s +WAVE_FILE=w.vcd | tee test.log\n\t$(MAKE) report > made.txt\n")
        want = "== svrun ../duv/a.sv ../duv/b.v ../tb/t.sv -I ../inc -D A=1 -D B -D C --top t --timescale 1ns/1ps -a +N=5 +verilator+seed+%s "
        self.expect(0, want % 4, "flow", "assert", "-n")
        self.expect(0, want % 9, "flow", "assert", "run_test", "--seed", "9", "-n")
        self.assertEqual(sorted(p.name for p in (self.dir / "sim").iterdir()), ["Makefile"])
        self.expect(2, "no test 'x'", "flow", "assert", "x")
        self.write("sim/Makefile", "run_test:\n\tverilator --binary --x-initial-edge --x-assign 0 -CFLAGS -DX=1 ../tb/t.sv stop.cpp\n\t./simv\n")
        self.expect(0, "== svrun ../tb/t.sv stop.cpp --verilator=--x-initial-edge --verilator=--x-assign --verilator=0 --cflags=-DX=1 -a ", "flow", "assert", "-n")
        self.write("sim/Makefile", "run_test:\n\tiverilog -o x a.v\n")
        self.expect(2, "Icarus Verilog, which does not check", "flow", "assert")
        self.write("sim/Makefile", "run_test:\n\tvcs a.v\n")
        self.expect(2, "no Verilator command", "flow", "assert")

    def test_no_makefile(self):
        self.expect(2, "no Makefile here", "flow", "run")

    def test_repository_makefiles(self):
        places = [Path(os.environ[k]) for k in ("FLOW_REPO",) if k in os.environ] + [HERE.parent, HERE.parent.parent]
        root = next((r for r in places if (r / "examples" / "uvm_project").is_dir()), None)
        if root is None:
            self.skipTest("the examples folder is not here")
        want = {"uvm_project": (["cov", "covhtml"], "covopen"), "sv_project": (["regress", "cov", "covhtml"], "covopen"),
                "counter": (["regress", "covtxt", "covhtml"], None)}
        for name, (cov, page) in want.items():
            shutil.copytree(root / "examples" / name, self.dir / name)
            code, out = self.call("flow", "cov", "-n", cwd=self.dir / name)
            self.assertEqual([l[8:] for l in out.splitlines() if l.startswith("== make ")], cov, out)
            if page:
                self.expect(0, page, "flow", "open", "-n", cwd=self.dir / name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
