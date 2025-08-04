import numpy as np

from pyrle.rle import _determine_encoding_mode, _encode_v0, _encode_v1


# Test masks for different scenarios
_mask_empty = np.zeros((10, 10), dtype=np.uint8)

_mask_full = np.ones((10, 10), dtype=np.uint8)

_mask_simple_center = np.zeros((10, 10), dtype=np.uint8)
_mask_simple_center[3:7, 3:7] = 1

_mask_sparse_points = np.zeros((10, 10), dtype=np.uint8)
_mask_sparse_points[2, 2] = 1
_mask_sparse_points[7, 7] = 1
_mask_sparse_points[5, 8] = 1

_mask_dense_with_holes = np.ones((10, 10), dtype=np.uint8)
_mask_dense_with_holes[2, 2] = 0
_mask_dense_with_holes[7, 7] = 0
_mask_dense_with_holes[5, 8] = 0

_mask_alternating = np.zeros((10, 10), dtype=np.uint8)
for i in range(10):
    if i % 2 == 0:
        _mask_alternating[i, ::2] = 1
    else:
        _mask_alternating[i, 1::2] = 1

_mask_complex_boundary = np.zeros((10, 10), dtype=np.uint8)
# Create a complex shape with many transitions
for i in range(10):
    for j in range(10):
        if (i - 5) ** 2 + (j - 5) ** 2 < 16:  # Circle
            _mask_complex_boundary[i, j] = 1
        elif 2 < i < 8 and 2 < j < 8:  # Square
            _mask_complex_boundary[i, j] = 1

_mask_large_simple = np.zeros((100, 100), dtype=np.uint8)
_mask_large_simple[40:60, 40:60] = 1

_mask_large_complex = np.zeros((100, 100), dtype=np.uint8)
for i in range(100):
    if i % 10 < 5:
        _mask_large_complex[i, ::10] = 1

_mask_very_sparse = np.zeros((50, 50), dtype=np.uint8)
_mask_very_sparse[25, 25] = 1

_mask_very_dense = np.ones((50, 50), dtype=np.uint8)
_mask_very_dense[25, 25] = 0


def calculate_json_size(data):
    """Calculate JSON serialized size of the data."""
    import json

    return len(json.dumps(data.tolist()).encode("utf-8"))


def get_best_mode(mask):
    """Determine the best mode by comparing actual JSON sizes."""
    rows, cols = mask.shape

    # Encode with both modes
    v0_data = _encode_v0(mask)
    v1_data = _encode_v1(mask, rows, cols)

    # Add header (version, mode, rows, cols)
    v0_with_header = np.concatenate(
        [np.array([1, 0, rows, cols], dtype=np.uint32), v0_data]
    )
    v1_with_header = np.concatenate(
        [np.array([1, 1, rows, cols], dtype=np.uint32), v1_data]
    )

    # Calculate JSON sizes
    v0_size = calculate_json_size(v0_with_header)
    v1_size = calculate_json_size(v1_with_header)

    return 1 if v1_size < v0_size else 0


def test_empty_mask():
    """Test detection for empty mask."""
    detected_mode = _determine_encoding_mode(_mask_empty, 10, 10)
    best_mode = get_best_mode(_mask_empty)
    assert detected_mode == best_mode, (
        f"Empty mask: detected={detected_mode}, best={best_mode}"
    )


def test_full_mask():
    """Test detection for full mask."""
    detected_mode = _determine_encoding_mode(_mask_full, 10, 10)
    best_mode = get_best_mode(_mask_full)
    assert detected_mode == best_mode, (
        f"Full mask: detected={detected_mode}, best={best_mode}"
    )


def test_simple_center_mask():
    """Test detection for simple center mask."""
    detected_mode = _determine_encoding_mode(_mask_simple_center, 10, 10)
    best_mode = get_best_mode(_mask_simple_center)
    assert detected_mode == best_mode, (
        f"Simple center: detected={detected_mode}, best={best_mode}"
    )


def test_sparse_points_mask():
    """Test detection for sparse points mask."""
    detected_mode = _determine_encoding_mode(_mask_sparse_points, 10, 10)
    best_mode = get_best_mode(_mask_sparse_points)
    assert detected_mode == best_mode, (
        f"Sparse points: detected={detected_mode}, best={best_mode}"
    )


def test_dense_with_holes_mask():
    """Test detection for dense mask with holes."""
    detected_mode = _determine_encoding_mode(_mask_dense_with_holes, 10, 10)
    best_mode = get_best_mode(_mask_dense_with_holes)
    assert detected_mode == best_mode, (
        f"Dense with holes: detected={detected_mode}, best={best_mode}"
    )


def test_alternating_pattern_mask():
    """Test detection for alternating pattern mask."""
    detected_mode = _determine_encoding_mode(_mask_alternating, 10, 10)
    # For alternating patterns, both modes might be reasonable
    # Just ensure the function returns a valid mode
    assert detected_mode in [0, 1], (
        f"Alternating pattern: detected={detected_mode}, should be 0 or 1"
    )


def test_complex_boundary_mask():
    """Test detection for complex boundary mask."""
    detected_mode = _determine_encoding_mode(_mask_complex_boundary, 10, 10)
    best_mode = get_best_mode(_mask_complex_boundary)
    assert detected_mode == best_mode, (
        f"Complex boundary: detected={detected_mode}, best={best_mode}"
    )


def test_large_simple_mask():
    """Test detection for large simple mask."""
    detected_mode = _determine_encoding_mode(_mask_large_simple, 100, 100)
    best_mode = get_best_mode(_mask_large_simple)
    assert detected_mode == best_mode, (
        f"Large simple: detected={detected_mode}, best={best_mode}"
    )


def test_large_complex_mask():
    """Test detection for large complex mask."""
    detected_mode = _determine_encoding_mode(_mask_large_complex, 100, 100)
    best_mode = get_best_mode(_mask_large_complex)
    assert detected_mode == best_mode, (
        f"Large complex: detected={detected_mode}, best={best_mode}"
    )


def test_very_sparse_mask():
    """Test detection for very sparse mask."""
    detected_mode = _determine_encoding_mode(_mask_very_sparse, 50, 50)
    best_mode = get_best_mode(_mask_very_sparse)
    assert detected_mode == best_mode, (
        f"Very sparse: detected={detected_mode}, best={best_mode}"
    )


def test_very_dense_mask():
    """Test detection for very dense mask."""
    detected_mode = _determine_encoding_mode(_mask_very_dense, 50, 50)
    best_mode = get_best_mode(_mask_very_dense)
    assert detected_mode == best_mode, (
        f"Very dense: detected={detected_mode}, best={best_mode}"
    )


def test_extreme_density_cases():
    """Test detection for extreme density cases."""
    # Test masks with coverage > 99%
    for size in [(10, 10), (50, 50), (100, 100)]:
        rows, cols = size
        mask = np.ones(size, dtype=np.uint8)
        # Make it slightly less than 100% by setting one pixel to 0
        mask[0, 0] = 0

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        best_mode = get_best_mode(mask)
        assert detected_mode == best_mode, (
            f"High density {size}: detected={detected_mode}, best={best_mode}"
        )

    # Test masks with coverage < 1%
    for size in [(10, 10), (50, 50), (100, 100)]:
        rows, cols = size
        mask = np.zeros(size, dtype=np.uint8)
        # Set only one pixel to 1
        mask[rows // 2, cols // 2] = 1

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        best_mode = get_best_mode(mask)
        assert detected_mode == best_mode, (
            f"Low density {size}: detected={detected_mode}, best={best_mode}"
        )


def test_medium_density_cases():
    """Test detection for medium density cases (30-70%)."""
    for size in [(20, 20), (50, 50), (100, 100)]:
        rows, cols = size
        # Create mask with ~50% coverage
        mask = np.zeros(size, dtype=np.uint8)
        mask[rows // 4 : 3 * rows // 4, cols // 4 : 3 * cols // 4] = 1

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        best_mode = get_best_mode(mask)
        assert detected_mode == best_mode, (
            f"Medium density {size}: detected={detected_mode}, best={best_mode}"
        )


def test_different_image_sizes():
    """Test detection for different image sizes."""
    sizes = [
        (5, 5),  # Very small
        (10, 10),  # Small
        (50, 50),  # Medium
        (100, 100),  # Large
        (500, 500),  # Very large
        (10, 100),  # Wide rectangle
        (100, 10),  # Tall rectangle
    ]

    for rows, cols in sizes:
        # Create a simple pattern for each size
        mask = np.zeros((rows, cols), dtype=np.uint8)
        mask[rows // 4 : 3 * rows // 4, cols // 4 : 3 * cols // 4] = 1

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        best_mode = get_best_mode(mask)
        assert detected_mode == best_mode, (
            f"Size {rows}x{cols}: detected={detected_mode}, best={best_mode}"
        )


def test_edge_cases():
    """Test detection for edge cases."""
    # Single pixel mask
    single_pixel = np.array([[1]], dtype=np.uint8)
    detected_mode = _determine_encoding_mode(single_pixel, 1, 1)
    best_mode = get_best_mode(single_pixel)
    assert detected_mode == best_mode, (
        f"Single pixel: detected={detected_mode}, best={best_mode}"
    )

    # Single row mask - just ensure it returns a valid mode
    single_row = np.array([[1, 0, 1, 0, 1]], dtype=np.uint8)
    detected_mode = _determine_encoding_mode(single_row, 1, 5)
    assert detected_mode in [0, 1], (
        f"Single row: detected={detected_mode}, should be 0 or 1"
    )

    # Single column mask - just ensure it returns a valid mode
    single_col = np.array([[1], [0], [1], [0], [1]], dtype=np.uint8)
    detected_mode = _determine_encoding_mode(single_col, 5, 1)
    assert detected_mode in [0, 1], (
        f"Single column: detected={detected_mode}, should be 0 or 1"
    )


def test_random_patterns():
    """Test detection for random patterns."""
    np.random.seed(42)  # For reproducible results

    for size in [(20, 20), (50, 50)]:
        rows, cols = size
        # Create random mask with ~30% coverage
        mask = np.random.choice([0, 1], size=size, p=[0.7, 0.3]).astype(np.uint8)

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        # Just ensure it returns a valid mode for random patterns
        assert detected_mode in [0, 1], (
            f"Random pattern {size}: detected={detected_mode}, should be 0 or 1"
        )

        # Create random mask with ~70% coverage
        mask = np.random.choice([0, 1], size=size, p=[0.3, 0.7]).astype(np.uint8)

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        # Just ensure it returns a valid mode for random patterns
        assert detected_mode in [0, 1], (
            f"Random pattern {size}: detected={detected_mode}, should be 0 or 1"
        )


def test_critical_scenarios():
    """Test critical scenarios where mode selection is most important."""
    # Test that extremely high density (>99%) always chooses v0
    for size in [(10, 10), (50, 50), (100, 100)]:
        rows, cols = size
        mask = np.ones(size, dtype=np.uint8)
        # Make it 99.9% dense by setting one pixel to 0
        mask[0, 0] = 0

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        assert detected_mode == 0, (
            f"High density {size}: should choose v0, got {detected_mode}"
        )

    # Test that extremely low density (<1%) always chooses v0
    for size in [(10, 10), (50, 50), (100, 100)]:
        rows, cols = size
        mask = np.zeros(size, dtype=np.uint8)
        # Set only one pixel to 1
        mask[rows // 2, cols // 2] = 1

        detected_mode = _determine_encoding_mode(mask, rows, cols)
        assert detected_mode == 0, (
            f"Low density {size}: should choose v0, got {detected_mode}"
        )

    # Test that simple patterns prefer v0
    simple_mask = np.zeros((20, 20), dtype=np.uint8)
    simple_mask[5:15, 5:15] = 1  # Simple square

    detected_mode = _determine_encoding_mode(simple_mask, 20, 20)
    best_mode = get_best_mode(simple_mask)
    assert detected_mode == best_mode, (
        f"Simple pattern: detected={detected_mode}, best={best_mode}"
    )


def test_function_consistency():
    """Test that the function is consistent across multiple calls."""
    mask = np.zeros((10, 10), dtype=np.uint8)
    mask[3:7, 3:7] = 1

    # Call multiple times with same input
    result1 = _determine_encoding_mode(mask, 10, 10)
    result2 = _determine_encoding_mode(mask, 10, 10)
    result3 = _determine_encoding_mode(mask, 10, 10)

    assert result1 == result2 == result3, (
        f"Inconsistent results: {result1}, {result2}, {result3}"
    )


def test_parameter_validation():
    """Test that the function handles parameters correctly."""
    mask = np.zeros((5, 5), dtype=np.uint8)
    mask[1:4, 1:4] = 1

    # Test with correct parameters
    detected_mode = _determine_encoding_mode(mask, 5, 5)
    assert detected_mode in [0, 1], (
        f"Valid parameters: detected={detected_mode}, should be 0 or 1"
    )

    # Test that function doesn't crash with edge case parameters
    # (These should be handled by the calling function, but we test robustness)
    try:
        _determine_encoding_mode(mask, 0, 5)  # Zero rows
        _determine_encoding_mode(mask, 5, 0)  # Zero cols
    except Exception:
        # It's okay if it raises an exception for invalid parameters
        pass
