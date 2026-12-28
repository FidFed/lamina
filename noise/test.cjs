// Standalone quality checks with Node core modules only.
// No CT files, names or labels are used.
"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
const read=n=>fs.readFileSync(path.join(__dirname,n));
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
require("./structure.js");

const size=128**3;
const warn=globalThis.laminaStructure;
const approx=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,[a,b].join(" vs "));
function noise(seed) {
  const x=new Uint8Array(size);
  let u=seed;
  for(let i=0;i<x.length;++i) {
    u^=u<<13; u^=u>>>17; u^=u<<5; x[i]=u>>>24;
  }
  return x;
}
function sanity() {
  const invalid=[null,[],new ArrayBuffer(size),new Int8Array(size),new Uint16Array(size/2)];
  for(const item of invalid) assert.throws(()=>warn(item),TypeError);
  for(const n of [0,size-1,size+1])assert.throws(()=>warn(new Uint8Array(n)),RangeError);
  const c=new Uint8Array(size).fill(125);
  assert.deepEqual(warn(c),{gap:0,low_structure:true});
  for(let axis=0;axis<3;++axis) {
    for(let i=0;i<size;++i)c[i]=(i>>>(axis*7))&127;
    assert.deepEqual(warn(c),{gap:1,low_structure:false});
  }
  // An arbitrary rank-one gradient should also give a unit gap.
  for(let i=0;i<size;++i)c[i]=(i&127)+(i>>>14);
  approx(warn(c).gap,1);
  // Tensor ties and zero tensor must remain finite and trigger the warning.
  const slab=j=>(j>=32 && j<96) ? 80 : 0;
  for(let i=0;i<size;++i)c[i]=slab(i&127)+slab(i>>>14);
  approx(warn(c).gap,0);
  const padded=new Uint8Array(size+11);
  const a=noise(30577);
  for(let i=0;i<size;++i)a[i]=(a[i]>>>2)+(i&127);
  const before=sha(a);
  const q=warn(a);
  padded.set(a,7);
  assert.deepEqual(warn(padded.subarray(7,size+7)),q);
  const p=new Uint8Array(size);
  for(let i=0;i<size;++i)p[i]=255-a[i];
  approx(warn(p).gap,q.gap);
  for(let i=0;i<size;++i)p[i]=a[((i&127)<<14)|(i>>>7)];
  approx(warn(p).gap,q.gap);
  assert.equal(sha(a),before);
  console.log("Passed type, size, rank, degeneracy, offset, inversion, permutation and non-mutation checks.");
}

async function heldOut() {
  require("../webcpu/lamina.js");
  const evaluate=await createLamina(read("../webcpu/lamina.wasm"));
  const summary={node:process.version,hash:sha(read("structure.js")),generator:"xorshift32 upper byte",
    first_seed:1,last_seed:64,count:0,warning:0,passed_score:0,warning_and_passed_score:0,
    passed_score_and_axis:0,max_gap:0,example:null};
  for(let seed=1;seed<=64;++seed) {
    const x=noise(seed);
    const q=warn(x),p=evaluate(x);
    ++summary.count;
    summary.warning+=Number(q.low_structure);
    summary.passed_score+=Number(!p.ambiguous);
    summary.warning_and_passed_score+=Number(!p.ambiguous && q.low_structure);
    summary.passed_score_and_axis+=Number(!p.ambiguous && !p.near_vertical_axis);
    summary.max_gap=Math.max(q.gap,summary.max_gap);
    if(!p.ambiguous && !p.near_vertical_axis && !summary.example)
      summary.example={seed,sha256:sha(x),gap:q.gap,score:p.score};
  }
  console.log(summary);
  if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(summary,null,2)+"\n",{flag:"wx"});
}
sanity();
if(process.argv[2])heldOut().catch(e=>{console.error(e);process.exitCode=1;});
