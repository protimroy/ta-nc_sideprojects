// Seeded independent stylized raster fixture, not WaveDrom renderer output.
export function fixture(seed){
 let state=seed>>>0;const rng=n=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return (state>>>8)%n};
 const cycles=6+rng(43),rows=2+rng(18),origin=40+rng(161),margin=5+rng(35),sx=1+rng(3),sy=1+rng(2),w=origin+cycles*40+margin,h=rows*30;
 const pix=new Uint8Array(w*h*3).fill(255),put=(x,y,c)=>{if(x>=0&&x<w&&y>=0&&y<h)pix.fill(c,(y*w+x)*3,(y*w+x)*3+3)};
 const line=(x0,y0,x1,y1,c)=>{let n=Math.max(Math.abs(x1-x0),Math.abs(y1-y0));for(let i=0;i<=n;i++)put(Math.round(x0+(x1-x0)*i/(n||1)),Math.round(y0+(y1-y0)*i/(n||1)),c)};
 for(let k=0;k<=cycles;k++)for(let y=0;y<h;y++)if(y%4!==3)put(origin+k*40,y,195);
 const expected=[];
 for(let j=0;j<rows;j++){let y=j*30,bus=rng(3)===0,prev="x",wave="x";for(let k=0;k<cycles;k++){let x=origin+k*40,s=k===0?"x":bus?(k===1||rng(3)>0?"=":"."):(k===1?String(rng(2)):rng(3)===0?String(1-Number(prev)):".");if(k>0)wave+=s;let actual=s==="."?prev:s;if(actual==="x"||actual==="="){line(x,y+5,x+40,y+5,0);line(x,y+25,x+40,y+25,0);if(actual==="="&&s==="="){line(x,y+5,x+6,y+15,0);line(x+6,y+15,x,y+25,0);line(x+6,y+15,x+12,y+5,0);line(x+6,y+15,x+12,y+25,0);}if(actual==="=")for(let t=18;t<25;t+=3)line(x+t,y+12,x+t,y+18,0);}
 else line(x+10,y+(actual==="1"?5:25),x+40,y+(actual==="1"?5:25),0);prev=actual;}expected.push(wave);}
 const W=w*sx,H=h*sy,p=new Uint8Array(W*H*3);for(let y=0;y<H;y++)for(let x=0;x<W;x++){const i=(Math.floor(y/sy)*w+Math.floor(x/sx))*3;p.set(pix.subarray(i,i+3),(y*W+x)*3)}
 return {p:{w:W,h:H,channels:3,pix:p},expected,layout:{origin:origin*sx,cellWidth:40*sx,cycles,rowHeight:30*sy,rows}};
}
