// rand_check.sv: test of the built-in constraint solver (uvm_rand.inc). Every random result is checked here again.
// One line per case shows how often each value came. It ends with "PASSED bad=0".
module rand_check;
  typedef enum bit [2:0] {ADD, SUB, MUL, DIV, NOP=6} op_e;
  typedef struct packed { bit [3:0] hi; bit [3:0] lo; } two_t;
  int N = 200, bad = 0;
  `define CHK(c, name) if (!(c)) begin bad++; if (bad < 40) $display("BAD %s at line %0d", name, `__LINE__); end

  class c_dist;  rand bit [7:0] a, b; constraint c { a dist {0 := 1, 255 := 1, [1:254] :/ 8}; b dist {0 := 1, 255 := 1, [1:254] :/ 8}; } endclass
  class c_impl;  rand bit wr; rand bit [31:0] data; constraint c { if (wr) data inside {[0:255], [32'hF000_0000:32'hFFFF_FFFF]}; } endclass
  class c_ord;   rand bit [7:0] a, b, d; constraint c { a < b; b < d; } endclass
  class c_addr;  rand bit [31:0] addr; rand bit [3:0] len; constraint c { addr[1:0] == 0; addr inside {[32'h1000:32'h1FFF]}; len > 0; len <= 8; } endclass
  class c_sgn;   rand int x; rand shortint y; constraint c { x inside {[-5:5]}; y < -100; y >= -110; } endclass
  class c_solve; rand bit s; rand bit [31:0] d; constraint c { s -> d == 0; solve s before d; } endclass
  class c_randc; randc bit [3:0] x; constraint c { x inside {[2:9]}; } endclass
  class c_arr;   rand bit [7:0] q[]; rand bit [3:0] n; constraint c { q.size() inside {[3:6]}; n == q.size(); foreach (q[i]) q[i] < 50; foreach (q[i]) if (i > 0) q[i] > q[i-1]; } endclass
  class c_uniq;  rand bit [3:0] v[8]; constraint c { unique {v}; } endclass
  class c_soft;  rand bit [7:0] x; constraint c { soft x == 7; } endclass
  class c_wide;  rand bit [63:0] w; rand bit [99:0] vw; constraint c { w > 64'h1_0000_0000; w < 64'h1_0000_1000; vw[99:90] == 10'h155; } endclass
  class c_enum;  rand op_e op; rand bit [7:0] a, b; constraint c { op != NOP; (op == DIV) -> b != 0; (op == SUB) -> a >= b; } endclass
  class c_sum;   rand bit [7:0] a, b, d; constraint c { a + b + d == 100; a > 10; } endclass
  class c_ops;   rand bit [15:0] a, b; rand two_t t; constraint c { a % 5 == 3; (b & 16'h00F0) == 16'h0050; a[15:8] == b[7:0]; t.hi == t.lo + 1; {t.lo, t.hi} != 8'h12; (a >> 2) != b; } endclass
  class c_mode;  rand bit [7:0] a, b; constraint lo { a < 10; } constraint hi { b > 200; } endclass
  class c_free;  rand bit [7:0] a; rand int unsigned n; int lim = 40; constraint c { n inside {[20:lim]}; } endclass
  class c_not;   rand bit [31:0] x; constraint c { !(x inside {[100:32'hFFFF_FFF0]}); x != 5; } endclass
  class c_child extends c_ord; rand bit [7:0] e; constraint k { e == (a ^ 8'h5A); } endclass
  class c_page;  rand bit [31:0] p; constraint c { p[11:0] == 0; p < 32'h0100_0000; } endclass

  int h[int];
  function automatic void show(string n);
    string s = "";
    foreach (h[k]) s = {s, $sformatf(" %0d:%0d", k, h[k])};
    $display("%-8s%s", n, s); h.delete();
  endfunction

  initial begin
    if ($value$plusargs("n=%d", N)) ;
    begin c_dist o = new; repeat (N) begin `CHK(o.randomize(), "dist") h[o.a==0 ? 0 : o.a==255 ? 2 : 1]++; end show("dist"); end
    begin c_impl o = new; repeat (N) begin `CHK(o.randomize() && (!o.wr || o.data inside {[0:255], [32'hF000_0000:32'hFFFF_FFFF]}), "impl") h[o.wr]++; end show("impl"); end
    begin c_ord o = new; repeat (N) begin `CHK(o.randomize() && o.a < o.b && o.b < o.d, "ord") h[o.b/64]++; end show("ord"); end
    begin c_addr o = new; repeat (N) begin `CHK(o.randomize() && o.addr[1:0]==0 && o.addr>=32'h1000 && o.addr<=32'h1FFF && o.len inside {[1:8]}, "addr") h[o.len]++; end show("addr"); end
    begin c_sgn o = new; repeat (N) begin `CHK(o.randomize() && o.x>=-5 && o.x<=5 && o.y < -100 && o.y >= -110, "sgn") h[o.x]++; end show("sgn"); end
    begin c_solve o = new; repeat (N) begin `CHK(o.randomize() && (!o.s || o.d==0), "solve") h[o.s]++; end show("solve"); end
    begin c_randc o = new; bit [15:0] seen; for (int i = 0; i < N/8*8; i++) begin if (i%8==0) seen = 0; `CHK(o.randomize() && o.x inside {[2:9]} && !seen[o.x], "randc") seen[o.x]=1; h[o.x]++; end show("randc"); end
    begin c_arr o = new; repeat (N/4) begin `CHK(o.randomize() && o.q.size() inside {[3:6]} && o.n == o.q.size(), "arr") foreach (o.q[i]) `CHK(o.q[i] < 50 && (i==0 || o.q[i] > o.q[i-1]), "arr elem") h[o.q.size()]++; end show("arr"); end
    begin c_uniq o = new; repeat (N/4) begin bit [15:0] s; s = 0; `CHK(o.randomize(), "uniq") foreach (o.v[i]) begin `CHK(!s[o.v[i]], "uniq elem") s[o.v[i]] = 1; end h[o.v[0]/4]++; end show("uniq"); end
    begin c_soft o = new; repeat (N/8) begin `CHK(o.randomize() && o.x == 7, "soft") `CHK(o.randomize() with {x > 100;} && o.x > 100, "soft over") h[o.x/64]++; end show("soft"); end
    begin c_wide o = new; repeat (N/8) begin `CHK(o.randomize() && o.w > 64'h1_0000_0000 && o.w < 64'h1_0000_1000 && o.vw[99:90]==10'h155, "wide") h[o.w[11:10]]++; end show("wide"); end
    begin c_enum o = new; repeat (N) begin `CHK(o.randomize() && o.op inside {ADD,SUB,MUL,DIV} && (o.op!=DIV || o.b!=0) && (o.op!=SUB || o.a>=o.b), "enum") h[o.op]++; end show("enum"); end
    begin c_sum o = new; repeat (N) begin `CHK(o.randomize() && 32'(o.a)+o.b+o.d==100 && o.a>10, "sum") h[o.a/20]++; end show("sum"); end
    begin c_ops o = new; repeat (N/4) begin `CHK(o.randomize() && o.a%5==3 && (o.b & 16'hF0)==16'h50 && o.a[15:8]==o.b[7:0] && 32'(o.t.hi)==32'(o.t.lo)+1 && {o.t.lo,o.t.hi}!=8'h12 && (o.a>>2)!=o.b, "ops") h[o.t.lo/4]++; end show("ops"); end
    begin c_mode o = new; repeat (N/4) begin
        `CHK(o.randomize() && o.a<10 && o.b>200, "mode") o.lo.constraint_mode(0); `CHK(o.randomize() && o.b>200, "mode2") h[o.a/64]++; o.lo.constraint_mode(1);
        o.a = 3; o.a.rand_mode(0); `CHK(o.randomize() && o.a==3 && o.b>200, "rmode") o.a = 77; `CHK(!o.randomize(), "rmode fail") o.a.rand_mode(1); end show("mode"); end
    begin c_free o = new; repeat (N) begin o.lim = 25 + $urandom_range(20); `CHK(o.randomize() && o.n>=20 && o.n<=o.lim, "free") h[o.a/64]++; end show("free"); end
    begin c_not o = new; repeat (N) begin `CHK(o.randomize() && !(o.x inside {[100:32'hFFFF_FFF0]}) && o.x!=5, "not") h[o.x>100]++; end show("not"); end
    begin c_child o = new; repeat (N) begin `CHK(o.randomize() && o.a<o.b && o.b<o.d && o.e==(o.a^8'h5A), "child") h[o.d/64]++; end show("child"); end
    begin c_page o = new; repeat (N) begin `CHK(o.randomize() && o.p[11:0]==0 && o.p < 32'h0100_0000, "page") h[o.p[23:22]]++; end show("page"); end
    begin c_ord o = new; `CHK(!o.randomize() with {a == 255;}, "unsat") `CHK(o.randomize() with {a == 200;} && o.a==200 && o.b>200 && o.d>o.b, "with") end
    begin c_ord o = new; o.a=1; o.b=2; o.d=3; `CHK(o.randomize(null), "check") o.d = 1; `CHK(!o.randomize(null), "check bad") `CHK(o.a==1 && o.b==2 && o.d==1, "check keep") end
    begin int x, y; `CHK(std::randomize(x, y) with { x inside {[1:6]}; y == x * 2; } && x>=1 && x<=6 && y==2*x, "std") end
    $display("%s bad=%0d", bad ? "FAILED" : "PASSED", bad); $finish;
  end
endmodule
