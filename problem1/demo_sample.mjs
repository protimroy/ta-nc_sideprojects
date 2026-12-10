import sharp from "sharp";
import {render} from "./invert.mjs";
const p=await render({signal:[{name:"clk_0",wave:"x01.0.1.",data:[]},{name:"bus_1",wave:"x=.=..=.",data:["B8","3F","19"]}],config:{hscale:1}});
process.stdout.write(await sharp(p.pix,{raw:{width:p.w,height:p.h,channels:3}}).png().toBuffer());
