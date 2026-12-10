// Conservative text-width estimates, NOT a measured SVG visibility guarantee.
export function planRendering(doc,{cellWidth=40,charWidth=9,busPadding=20,namePadding=20}={}){
 if(!Array.isArray(doc.signal)||!doc.signal.length)throw Error("flat signal list required");
 let hscale=1,nameWidth=0,offenders=[];
 for(let [row,s] of doc.signal.entries()){
  if(typeof s.name!=="string"||typeof s.wave!=="string"||!s.wave||!Array.isArray(s.data))throw Error("unsupported signal");
  nameWidth=Math.max(nameWidth,Math.ceil([...s.name].length*charWidth+namePadding));
  const starts=[...s.wave].flatMap((c,i)=>c==="="?[i]:[]);
  if(starts.length!==s.data.length)throw Error("bus value count mismatch");
  for(let k=0;k<starts.length;k++){
   const start=starts[k],next=[...s.wave].findIndex((c,i)=>i>start&&c!==".");
   const duration=(next<0?s.wave.length:next)-start;
   const required=Math.ceil(([...String(s.data[k])].length*charWidth+busPadding)/(cellWidth*duration));
   if(required>1)offenders.push({row,cycle:start,length:[...String(s.data[k])].length,duration,requiredHscale:required});
   hscale=Math.max(hscale,required);
  }
 }
 return {recommendedHscale:hscale,estimatedNameRegionWidth:nameWidth,overflowRiskCount:offenders.length,offenders,doc:{...doc,config:{...doc.config,hscale}}};
}
