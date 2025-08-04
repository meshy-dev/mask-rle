import numpy as np

from pyrle.rle import (
    _decode_v0,
    _decode_v1_loop,
    _decode_v1_np,
    _encode_v0,
    _encode_v1_loop,
    _encode_v1_np,
)


_mask_6x5_0 = np.array(
    [
        [0, 0, 0, 0, 0],
        [1, 1, 0, 0, 0],
        [0, 0, 1, 0, 0],
        [0, 1, 0, 1, 0],
        [0, 0, 0, 0, 0],
        [0, 0, 1, 0, 1],
    ],
    dtype=np.uint8,
)
# NOTE: "fmt: off/on" does not work here, use "# fmt: skip" instead
# See https://docs.astral.sh/ruff/formatter/#format-suppression for more details
_rle_v0_6x5_0 = np.array(
    [
        # 1, 0, 6, 5,  # version, mode, rows, cols
        # [start, length] pairs where start is the index of the first pixel in the run
        5, 2,
        12, 1,
        16, 1,
        18, 1,
        27, 1,
        29, 1,
    ],
    dtype=np.uint32,
)  # fmt: skip
_rle_v1_6x5_0 = np.array(
    [
        # 1, 1, 6, 5,  # version, mode, rows, cols
        # row 0: empty
        1, 0, 0, 2,  # row 1: [0, 2]
        2, 0, 2, 1,  # row 2: [2, 1]
        3, 0, 1, 1, 3, 1,  # row 3: [1, 1], [3, 1]
        # row 4: empty
        5, 0, 2, 1, 4, 1,  # row 5: [2, 1], [4, 1]
    ],
    dtype=np.uint32,
)  # fmt: skip


def test_encode_and_decode_v0_simple():
    assert np.all(_rle_v0_6x5_0 == _encode_v0(_mask_6x5_0))
    assert np.all(_mask_6x5_0 == _decode_v0(_rle_v0_6x5_0, 6, 5))


def test_encode_and_decode_v1_simple():
    assert np.all(_rle_v1_6x5_0 == _encode_v1_loop(_mask_6x5_0, 6, 5))
    assert np.all(_rle_v1_6x5_0 == _encode_v1_np(_mask_6x5_0, 6, 5))
    assert np.all(_mask_6x5_0 == _decode_v1_loop(_rle_v1_6x5_0, 6, 5))
    assert np.all(_mask_6x5_0 == _decode_v1_np(_rle_v1_6x5_0, 6, 5))
