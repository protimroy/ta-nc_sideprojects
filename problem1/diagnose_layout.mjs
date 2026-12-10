import { render, invert } from "./invert.mjs";
import { inferLayout, dynamicGeometry } from "./dynamic_geometry.mjs";
import sharp from "sharp";
const doc={signal:[{name:"clk_0",wave:"x01.0.1.",data:[]},{name:"bus_1",wave:"x=.=..=.",data:["B8","3F","19"]}],config:{hscale:1}};
const p=await render(doc);
const cols=Array.from({length:p.w},(_,x)=>{let gray=0,dark=0;for(let y=0;y<p.h;y++){const i=(y*p.w+x)*3,v=p.pix[i];if(v===p.pix[i+1]&&v===p.pix[i+2]){gray+=+(v>=100&&v<250);dark+=+(v<100)}}return {x,gray,dark}});
const rows=Array.from({length:p.h},(_,y)=>{let dark=0,gray=0;for(let x=0;x<p.w;x++){const i=(y*p.w+x)*3,v=p.pix[i];if(v===p.pix[i+1]&&v===p.pix[i+2]){gray+=+(v>=100&&v<250);dark+=+(v<100)}}return {y,dark,gray}});
console.log("DIAGNOSTIC",JSON.stringify({dimensions:[p.w,p.h],topCols:cols.sort((a,b)=>b.gray-a.gray).slice(0,35),rows}));
try{console.log("LAYOUT",JSON.stringify(inferLayout(p)));console.log("GEOMETRY",JSON.stringify(dynamicGeometry(p)));}catch(e){console.log("LAYOUT_ERROR",String(e))}
const out=await invert(p);console.log("INVERT",JSON.stringify(out));
await sharp(p.pix,{raw:{width:p.w,height:p.h,channels:3}}).png().toFile("diagnostic.png");
