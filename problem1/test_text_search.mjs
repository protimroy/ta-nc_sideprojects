import assert from "node:assert/strict";
import { hypotheses, expandText } from "./text_search.mjs";
const hex=[...hypotheses("CE","data")];
assert.equal(new Set([...hex,"CE"].filter(x=>x.length===2)).size,256);
const a=await expandText("CE","data",async s=>s==="B8"?0:1,{initialScore:1});assert.equal(a.value,"B8");assert.equal(a.score,0);
const b=await expandText("hus_1","name",async s=>s==="bus_1"?0:1,{initialScore:1});assert.equal(b.value,"bus_1");
const c=await expandText("sig","name",async()=>1,{budget:7,initialScore:1});assert.ok(c.evaluated<=7);assert.equal(c.value,"sig");
const d=await expandText("sig","name",async()=>{throw Error("should not run")},{initialScore:0});assert.equal(d.evaluated,0);
console.log("Text expansion: five test groups passed");
