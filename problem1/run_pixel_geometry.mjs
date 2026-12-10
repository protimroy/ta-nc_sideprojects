import { readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { pngDecode } from "./pixel_png.mjs";
import { decodeGeometry } from "./pixel_geometry.mjs";

const root = dirname(fileURLToPath(import.meta.url));
const [image, prior] = process.argv.slice(2);
if (!image) throw Error("Usage: node run_pixel_geometry.mjs IMAGE [VLM_CODE_JSON]");
const doc = prior ? JSON.parse(readFileSync(prior, "utf8")) : null;
const code = decodeGeometry(pngDecode(readFileSync(resolve(root,image)).toString("base64")),doc);
console.log(JSON.stringify({image,code}));
