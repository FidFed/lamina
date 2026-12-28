// Extreme output bounds and a nonsquare regular patch. Synthetic input only.
"use strict";
const assert=require("node:assert/strict");
const {publicDigest,save}=require("./check-common.cjs");
const {parseArgs}=require("node:util");
const {values}=parseArgs({options:{out:{type:"string"}}});
require("./phantom.js");
const estimate=()=>({edge:{normal_zyx:[0,0,1],score:.1,abstain:false,near_vertical_axis:false}});
function trim(b,width,height) {
  const rows=b.slice(0,134+4*width*height);
  const v=new DataView(rows.buffer);
  v.setUint32(30,height,true);
  v.setUint32(18+6*12,height,true);
  v.setUint32(18+7*12,width*height*4,true);
  return rows;
}
async function main() {
  const dims=[];
  for(const [cells,rows,pitch] of [[4,4,128],[8,7,16],[7,6,17]]) {
    const p=laminaPhantom("weak",{cells,pitch:16});
    for(const k of ["x","y","z"]) p[k]=trim(p[k],cells+1,rows+1);
    p.pitch=pitch;
    const info=LaminaRender.inspect(p);
    assert.deepEqual(info.vertices,[rows+1,cells+1]);
    const {report,layers,tiffs}=await LaminaRender.render(p,estimate);
    assert.equal(report.decision,"keep");
    const w=cells*pitch,h=rows*pitch;
    assert.deepEqual(report.render.shape,[17,h,w]);
    assert.ok(layers.every(a=>a.length===w*h));
    for(const data of tiffs) {
      assert.equal(data.length,122+w*h);
      const tags=new DataView(data.buffer);
      assert.equal(tags.getUint32(18,true),w);
      assert.equal(tags.getUint32(30,true),h);
      assert.equal(tags.getUint32(18+6*12,true),h);
    }
    dims.push([w,h]);
  }
  save(values.out,{node:process.version,render_sha256:publicDigest(),mock_vote:true,verified_width_height:dims});
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
