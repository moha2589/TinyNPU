// slave spi interface. very cool
// rx_valid is high for one clk tick when rx_data holds a new byte.
// tx_data must be ready before the 8th sclk fall to go out as the next byte.
module spi (
    input clk,
    input reset,
    input sclk,
    input cs_n,
    input mosi,
    input [7:0] tx_data,
    output miso,
    output [7:0] rx_data,
    output reg rx_valid
);

  // Store sclk in 3 chained flip flops to avoid metastability corruption
  reg sclk_ff1, sclk_ff2, sclk_ff3;
  // Similarly, chain mosi and cs_n with 2 flip flops.
  reg mosi_ff1, mosi_ff2;
  reg cs_n_ff1, cs_n_ff2;

  reg [7:0] rx_shift, tx_shift;
  reg [2:0] counter;

  // These detect changes in sclk: receive on rise, send on fall
  wire sclk_rise = sclk_ff2 & ~sclk_ff3;
  wire sclk_fall = ~sclk_ff2 & sclk_ff3;

  // Outputs
  assign rx_data = rx_shift;
  assign miso = tx_shift[7];

  // cs_n is active low, invert to active high
  wire cs = ~cs_n_ff2;

  always @(posedge clk) begin
    if (reset) begin
      sclk_ff1 <= 0;
      sclk_ff2 <= 0;
      sclk_ff3 <= 0;
      mosi_ff1 <= 0;
      mosi_ff2 <= 0;
      rx_shift <= 0;
      tx_shift <= 0;
      rx_valid <= 0;
      counter  <= 0;
      cs_n_ff1 <= 1;
      cs_n_ff2 <= 1;
    end else begin
      // Shift the flip flop chains
      sclk_ff1 <= sclk;
      sclk_ff2 <= sclk_ff1;
      sclk_ff3 <= sclk_ff2;
      mosi_ff1 <= mosi;
      mosi_ff2 <= mosi_ff1;
      cs_n_ff1 <= cs_n;
      cs_n_ff2 <= cs_n_ff1;
      rx_valid <= 0;

      // Receive: shift in one bit from mosi on each sclk rise. rx_valid pulses
      // on the 8th bit.
      if (cs & sclk_rise) begin
        if (counter == 3'd7) begin
          rx_valid <= 1;
        end
        rx_shift <= {rx_shift[6:0], mosi_ff2};
        counter  <= counter + 1;
      end

      // Asleep: reset the bit counter and load the first byte to send
      if (~cs) begin
        counter  <= 0;
        tx_shift <= tx_data;
      end

      // Send: shift out the next bit on each sclk fall. The counter has already
      // wrapped to 0 by the 8th fall, so that's when we load the next byte.
      if (cs & sclk_fall) begin
        if (counter == 3'd0) begin
          tx_shift <= tx_data;
        end else begin
          tx_shift <= tx_shift << 1;
        end
      end
    end

  end
endmodule
