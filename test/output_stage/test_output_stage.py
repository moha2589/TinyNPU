import os
import random
import sys

import cocotb
import numpy as np
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, Timer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "golden"))
import golden

PSUM_MIN = -(2 ** (golden.PSUM_BITS - 1))
PSUM_MAX = 2 ** (golden.PSUM_BITS - 1) - 1
ACC_MIN = -(2 ** (golden.ACC_BITS - 1))
ACC_MAX = 2 ** (golden.ACC_BITS - 1) - 1


# ---------------------------------------------------------------- helpers


async def start(dut):
    """Start the clock, reset, and leave us just after a falling edge."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.reset.value = 1
    dut.clear.value = 0
    dut.acc_en.value = 0
    for c in range(4):
        getattr(dut, f"psum{c}").value = 0
    dut.col_sel.value = 0
    dut.requant_en.value = 0
    dut.byte_sel.value = 0
    await ClockCycles(dut.clk, 2)
    await FallingEdge(dut.clk)
    dut.reset.value = 0


async def step(dut, psums, en, clear=0):
    """Drive one clock cycle: the inputs are captured on the rising edge."""
    for c in range(4):
        getattr(dut, f"psum{c}").value = int(psums[c])
    dut.acc_en.value = en
    dut.clear.value = clear
    await FallingEdge(dut.clk)
    dut.acc_en.value = 0
    dut.clear.value = 0


async def read_byte(dut, col, requant, byte=0):
    """data_out is combinational, so set the selects and let it settle."""
    dut.col_sel.value = col
    dut.requant_en.value = requant
    dut.byte_sel.value = byte
    await Timer(100, unit="ps")
    return dut.data_out.value.to_unsigned()


async def read_raw(dut, col):
    """Read all 4 raw bytes of a column and rebuild the signed value."""
    value = 0
    for b in range(4):
        value |= (await read_byte(dut, col, requant=0, byte=b)) << (8 * b)
    return value - (1 << 32) if value & (1 << 31) else value


async def load(dut, values):
    """Clear, then add psum-sized chunks until column c holds values[c]."""
    await step(dut, [0] * 4, en=0, clear=1)
    left = list(values)
    while any(left):
        chunk = [max(PSUM_MIN, min(PSUM_MAX, v)) for v in left]
        en = sum(1 << c for c in range(4) if left[c] != 0)
        await step(dut, chunk, en)
        left = [v - ch for v, ch in zip(left, chunk)]


async def run_layer(dut, x, W):
    """Feed every tile of a layer through the output stage, like the chip will.

    For each group of 4 neurons: clear, add every tile's 4 column psums, then
    yield the group number so the caller can read the 4 finished columns.
    """
    for a in range(len(W) // 4):
        await step(dut, [0] * 4, en=0, clear=1)
        for b in range(len(W[0]) // 4):
            W4 = W[4 * a : 4 * a + 4, 4 * b : 4 * b + 4].T
            await step(dut, golden.tile(x[4 * b : 4 * b + 4], W4), en=0b1111)
        yield a


# ---------------------------------------------------------------- tests


@cocotb.test()
async def test_layer1(dut):
    """All 32 layer 1 neurons: accumulate 196 tiles, then requantize."""
    await start(dut)
    x = np.array([random.randint(0, 127) for _ in range(golden.W1.shape[1])])
    expected = golden.layer(x, golden.W1)

    async for a in run_layer(dut, x, golden.W1):
        for c in range(4):
            n = 4 * a + c
            raw = await read_raw(dut, c)
            assert raw == expected[n], f"neuron {n}: raw {raw}, expected {expected[n]}"
            got = await read_byte(dut, c, requant=1)
            want = golden.requantize(expected[n])
            assert got == want, f"neuron {n} (acc {raw}): got {got}, expected {want}"


@cocotb.test()
async def test_layer2(dut):
    """Layer 2 scores come out raw (requant_en = 0), not clamped."""
    await start(dut)
    h = np.array([random.randint(0, 127) for _ in range(golden.W2.shape[1])])
    W = golden.pad_0_rows(golden.W2)
    expected = golden.layer(h, W)

    async for a in run_layer(dut, h, W):
        for c in range(4):
            n = 4 * a + c
            raw = await read_raw(dut, c)
            assert raw == expected[n], f"score {n}: got {raw}, expected {expected[n]}"


@cocotb.test()
async def test_enable_and_clear(dut):
    """Random psums, random per-column enables, occasional clears."""
    await start(dut)
    model = [0, 0, 0, 0]
    for cycle in range(400):
        psums = [random.randint(PSUM_MIN, PSUM_MAX) for _ in range(4)]
        en = random.randint(0, 15)
        clear = int(random.random() < 0.05)
        await step(dut, psums, en, clear)

        for c in range(4):
            if clear:  # clear wins over acc_en
                model[c] = 0
            elif en >> c & 1:
                model[c] = golden.wrap(model[c] + psums[c], golden.ACC_BITS)

        for c in range(4):
            got = await read_raw(dut, c)
            assert got == model[c], (
                f"cycle {cycle} col {c} (en {en:04b}, clear {clear}): "
                f"got {got}, expected {model[c]}"
            )


@cocotb.test()
async def test_requantize(dut):
    """Edge cases and random values through the requantizer, on every column."""
    await start(dut)

    def first_acc_giving(k):
        """Smallest acc where requantize(acc) >= k."""
        num = k * 2**golden.SHIFT - 2 ** (golden.SHIFT - 1)
        return -(-num // golden.M)  # ceiling division

    t1, t127 = first_acc_giving(1), first_acc_giving(127)
    edges = [ACC_MIN, ACC_MAX, 0, -1, 1, t1 - 1, t1, t127 - 1, t127, t127 + 1]
    values = edges + [random.randint(ACC_MIN, ACC_MAX) for _ in range(200)]
    values += [random.randint(t1 - 100, t127 + 100) for _ in range(200)]
    while len(values) % 4:
        values.append(0)

    for i in range(0, len(values), 4):
        group = values[i : i + 4]
        await load(dut, group)
        for c, v in enumerate(group):
            assert await read_raw(dut, c) == v, f"col {c}: failed to load {v}"
            got = await read_byte(dut, c, requant=1)
            want = golden.requantize(v)
            assert got == want, f"col {c} acc {v}: got {got}, expected {want}"
