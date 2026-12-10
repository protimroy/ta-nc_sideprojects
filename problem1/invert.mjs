// Node 22, WaveDrom 3.11.0, sharp 0.34.1, Tesseract 5+ with eng.
import { readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { performance } from "node:perf_hooks";
import WaveDrom from "wavedrom";
import sharp from "sharp";
import { dynamicGeometry } from "./dynamic_geometry.mjs";
import { comparePixels } from "./pixel_verify.mjs";
import { assemble, refine } from "./inversion_core.mjs";
import { expandText } from "./text_search.mjs";

const MAX_PIXELS=16_000_000;
async function raster(input){
 const {data,info}=await sharp(input,{limitInputPixels:MAX_PIXELS}).flatten({background:"#fff"})
  .removeAlpha().toColourspace("srgb").raw().toBuffer({resolveWithObject:true});
 if(info.channels!==3)throw Error("expected RGB");
 return {w:info.width,h:info.height,channels:3,pix:data};
}
export async function render(doc){
 if(!doc.signal.length||doc.signal.length>100||!Number.isInteger(doc.config.hscale)||doc.config.hscale<1||doc.config.hscale>6)throw Error("unsupported document");
 for(const s of doc.signal){
  if(!/^[A-Za-z0-9_.:\[\]?\-]{1,100}$/.test(s.name)||!/^[x.01=]{1,256}$/.test(s.wave)||!s.data.every(v=>/^[0-9A-F?]{1,32}$/.test(v)))throw Error("unsupported source characters");
 }
 const tree=WaveDrom.renderAny(0,structuredClone(doc),WaveDrom.waveSkin,false,false);
 return raster(Buffer.from(WaveDrom.onml.stringify(tree)));
}
// Raster coordinates are aligned at the waveform origin, not the left canvas edge.
// For the default skin the final grid line has a 20px right margin at native size.
function originOf(p,l){return p.w-l.cycles*l.cellWidth-20;}
function rgb(p,x,y,c){return x<0||x>=p.w||y<0||y>=p.h?255:p.pix[(y*p.w+x)*3+c];}
async function recognize(p,box,blue,{blank,origin,blankOrigin}={}){
 let {x0,x1,y0,y1}=box;
 x0=Math.max(0,Math.floor(x0));x1=Math.min(p.w,Math.ceil(x1));y0=Math.max(0,Math.floor(y0));y1=Math.min(p.h,Math.ceil(y1));
 const w=x1-x0,h=y1-y0;
 if(w<1||h<1)return {text:"?",candidates:["?"],warning:"empty_crop"};
 const mask=Buffer.alloc(w*h,255);
 let minX=w,maxX=-1,minY=h,maxY=-1,leftInk=false;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const px=x+x0,py=y+y0,r=rgb(p,px,py,0),g=rgb(p,px,py,1),b=rgb(p,px,py,2);
  // Preserve antialiased intensity. Subtract a text-free rendering for bus labels.
  const v=blue?255-Math.max(0,Math.min(255,(b-r)*1.5)):
    blank?255-Math.max(0,rgb(blank,px-origin+blankOrigin,py,0)-r):Math.round((r+g+b)/3);
  mask[y*w+x]=v;
  if(v<235){minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);if(x===0)leftInk=true;}
 }
 if(maxX<0)return {text:"?",candidates:["?"],warning:"no_ink"};
 const cw=maxX-minX+1,ch=maxY-minY+1;
 const whitelist=blue?"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.:[]-":"0123456789ABCDEF";
 const hypotheses=[];
 for(const [binary,psm] of [[false,"7"],[false,"8"],[false,"13"],[true,"7"],[true,"8"]]){
  const crop=Buffer.alloc(cw*ch);
  for(let y=0;y<ch;y++)for(let x=0;x<cw;x++){
   const v=mask[(y+minY)*w+x+minX];crop[y*cw+x]=binary?(v<180?0:255):v;
  }
  const img=await sharp(crop,{raw:{width:cw,height:ch,channels:1}})
   .resize(cw*4,ch*4,{kernel:binary?"nearest":"cubic"})
   .extend({top:24,bottom:24,left:24,right:24,background:"#fff"}).png().toBuffer();
  const out=spawnSync("tesseract",["stdin","stdout","-l","eng","--psm",psm,"-c","tessedit_char_whitelist="+whitelist,"-c","load_system_dawg=0","-c","load_freq_dawg=0"],{input:img,timeout:10000,maxBuffer:1_000_000});
  if(out.status!==0)continue;
  const s=out.stdout.toString().replace(/\s/g,"");if(s&&s.length<=(blue?100:32))hypotheses.push(s);
 }
 const candidates=[...new Set(hypotheses)];if(!candidates.length)candidates.push("?");
 return {text:candidates[0],candidates,warning:leftInk&&blue?"possible_clipping":candidates[0]==="?"?"empty_ocr":null};
}
function fieldError(ref,candidate,l,field){
 const co=originOf(candidate,l),ro=l.origin;
 if(candidate.h!==ref.h||co<0)return Infinity;
 let sum=0;
 const y0=field.row*l.rowHeight,y1=y0+l.rowHeight;
 const lo=field.kind==="name"?-Math.max(ro,co):field.start*l.cellWidth;
 const hi=field.kind==="name"?0:field.end*l.cellWidth;
 for(let y=y0;y<y1;y++)for(let x=lo;x<hi;x++)for(let c=0;c<3;c++)
  sum+=Math.abs(rgb(ref,x+ro,y,c)-rgb(candidate,x+co,y,c));
 return sum;
}
async function selectText(reference,initial,l,fields){
 let code=structuredClone(initial),evaluated=0,expanded=0;const audit=[];const expansionBudget=1600;
 for(const field of fields){
  const get=d=>field.kind==="name"?d.signal[field.row].name:d.signal[field.row].data[field.index];
  const set=(d,v)=>{if(field.kind==="name")d.signal[field.row].name=v;else d.signal[field.row].data[field.index]=v;};
  let winner=get(code),best=Infinity,scores=[];
  for(const value of [...new Set([winner,...field.candidates])].slice(0,12)){
   const candidate=structuredClone(code);set(candidate,value);
   try{const image=await render(candidate),score=fieldError(reference,image,l,field);evaluated++;scores.push({value,score});
    if(score<best){winner=value;best=score;}
   }catch(e){scores.push({value,error:String(e)});}
  }
  const ocrWinner=winner,ocrScore=best;
  let expansion=null;
  if(best>0&&expanded<expansionBudget){
   expansion=await expandText(winner,field.kind,async value=>{
    const candidate=structuredClone(code);set(candidate,value);
    return fieldError(reference,await render(candidate),l,field);
   },{budget:Math.min(field.kind==="data"?320:640,expansionBudget-expanded),initialScore:best});
   expanded+=expansion.evaluated;winner=expansion.value;best=expansion.score;
  }
  set(code,winner);audit.push({...field,ocrWinner,ocrScore,selected:winner,selectedScore:best,scores,expansion});
 }
 return {code,evaluated,expanded,audit};
}
export async function invert(reference,{budget=48,textCandidates=null}={}){
 const started=performance.now();
 let geometry;
 try{geometry=dynamicGeometry(reference);}catch(e){return {status:"unsupported_layout",error:String(e)};}
 const l=geometry.layout,text=[],warnings=[],fields=[];
 // Subtract a label-free image with the same recovered geometry. No reference labels used.
 let blank=null;try{blank=await render({signal:geometry.signal.map(r=>({name:"_",wave:r.wave,data:[]})),config:{hscale:l.cellWidth*30/(40*l.rowHeight)}});}catch(e){warnings.push({reason:"blank_render_failed",error:String(e)});}
 const subtraction=blank?{blank,origin:l.origin,blankOrigin:originOf(blank,l)}:{};
 for(const [j,row] of geometry.signal.entries()){
  const y=j*l.rowHeight;
  const name=await recognize(reference,{x0:0,x1:l.origin,y0:y,y1:y+l.rowHeight},true);
  fields.push({kind:"name",row:j,candidates:[...name.candidates,...(textCandidates?.[j]?.name??[])]});
  if(name.warning)warnings.push({row:j,field:"name",reason:name.warning});
  const data=[],starts=[...row.wave].flatMap((c,i)=>c==="="?[i]:[]);
  for(const [i,k] of starts.entries()){
   const end=starts[i+1]??l.cycles;
   const val=await recognize(reference,{x0:l.origin+k*l.cellWidth+9*l.rowHeight/30,x1:l.origin+end*l.cellWidth-7*l.rowHeight/30,y0:y+6*l.rowHeight/30,y1:y+25*l.rowHeight/30},false,subtraction);
   fields.push({kind:"data",row:j,index:i,start:k,end,candidates:[...val.candidates,...(textCandidates?.[j]?.data?.[i]??[])]});
   if(val.warning)warnings.push({row:j,field:"data",index:i,reason:val.warning});
   data.push(val.text);
  }
  text.push({name:name.text,data});
 }
 let initial;
 try{initial=assemble(geometry,text);}catch(e){return {status:"unsupported_layout",error:String(e),layout:l,warnings};}
 const measure=async doc=>comparePixels(reference,await render(doc),l,{threshold:0});
 const selection=await selectText(reference,initial,l,fields);
 const result=await refine(selection.code,measure,{budget});
 return {...result,initial,selected:selection.code,textAudit:selection.audit,textEvaluated:selection.evaluated,expandedEvaluations:selection.expanded,layout:l,warnings,elapsedMs:Math.round(performance.now()-started)};
}
if(process.argv[1]&&process.argv[1].endsWith("/invert.mjs")){
 const [path,out,candidatesPath]=process.argv.slice(2);
 if(!path)throw Error("Usage: node invert.mjs INPUT.png [RESULT.json]");
 const result=await invert(await raster(readFileSync(path)),{textCandidates:candidatesPath?JSON.parse(readFileSync(candidatesPath,"utf8")):null});
 const payload=JSON.stringify(result,null,2)+"\n";
 if(out)writeFileSync(out,payload,{flag:"wx"});else console.log(payload);
 if(result.status!=="pixel_match_candidate")process.exitCode=1;
}
