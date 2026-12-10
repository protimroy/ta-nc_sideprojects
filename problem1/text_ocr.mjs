// Renderer-specific supervised glyph template OCR. No external dependencies.
export function textOCR(){
 const mask=(p,x,y,blue)=>{if(x<0||x>=p.w||y<0||y>=p.h)return false;let i=(y*p.w+x)*p.channels,r=p.pix[i],g=p.pix[i+1],b=p.pix[i+2];return blue?b-r>65:r<120&&g<120&&b<120};
 function glyph(p,x0,x1,y0,y1,blue){
  let pts=[];for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)if(mask(p,x,y,blue))pts.push([x,y]);
  if(!pts.length)return null;
  let a=Math.min(...pts.map(v=>v[0])),b=Math.max(...pts.map(v=>v[0])),c=Math.min(...pts.map(v=>v[1])),d=Math.max(...pts.map(v=>v[1]));
  const w=b-a+1,h=d-c+1;let bitmap=Array.from({length:144},(_,i)=>+mask(p,a+Math.floor((i%12+.5)*w/12),c+Math.floor((Math.floor(i/12)+.5)*h/12),blue));
  return {bitmap,w,h,top:c-y0};
 }
 function nameSlots(p,l,j){
  const pitch=8.8,end=l.origin-10,y=j*l.rowHeight,slots=[];
  for(let k=0;end-k*pitch>0;k++){
   let right=Math.round(end-k*pitch),left=Math.round(end-(k+1)*pitch);
   let g=glyph(p,Math.max(0,left),right,y+7,y+26,true);
   slots.push({g,clipped:left<0});
  }
  while(slots.length&&!slots[slots.length-1].g)slots.pop();return slots.reverse();
 }
 function busSlots(p,l,j,wave){
  let starts=[...wave].flatMap((c,i)=>c==="="?[i]:[]);return starts.map((k,i)=>{
   let x=l.origin+k*l.cellWidth,end=l.origin+(starts[i+1]??wave.length)*l.cellWidth,y=j*l.rowHeight;
   let x0=x+9,x1=end-7,y0=y+9,y1=y+22;
   let runs=[];for(let xx=x0;xx<x1;xx++){let hit=false;for(let yy=y0;yy<y1;yy++)if(mask(p,xx,yy,false)){hit=true;break;}if(hit){if(runs.length&&runs[runs.length-1][1]===xx)runs[runs.length-1][1]=xx+1;else runs.push([xx,xx+1]);}}
   return runs.map(([a,b])=>glyph(p,a,b,y0,y1,false)).filter(Boolean);
  })
 }
 const train=(bank,gs,chars)=>{if(gs.length!==chars.length||gs.some(x=>!x))return false;for(let i=0;i<gs.length;i++){let ch=chars[i];(bank[ch]??=[]).push(gs[i]);}return true;};
 const classify=(bank,g)=>{if(!g)return "?";let best={ch:"?",d:Infinity},second=Infinity;for(let [ch,examples] of Object.entries(bank)){let d=Math.min(...examples.map(v=>{let diff=0;for(let i=0;i<144;i++)diff+=+(v.bitmap[i]!==g.bitmap[i]);return diff+3*Math.abs(v.w-g.w)+3*Math.abs(v.h-g.h)+2*Math.abs(v.top-g.top)}));if(d<best.d){second=best.d;best={ch,d};}else if(d<second)second=d;}return best.d>55||second-best.d<2?"?":best.ch;};
 return {nameSlots,busSlots,train,classify};
}
