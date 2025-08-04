/// <reference types="bun" />
/// <reference types="node" />
import { join } from "node:path";
import { ENTRYPOINTS, SRC_DIR } from "./common.ts";

const results = await Promise.all([
	Bun.build({
		entrypoints: ENTRYPOINTS.map((entry) => join(SRC_DIR, `${entry}.ts`)),
		root: SRC_DIR,
		outdir: "./dist",
		format: "esm",
		naming: "[dir]/[name].js",
		sourcemap: "external",
		minify: true,
	}),
	Bun.build({
		entrypoints: ENTRYPOINTS.map((entry) => join(SRC_DIR, `${entry}.ts`)),
		root: SRC_DIR,
		outdir: "./dist",
		format: "cjs",
		naming: "[dir]/[name].cjs",
		sourcemap: "external",
		minify: true,
	}),
]);
for (const result of results) {
	if (!result.success) {
		console.error(result.logs);
	}
}
