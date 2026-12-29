module output_stage #(
    parameter integer WIDTH = 25,
    parameter integer M = 25,
    parameter integer SHIFT = 16
) (
    input signed [WIDTH-1:0] acc,
    output [7:0] data_out

);
  wire signed [30:0] product;
  wire signed [31:0] rounded;
  wire signed [15:0] shifted;

  assign product  = acc * M;  // 25 bit * 6 bit = 31 bit
  assign rounded  = product + (1 << (SHIFT - 1));  // 31 bit + 15 bit = 32 bit
  assign shifted  = rounded >>> SHIFT;  // 32 bit shifted right by 16 = 16 bit

  // shifted is now a signed 16 bit number. We want to drop the negative range and anything above 127. If shifted is still in that range, send it to data_out

  assign data_out = shifted[15] ? 0 : (shifted > 127 ? 127 : shifted);

endmodule

