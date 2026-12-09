// 8-bit ALU with a registered result (no FSM). Training example for the Verilog design flow.
// op: 0 add, 1 sub, 2 and, 3 or, 4 xor, 5 shift left by 1, 6 shift right by 1, 7 pass a
module alu (
  input  wire       clk,
  input  wire       rst_n,     // synchronous, active-low reset
  input  wire       en,        // result is updated only when en = 1
  input  wire [2:0] op,
  input  wire [7:0] a,
  input  wire [7:0] b,
  output reg  [7:0] y,
  output reg        carry,     // carry (add) or borrow (sub), else 0
  output wire       zero       // 1 when y is 0
);
  reg [8:0] r;                 // 9 bits: result plus carry/borrow

  always @(*) begin
    case (op)
      3'd0:    r = {1'b0, a} + {1'b0, b};
      3'd1:    r = {1'b0, a} - {1'b0, b};
      3'd2:    r = {1'b0, a & b};
      3'd3:    r = {1'b0, a | b};
      3'd4:    r = {1'b0, a ^ b};
      3'd5:    r = {1'b0, a[6:0], 1'b0};
      3'd6:    r = {1'b0, 1'b0, a[7:1]};
      default: r = {1'b0, a};
    endcase
  end

  always @(posedge clk) begin
    if (!rst_n) begin
      y     <= 8'd0;
      carry <= 1'b0;
    end else if (en) begin
      y     <= r[7:0];
      carry <= r[8];
    end
  end

  assign zero = (y == 8'd0);
endmodule
