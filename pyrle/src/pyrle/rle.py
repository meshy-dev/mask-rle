# Copyright (c) Meshy LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from array import array
from typing import Literal, Sequence

from numpy import add as np_add
from numpy import all as np_all
from numpy import array as np_array
from numpy import (
    asarray,
    concatenate,
    cumsum,
    diff,
    int32,
    int64,
    ndarray,
    pad,
    uint8,
    uint32,
    uint64,
    unique,
    zeros,
)
from numpy import max as np_max
from numpy import min as np_min
from numpy import sum as np_sum
from numpy import maximum as np_maximum
from numpy.typing import NDArray

_TYPE_CODE = "I"
if array(_TYPE_CODE).itemsize != 4:
    _TYPE_CODE = "L"

RLESequence = Sequence[int] | NDArray[uint32]
Mask = NDArray[uint8]  # shape: (rows, cols)


def _validate_mask(mask: Mask) -> tuple[int, int]:
    """Validate the mask and return the shape."""
    if not isinstance(mask, ndarray):
        raise ValueError("Mask must be a numpy array")
    if mask.ndim != 2:
        raise ValueError("Mask must be 2D")
    # Fastest way that I know to check if the mask is binary
    # Faster than:
    # - np.all(np.isin(a, [0, 1]))
    # - np.unique(a)
    if np_min(mask) < 0 or np_max(mask) > 1 or not np_all((mask == 0) | (mask == 1)):
        raise ValueError("Mask must be binary")
    return mask.shape


def _validate_and_transform_rle(
    rle: RLESequence,
) -> tuple[NDArray[uint32], int, int, int, int]:  # data, version, mode, rows, cols
    if not isinstance(rle, (list, tuple, array, ndarray)):
        raise ValueError(f"Expected RLE to be a list, tuple, or array, got {type(rle)}")
    try:
        rle = np_array(rle).astype(uint32)
    except Exception as exc:
        raise ValueError(f"Failed to convert RLE to uint32 array: {exc}") from exc
    if rle.ndim != 1:
        raise ValueError(f"Expected RLE to be 1D, got {rle.ndim}D")
    if rle.size % 2 != 0 or rle.size < 4:
        raise ValueError(f"RLE size is invalid: {rle.size}")
    version, mode, rows, cols = rle[:4].astype(int)
    if version != 1:
        raise ValueError(f"RLE version is invalid: {version}")
    return rle[4:], version, mode, rows, cols


def _encode_v0(mask: Mask) -> NDArray[uint32]:
    padded = pad(mask.flatten(), (1, 1), mode="constant", constant_values=0)
    rle = asarray(padded[1:] != padded[:-1]).nonzero()[0]
    rle[1::2] = rle[1::2] - rle[:-1:2]
    return rle.astype(uint32)


def _decode_v0(data: NDArray[uint32], rows: int, cols: int) -> Mask:
    pairs = data.reshape((-1, 2))

    mask = zeros(rows * cols + 1, dtype=int64)
    starts = pairs[:, 0]
    ends = starts + pairs[:, 1]
    np_add.at(mask, starts, 1)
    np_add.at(mask, ends, -1)
    mask = cumsum(mask)[:-1].astype(uint8)
    return mask.reshape((rows, cols))


def _encode_v1_loop(mask: Mask, rows: int, cols: int) -> NDArray[uint32]:
    # Pre-allocate result array with maximum possible size
    # Each row can have at most cols+1 transitions, so max size is:
    # rows * (cols + 3)
    max_size, pos = rows * (cols + 3), 0
    result = zeros(max_size, dtype=uint32)

    for row in range(rows):
        row_mask = mask[row, :]

        padded = pad(row_mask, (1, 1), mode="constant", constant_values=0)
        row_rle = asarray(padded[1:] != padded[:-1]).nonzero()[0]
        row_rle[1::2] = row_rle[1::2] - row_rle[:-1:2]

        if len(row_rle) > 0:
            result[pos] = row
            result[pos + 1] = 0
            pos += 2

            rle_len = len(row_rle)
            result[pos : pos + rle_len] = row_rle
            pos += rle_len

    return result[:pos]


def _encode_v1_np(mask: Mask, rows: int, cols: int) -> NDArray[uint32]:
    # Pre-allocate result array with maximum possible size
    # Each row can have at most cols+1 transitions, so max size is:
    # rows * (cols + 3)
    max_size, pos = rows * (cols + 3), 0
    result = zeros(max_size, dtype=uint32)

    padded_mask = pad(mask, ((0, 0), (1, 1)), mode="constant", constant_values=0)
    diff_matrix = padded_mask[:, 1:] != padded_mask[:, :-1]
    row_idx, col_idx = asarray(diff_matrix).nonzero()

    if len(row_idx) == 0:
        return result[:pos]

    unique_rows, idx_start, counts = unique(
        row_idx,
        return_index=True,
        return_counts=True,
    )

    for row, start, count in zip(unique_rows, idx_start, counts):
        rle = col_idx[start : start + count]
        if len(rle) > 1:
            rle[1::2] = rle[1::2] - rle[:-1:2]

        result[pos] = row
        result[pos + 1] = 0
        pos += 2

        rle_len = len(rle)
        result[pos : pos + rle_len] = rle
        pos += rle_len

    return result[:pos]


def _enable_encode_v1_np(mask: Mask) -> bool:
    total_pixels = mask.size
    if total_pixels < 100_000:  # <100K pixels (e.g., 256x256, 320x320)
        return True
    if total_pixels > 1_000_000:  # >1M pixels (e.g., 1024x1024, 1920x1080)
        return False

    coverage = np_sum(mask) / total_pixels
    if coverage < 0.15 or coverage > 0.85:
        return True  # Very sparse or dense data: use np version
    return False


def _encode_v1(mask: Mask, rows: int, cols: int) -> NDArray[uint32]:
    if _enable_encode_v1_np(mask):
        return _encode_v1_np(mask, rows, cols)
    else:
        return _encode_v1_loop(mask, rows, cols)


def _decode_v1_loop(data: NDArray[uint32], rows: int, cols: int) -> Mask:
    mask = zeros((rows, cols), dtype=uint8)
    pairs = data.reshape((-1, 2))
    row = 0

    for start, length in pairs:
        if length == 0:
            row = start
            continue
        mask[row, start : start + length] = 1
    return mask


def _enable_decode_v1_np(data: NDArray[uint32], rows: int, cols: int) -> bool:
    """Determine whether to use numpy-based decoding for better performance.
    
    Based on benchmark results:
    - Small masks (< 50x50): Use loop for sparse data, np for dense data
    - Medium masks (50x50 - 100x100): Use np for most cases
    - Large masks (> 200x200): Always use np (6x speedup)
    """
    total_pixels = rows * cols
    
    # For very small masks (< 2500 pixels, e.g., 50x50)
    if total_pixels < 2500:
        # Count non-zero pairs to estimate data complexity
        pairs = data.reshape((-1, 2))
        non_zero_pairs = np_sum(pairs[:, 1] != 0)
        # Use np for dense data (many non-zero pairs)
        return non_zero_pairs > total_pixels * 0.05
    
    # For medium masks (2500 - 40000 pixels, e.g., 50x50 - 200x200)
    if total_pixels < 40000:
        # Use np for most cases, except very sparse data
        pairs = data.reshape((-1, 2))
        non_zero_pairs = np_sum(pairs[:, 1] != 0)
        return non_zero_pairs > total_pixels * 0.01
    
    # For large masks (> 40000 pixels, e.g., > 200x200)
    # Always use np version (significant speedup)
    return True


def _decode_v1_np(data: NDArray[uint32], rows: int, cols: int) -> Mask:
    pairs = data.reshape((-1, 2)).astype(uint64)
    offsets = ((pairs[:, 1] == 0) * pairs[:, 0] * cols).astype(uint64)
    np_maximum.accumulate(offsets, out=offsets)
    real_pair_indices = pairs[:, 1] != 0
    pairs = pairs[real_pair_indices]
    offsets = offsets[real_pair_indices]
    pairs[:, 0] += offsets
    mask = zeros(rows * cols + 1, dtype=int32)
    starts = pairs[:, 0]
    ends = starts + pairs[:, 1]
    np_add.at(mask, starts, 1)
    np_add.at(mask, ends, -1)
    mask = cumsum(mask)[:-1].astype(uint8)
    return mask.reshape((rows, cols))


def _determine_encoding_mode(mask: Mask, rows: int, cols: int) -> Literal[0, 1]:
    """Determine encoding mode.

    Based on test results analysis, main improvements:

    1. For extremely high density masks (>99%), directly choose v0 mode;
    2. Adjust density thresholds for more precise boundary case handling;
    3. Optimize boundary complexity calculation.
    """
    coverage = np_sum(mask) / mask.size

    # For extremely high density masks (>99%), v0 is usually better
    if coverage > 0.99:
        return 0

    # For extremely low density masks (<1%), v0 is usually better
    if coverage < 0.01:
        return 0

    # Calculate average transitions per row
    padded = pad(mask, ((0, 0), (1, 1)), constant_values=0)
    diff_ = diff(padded, axis=1) != 0
    transitions_per_row = np_sum(diff_, axis=1)
    avg_transitions_per_row = transitions_per_row.mean()

    # Calculate boundary complexity
    boundary_length = 0
    area = np_sum(mask)

    if area > 0:
        boundary_length += np_sum(mask[1:, :] != mask[:-1, :])
        boundary_length += np_sum(mask[:-1, :] != mask[1:, :])
        boundary_length += np_sum(mask[:, 1:] != mask[:, :-1])
        boundary_length += np_sum(mask[:, :-1] != mask[:, 1:])
        boundary_length = boundary_length // 2

    boundary_complexity = boundary_length / np_maximum(area, 1)

    score = 0

    # Density scoring - adjusted thresholds
    if coverage > 0.8:
        score += 2
    elif coverage > 0.6:
        score += 1
    elif coverage < 0.05:
        score -= 1

    # Transition count scoring
    if avg_transitions_per_row > 6:
        score += 2
    elif avg_transitions_per_row > 3:
        score += 1
    elif avg_transitions_per_row < 1.2:
        score -= 1

    # Boundary complexity scoring
    if boundary_complexity > 0.9:
        score += 2
    elif boundary_complexity > 0.6:
        score += 1
    elif boundary_complexity < 0.2:
        score -= 1

    # Image size scoring
    total_pixels = rows * cols
    if total_pixels > 1_000_000:  # Over 1M pixels
        score += 1
    elif total_pixels < 10_000:  # Less than 10K pixels
        score -= 1

    # Special case adjustments
    # For medium density (30-70%) and medium size masks, v1 is usually better
    if 0.3 <= coverage <= 0.7 and 10_000 <= total_pixels <= 1_000_000:
        score += 1

    return 1 if score >= 1 else 0


def encode(mask: Mask, mode: Literal[0, 1] | None = None) -> NDArray[uint32]:
    """Encode 2D binary mask (2D numpy array) to RLE.

    :type mask: numpy.ndarray
    :param mask: 2D binary mask where 0 means background and 1 means foreground.

    :type mode: Literal[0, 1] | None
    :param mode: Encoding mode. Default to None to automatically detect optimal mode.

        - 0: better for very sparse/dense masks with simple patterns.
        - 1: better for complex patterns with many transitions.

    :rtype: numpy.ndarray
    :return: Encoded RLE.

    :Example:

        Basic usage with auto-detection:

        >>> import numpy as np
        >>> from pyrle.rle import encode
        >>> 
        >>> # Create a simple rectangular mask
        >>> mask = np.zeros((100, 100), dtype=np.uint8)
        >>> mask[40:60, 40:60] = 1  # Rectangle in the center
        >>> 
        >>> # Encode with auto-detection (recommended)
        >>> encoded = encode(mask)
        >>> print(f"Encoded size: {len(encoded)} elements")
        >>> print(f"Mode used: {encoded[1]}")

        Force specific encoding mode:

        >>> # Force mode 0 (better for simple patterns)
        >>> encoded_v0 = encode(mask, mode=0)
        >>> 
        >>> # Force mode 1 (better for complex patterns)
        >>> encoded_v1 = encode(mask, mode=1)
        >>> 
        >>> # Compare sizes
        >>> print(f"Mode 0 size: {len(encoded_v0)}")
        >>> print(f"Mode 1 size: {len(encoded_v1)}")

        Complex pattern example:

        >>> # Create a complex pattern
        >>> complex_mask = np.zeros((50, 50), dtype=np.uint8)
        >>> for i in range(0, 50, 2):
        ...     complex_mask[i, :] = 1  # Alternating rows
        >>> 
        >>> # Auto-detect will likely choose mode 1 for this pattern
        >>> encoded = encode(complex_mask)
        >>> print(f"Complex pattern encoded with mode: {encoded[1]}")

    :raises ValueError: If mode is not 0 or 1
    :raises ValueError: If mask is not 2D or not binary
    """
    rows, cols = _validate_mask(mask)

    if mode is None:
        mode = _determine_encoding_mode(mask, rows, cols)
    elif mode not in (0, 1):
        raise ValueError(f"Invalid encoding mode: {mode}. Must be 0 or 1")

    match mode:
        case 0:
            encoded_data = _encode_v0(mask)
        case 1:
            encoded_data = _encode_v1(mask, rows, cols)
        case _:
            raise ValueError(f"Unknown encoding mode: {mode}")
    header = np_array([1, mode, rows, cols], dtype=uint32)
    return concatenate([header, encoded_data]).astype(uint32)


def _decode_v1(data: NDArray[uint32], rows: int, cols: int) -> Mask:
    """Decode v1 RLE data using the best performing implementation."""
    if _enable_decode_v1_np(data, rows, cols):
        return _decode_v1_np(data, rows, cols)
    else:
        return _decode_v1_loop(data, rows, cols)


def decode(rle: RLESequence) -> Mask:
    """Decode RLE to 2D binary mask (2D numpy array of type uint8).

    :type rle: Sequence[int] | NDArray[uint32]
    :param rle: RLE encoded data.

    :rtype: numpy.ndarray
    :return: Decoded 2D binary mask.

    :Example:

        Basic decode usage:

        >>> import numpy as np
        >>> from pyrle.rle import encode, decode
        >>> 
        >>> # Create and encode a mask
        >>> original_mask = np.zeros((50, 50), dtype=np.uint8)
        >>> original_mask[20:30, 20:30] = 1  # Square in the center
        >>> encoded = encode(original_mask)
        >>> 
        >>> # Decode back to mask
        >>> decoded_mask = decode(encoded)
        >>> 
        >>> # Verify they are identical
        >>> np.array_equal(original_mask, decoded_mask)
        True

        Working with different encoding modes:

        >>> # Create a mask
        >>> mask = np.zeros((100, 100), dtype=np.uint8)
        >>> mask[40:60, 40:60] = 1
        >>> 
        >>> # Encode with different modes
        >>> encoded_v0 = encode(mask, mode=0)
        >>> encoded_v1 = encode(mask, mode=1)
        >>> 
        >>> # Both can be decoded the same way
        >>> decoded_v0 = decode(encoded_v0)
        >>> decoded_v1 = decode(encoded_v1)
        >>> 
        >>> # Results are identical
        >>> np.array_equal(decoded_v0, decoded_v1)
        True
        >>> np.array_equal(decoded_v0, mask)
        True

        Complex pattern round-trip:

        >>> # Create a complex pattern
        >>> complex_mask = np.zeros((30, 30), dtype=np.uint8)
        >>> for i in range(0, 30, 3):
        ...     complex_mask[i:i+2, :] = 1  # Stripes
        >>> 
        >>> # Encode and decode
        >>> encoded = encode(complex_mask)
        >>> decoded = decode(encoded)
        >>> 
        >>> # Verify round-trip
        >>> np.array_equal(complex_mask, decoded)
        True
        >>> print(f"Original shape: {complex_mask.shape}")
        >>> print(f"Decoded shape: {decoded.shape}")

    :raises ValueError: If RLE data format is invalid
    :raises ValueError: If encoding mode is unknown
    """
    data, _, mode, rows, cols = _validate_and_transform_rle(rle)
    match mode:
        case 0:
            mask = _decode_v0(data, rows, cols)
        case 1:
            mask = _decode_v1(data, rows, cols)
        case _:
            raise ValueError(f"Unknown encoding mode: {mode}")
    return mask
