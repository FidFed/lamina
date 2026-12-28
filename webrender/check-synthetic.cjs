"use strict";
const {hash,load,evaluator,publicDigest,stats,compare,save}=require("./check-common.cjs");
const {execFileSync}=require("node:child_process");
const {parseArgs}=require("node:util");
const assert=require("node:assert/strict");
const path=require("node:path");
require("./phantom.js");
const {values}=parseArgs({options:{python:{type:"string"},out:{type:"string"}}});

function reference(p) {
  const data=[p.scan,p.x,p.y,p.z,p.meta];
  const line=JSON.stringify({lengths:data.map(b=>b.byteLength),um:p.um})+"\n";
  const input=Buffer.concat([Buffer.from(line),...data]);
  return JSON.parse(execFileSync(values.python,["-I","-B",path.resolve(__dirname,"reference.py")],
    {input,windowsHide:true,timeout:180000}));
}
async function main() {
  const judge=await evaluator();
  const summary=stats(),runs=[];
  let first;
  for(const [mode,cells,pitch,uint16] of [
    ["demo",5,20,false],["flip",5,20,false],["weak",5,20,false],
    ["demo",7,16,true],["flip",8,16,true]
  ]) {
    const input=laminaPhantom(mode,{cells,pitch,uint16});
    const shape=LaminaRender.inspect(input);
    assert.equal(shape.pitch,pitch);
    assert.equal(shape.width,cells*pitch);assert.equal(shape.height,shape.width);
    assert.deepEqual(shape.vertices,[cells+1,cells+1]);
    assert.equal(shape.dtype,uint16?"uint16":"uint8");
    const events=[];
    const before=hash(input.scan);
    const result=await LaminaRender.render(input,judge,e=>events.push(e));
    assert.deepEqual(result.info,shape);
    assert.equal(hash(input.scan),before);
    const r=result.report;
    assert.equal(r.decision,{demo:"keep",flip:"reverse",weak:"abstain"}[mode]);
    assert.equal(events.length,result.layers?26:9);
    for(let i=0;i<events.length;i++) {
      assert.deepEqual(events[i],i<9?{stage:"vote",done:i+1,total:9}:{stage:"layer",done:i-8,total:17});
    }
    if(result.layers) {
      assert.equal(result.layers.length,17);
      assert.equal(new Set(result.tiffs.map(hash)).size,17);
      for(let i=0;i<17;i++) {
        const layer=result.layers[i];
        assert.ok(layer instanceof (uint16?Uint16Array:Uint8Array));
        assert.deepEqual(LaminaRender.writeTiff(layer,shape.width,shape.height),result.tiffs[i]);
      }
      if(uint16) assert.ok(result.layers[8].some(v=>v%257!==0));
      if(mode==="demo" && cells===5) first=result.layers;
      if(mode==="flip" && cells===5) {
        for(let i=0;i<17;i++) for(let y=0;y<100;y++) for(let x=0;x<100;x++) {
          assert.equal(result.layers[i][100*y+x],first[i][100*y+99-x]);
        }
      }
    } else {
      assert.equal(r.abstentions,9);assert.equal(result.tiffs,null);
      assert.ok(r.samples.every(s=>s.status==="weak_signal"));
    }
    if(values.python) compare(result,reference(input),summary);
    const record={mode,cells,pitch,dtype:shape.dtype,decision:r.decision,keep:r.keep,reverse:r.reverse,abstentions:r.abstentions};
    runs.push(record);
    console.log("Passed",mode,cells,shape.dtype,r.decision);
  }
  save(values.out,{node:process.version,render_sha256:publicDigest(),phantom_sha256:hash(load("phantom.js")),
                   runs,python:values.python?summary:null});
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
