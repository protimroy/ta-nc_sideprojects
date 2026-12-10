// Aligned same-renderer RGB/RGBA comparison. Localize changes rather than trusting a global score.
export function comparePixels(a,b,layout,{threshold=16,background=255}={}){
 if(a.w!==b.w||a.h!==b.h) return {comparable:false,reason:"dimension mismatch",a:[a.w,a.h],b:[b.w,b.h]};
 const {origin,cellWidth,cycles,rowHeight,rows}=layout;
 if(!Number.isInteger(rows)||!Number.isInteger(cycles)||rows<1||cycles<1||origin<0||origin+cellWidth*cycles>a.w||rowHeight*rows>a.h)throw Error("invalid region geometry");
 if(![3,4].includes(a.channels)||![3,4].includes(b.channels))throw Error("RGB/RGBA required");
 function metric(x0,y0,x1,y1){
  let pixels=0,changed=0,abs=0,fgUnion=0,fgIntersection=0,fgChanged=0;
  for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
   const i=(y*a.w+x)*a.channels,j=(y*b.w+x)*b.channels;
   let delta=0,fgA=0,fgB=0;
   for(let c=0;c<3;c++){
    let aa=a.channels===4?a.pix[i+3]/255:1,ba=b.channels===4?b.pix[j+3]/255:1;
    let av=Math.round(a.pix[i+c]*aa+background*(1-aa)),bv=Math.round(b.pix[j+c]*ba+background*(1-ba));
    delta=Math.max(delta,Math.abs(av-bv));abs+=Math.abs(av-bv);fgA=Math.max(fgA,Math.abs(background-av));fgB=Math.max(fgB,Math.abs(background-bv));
   }
   pixels++;changed+=+(delta>threshold);
   let fa=fgA>threshold,fb=fgB>threshold;
   fgUnion+=+(fa||fb);fgIntersection+=+(fa&&fb);fgChanged+=+((fa||fb)&&delta>threshold);
  }
  return {pixels,changed,changedFraction:changed/pixels,mae:abs/(3*pixels),foregroundIoU:fgUnion?fgIntersection/fgUnion:1,foregroundChangedFraction:fgUnion?fgChanged/fgUnion:0};
 }
 const full=metric(0,0,a.w,a.h), regions=[];
 for(let row=0;row<rows;row++){
  let y0=row*rowHeight,y1=y0+rowHeight;
  if(origin>0){let r=metric(0,y0,origin,y1);if(r.changed)regions.push({type:"name",row,...r});}
  for(let cycle=0;cycle<cycles;cycle++){let x0=origin+cycle*cellWidth,x1=x0+cellWidth;let r=metric(x0,y0,x1,y1);if(r.changed)regions.push({type:"wave-cell",row,cycle,...r});}
 }
 return {comparable:true,threshold,full,exact:full.mae===0,withinThreshold:full.changed===0,regions:regions.sort((a,b)=>b.foregroundChangedFraction-a.foregroundChangedFraction)};
}
