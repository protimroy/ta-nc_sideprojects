import { readFileSync, writeFileSync } from "node:fs";
import { planRendering } from "./render_plan.mjs";

const [input, output] = process.argv.slice(2);
if (!input || !output) {
  console.error("Usage: node run_render_plan.mjs SOURCE.json PLANNED.json");
  process.exit(2);
}
const {doc, ...report} = planRendering(JSON.parse(readFileSync(input, "utf8")));
writeFileSync(output, JSON.stringify(doc, null, 2)+"\n", {flag:"wx"});
console.log(JSON.stringify(report, null, 2));
