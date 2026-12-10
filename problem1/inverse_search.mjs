// Requires: npm install --no-save wavedrom@3.11.0 sharp
// Usage: node inverse_search.mjs reference.png candidates.jsonl
// Each line is a candidate WaveDrom document or {code: document}.
import { readFileSync } from "node:fs";
import WaveDrom from "wavedrom";
import sharp from "sharp";

async function raster(input) {
  const {data,info}=await sharp(input).flatten({background:"#fff"}).removeAlpha()
    .toColourspace("srgb").raw().toBuffer({resolveWithObject:true});
  return {data,width:info.width,height:info.height,channels:info.channels};
}
async function render(doc) {
  const tree=WaveDrom.renderAny(0,structuredClone(doc),WaveDrom.waveSkin,false,false);
  return raster(Buffer.from(WaveDrom.onml.stringify(tree)));
}
function residual(a,b) {
  if(a.width!==b.width || a.height!==b.height || a.channels!==b.channels)
    return {comparable:false,reason:"dimension mismatch",mae:null,changedPixels:null};
  let sum=0,changedPixels=0;
  for(let i=0;i<a.data.length;i+=a.channels){
    let changed=false;
    for(let j=0;j<a.channels;j++){
      const diff=Math.abs(a.data[i+j]-b.data[i+j]);sum+=diff;changed ||= diff!==0;
    }
    changedPixels+=Number(changed);
  }
  return {comparable:true,mae:sum/a.data.length,changedPixels};
}
async function rank(reference,candidates){
  const results=[];
  for(const [index,doc] of candidates.entries()){
    try{results.push({index,code:doc,...residual(reference,await render(doc))});}
    catch(e){results.push({index,comparable:false,reason:String(e),mae:null});}
  }
  results.sort((a,b)=>(a.mae??Infinity)-(b.mae??Infinity));
  const valid=results.filter(x=>x.comparable);
  return {status:!valid.length?"no_comparable_candidate":valid[0].mae!==0?"nonzero_residual":valid.filter(x=>x.mae===0).length===1?"unique_exact_in_candidate_set":"ambiguous_exact",results};
}
if(process.argv[2]==="--selftest"){
  const candidates=[];
  for(const name of ["sig0","sigO"])
    for(const value of ["B8","88","38"])
      for(const wave of ["x01.","x0.1"])
        candidates.push({signal:[{name,wave},{name:"bus0",wave:"x=..",data:[value]}],config:{hscale:2}});
  const report=await rank(await render(candidates[0]),candidates);
  console.log(JSON.stringify(report,null,2));
  if(report.status!=="unique_exact_in_candidate_set"||report.results[0].index!==0)process.exitCode=1;
}else{
  const [referencePath,candidatesPath]=process.argv.slice(2);
  if(!referencePath||!candidatesPath)throw Error("Usage: node inverse_search.mjs reference.png candidates.jsonl | --selftest");
  const candidates=readFileSync(candidatesPath,"utf8").trim().split("\n").map(line=>{
    const item=JSON.parse(line);return typeof item.code==="string"?JSON.parse(item.code):item.code??item;
  });
  if(!candidates.length||candidates.length>256)throw Error("Expected 1–256 candidates");
  console.log(JSON.stringify(await rank(await raster(readFileSync(referencePath)),candidates),null,2));
}
