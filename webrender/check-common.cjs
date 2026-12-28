"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
const hash=b=>crypto.createHash("sha256").update(b).digest("hex");
function load(p,sha) {
  const b=fs.readFileSync(path.resolve(__dirname,p));
  if(sha) assert.equal(hash(b),sha,"Unexpected reference file");
  return b;
}
const engine=fs.existsSync(path.resolve(__dirname,"lamina.wasm"))?".":"../webrilievo";
load(engine+"/lamina.js","7acb6dcbaa74f7d47bbfd869d822a8b32b353e009e045302e66e042382b3d0f9");
require(engine+"/lamina.js");
require("./render.js");
const evaluator=()=>createLamina(load(engine+"/lamina.wasm","d9a6e3ff10152eff074cd8341280b5292f7b6876d8025b612d338ec2245a7bd6"));
const publicDigest=()=>hash(load("render.js"));
const name=i=>String(i).padStart(2,"0")+".tif";
const asBytes=t=>Buffer.from(t.buffer,t.byteOffset,t.byteLength);
const pixels=layers=>hash(Buffer.concat(layers.map(asBytes)));
function stats() {
  return {patches:0,keep:0,reverse:0,abstain:0,samples:0,votes:0,crop_digests:0,
    tiff_digests:0,pixels:0,max_score_error:0,max_geometry_error:0};
}
function compare(result,ref,summary) {
  const {report:r,info,layers,tiffs}=result;
  assert.equal(r.method,"edge");assert.equal(r.level,0);
  assert.equal(r.samples.length,9);
  const expected=structuredClone(ref);
  // The archived experiment expresses positions in voxels. Convert its unit
  // spacing to the identical physical units used by the local file interface.
  if(expected.spacing_um.every(t=>t===1)) {
    expected.spacing_um=[info.um,info.um,info.um];
    for(const s of expected.samples) if(s.center_zyx_um) s.center_zyx_um=s.center_zyx_um.map(t=>t*info.um);
  }
  expected.method="edge";expected.level=0;
  const pixelHash=expected.pixel_sha256;delete expected.pixel_sha256;
  function verify(a,b,key) {
    if(typeof b==="number") {
      assert.ok(Number.isFinite(a),key);
      const error=Math.abs(a-b);
      if(key==="score") {
        summary.max_score_error=Math.max(summary.max_score_error,error);
        assert.ok(error<1e-6,key);
      } else {
        summary.max_geometry_error=Math.max(summary.max_geometry_error,error);
        assert.ok(error<1e-10,key);
      }
    } else if(b!==null && typeof b==="object") {
      assert.equal(Array.isArray(a),Array.isArray(b),key);
      assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort(),key);
      for(const field of Object.keys(b)) verify(a[field],b[field],field);
    } else assert.equal(a,b,key);
  }
  verify(r,expected,"report");
  ++summary.patches;
  ++summary[r.decision];
  for(const s of r.samples) {
    ++summary.samples;
    if(s.vote!==null) ++summary.votes;
    if(s.ct_sha256) ++summary.crop_digests;
  }
  if(r.decision==="abstain") {
    assert.equal(layers,null);assert.equal(tiffs,null);
    assert.equal(r.render,undefined);assert.equal(r.tiff_sha256,undefined);
  } else {
    assert.equal(layers.length,17);assert.equal(tiffs.length,17);
    assert.equal(pixels(layers),pixelHash);
    for(let i=0;i<17;i++) {
      assert.equal(layers[i].length,info.height*info.width);
      assert.equal(hash(tiffs[i]),expected.tiff_sha256[name(i)]);
      ++summary.tiff_digests;
      summary.pixels+=layers[i].length;
    }
  }
}
function save(filename,result) {
  if(filename) fs.writeFileSync(filename,JSON.stringify(result,null,2)+"\n",{flag:"wx"});
  console.log(result);
}
module.exports={hash,load,evaluator,publicDigest,name,asBytes,pixels,stats,compare,save};
