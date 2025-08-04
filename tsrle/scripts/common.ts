/// <reference types="bun" />
/// <reference types="node" />
import { dirname, join, parse } from "node:path";
import { fileURLToPath } from "node:url";

export const PROJECT_DIR = dirname(dirname(fileURLToPath(import.meta.url)));
export const SRC_DIR = join(PROJECT_DIR, "src");
export const DIST_DIR = join(PROJECT_DIR, "dist");
export const ENTRYPOINTS = (
	await Array.fromAsync(new Bun.Glob("**/*.ts").scan(SRC_DIR))
).map((path) => {
	const parsed = parse(path);
	return join(dirname(path), parsed.name);
});
