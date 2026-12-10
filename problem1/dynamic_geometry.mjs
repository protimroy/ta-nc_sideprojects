// Infer regular grid and rail geometry from RGB/RGBA pixels; constrained legacy style.
export function inferLayout(p){
 if(![3,4].includes(p.channels))throw Error("unsupported channels");
 const at=(x,y)=>{let i=(y*p.w+x)*p.channels;return p.channels===4&&p.pix[i+3]<100?255:p.pix[i]===p.pix[i+1]&&p.pix[i]===p.pix[i+2]?p.pix[i]:255};
 const group=(flags)=>{let out=[];for(let i=0;i<flags.length;i++){if(flags[i]&&(i===0||!flags[i-1]))out.push([i,i]);else if(flags[i])out[out.length-1][1]=i;}return out};
 const gray=Array.from({length:p.w},(_,x)=>{let n=0;for(let y=0;y<p.h;y++){let v=at(x,y);n+=+(v>=100&&v<250)}return n});
 const max=Math.max(...gray);if(max<3)throw Error("grid absent");
 const peaks=group(gray.map(v=>v>=max*.55)).map(a=>a[0]);
 let best=[];
 for(let a=0;a<peaks.length;a++)for(let b=a+1;b<peaks.length;b++){
  const pitch=peaks[b]-peaks[a];if(pitch<20||pitch>240)continue;
  const set=new Set(peaks);let chain=[peaks[a]];for(let x=peaks[a]+pitch;set.has(x);x+=pitch)chain.push(x);
  if(chain.length>best.length)best=chain;
 }
 if(best.length<4)throw Error("regular grid not found");
 const origin=best[0],cellWidth=best[1]-origin,cycles=best.length-1;
 const left=origin+Math.ceil(cellWidth*.3),right=origin+Math.floor(cellWidth*.7);
 const rails=group(Array.from({length:p.h},(_,y)=>{let d=0;for(let x=left;x<right;x++)d+=+(at(x,y)<100);return d>=(right-left)*.75})).map(a=>a[0]);
 if(rails.length<2||rails.length%2)throw Error("row rails missing");
 const rows=rails.length/2,rowHeight=p.h/rows;
 if(!Number.isInteger(rowHeight)||rowHeight<15||rowHeight>180||rails.some((y,i)=>Math.abs(y-(Math.floor(i/2)*rowHeight+(i%2?25:5)*rowHeight/30))>1))throw Error("irregular row geometry");
 return {origin,cellWidth,cycles,rowHeight,rows};
}
export function dynamicGeometry(p,layout=inferLayout(p)){
 const {origin,cellWidth,cycles,rowHeight,rows}=layout;
 const dark=(j,k,dx,dy)=>{let x=origin+k*cellWidth+Math.floor(dx*cellWidth/40),y=j*rowHeight+Math.floor(dy*rowHeight/30);if(x<0||x>=p.w||y<0||y>=p.h)return false;let i=(y*p.w+x)*p.channels;return p.pix[i]<100&&p.pix[i+1]<100&&p.pix[i+2]<100&&(p.channels===3||p.pix[i+3]>100)};
 return {layout,signal:Array.from({length:rows},(_,j)=>{
  let wave="",prev=null,active=false;
  for(let k=0;k<cycles;k++){
   let t=0,b=0,up=0,down=0;for(let dx=12;dx<29;dx++){t+=+dark(j,k,dx,5);b+=+dark(j,k,dx,25)}
   if(k>0)for(let dx=-5;dx<12;dx++){for(let dy=7;dy<11;dy++)up+=+dark(j,k,dx,dy);for(let dy=21;dy<25;dy++)down+=+dark(j,k,dx,dy)}
   const boundary=up>=3&&down>=3;let s;
   if(t>12&&b>12){if(boundary||active){s="=";active=true}else s="x"}
   else if(t>12&&b<5)s="1";else if(b>12&&t<5)s="0";else throw Error("uncertain rail "+j+":"+k);
   wave+=s==="="?((prev!=="="||boundary)?"=":"."):(s===prev?".":s);prev=s;
  }
  return {name:"row_"+j,wave,data:[]}
 })};
}
