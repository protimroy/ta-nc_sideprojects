import { readFileSync,writeFileSync } from "node:fs";
import WaveDrom from "wavedrom";
import sharp from "sharp";
import { invert,render } from "./invert.mjs";
const [input,output,preview]=process.argv.slice(2);
const {data,info}=await sharp(readFileSync(input),{limitInputPixels:16000000}).flatten({background:"#fff"}).removeAlpha().toColourspace("srgb").raw().toBuffer({resolveWithObject:true});
if(info.channels!==3)throw Error("expected RGB");
const result=await invert({w:info.width,h:info.height,channels:3,pix:data});
if(result.code){
 const p=await render(result.code);
 await sharp(p.pix,{raw:{width:p.w,height:p.h,channels:3}}).png().toFile(preview);
}
writeFileSync(output,JSON.stringify({status:result.status,code:result.code,verification:result.verification,elapsedMs:result.elapsedMs,warnings:result.warnings,error:result.error},null,2));
