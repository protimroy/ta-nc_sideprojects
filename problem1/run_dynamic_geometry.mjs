import { readFileSync } from "node:fs";
import { pngDecode } from "./pixel_png.mjs";
import { dynamicGeometry } from "./dynamic_geometry.mjs";
import { fixture } from "./dynamic_fixture.mjs";
import assert from "node:assert/strict";

const arg = process.argv[2];
if (arg === "--selftest") {
  let rows = 0;
  for (let seed = 1001; seed <= 1030; seed++) {
    const q = fixture(seed);
    const actual = dynamicGeometry(q.p);
    assert.deepEqual(actual.layout, q.layout);
    assert.deepEqual(actual.signal.map(r => r.wave), q.expected);
    rows += q.expected.length;
  }
  for (let seed = 1001; seed <= 1005; seed++) {
    const {p} = fixture(seed);
    for (let i = 0; i < p.pix.length; i++) if (p.pix[i] === 195) p.pix[i] = 255;
    assert.throws(() => dynamicGeometry(p), /grid absent|regular grid not found/);
  }
  console.log(JSON.stringify({syntheticCases:30,rows,missingGridRejections:5}));
} else {
  if (!arg) throw Error("Usage: node run_dynamic_geometry.mjs IMAGE | --selftest");
  console.log(JSON.stringify(dynamicGeometry(pngDecode(readFileSync(arg).toString("base64")))));
}
