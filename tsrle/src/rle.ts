export type Mask = Uint8Array; // 2D binary mask flattened to 1D
export type RLESequence = Uint32Array;
export type EncodingMode = 0 | 1;

function validateMask(mask: Mask, rows: number, cols: number): void {
	if (mask.length !== rows * cols) {
		throw new Error(
			`Mask length ${mask.length} does not match rows*cols ${rows * cols}`,
		);
	}

	// Check if mask is binary
	for (let i = 0; i < mask.length; i++) {
		if (mask[i] !== 0 && mask[i] !== 1) {
			throw new Error("Mask must be binary (only 0 and 1 values)");
		}
	}
}

function validateAndTransformRLE(rle: RLESequence): {
	data: Uint32Array;
	version: number;
	mode: number;
	rows: number;
	cols: number;
} {
	const length = rle.length;
	if (length < 4 || length % 2 !== 0) {
		throw new Error(`RLE size is invalid: ${length}`);
	}

	const version = rle[0];
	const mode = rle[1];
	const rows = rle[2];
	const cols = rle[3];

	if (version !== 1) {
		throw new Error(`RLE version is invalid: ${version}`);
	}

	return {
		data: rle.slice(4),
		version,
		mode,
		rows,
		cols,
	};
}

export function encodeV0(
	mask: Mask,
	fgVal: number = 1,
	bgVal: number = 0,
): RLESequence {
	const pairs: number[] = [];
	const length = mask.length;
	let runStart = -1;
	for (let i = 0; i < length; ++i) {
		const iVal = mask[i];
		if (runStart === -1 && iVal === fgVal) {
			runStart = i;
		} else if (iVal === bgVal && runStart !== -1) {
			pairs.push(runStart, i - runStart);
			runStart = -1;
		}
	}
	if (runStart !== -1) {
		pairs.push(runStart, length - runStart);
	}
	return new Uint32Array(pairs);
}

export function encodeV1(
	mask: Mask,
	rows: number,
	cols: number,
	fgVal: number = 1,
	bgVal: number = 0,
): RLESequence {
	const result: number[] = [];

	for (let row = 0; row < rows; ++row) {
		const rowStart = row * cols;
		const runs: number[] = [];
		let runStart = -1;

		for (let i = 0; i < cols; ++i) {
			const iVal = mask[rowStart + i];
			if (iVal === fgVal && runStart === -1) {
				runStart = i;
			} else if (iVal === bgVal && runStart !== -1) {
				runs.push(runStart, i - runStart);
				runStart = -1;
			}
		}
		if (runStart !== -1) {
			runs.push(runStart, cols - runStart);
		}
		if (runs.length > 0) {
			result.push(row, 0);
			result.push(...runs);
		}
	}

	return new Uint32Array(result);
}

export function decodeV0(
	rle: RLESequence | number[],
	rows: number,
	cols: number,
	fgVal: number = 1,
): Mask {
	const data = Array.isArray(rle) ? new Uint32Array(rle) : rle;
	const size = rows * cols;
	const mask = new Uint8Array(size);

	const length = data.length;
	for (let i = 0; i < length; i += 2) {
		const runStart = data[i];
		const len = data[i + 1];
		for (let j = 0; j < len; ++j) {
			const pos = runStart + j;
			if (pos < size) {
				mask[pos] = fgVal;
			}
		}
	}

	return mask;
}

export function decodeV1(rle: RLESequence, fgVal: number = 1): Mask {
	const { data, rows, cols } = validateAndTransformRLE(rle);
	const size = rows * cols;
	const mask = new Uint8Array(size);

	let currentRow = 0;
	const length = data.length;

	for (let i = 0; i < length; i += 2) {
		const runStart = data[i];
		const runLen = data[i + 1];

		if (runLen === 0) {
			currentRow = runStart;
		} else {
			const rowStart = currentRow * cols;
			const begin = rowStart + runStart;
			const end = Math.min(begin + runLen, size);
			for (let pos = begin; pos < end; ++pos) {
				mask[pos] = fgVal;
			}
		}
	}

	return mask;
}

/**
 * Estimates the coverage (proportion of foreground pixels) in a mask.
 *
 * For small masks (length < 400), uses exact calculation by traversing all pixels.
 * For large masks, uses random sampling with 384 samples for 95% confidence level
 * and 5% margin of error.
 *
 * Mathematical basis: For 95% confidence level (z_{0.025} ≈ 1.96) and 5% error (ε = 0.05),
 * the required sample size is m ≥ z_{α/2}^2 / (4ε^2) = 1.96^2 / (4 * 0.05^2) = 384.16.
 * We use m = 384 samples for efficiency.
 *
 * @param mask - The binary mask to analyze
 * @param fgVal - The foreground value (default: 1)
 * @returns The estimated coverage ratio (0.0 to 1.0)
 */
function estimateCoverage(mask: Mask, fgVal: number = 1): number {
	const length = mask.length;

	// For small masks, use exact calculation
	if (length < 400) {
		let count = 0;
		for (let i = 0; i < length; i++) {
			if (mask[i] === fgVal) count++;
		}
		return count / length;
	}

	// For large masks, use random sampling
	const sampleSize = 384;
	const step = Math.floor(length / sampleSize);
	let count = 0;

	for (let i = 0; i < sampleSize; i++) {
		const index = i * step;
		if (index < length && mask[index] === fgVal) {
			count++;
		}
	}

	return count / sampleSize;
}

function determineEncodingMode(
	mask: Mask,
	rows: number,
	cols: number,
	fgVal: number = 1,
): EncodingMode {
	const totalPixels = mask.length;
	const coverage = estimateCoverage(mask, fgVal);

	// For extremely high/low density masks, v0 is usually better
	if (coverage > 0.99 || coverage < 0.01) {
		return 0;
	}

	// Calculate average transitions per row
	let totalTransitions = 0;
	for (let row = 0; row < rows; row++) {
		const rowStart = row * cols;
		for (let col = 1; col < cols; col++) {
			if (mask[rowStart + col] !== mask[rowStart + col - 1]) {
				totalTransitions++;
			}
		}
	}
	const avgTransitionsPerRow = totalTransitions / rows;

	// Calculate boundary complexity (only if area > 0)
	const area = Math.floor(coverage * totalPixels);
	let boundaryComplexity = 0;

	if (area > 0) {
		let boundaryLength = 0;

		// Vertical boundaries
		for (let row = 1; row < rows; row++) {
			for (let col = 0; col < cols; col++) {
				if (mask[row * cols + col] !== mask[(row - 1) * cols + col]) {
					boundaryLength++;
				}
			}
		}

		// Horizontal boundaries
		for (let row = 0; row < rows; row++) {
			for (let col = 1; col < cols; col++) {
				if (mask[row * cols + col] !== mask[row * cols + col - 1]) {
					boundaryLength++;
				}
			}
		}

		boundaryComplexity = boundaryLength / area;
	}

	let score = 0;

	// Density scoring
	if (coverage > 0.8) {
		score += 2;
	} else if (coverage > 0.6) {
		score += 1;
	} else if (coverage < 0.05) {
		score -= 1;
	}

	// Transition count scoring
	if (avgTransitionsPerRow > 6) {
		score += 2;
	} else if (avgTransitionsPerRow > 3) {
		score += 1;
	} else if (avgTransitionsPerRow < 1.2) {
		score -= 1;
	}

	// Boundary complexity scoring
	if (boundaryComplexity > 0.9) {
		score += 2;
	} else if (boundaryComplexity > 0.6) {
		score += 1;
	} else if (boundaryComplexity < 0.2) {
		score -= 1;
	}

	// Image size scoring
	if (totalPixels > 1_000_000) {
		score += 1;
	} else if (totalPixels < 10_000) {
		score -= 1;
	}

	// Special case adjustments
	if (
		coverage >= 0.3 &&
		coverage <= 0.7 &&
		totalPixels >= 10_000 &&
		totalPixels <= 1_000_000
	) {
		score += 1;
	}

	return score >= 1 ? 1 : 0;
}

export type EncodeOptions = {
	fgVal?: number;
	bgVal?: number;
	mode?: EncodingMode;
};

export function encode(
	mask: Mask,
	rows: number,
	cols: number,
	options?: EncodeOptions,
): RLESequence {
	validateMask(mask, rows, cols);
	const { fgVal = 1, bgVal = 0, mode } = options ?? {};

	let encodingMode: EncodingMode;
	if (mode === undefined) {
		encodingMode = determineEncodingMode(mask, rows, cols);
	} else if (mode !== 0 && mode !== 1) {
		throw new Error(`Invalid encoding mode: ${mode}. Must be 0 or 1`);
	} else {
		encodingMode = mode;
	}

	let encodedData: Uint32Array;
	switch (encodingMode) {
		case 0:
			encodedData = encodeV0(mask, fgVal, bgVal);
			break;
		case 1:
			encodedData = encodeV1(mask, rows, cols, fgVal, bgVal);
			break;
		default:
			throw new Error(`Unknown encoding mode: ${encodingMode}`);
	}

	// Create header: [version, mode, rows, cols]
	const header = new Uint32Array([1, encodingMode, rows, cols]);

	// Combine header and data
	const result = new Uint32Array(header.length + encodedData.length);
	result.set(header, 0);
	result.set(encodedData, header.length);

	return result;
}

export type DecodeOptions = {
	fgVal?: number;
};

export function decode(
	rle: RLESequence,
	options?: DecodeOptions,
): { mask: Mask; rows: number; cols: number } {
	const { data, mode, rows, cols } = validateAndTransformRLE(rle);
	const { fgVal = 1 } = options ?? {};

	let mask: Mask;
	switch (mode) {
		case 0:
			mask = decodeV0(data, rows, cols, fgVal);
			break;
		case 1:
			mask = decodeV1(rle, fgVal);
			break;
		default:
			throw new Error(`Unknown encoding mode: ${mode}`);
	}

	return { mask, rows, cols };
}
