/* Deterministic two-sided fibre phantom. Not based on a real papyrus. */
'use strict';
const EDGE = 128, PIXELS = EDGE * EDGE, COUNT = PIXELS * EDGE;
const SIN = new Float64Array(4096);
for (let i=0;i<4096;i++) SIN[i]=Math.sin(i*Math.PI/2048);
const pulse = a=>SIN[(Math.floor(a*4096)) & 4095];

function phantom(mode) {
  const x = new Uint8Array(COUNT);
  let seed=36501;
  const noise=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296-.5};
  for(let z=0,j=0;z<EDGE;z++)for(let y=0;y<EDGE;y++){
    const zz=z-63.5,yy=y-63.5;
    const base=0.335*yy-0.155*zz+3.1*pulse(yy/148+0.12)+1.8*pulse(zz/104-0.04)+.9*pulse(yy/87+zz/60);
    const warp=.36*pulse(zz/16+yy/49);
    for(let i=0;i<EDGE;i++,j++){
      const depth=i-63.5, t=depth+base+.38*pulse(zz/45-depth/40+yy/98);
      const u=.25+t/24.1+.024*pulse(t/40+yy/64);
      const s=pulse(u),c=pulse(u+.25);
      const fibresZ=.77*pulse((z+warp)/8+t/83)+.3*pulse(z/4.7-t/39+y/91);
      const fibresY=.78*pulse((y+warp)/8.6-t/52)+.23*pulse(y/4.3+t/40-z/64);
      const f=mode==='weak' ? 0 : 1;
      const val=121+56*s+f*(18*(1+c)*fibresZ+19*(1-c)*fibresY)
           +4*pulse(t/4.2+yy/29)+ (noise()+noise()+noise())*14;
      x[mode==='flip'?j+127-2*i:j]=Math.max(0,Math.min(255,Math.round(val)));
    }
  }
  return x;
}

function readVoxels(buffer,filename) {
  const bytes=new Uint8Array(buffer);
  if (!/\.npy$/i.test(filename)){
    if (!/\.(u8|raw|bin)$/i.test(filename) || bytes.byteLength!==COUNT)
      throw Error('shape');
    return {cube:bytes,format:'uint8 / RAW'};
  }
  const bad=()=>{throw Error('npy')};
  if(bytes.length<10 || ![0x93,0x4e,0x55,0x4d,0x50,0x59].every((v,i)=>bytes[i]===v))bad();
  const version=bytes[6],dv=new DataView(buffer);
  if(version<1||version>3||bytes[7]!==0||bytes.length<12)bad();
  const offset=version===1?10:12;
  const n=version===1?dv.getUint16(8,true):dv.getUint32(8,true);
  if(n<36||n>65536||offset+n>=bytes.length)bad();
  const header=new TextDecoder('utf-8',{fatal:true}).decode(bytes.slice(offset,offset+n)).trim();
  if(header[0]!=='{'||header.at(-1)!=='}')bad();
  let check=header.slice(1,-1);
  const fields=[
    /['"]descr['"]\s*:\s*['"]([<>=|]?u[12])['"]/,
    /['"]fortran_order['"]\s*:\s*False/,
    /['"]shape['"]\s*:\s*\(\s*128\s*,\s*128\s*,\s*128\s*,?\s*\)/
  ];
  const dt=check.match(fields[0])?.[1];
  for(const re of fields){if(!re.test(check))bad();check=check.replace(re,'x')}
  if(!/^\s*x\s*,\s*x\s*,\s*x\s*,?\s*$/.test(check))bad();
  const begin=offset+n; const nbyte=Number(dt.at(-1));
  if(begin+nbyte*COUNT!==bytes.length)bad();
  if(nbyte===1)return {cube:bytes.subarray(begin),format:'uint8 / NPY'};
  if(!/^[<>]u2$/.test(dt))bad();
  const cube=new Uint8Array(COUNT);
  for(let j=0;j<COUNT;j++)cube[j]=Math.round(dv.getUint16(begin+j*2,dt[0]==='<')/257);
  return {cube,format:'uint16 ÷ 257 / NPY'};
}
