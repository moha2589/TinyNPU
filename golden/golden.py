import os

import numpy as np

PSUM_BITS = 18  # width of a psum inside the array (PE.v)
ACC_BITS = 25  # width of each column accumulator (output_stage.v)

_d = np.load(os.path.join(os.path.dirname(__file__), "w_int8.npz"))
W1 = _d["w1"].astype(np.int64)
W2 = _d["w2"].astype(np.int64)
M = int(_d["m"])
SHIFT = int(_d["shift"])


def wrap(value, bits):
    half = 2 ** (bits - 1)
    return ((value + half) % (2 * half)) - half


def pe_mac(psum, x, weight):
    """Multiply and Add"""
    return wrap(psum + x * weight, PSUM_BITS)


def tile(x4, W4):
    """
    x0 -> 0 -> 0 -> 0 -> 0
          |    |    |    |
    x1 -> 0 -> 0 -> 0 -> 0
          |    |    |    |
    x2 -> 0 -> 0 -> 0 -> 0
          |    |    |    |
    x3 -> 0 -> 0 -> 0 -> 0
          v    v    v    v
         p0   p1   p2   p3

    """
    psums = [0, 0, 0, 0]
    for row in range(len(psums)):
        for col in range(len(psums)):
            psums[col] = pe_mac(psums[col], int(x4[row]), int(W4[row][col]))
    return psums


def layer(x, W):
    """
    Each layer has a different amount of weights (784 * 32 for layer 1 and 32 * 10 for layer 2). Each layer is given a matrix of inputs and weights and splits them into 4x4 to be sent to tile()
    """
    outputs = [0] * len(W)
    for a in range(len(W) // 4):
        totals = [0] * 4
        for b in range(len(W[0]) // 4):
            # W is stored PyTorch-style as W[output][input]. The array wants
            # W4[row][col] = weight from input row to output col, so transpose.
            W4 = W[4 * a : 4 * a + 4, 4 * b : 4 * b + 4].T
            x4 = x[4 * b : 4 * b + 4]
            part = tile(x4, W4)
            for k in range(4):
                totals[k] = wrap(totals[k] + part[k], ACC_BITS)
        outputs[4 * a : 4 * a + 4] = totals
    return outputs


def requantize(acc):
    """The ReLU stage, normalize everything to be between 0 -> 127"""
    y = (acc * M + (1 << (SHIFT - 1))) >> SHIFT
    return max(0, min(127, y))


def pad_0_rows(W):
    """This helper functions pads the W with extra 0 rows such that it can be split into tiles"""
    extra = -len(W) % 4
    return np.vstack([W, np.zeros((extra, W.shape[1]), dtype=W.dtype)])


def network(x):
    hidden = [requantize(v) for v in layer(x, W1)]
    scores = layer(np.array(hidden), pad_0_rows(W2))[: len(W2)]
    return scores, int(np.argmax(scores))


def quantize_image(pixels):
    """I'm not even gonna pretend to know what this does"""
    return np.round(np.asarray(pixels, dtype=np.float64) / 255 * 127).astype(np.int64)


def self_check():
    """layer() must give the same answer as plain matrix multiplication."""
    rng = np.random.default_rng(0)
    x = rng.integers(0, 128, W1.shape[1])
    assert np.array_equal(layer(x, W1), W1 @ x), "layer() disagrees with W1 @ x"
    h = rng.integers(0, 128, W2.shape[1])
    assert np.array_equal(layer(h, pad_0_rows(W2))[: len(W2)], W2 @ h), (
        "layer() disagrees with W2 @ h"
    )
    print("golden self-check passed")


def test(n_images=None):
    # Imported here so the hardware tests don't need torchvision installed
    from torchvision import datasets

    test_data = datasets.MNIST(root="data", train=False, download=True)
    size = len(test_data) if n_images is None else n_images
    correct = 0

    for i in range(size):
        img, label = test_data[i]
        x = quantize_image(np.array(img).reshape(-1))
        _, digit = network(x)
        correct += digit == label

    print(
        f"Golden model ({size} images): \n Accuracy: {(100 * correct / size):>0.1f}% \n"
    )


if __name__ == "__main__":
    self_check()
    test(n_images=500)
