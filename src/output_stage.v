`default_nettype none

// Output stage: one 25-bit accumulator per column of the 4x4 array, plus a
// single requantizer shared by all four columns.
//
// A neuron needs many tiles (196 for layer 1), so each tile's column psum is
// added into that column's accumulator. When all tiles are done, the result is
// read out one byte at a time:
//   requant_en = 1: the requantized + ReLU'd value, 0..127 (layer 1 -> hidden)
//   requant_en = 0: the raw accumulator, byte byte_sel of its 32-bit sign
//                   extension (layer 2 scores, which must not be clamped)
//
// Matches golden.layer() (accumulation) and golden.requantize().

module output_stage #(
    parameter M     = 25,  // requantize multiplier, from golden/w_int8.npz
    parameter SHIFT = 16   // requantize shift, from golden/w_int8.npz
) (
    input wire clk,
    input wire reset,

    // Accumulate
    input wire               clear,   // zero all 4 accumulators (wins over acc_en)
    input wire        [ 3:0] acc_en,  // acc_en[c] = 1: add psum<c> into column c
    input wire signed [17:0] psum0,   // column results from compute_array
    input wire signed [17:0] psum1,
    input wire signed [17:0] psum2,
    input wire signed [17:0] psum3,

    // Read out
    input  wire [1:0] col_sel,     // which column to read
    input  wire       requant_en,  // 1 = requantized byte, 0 = raw byte
    input  wire [1:0] byte_sel,    // raw mode only: 0 = lowest byte, 3 = highest
    output wire [7:0] data_out
);

    // 25 bits holds the largest layer 1 sum: 784 * 127 * 127 = 12.6M < 2^24.
    localparam ACC_BITS = 25;

    reg signed [ACC_BITS-1:0] acc0, acc1, acc2, acc3;

    // Sign-extend each 18-bit psum to the accumulator width
    wire signed [ACC_BITS-1:0] ext0 = {{(ACC_BITS - 18) {psum0[17]}}, psum0};
    wire signed [ACC_BITS-1:0] ext1 = {{(ACC_BITS - 18) {psum1[17]}}, psum1};
    wire signed [ACC_BITS-1:0] ext2 = {{(ACC_BITS - 18) {psum2[17]}}, psum2};
    wire signed [ACC_BITS-1:0] ext3 = {{(ACC_BITS - 18) {psum3[17]}}, psum3};

    always @(posedge clk) begin
        if (reset || clear) begin
            acc0 <= 0;
            acc1 <= 0;
            acc2 <= 0;
            acc3 <= 0;
        end else begin
            if (acc_en[0]) acc0 <= acc0 + ext0;
            if (acc_en[1]) acc1 <= acc1 + ext1;
            if (acc_en[2]) acc2 <= acc2 + ext2;
            if (acc_en[3]) acc3 <= acc3 + ext3;
        end
    end

    // Pick the column being read
    wire signed [ACC_BITS-1:0] acc = (col_sel == 2'd0) ? acc0 :
                                     (col_sel == 2'd1) ? acc1 :
                                     (col_sel == 2'd2) ? acc2 : acc3;

    // Requantize: y = (acc * M + 2^(SHIFT-1)) >> SHIFT, then clamp to 0..127.
    // 40 bits is enough for any M below 2^15. M is a constant, so synthesis
    // builds the multiply from shifts and adds (25 = 16 + 8 + 1).
    localparam signed [15:0] M_S = M;

    wire signed [39:0] product = acc * M_S;
    wire signed [39:0] rounded = product + (40'sd1 <<< (SHIFT - 1));
    wire signed [39:0] shifted = rounded >>> SHIFT;

    wire [7:0] requantized = shifted[39]           ? 8'd0   :  // negative -> 0 (ReLU)
                             (shifted > 40'sd127)  ? 8'd127 :  // too big   -> 127
                                                     shifted[7:0];

    // Raw: sign-extend to 32 bits and pick one byte
    wire [31:0] raw = {{(32 - ACC_BITS) {acc[ACC_BITS-1]}}, acc};
    wire [ 7:0] raw_byte = raw[8*byte_sel+:8];

    assign data_out = requant_en ? requantized : raw_byte;

endmodule
