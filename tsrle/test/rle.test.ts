import { expect, describe, it } from "bun:test";
import { encode, decode, encodeV0, encodeV1, decodeV0, decodeV1 } from "../src/rle.js";

const mask6x5 = new Uint8Array(
	[
		[0, 0, 0, 0, 0],
		[1, 1, 0, 0, 0],
		[0, 0, 1, 0, 0],
		[0, 1, 0, 1, 0],
		[0, 0, 0, 0, 0],
		[0, 0, 1, 0, 1],
	].flat(),
);

const rleV0_6x5 = new Uint32Array(
	[
		// [1, 0, 6, 5],  // version, mode, rows, cols
		// [start, length] pairs where start is the index of the first pixel in the run
		[5, 2],
		[12, 1],
		[16, 1],
		[18, 1],
		[27, 1],
		[29, 1],
	].flat(),
);

const rleV1_6x5 = new Uint32Array(
	[
		// Each row mark is a pair of [row, 0]
		// Each run is a pair of [start, length], where start is the relative index within the row,
		// and length is the number of pixels in the run.
		[1, 0], // row 1: [0, 2]
		[0, 2],
		[2, 0], // row 2: [2, 1]
		[2, 1],
		[3, 0], // row 3: [1, 1], [3, 1]
		[1, 1],
		[3, 1],
		[5, 0], // row 5: [2, 1], [4, 1]
		[2, 1],
		[4, 1],
	].flat(),
);

// Small mask for testing auto mode selection (ensures deterministic coverage calculation)
const mask4x3 = new Uint8Array(
	[
		[0, 0, 0],
		[1, 1, 0],
		[0, 0, 1],
		[0, 1, 0],
	].flat(),
);

describe("RLE Encoding and Decoding", () => {
	describe("encodeV0", () => {
		it("should encode mask correctly", () => {
			const result = encodeV0(mask6x5);
			expect(result).toEqual(rleV0_6x5);
		});
	});

	describe("encodeV1", () => {
		it("should encode mask correctly", () => {
			const result = encodeV1(mask6x5, 6, 5);
			expect(result).toEqual(rleV1_6x5);
		});
	});

	describe("decodeV0", () => {
		it("should decode RLE correctly", () => {
			const result = decodeV0(rleV0_6x5, 6, 5);
			expect(result).toEqual(mask6x5);
		});
	});

	describe("decodeV1", () => {
		it("should decode RLE correctly", () => {
			// Create full RLE with header
			const fullRle = new Uint32Array([1, 1, 6, 5, ...rleV1_6x5]);
			const result = decodeV1(fullRle);
			expect(result).toEqual(mask6x5);
		});
	});

	describe("encode", () => {
		it("should encode with mode 0", () => {
			const result = encode(mask6x5, 6, 5, { mode: 0 });
			expect(result[0]).toBe(1); // version
			expect(result[1]).toBe(0); // mode
			expect(result[2]).toBe(6); // rows
			expect(result[3]).toBe(5); // cols
			expect(result.slice(4)).toEqual(rleV0_6x5);
		});

		it("should encode with mode 1", () => {
			const result = encode(mask6x5, 6, 5, { mode: 1 });
			expect(result[0]).toBe(1); // version
			expect(result[1]).toBe(1); // mode
			expect(result[2]).toBe(6); // rows
			expect(result[3]).toBe(5); // cols
			expect(result.slice(4)).toEqual(rleV1_6x5);
		});

		it("should auto-select mode when not specified", () => {
			// Create a larger mask that will consistently select mode 1
			const largeMask = new Uint8Array(20 * 20); // 400 pixels
			// Fill with a pattern that gives ~40% coverage
			for (let i = 0; i < largeMask.length; i++) {
				largeMask[i] = i % 5 < 2 ? 1 : 0; // 40% coverage
			}
			const result = encode(largeMask, 20, 20);
			expect(result[0]).toBe(1); // version
			expect(result[1]).toBe(1); // mode (should auto-select)
			expect(result[2]).toBe(20); // rows
			expect(result[3]).toBe(20); // cols
		});

		it("should throw error for invalid mode", () => {
			expect(() => encode(mask6x5, 6, 5, { mode: 2 as any })).toThrow(
				"Invalid encoding mode: 2",
			);
		});

		it("should throw error for invalid mask length", () => {
			const invalidMask = new Uint8Array([0, 1, 0]);
			expect(() => encode(invalidMask, 6, 5)).toThrow(
				"Mask length 3 does not match rows*cols 30",
			);
		});

		it("should throw error for non-binary mask", () => {
			const invalidMask = new Uint8Array(30);
			invalidMask[0] = 2;
			expect(() => encode(invalidMask, 6, 5)).toThrow(
				"Mask must be binary (only 0 and 1 values)",
			);
		});
	});

	describe("decode", () => {
		it("should decode mode 0 RLE", () => {
			const encoded = encode(mask6x5, 6, 5, { mode: 0 });
			const result = decode(encoded);
			expect(result.mask).toEqual(mask6x5);
			expect(result.rows).toBe(6);
			expect(result.cols).toBe(5);
		});

		it("should decode mode 1 RLE", () => {
			const encoded = encode(mask6x5, 6, 5, { mode: 1 });
			const result = decode(encoded);
			expect(result.mask).toEqual(mask6x5);
			expect(result.rows).toBe(6);
			expect(result.cols).toBe(5);
		});

		it("should throw error for invalid RLE size", () => {
			const invalidRle = new Uint32Array([1, 0, 6, 5, 1]); // odd size
			expect(() => decode(invalidRle)).toThrow("RLE size is invalid: 5");
		});

		it("should throw error for invalid version", () => {
			const invalidRle = new Uint32Array([2, 0, 6, 5, 1, 1]); // version 2
			expect(() => decode(invalidRle)).toThrow("RLE version is invalid: 2");
		});

		it("should throw error for unknown mode", () => {
			const invalidRle = new Uint32Array([1, 2, 6, 5, 1, 1]); // mode 2
			expect(() => decode(invalidRle)).toThrow("Unknown encoding mode: 2");
		});
	});

	describe("round-trip tests", () => {
		it("should encode and decode mode 0 correctly", () => {
			const encoded = encode(mask6x5, 6, 5, { mode: 0 });
			const decoded = decode(encoded);
			expect(decoded.mask).toEqual(mask6x5);
		});

		it("should encode and decode mode 1 correctly", () => {
			const encoded = encode(mask6x5, 6, 5, { mode: 1 });
			const decoded = decode(encoded);
			expect(decoded.mask).toEqual(mask6x5);
		});

		it("should encode and decode with auto mode selection", () => {
			const encoded = encode(mask4x3, 4, 3);
			const decoded = decode(encoded);
			expect(decoded.mask).toEqual(mask4x3);
		});
	});

	describe("edge cases", () => {
		it("should handle empty mask", () => {
			const emptyMask = new Uint8Array(6 * 5);
			const encoded = encode(emptyMask, 6, 5, { mode: 0 });
			const decoded = decode(encoded);
			expect(decoded.mask).toEqual(emptyMask);
		});

		it("should handle full mask", () => {
			const fullMask = new Uint8Array(6 * 5).fill(1);
			const encoded = encode(fullMask, 6, 5, { mode: 0 });
			const decoded = decode(encoded);
			expect(decoded.mask).toEqual(fullMask);
		});

		it("should handle single pixel mask", () => {
			const singleMask = new Uint8Array(1);
			singleMask[0] = 1;
			const encoded = encode(singleMask, 1, 1, { mode: 0 });
			const decoded = decode(encoded);
			expect(decoded.mask).toEqual(singleMask);
		});
	});
});
