
`timescale 1ns / 1ps

module two_by_two_matrix_multiplication_tb;

    reg clk;
    reg reset;
    reg load_weight;

    reg signed [7:0] weight00;
    reg signed [7:0] weight01;
    reg signed [7:0] weight10;
    reg signed [7:0] weight11;

    reg signed [7:0] data_row0;
    reg signed [7:0] data_row1;

    reg signed [17:0] psum_col0;
    reg signed [17:0] psum_col1;

    wire signed [17:0] result_col0;
    wire signed [17:0] result_col1;

    // Instantiate compute array
    compute_array DUT (
        .clk(clk),
        .reset(reset),

        .load_weight(load_weight),

        .weight00(weight00),
        .weight01(weight01),
        .weight10(weight10),
        .weight11(weight11),

        .data_row0(data_row0),
        .data_row1(data_row1),

        .psum_col0(psum_col0),
        .psum_col1(psum_col1),

        .result_col0(result_col0),
        .result_col1(result_col1)
    );

    // 10 ns clock period
    always #5 clk = ~clk;

    initial begin

        $dumpfile("compute_array.vcd");
        $dumpvars(0, two_by_two_matrix_multiplication_tb);

        // Initialize signals
        clk = 0;
        reset = 1;
        load_weight = 0;

        weight00 = 0;
        weight01 = 0;
        weight10 = 0;
        weight11 = 0;

        data_row0 = 0;
        data_row1 = 0;

        psum_col0 = 0;
        psum_col1 = 0;

        // Reset circuit
        @(posedge clk);
        #1;
        reset = 0;

        // ---------------------------------
        // Load matrix B into the PEs
        //
        // B = [ 5  6 ]
        //     [ 7  8 ]
        // ---------------------------------

        @(negedge clk);

        load_weight = 1;

        weight00 = 5;
        weight01 = 6;
        weight10 = 7;
        weight11 = 8;

        @(posedge clk);
        #1;

        load_weight = 0;

        $display("Weights loaded.");

        // ---------------------------------
        // Feed matrix A into the array
        //
        // A = [ 1  2 ]
        //     [ 3  4 ]
        //
        // Inputs are staggered by one cycle.
        // ---------------------------------

        // Cycle 1: First element of row 0
        @(negedge clk);
        data_row0 = 1;
        data_row1 = 0;

        @(posedge clk);
        #1;

        $display("Cycle 1: col0=%0d col1=%0d",
                 result_col0, result_col1);

        // Cycle 2: Second element of row 0
        @(negedge clk);
        data_row0 = 0;
        data_row1 = 2;

        @(posedge clk);
        #1;

        $display("Cycle 2: col0=%0d col1=%0d",
                 result_col0, result_col1);

        // Check C00 = 1*5 + 2*7 = 19
        if (result_col0 !== 18'sd19)
            $display("ERROR: C00 expected 19, got %0d",
                     result_col0);
        else
            $display("PASS: C00 = %0d", result_col0);

        // Cycle 3: First element of row 1
        @(negedge clk);
        data_row0 = 3;
        data_row1 = 0;

        @(posedge clk);
        #1;

        $display("Cycle 3: col0=%0d col1=%0d",
                 result_col0, result_col1);

        // Check C01 = 1*6 + 2*8 = 22
        if (result_col1 !== 18'sd22)
            $display("ERROR: C01 expected 22, got %0d",
                     result_col1);
        else
            $display("PASS: C01 = %0d", result_col1);

        // Cycle 4: Second element of row 1
        @(negedge clk);
        data_row0 = 0;
        data_row1 = 4;

        @(posedge clk);
        #1;

        $display("Cycle 4: col0=%0d col1=%0d",
                 result_col0, result_col1);

        // Check C10 = 3*5 + 4*7 = 43
        if (result_col0 !== 18'sd43)
            $display("ERROR: C10 expected 43, got %0d",
                     result_col0);
        else
            $display("PASS: C10 = %0d", result_col0);

        // Cycle 5: Flush remaining pipeline data
        @(negedge clk);
        data_row0 = 0;
        data_row1 = 0;

        @(posedge clk);
        #1;

        $display("Cycle 5: col0=%0d col1=%0d",
                 result_col0, result_col1);

        // Check C11 = 3*6 + 4*8 = 50
        if (result_col1 !== 18'sd50)
            $display("ERROR: C11 expected 50, got %0d",
                     result_col1);
        else
            $display("PASS: C11 = %0d", result_col1);

        // Finish simulation
        #10;
        $display("--------------------------------");
        $display("Matrix multiplication test done.");
        $display("--------------------------------");

        $finish;

    end

endmodule
