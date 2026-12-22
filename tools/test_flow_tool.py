"""Tests of vrun, svrun, uvmrun and flow.  python3 test_flow_tool.py [-v] [ClassName ...]   (UVM=1: also UVM, slower)

Every test works in its own new temporary folder and calls the commands as a user does.
"""
import os
import shutil
import subprocess
import sys
import tempfile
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
class bad extends uvm_test;
  `uvm_component_utils(bad)
  function new(string n, uvm_component p); super.new(n, p); endfunction
  task run_phase(uvm_phase phase); `uvm_error("SB",
`include "text.svh"
  ) endtask
endclass
module top; initial run_test(); endmodule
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
