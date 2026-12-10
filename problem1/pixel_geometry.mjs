// Fixed legacy WaveDrom style; uses VLM names, bus labels and row count.
export function decodeGeometry(p,doc=null){
 const W=40,H=30,N=40,origin=p.w-20-W*N;
 if(origin<5||p.h%H!==0||(doc&&p.h!==doc.signal.length*H)||![3,4].includes(p.channels))throw Error("unsupported layout");
 const dark=(x,y)=>{let i=(y*p.w+x)*p.channels;return p.pix[i]<100&&p.pix[i+1]<100&&p.pix[i+2]<100&&(p.channels===3||p.pix[i+3]>100)};
 const geometryOnly=doc===null;
 if(geometryOnly)doc={signal:Array.from({length:p.h/H},(_,j)=>({name:`row_${j}`,wave:'',data:[]})),config:{hscale:1}};
 return {...doc,signal:doc.signal.map((row,j)=>{
  let wave="",prev=null,bus=row.wave.includes("="),active=false;
  for(let k=0;k<N;k++){
   let x=origin+k*W,y=j*H,t=0,b=0,up=0,down=0;
   for(let dx=12;dx<29;dx++){t+=+dark(x+dx,y+5);b+=+dark(x+dx,y+25)}
   if(k>0)for(let dx=-5;dx<12;dx++){
    for(let dy=7;dy<11;dy++)up+=+dark(x+dx,y+dy);
    for(let dy=21;dy<25;dy++)down+=+dark(x+dx,y+dy);
   }
   const boundary=up>=3&&down>=3;
   let s;
   if(t>12&&b>12){if((bus||geometryOnly)&&(boundary||active)){s="=";active=true;}else s="x";}
   else if(t>12&&b<5)s="1";
   else if(b>12&&t<5)s="0";
   else throw Error("uncertain rail "+j+":"+k+" "+t+","+b);
   wave+=s==="="?((prev!=="="||boundary)?"=":"."):(s===prev?".":s);
   prev=s;
  }
  if(!geometryOnly&&bus&&[...wave].filter(x=>x==="=").length!==row.data.length)throw Error("bus label count mismatch "+row.name);
  return {...row,wave}
 })}
}
