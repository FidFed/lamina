// Parser, geometry, vote and interpolation checks using synthetic data only.
"use strict";
const assert=require("node:assert/strict");
const {hash,publicDigest,save}=require("./check-common.cjs");
const {parseArgs}=require("node:util");
const {values}=parseArgs({options:{out:{type:"string"}}});
require("./phantom.js");
const {inspect,render,writeTiff}=LaminaRender;
const enc=s=>new TextEncoder().encode(s);
const view=a=>new DataView(a.buffer,a.byteOffset,a.byteLength);
const rejected={};
function rejects(code,fn) {
  assert.throws(fn,e=>e.code===code && typeof e.message==="string");
  rejected[code]=(rejected[code]||0)+1;
}
async function refuses(code,fn) {
  await assert.rejects(fn,e=>e.code===code && typeof e.message==="string");
  rejected[code]=(rejected[code]||0)+1;
}
const change=(b,edit)=>{const copy=b.slice();edit(view(copy));return copy;};
function makeHeader(desc,version=1,payload=1) {
  const b=new Uint8Array(128+payload);
  const start=version===1?10:12;
  b.set([147,78,85,77,80,89,version,0,128-start,0]);
  b.set(enc(desc.padEnd(127-start," ")+"\n"),start);
  return b;
}
function coords(b,point) {
  return change(b,v=>{
    for(let i=0;i<36;i++) v.setFloat32(134+4*i,point(Math.floor(i/6),i%6),true);
  });
}
function strips(source,little=false) {
  // Three equal strips, with vectors of offsets and byte counts.
  const b=new Uint8Array(158+144),v=view(b),x=view(source);
  b[0]=b[1]=little?73:77;
  v.setUint16(2,42,little); v.setUint32(4,8,little);v.setUint16(8,10,little);
  for(let k=10;k<130;k+=12) {
    const tag=x.getUint16(k,true),type=x.getUint16(k+2,true);
    const size=tag===273||tag===279?3:1;
    const value=tag===273?134:tag===278?2:tag===279?146:x.getUint32(k+8,true);
    v.setUint16(k,tag,little);v.setUint16(k+2,type,little);v.setUint32(k+4,size,little);
    if(type===3) v.setUint16(k+8,value,little);
    else v.setUint32(k+8,value,little);
  }
  for(let j=0;j<3;j++) {
    v.setUint32(134+j*4,158+48*j,little);
    v.setUint32(146+j*4,48,little);
  }
  for(let j=0;j<36;j++) v.setFloat32(158+j*4,x.getFloat32(134+j*4,true),little);
  return b;
}
function unsignedRamp(version,kind) {
  const desc="{'shape': (192,192,192,), 'descr':'"+kind+"', 'fortran_order':False,}";
  const wide=kind.endsWith("2");
  const b=makeHeader(desc,version,(wide?2:1)*192**3);
  const row=new Uint8Array((wide?2:1)*192);
  for(let x=0;x<192;x++) {
    if(wide) view(row).setUint16(x*2,x*257+7,kind==="<u2");
    else row[x]=x;
  }
  for(let i=128;i<b.length;i+=row.length) b.set(row,i);
  return b;
}
function mock(votes) {
  let at=0;
  return data=>{
    assert.ok(data instanceof Uint8Array && data.length===128**3);
    const k=votes[at++], edge={normal_zyx:[0,0,1],score:.001,near_vertical_axis:false,abstain:false};
    if(k==="r") {edge.normal_zyx=[0,0,-1];edge.score=-.001;}
    if(k==="w") edge.score=.000999;
    if(k==="a") edge.abstain=true;
    if(k==="i") edge.normal_zyx=[1,0,0];
    if(k==="t") {edge.normal_zyx=[Math.sqrt(.75),0,.5];edge.near_vertical_axis=true;}
    return {edge};
  };
}
async function main() {
  const p=laminaPhantom("weak");
  const inspectBad=(code,obj)=>rejects(code,()=>inspect({...p,...obj}));
  inspectBad("scan",{scan:new Int8Array(5)});
  inspectBad("scan",{scan:new Uint8Array()});
  inspectBad("scan",{scan:new Uint8Array(new SharedArrayBuffer(128))});
  inspectBad("npy",{scan:p.scan.subarray(0,-1)});
  inspectBad("npy",{scan:p.scan.subarray(0,8)});
  for(const [index,value] of [[0,0],[6,4],[7,1],[9,255],[127,65]]) {
    inspectBad("npy",{scan:change(p.scan.subarray(0,256),v=>v.setUint8(index,value))});
  }
  const dict="{'descr':'|u1','shape':(192,192,192),'fortran_order':False}";
  for(const desc of [dict.replace("False","True"),dict.replace("|u1","<f4"),
                    dict.replace("|u1","|O"),dict.replace("'shape'","'descr'"),
                    dict.replace("192,192,192","1,192"),dict.replace("192","-1"),
                    dict.replace("192","2**7"),dict.replace("192","1e4"),dict+"extra"]) {
    inspectBad("npy",{scan:makeHeader(desc)});
  }
  for(const shape of ["127,192,192","999999999,999999999,999999999","257,512,512"]) {
    inspectBad("size",{scan:makeHeader(dict.replace("192,192,192",shape))});
  }
  for(const um of [Infinity,NaN,null,1,"9",10.51]) inspectBad("spacing",{um});
  for(const pitch of [0,1.2,129,NaN,"16"]) inspectBad("pitch",{pitch});
  inspectBad("size",{pitch:103});
  for(const meta of [null,enc("{"),enc('{"scale":[0,1]}'),enc('{"scale":[1]}'),
                    enc('{"scale":[1e400,1]}'),enc('{"scale":[true,true]}')]) inspectBad("meta",{meta});
  for(const meta of ['{"scale":[.1,.2]}'.replaceAll(".","0."),'{"scale":[0.033,0.033]}']) {
    inspectBad("pitch",{meta:enc(meta)});
  }
  inspectBad("size",{meta:new Uint8Array(65537)});
  inspectBad("size",{x:new Uint8Array(2097153)});
  inspectBad("tiff",{z:null});
  inspectBad("tiff",{y:p.y.subarray(0,-1)});
  inspectBad("tiff",{x:p.x.subarray(0,12)});
  const tiffBad=(code,fn)=>inspectBad(code,{x:change(p.x,fn)});
  tiffBad("tiff",v=>v.setUint8(0,1));
  tiffBad("tiff",v=>v.setUint16(2,43,true));
  tiffBad("tiff",v=>v.setUint32(4,4294967290,true));
  tiffBad("tiff",v=>v.setUint16(8,65535,true));
  tiffBad("tiff",v=>v.setUint32(130,8,true));
  tiffBad("tiff",v=>v.setUint16(22,256,true));
  tiffBad("tiff",v=>v.setUint16(22,324,true));
  tiffBad("tiff",v=>v.setUint16(12,5,true));
  tiffBad("size",v=>v.setUint32(18,4294967295,true));
  tiffBad("tiff",v=>v.setUint32(14,4294967295,true));
  for(const [i,u] of [[0,1],[2,16],[3,5],[4,0],[5,8],[5,4294967290],[6,0],[7,99],[8,2],[9,1]]) {
    tiffBad("tiff",v=>v.setUint32(18+12*i,u,true));
  }
  for(const u of [-1,NaN,Infinity,192]) tiffBad("geometry",v=>v.setFloat32(134,u,true));
  for(const [p0,u] of [[134,8],[138,158],[146,47],[150,0]]) {
    inspectBad("tiff",{x:change(strips(p.x),v=>v.setUint32(p0,u,false))});
  }
  const explicit={...p,meta:undefined,pitch:16,x:coords(p.x,()=>95.5),scan:unsignedRamp(1,"|u1")};
  assert.equal(inspect(explicit).width,80);
  const keep=()=>mock("kkkkkkkkk");
  await refuses("engine",()=>render(explicit,null));
  await refuses("engine",()=>render(explicit,()=>({edge:null})));
  await refuses("engine",()=>render(explicit,()=>({edge:{normal_zyx:[1,1,1],score:.1,abstain:false,near_vertical_axis:false}})));
  await refuses("geometry",()=>render({...explicit,y:coords(p.y,()=>85)},keep()));
  await refuses("geometry",()=>render({...explicit,y:coords(p.y,(_,j)=>j%2?70:120)},keep()));
  await refuses("coverage",()=>render({...explicit,y:coords(p.y,(_,j)=>j===0?0:45.5+20*j)},keep()));
  rejects("size",()=>writeTiff(new Uint8Array(1),513,1));
  rejects("tiff",()=>writeTiff(new Uint8Array(1),2,1));
  rejects("tiff",()=>writeTiff(new Float32Array(2),2,1));

  const controls=[
    ["tkkkrwaia","keep","ok"],["kkkkrrwia","abstain","mixed_votes"],
    ["kkkkwiawa","abstain","insufficient_votes"],["rrrrrkkkk","abstain","mixed_votes"],
    ["rrrrrrrrk","reverse","ok"]
  ];
  for(const [bits,decision,status] of controls) {
    const {report:r,layers}=await render(explicit,mock(bits));
    assert.equal(r.decision,decision);assert.equal(r.status,status);
    if(bits[0]==="t") {
      assert.equal(r.samples[0].vote,"keep");
      assert.equal(r.samples[0].near_vertical_axis,true);
      assert.equal(r.samples[7].status,"inconsistent_axes");
    }
    if(layers) {
      assert.ok(layers[8].every(x=>x===96));
      assert.ok(layers[decision==="keep"?7:9].every(x=>x===94));
      assert.ok(layers[decision==="keep"?9:7].every(x=>x===96));
    } else assert.equal(r.decision,"abstain");
  }
  const flat=await render({...explicit,x:coords(p.x,()=>12)},keep());
  assert.ok(flat.report.samples.every(x=>x.status==="outside_scan") && flat.tiffs===null);
  const duplicate=await render({...explicit,y:coords(p.y,(_,j)=>95+.1*j),z:coords(p.z,i=>95+.1*i)},keep());
  assert.equal(duplicate.report.samples.filter(r=>r.status==="duplicate_crop").length,8);
  assert.equal(duplicate.layers,null);
  const constant=await render({...explicit,scan:explicit.scan.slice().fill(21,128)},()=>{throw Error();});
  assert.ok(constant.report.samples.every(s=>s.status==="constant_ct") && constant.tiffs===null);

  const small=await render(explicit,keep());
  const le={...explicit,scan:unsignedRamp(2,"<u2"),x:strips(explicit.x,true)};
  const big={...explicit,scan:unsignedRamp(3,">u2"),x:strips(explicit.x),y:strips(p.y),z:strips(p.z)};
  const little=await render(le,keep());
  // Offset views, private snapshots and endian conversion.
  const tmp=new Uint8Array(big.scan.length+5);
  tmp.set(big.scan,3);big.scan=tmp.subarray(3,3+big.scan.length);
  const large=await render(big,keep(),({stage,done})=>{if(stage==="vote"&&done===1) big.scan.fill(0);});
  assert.deepEqual(little.report,large.report);
  assert.deepEqual(little.tiffs,large.tiffs);
  assert.deepEqual(little.report.samples,small.report.samples);
  assert.equal(little.info.dtype,"uint16");
  assert.ok(little.layers[8].every(x=>x===24550));
  assert.equal(hash(little.tiffs[8]),large.report.tiff_sha256["08.tif"]);
  save(values.out,{node:process.version,render_sha256:publicDigest(),invalid_or_unsupported:rejected,
                   rejections:Object.values(rejected).reduce((a,b)=>a+b),ballot_cases:controls.length,
                   byte_orders:2,strip_layouts:2,npy_versions:[1,2,3],nearest_even:true,private_snapshots:true});
}
main().catch(e=>{console.error(e.message,e.stack?.split("\n").find(t=>t.includes("check-inputs.cjs")));process.exitCode=1;});
