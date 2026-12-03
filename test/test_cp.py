# import os
# import random
# import sys

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge


@cocotb.test()
async def testCA(dut):
    dut._log.info("Test Began")
    # generate clock
    cocotb.start_soon(Clock(dut.clk, 2, unit="ns").start())
