// Usage: node tests/wasm/features_node.mjs  -> prints the runFeatures facts as JSON.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { runFeatures } from "./features_core.mjs";

const vendor = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../web/wasm/vendor/relate-wasm/");
const relate = await import(path.join(vendor, "relate.js"));
const { parseEnvelope } = await import(path.join(vendor, "envelope.js"));
relate.initSync({ module: readFileSync(path.join(vendor, "relate_bg.wasm")) });
process.stdout.write(JSON.stringify(runFeatures(relate, parseEnvelope)));
