import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { pngDecode } from "./pixel_png.mjs";
import { dynamicGeometry } from "./dynamic_geometry.mjs";
import { textOCR } from "./text_ocr.mjs";

const root = dirname(fileURLToPath(import.meta.url));
const loadImage = path => pngDecode(readFileSync(resolve(root,path)).toString("base64"));
const loadJSONL = path => readFileSync(resolve(root,path),"utf8").trim().split("\n").map(JSON.parse);
const o = textOCR(), bank = {}, busBank = {};
const calibration = ["P01_CHATGPT_PILOT.jsonl","P01_CHATGPT_63.jsonl"].flatMap(f=>loadJSONL("results/"+f));
for (const example of calibration) {
  const p=loadImage(example.image), l=dynamicGeometry(p).layout;
  for (const [j,row] of example.code.signal.entries()) {
    const s=o.nameSlots(p,l,j), chars=[...row.name].slice(-s.length);
    for(let k=0;k<s.length;k++) if(!s[k].clipped && s[k].g && chars[k]) o.train(bank,[s[k].g],[chars[k]]);
    const bus=o.busSlots(p,l,j,row.wave);
    for(let k=0;k<bus.length;k++) o.train(busBank,bus[k],[...row.data[k]]);
  }
}
const targets=process.argv.slice(2);
if(!targets.length) throw Error("Usage: node run_text_ocr.mjs IMAGE [IMAGE ...]");
for(const image of targets){
  const p=loadImage(image), a=dynamicGeometry(p), l=a.layout;
  if(l.rowHeight!==30 || l.cellWidth!==40) throw Error("OCR pilot requires original pixel scale");
  const signal=a.signal.map((r,j)=>{
    const s=o.nameSlots(p,l,j);
    return {name:s.map(v=>v.clipped?"?":o.classify(bank,v.g)).join(""),wave:r.wave,
      data:o.busSlots(p,l,j,r.wave).map(gs=>gs.map(g=>o.classify(busBank,g)).join("")||"?"),
      clipped:s.some(v=>v.clipped)};
  });
  console.log(JSON.stringify({image,signal}));
}
