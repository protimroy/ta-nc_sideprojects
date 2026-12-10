// Bounded residual-guided search. Dependency injection permits deterministic tests.
export function assemble(geometry, text) {
 const {layout,signal}=geometry;
 if(text.length!==signal.length)throw Error("text/geometry row mismatch");
 const hscale=layout.cellWidth*30/(40*layout.rowHeight);
 if(!Number.isInteger(hscale)||hscale<1||hscale>6)throw Error("unsupported hscale");
 return {signal:signal.map((r,j)=>{
  const t=text[j],n=[...r.wave].filter(c=>c==="=").length;
  if(t.data.length!==n)throw Error("text/geometry bus count mismatch");
  return {name:t.name||"?",wave:r.wave,data:t.data.map(s=>s||"?")};
 }),config:{hscale}};
}
export function localEdits(doc,region,alphabet="0123456789ABCDEF"){
 const row=doc.signal[region.row];if(!row)return [];
 const variants=[],emit=(field,i,value)=>{
  const next=structuredClone(doc);
  if(field==="name")next.signal[region.row].name=value;
  else next.signal[region.row].data[i]=value;
  variants.push(next);
 };
 const confusions={"0":"Oo","O":"0o","o":"O0","1":"Il","I":"1l","l":"1I","5":"S","S":"5","8":"B3","B":"83","3":"8B","6":"G","G":"6","2":"Z","Z":"2"};
 if(region.type==="name"){
  for(let i=0;i<row.name.length;i++)for(const c of confusions[row.name[i]]||"")
   emit("name",0,row.name.slice(0,i)+c+row.name.slice(i+1));
 }else{
  const starts=[...row.wave].flatMap((c,i)=>c==="="?[i]:[]);
  const idx=starts.findIndex((s,i)=>s<=region.cycle&&region.cycle<(starts[i+1]??row.wave.length));
  if(idx>=0){
   const value=row.data[idx];
   for(let i=0;i<value.length;i++)for(const c of alphabet)
    if(c!==value[i])emit("data",idx,value.slice(0,i)+c+value.slice(i+1));
  }
 }
 return variants;
}
export async function refine(initial,measure,{budget=48,propose=localEdits}={}){
 if(!Number.isInteger(budget)||budget<1||budget>256)throw Error("invalid budget");
 let evaluated=0,accepted=0,seen=new Set(),best=null,trace=[];
 async function test(doc){
  const key=JSON.stringify(doc);if(seen.has(key)||evaluated>=budget)return null;
  seen.add(key);evaluated++;
  try{const m=await measure(doc);if(!m.comparable||!Number.isFinite(m.full?.mae))return null;
   return {doc,m};
  }catch(e){trace.push({error:String(e)});return null;}
 }
 best=await test(initial);
 if(!best)return {status:"initial_not_comparable",code:initial,evaluated,accepted,trace};
 while(!best.m.exact&&evaluated<budget){
  let winner=best;
  const regions=best.m.regions.slice(0,4);
  // Round-robin across regions so one long label cannot consume the budget.
  const queues=regions.map(r=>propose(best.doc,r));
  while(queues.some(q=>q.length)&&evaluated<budget){
   for(const q of queues){
    if(!q.length||evaluated>=budget)continue;
    const c=await test(q.shift());
    if(c&&c.m.full.mae<winner.m.full.mae)winner=c;
    if(winner.m.exact)break;
   }
   if(winner.m.exact)break;
  }
  if(winner===best)break;
  trace.push({from:best.m.full.mae,to:winner.m.full.mae});best=winner;accepted++;
 }
 return {status:best.m.exact?"pixel_match_candidate":"unverified",code:best.doc,evaluated,accepted,trace,verification:best.m};
}
