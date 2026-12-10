import { readFileSync } from "node:fs";
import { pngDecode } from "./pixel_png.mjs";
import { inferLayout } from "./dynamic_geometry.mjs";
import { comparePixels } from "./pixel_verify.mjs";

const [referencePath, candidatePath] = process.argv.slice(2);
if (!referencePath || !candidatePath) {
  console.error("Usage: node run_pixel_verify.mjs REFERENCE.png CANDIDATE.png");
  process.exit(2);
}
const decode = path => pngDecode(readFileSync(path).toString("base64"));
const reference = decode(referencePath), candidate = decode(candidatePath);
const result = comparePixels(reference, candidate, inferLayout(reference));
console.log(JSON.stringify(result, null, 2));
process.exitCode = result.comparable && result.exact ? 0 : 1;
