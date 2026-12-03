import os
import random
import sys

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "golden"))
import golden


@cocotb.test()
async def testPE(dut):
    dut._log.info("Running test!")
    # generate clock
    cocotb.start_soon(Clock(dut.clk, 2, unit="ns").start())

    # Reset the PE to a known state (0)
    dut.reset.value = 1
    dut.load_weight.value = 0
    dut.weight_in.value = 0
    dut.data_in.value = 0
    dut.psum_in.value = 0
    await ClockCycles(dut.clk, 2)
    await FallingEdge(dut.clk)
    dut.reset.value = 0

    # Send in inputs
    for _ in range(200):
        # Load the weights on a falling edge to be stored on the next rising edge
        weight = random.randint(-128, 127)
        x = random.randint(-128, 127)
        y = random.randint(-(2**17), 2**17 - 1)
        await FallingEdge(dut.clk)
        dut.load_weight.value = 1
        dut.weight_in.value = weight
        await FallingEdge(dut.clk)
        dut.load_weight.value = 0
        await FallingEdge(dut.clk)  # must be included to pass over ReadOnly()
        dut.data_in.value = x
        dut.psum_in.value = y
        await RisingEdge(dut.clk)
        await ReadOnly()
        actual = dut.psum_out.value.to_signed()
        expected = golden.pe_mac(y, x, weight)
        assert actual == expected, (
            f"x = {x} weight = {weight} sum = {y}: got {actual}, expected {expected}"
        )
