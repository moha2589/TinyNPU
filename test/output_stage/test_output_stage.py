import os
import random
import sys

import cocotb
from cocotb.triggers import Timer
# from cocotb.clock import Clock
# from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "golden"))

import golden


@cocotb.test()
async def testOS(dut):
    dut._log.info("Running test!")

    def helper(k):
        a = 0
        y = (a * 25 + (1 << (16 - 1))) >> 16
        while y != k:
            a += 1
            y = (a * 25 + (1 << (16 - 1))) >> 16
        return a

    x = (helper(1), helper(128), random.randint(-(2**24), 24), -(2**24), 2**24)

    for i in x:
        dut.acc.value = i
        await Timer(1, unit="ns")
        actual = dut.data_out.value
        expected = golden.requantize(i)
        assert actual == expected, f"input: {i}, got: {actual}, expected: {expected}"
