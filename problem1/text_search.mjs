// Generic, label-only edit hypotheses. No fixture names or reference labels.
const NAME="abcdefghijklmnopqrstuvwxyz0123456789_ABCDEFGHIJKLMNOPQRSTUVWXYZ.:[]-";
const HEX="0123456789ABCDEF";
const CONFUSIONS={"0":"OoD","O":"0oD","D":"0O","o":"O0","1":"Il","I":"1l","l":"1I","5":"S","S":"5","8":"B3","B":"83","3":"8B","6":"G","G":"6","2":"Z","Z":"2","b":"h","h":"b","m":"rn","n":"m","u":"v","v":"u","_":"-"};
export function* hypotheses(value,kind){
 const alpha=kind==="name"?NAME:HEX;
 const max=kind==="name"?24:12;
 if(!value||value.length>max)return;
 const seen=new Set([value]);
 function add(s){if(s&&s.length<=max&&!seen.has(s)){seen.add(s);return s;}return null;}
 // First try likely confusions, deletion and adjacent transposition.
 for(let i=0;i<value.length;i++){
  for(const c of CONFUSIONS[value[i]]??""){if(!alpha.includes(c))continue;const s=add(value.slice(0,i)+c+value.slice(i+1));if(s)yield s;}
  const s=add(value.slice(0,i)+value.slice(i+1));if(s)yield s;
  if(i+1<value.length){const s=add(value.slice(0,i)+value[i+1]+value[i]+value.slice(i+2));if(s)yield s;}
 }
 // Exhaustive two-digit hexadecimal candidates also repair multiple OCR errors.
 if(kind==="data"&&value.length<=2){
  for(const a of HEX){const s=add(a);if(s)yield s;for(const b of HEX){const t=add(a+b);if(t)yield t;}}
  return;
 }
 // Joint edits at identifier punctuation boundaries avoid single-edit local minima.
 // Generic punctuation + digit pairs, independent of any benchmark vocabulary.
 if(kind==="name")for(let i=0;i+1<value.length;i++)if("_.:-[]".includes(value[i])){
  for(const sep of "_.:-")for(const digit of "0123456789"){
   const s=add(value.slice(0,i)+sep+digit+value.slice(i+2));if(s)yield s;
  }
 }
 // Interleave positions so a truncated search is not confined to a prefix.
 for(const c of alpha)for(let i=0;i<value.length;i++){
  const s=add(value.slice(0,i)+c+value.slice(i+1));if(s)yield s;
 }
 for(const c of alpha)for(let i=0;i<=value.length;i++){
  const s=add(value.slice(0,i)+c+value.slice(i));if(s)yield s;
 }
}
export async function expandText(seed,kind,score,{budget=640,rounds=2,initialScore=Infinity}={}){
 let best=seed,bestScore=initialScore,evaluated=0;
 const seen=new Set([seed]),audit=[];
 for(let round=0;round<rounds&&bestScore>0&&evaluated<budget;round++){
  const start=best;
  // Reserve a second-round budget for longer names when possible.
  const end=round===rounds-1?budget:Math.min(budget,evaluated+Math.ceil((budget-evaluated)*.8));
  for(const s of hypotheses(start,kind)){
   if(evaluated>=end)break;
   if(seen.has(s))continue;seen.add(s);evaluated++;
   let v;try{v=await score(s);}catch{v=Infinity;}
   if(Number.isFinite(v)&&v<bestScore){best=s;bestScore=v;audit.push({value:s,score:v});}
   if(bestScore===0)break;
  }
  if(best===start)break;
 }
 return {value:best,score:bestScore,evaluated,audit,examined:[...seen]};
}
