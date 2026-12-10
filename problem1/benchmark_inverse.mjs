// Controlled, independently seeded same-renderer benchmark; no legacy labels.
// npm run benchmark -- 100
import { writeFileSync } from "node:fs";
import { render, invert } from "./invert.mjs";
const n=Number(process.argv[2]??100);
const firstSeed=Number(process.argv[3]??90001);
if(!Number.isSafeInteger(firstSeed)||firstSeed<1||firstSeed+n>2**32)throw Error('invalid seed range');
if(!Number.isInteger(n)||n<1||n>100)throw Error("1–100 cases");
function fixture(seed){
 let state=seed>>>0;
 const rng=max=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)%max};
 const cycles=8+rng(9),rows=3+rng(3);
 const roots=["clk","ready","valid","reset","addr","data","req","ack","flag","busy"];
 const signal=[];
 for(let j=0;j<rows;j++){
  let name=roots[(j+seed)%roots.length]+"_"+j;
  let wave="x",data=[],last="x",bus=j===rows-1;
  for(let k=1;k<cycles;k++){
   if(bus){if(k===1||rng(3)===0){wave+="=";data.push("0123456789ABCDEF"[rng(16)]+"0123456789ABCDEF"[rng(16)]);}else wave+=".";}
   else {let next=String(rng(2));wave+=next===last?".":next;last=next;}
  }
  signal.push({name,wave,data});
 }
 return {signal,config:{hscale:1}};
}
const canonical=d=>JSON.stringify({signal:d.signal.map(r=>({name:r.name,wave:r.wave,data:r.data})),config:{hscale:d.config.hscale}});
const results=[];
const prior=new Set(Array.from({length:100},(_,i)=>canonical(fixture(90001+i))));
const targets=Array.from({length:n},(_,i)=>fixture(firstSeed+i));
const keys=targets.map(canonical);
if(new Set(keys).size!==n)throw Error('duplicate target in benchmark');
if(firstSeed!==90001&&keys.some(k=>prior.has(k)))throw Error('target overlaps earlier benchmark');
function fieldMetrics(target,result){
 const m={names:0,bus:0,waves:0,initialNames:0,initialBus:0,selectedNames:0,selectedBus:0,finalNames:0,finalBus:0,finalWaves:0,nameRecall:0,busRecall:0,expandedNameRecall:0,expandedBusRecall:0};
 for(const [j,t] of target.signal.entries()){
  m.names++;m.waves++;m.bus+=t.data.length;
  for(const [k,d] of [["initial",result.initial],["selected",result.selected],["final",result.code]]){
   if(d?.signal[j]?.name===t.name)m[k+"Names"]++;
   m[k+"Bus"]+=t.data.filter((v,i)=>d?.signal[j]?.data?.[i]===v).length;
  }
  if(result.code?.signal[j]?.wave===t.wave)m.finalWaves++;
  const na=result.textAudit?.find(f=>f.kind==="name"&&f.row===j);
  if(na?.candidates.includes(t.name))m.nameRecall++;
  if(na?.candidates.includes(t.name)||na?.expansion?.examined.includes(t.name))m.expandedNameRecall++;
  m.busRecall+=t.data.filter((v,i)=>result.textAudit?.find(f=>f.kind==="data"&&f.row===j&&f.index===i)?.candidates.includes(v)).length;
  m.expandedBusRecall+=t.data.filter((v,i)=>{const a=result.textAudit?.find(f=>f.kind==="data"&&f.row===j&&f.index===i);return a?.candidates.includes(v)||a?.expansion?.examined.includes(v)}).length;
 }
 return m;
}
for(let i=0;i<n;i++){
 const seed=firstSeed+i,target=targets[i];
 let record={seed};
 try{
  const image=await render(target),result=await invert(image,{budget:48});
  record={seed,status:result.status,initialExact:!!result.initial&&canonical(result.initial)===canonical(target),exact:!!result.code&&canonical(result.code)===canonical(target),evaluated:result.evaluated,expandedEvaluations:result.expandedEvaluations,elapsedMs:result.elapsedMs,warnings:result.warnings,error:result.error,reference:target,prediction:result.code,fields:fieldMetrics(target,result),textAudit:result.textAudit};
 }catch(e){record={seed,status:"error",exact:false,error:String(e),reference:target,fields:fieldMetrics(target,{})}}
 results.push(record);
 console.log(JSON.stringify({seed,status:record.status,exact:record.exact,initialExact:record.initialExact,elapsedMs:record.elapsedMs,error:record.error,fields:record.fields,expandedEvaluations:record.expandedEvaluations,mismatches:record.reference?.signal.flatMap((s,j)=>{const p=record.prediction?.signal[j];return [...(s.name!==p?.name?[{row:j,kind:"name",target:s.name,pred:p?.name}]:[]),...s.data.flatMap((v,i)=>v!==p?.data?.[i]?[{row:j,index:i,kind:"data",target:v,pred:p?.data?.[i]}]:[])]})}));
}
const summary={n,firstSeed,lastSeed:firstSeed+n-1,uniqueTargets:new Set(keys).size,exact:results.filter(r=>r.exact).length,initialExact:results.filter(r=>r.initialExact).length,pixelMatched:results.filter(r=>r.status==="pixel_match_candidate").length,falsePixelMatch:results.filter(r=>r.status==="pixel_match_candidate"&&!r.exact).length,statuses:{}};
for(const r of results)summary.statuses[r.status]=(summary.statuses[r.status]??0)+1;
summary.fields={};for(const r of results)for(const [k,v] of Object.entries(r.fields??{}))summary.fields[k]=(summary.fields[k]??0)+v;
const latencies=results.map(r=>r.elapsedMs).filter(Number.isFinite).sort((a,b)=>a-b);
summary.latencyMs={measured:latencies.length,median:latencies.length?latencies[Math.floor((latencies.length-1)/2)]:null,p95:latencies.length?latencies[Math.ceil(latencies.length*.95)-1]:null,max:latencies.at(-1)??null};
summary.expandedEvaluations=results.reduce((a,r)=>a+(r.expandedEvaluations??0),0);
writeFileSync("benchmark_results.json",JSON.stringify({summary,results},null,2)+"\n");
console.log(JSON.stringify(summary));
if(summary.exact/n<0.95 || summary.falsePixelMatch!==0 || summary.pixelMatched/n<0.95 || (summary.fields.finalWaves??0)/(summary.fields.waves||1)<0.99)process.exitCode=1;
