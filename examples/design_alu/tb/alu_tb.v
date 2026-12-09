`timescale 1ns/1ps
// Self-checking testbench for alu: reset check, all ops with corner values, then 500 random vectors.
// A reference model computes the expected result; the run ends with "PASS: all checks passed".
module alu_tb;
  reg        clk = 0, rst_n = 0, en = 0;
  reg  [2:0] op;               // no start value: the first value applied is then a change, which
  reg  [7:0] a, b;             // makes the ALU's always @(*) compute (also when that value is 0)
  wire [7:0] y;
  wire       carry, zero;
  integer    errors = 0, checks = 0, i, k;
  reg  [8:0] exp;

  alu dut (.clk(clk), .rst_n(rst_n), .en(en), .op(op), .a(a), .b(b), .y(y), .carry(carry), .zero(zero));
  always #5 clk = ~clk;

  // reference model
  function [8:0] model(input [2:0] o, input [7:0] x, input [7:0] z);
    case (o)
      3'd0:    model = {1'b0, x} + {1'b0, z};
      3'd1:    model = {1'b0, x} - {1'b0, z};
      3'd2:    model = {1'b0, x & z};
      3'd3:    model = {1'b0, x | z};
      3'd4:    model = {1'b0, x ^ z};
      3'd5:    model = {1'b0, x[6:0], 1'b0};
      3'd6:    model = {2'b00, x[7:1]};
      default: model = {1'b0, x};
    endcase
  endfunction

  task check(input [8:0] e);
    begin
      checks = checks + 1;
      if (y !== e[7:0] || carry !== e[8] || zero !== (e[7:0] == 8'd0)) begin
        errors = errors + 1;
        if (errors <= 5)
          $display("ERROR t=%0t op=%0d a=%h b=%h: y=%h carry=%b zero=%b, expected y=%h carry=%b",
                   $time, op, a, b, y, carry, zero, e[7:0], e[8]);
      end
    end
  endtask

  // apply one operation, then check after the clock edge
  task apply(input [2:0] o, input [7:0] x, input [7:0] z);
    begin
      @(negedge clk); op = o; a = x; b = z; en = 1;
      @(negedge clk); check(model(o, x, z));
    end
  endtask

  initial begin
    $dumpfile("dump.vcd");
    $dumpvars(0, alu_tb);
    // reset: y = 0, carry = 0, zero = 1
    repeat (2) @(negedge clk);
    check(9'd0);
    rst_n = 1;
    // every op with corner values
    for (k = 0; k < 8; k = k + 1) begin
      apply(k, 8'h00, 8'h00);
      apply(k, 8'hFF, 8'h01);
      apply(k, 8'h80, 8'hFF);
      apply(k, 8'h55, 8'hAA);
    end
    // en = 0 keeps the old result
    @(negedge clk); en = 0; op = 3'd0; a = 8'h12; b = 8'h34;
    @(negedge clk); check(model(3'd7, 8'h55, 8'hAA));
    // random vectors
    for (i = 0; i < 500; i = i + 1)
      apply($random, $random, $random);
    $display("checks=%0d errors=%0d", checks, errors);
    if (errors == 0 && checks > 0) $display("PASS: all checks passed");
    else                           $display("FAIL: %0d errors", errors);
    $finish;
  end
endmodule
