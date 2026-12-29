import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer,ClockCycles, FallingEdge, ReadOnly, RisingEdge

async def spi_transfer(dut, data, half_ns=100):
    """Simulate a master interface"""
    received = []
    dut.cs_n.value = 0
    await Timer(half_ns, unit="ns")
    for byte in data:
        value = 0
        for i in range(7, -1, -1):
            dut.mosi.value = (byte >> i) & 1
            await Timer(half_ns, unit="ns")
            value = (value << 1) | int(dut.miso.value)
            dut.sclk.value = 1
            await Timer(half_ns, unit="ns")
            dut.sclk.value = 0
        received.append(value)
    await Timer(half_ns, unit="ns")
    dut.cs_n.value = 1
    await Timer(half_ns, unit="ns")
    return received

async def watch_rx(dut, received):
    while True:
        await FallingEdge(dut.clk)
        if int(dut.rx_valid.value):
            received.append(int(dut.rx_data.value))


@cocotb.test()
async def testSPI(dut):
    dut._log.info("Running test!")
    examples = [0x00, 0xFF, 0x80, 0x01] + [random.randrange(256) for _ in range(50)]
    received = []
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    dut.cs_n.value = 1
    dut.sclk.value = 0
    dut.mosi.value = 0
    dut.tx_data.value = 0

    dut.reset.value = 1
    await ClockCycles(dut.clk, 2)
    dut.reset.value = 0

    # Send
    for byte in examples:
        dut.tx_data.value = byte
        await ClockCycles(dut.clk, 2)
        answer = await spi_transfer(dut, [0]) # Microcontroller has to send a dummy bit to recieve a reply
        assert answer[0] == int(dut.tx_data.value)

    # Receive
    cocotb.start_soon(watch_rx(dut, received))
    await spi_transfer(dut, examples)

    assert  received == examples, (f"Failure!")
