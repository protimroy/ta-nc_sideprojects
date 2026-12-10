// Node 22, WaveDrom 3.11.0, sharp 0.34.1, Tesseract 5+ with eng.
import { readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { performance } from "node:perf_hooks";
import WaveDrom from "wavedrom";
import sharp from "sharp";
import { dynamicGeometry } from "./dynamic_geometry.mjs";
import { comparePixels } from "./pixel_verify.mjs";
import { assemble, refine } from "./inversion_core.mjs";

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
async function recognize(p,box,blue){
 let {x0,x1,y0,y1}=box;
 x0=Math.max(0,Math.floor(x0));x1=Math.min(p.w,Math.ceil(x1));y0=Math.max(0,Math.floor(y0));y1=Math.min(p.h,Math.ceil(y1));
 let w=x1-x0,h=y1-y0;if(w<1||h<1)return {text:"?",warning:"empty_crop"};
 let mask=Buffer.alloc(w*h,255),ink=0,leftInk=false;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const i=((y+y0)*p.w+x+x0)*3,r=p.pix[i],g=p.pix[i+1],b=p.pix[i+2];
  const value=blue?b-r>50:r<150&&g<150&&b<150;
  if(value){mask[y*w+x]=0;ink++;if(x===0)leftInk=true;}
 }
 if(!ink)return {text:"?",warning:"no_ink"};
 const img=await sharp(mask,{raw:{width:w,height:h,channels:1}}).resize(w*4,h*4,{kernel:"nearest"}).extend({top:20,bottom:20,left:20,right:20,background:"#fff"}).png().toBuffer();
 const whitelist=blue?"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.:[]-":"0123456789ABCDEF";
 const out=spawnSync("tesseract",["stdin","stdout","-l","eng","--psm","7","-c","tessedit_char_whitelist="+whitelist,"-c","load_system_dawg=0","-c","load_freq_dawg=0"],{input:img,timeout:10000,maxBuffer:1_000_000});
 if(out.status!==0)return {text:"?",warning:"ocr_failed"};
 const text=out.stdout.toString().replace(/\s/g,"");
 return {text:text||"?",warning:leftInk&&blue?"possible_clipping":text?null:"empty_ocr"};
}
export async function invert(reference,{budget=48}={}){
 const started=performance.now();
 let geometry;
 try{geometry=dynamicGeometry(reference);}catch(e){return {status:"unsupported_layout",error:String(e)};}
 const l=geometry.layout,text=[],warnings=[];
 for(const [j,row] of geometry.signal.entries()){
  const y=j*l.rowHeight;
  const name=await recognize(reference,{x0:0,x1:l.origin,y0:y,y1:y+l.rowHeight},true);
  if(name.warning)warnings.push({row:j,field:"name",reason:name.warning});
  const data=[],starts=[...row.wave].flatMap((c,i)=>c==="="?[i]:[]);
  for(const [i,k] of starts.entries()){
   const end=starts[i+1]??l.cycles;
   const val=await recognize(reference,{x0:l.origin+k*l.cellWidth+9*l.rowHeight/30,x1:l.origin+end*l.cellWidth-7*l.rowHeight/30,y0:y+9*l.rowHeight/30,y1:y+22*l.rowHeight/30},false);
   if(val.warning)warnings.push({row:j,field:"data",index:i,reason:val.warning});
   data.push(val.text);
  }
  text.push({name:name.text,data});
 }
 let initial;
 try{initial=assemble(geometry,text);}catch(e){return {status:"unsupported_layout",error:String(e),layout:l,warnings};}
 const measure=async doc=>comparePixels(reference,await render(doc),l,{threshold:0});
 const result=await refine(initial,measure,{budget});
 return {...result,initial,layout:l,warnings,elapsedMs:Math.round(performance.now()-started)};
}
if(process.argv[1]&&process.argv[1].endsWith("/invert.mjs")){
 const [path,out]=process.argv.slice(2);
 if(!path)throw Error("Usage: node invert.mjs INPUT.png [RESULT.json]");
 const result=await invert(await raster(readFileSync(path)));
 const payload=JSON.stringify(result,null,2)+"\n";
 if(out)writeFileSync(out,payload,{flag:"wx"});else console.log(payload);
 if(result.status!=="pixel_match_candidate")process.exitCode=1;
}
