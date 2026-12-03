
module compute_array (
    input clk,
    input reset,

    // Weight loading
    input load_weight,
    input signed [7:0] weight00,
    input signed [7:0] weight01,
    input signed [7:0] weight10,
    input signed [7:0] weight11,

    // Input data streams (one per row)
    input signed [7:0] data_row0,
    input signed [7:0] data_row1,

    // Initial partial sums (one per column)
    input signed [17:0] psum_col0,
    input signed [17:0] psum_col1,

    // Final outputs
    output signed [17:0] result_col0,
    output signed [17:0] result_col1
);

    // Internal connections
    wire signed [7:0] data00_out;
    wire signed [7:0] data10_out;

    wire signed [17:0] psum00_out;
    wire signed [17:0] psum01_out;

    wire signed [17:0] psum10_out;
    wire signed [17:0] psum11_out;


    // Top-left PE
    PE pe00 (
        .clk(clk),
        .reset(reset),
        .load_weight(load_weight),
        .weight_in(weight00),
        .data_in(data_row0),
        .psum_in(psum_col0),
        .data_out(data00_out),
        .psum_out(psum00_out)
    );


    // Top-right PE
    PE pe01 (
        .clk(clk),
        .reset(reset),
        .load_weight(load_weight),
        .weight_in(weight01),
        .data_in(data00_out),
        .psum_in(psum_col1),
        .data_out(),
        .psum_out(psum01_out)
    );


    // Bottom-left PE
    PE pe10 (
        .clk(clk),
        .reset(reset),
        .load_weight(load_weight),
        .weight_in(weight10),
        .data_in(data_row1),
        .psum_in(psum00_out),
        .data_out(data10_out),
        .psum_out(psum10_out)
    );


    // Bottom-right PE
    PE pe11 (
        .clk(clk),
        .reset(reset),
        .load_weight(load_weight),
        .weight_in(weight11),
        .data_in(data10_out),
        .psum_in(psum01_out),
        .data_out(),
        .psum_out(psum11_out)
    );


    // Final results
    assign result_col0 = psum10_out;
    assign result_col1 = psum11_out;

endmodule
