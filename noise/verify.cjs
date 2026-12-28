// Aggregate-only audit of a frozen quality warning on unlabelled NPY blocks.
"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const {performance}=require("node:perf_hooks");
const assert=require("node:assert/strict");
const read=name=>fs.readFileSync(path.join(__dirname,name));
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const indexHash=sha(read("structure.js"));
assert.equal(indexHash,"38df25ec34627aeebdc8a2e92ec3865613f85628685ba8d3c4f632979c253581");
const wasm=read("../webcpu/lamina.wasm");
assert.equal(sha(wasm),"27bf2315010adce271b6c89bdb4568b0dc7b80b1cc3fb195e39cda1d96281fd2");
assert.equal(sha(read("../webcpu/lamina.js")),"343fb07dc370f7cf09d9812313dfc64ed289808954d2c4590a9fefdb81db7f99");
require("./structure.js");
require("../webcpu/lamina.js");
const N=128**3, seen=new Set();

function checkNPY(raw) {
  assert.equal(raw.subarray(0,6).toString("latin1"),"\x93NUMPY");
  assert.ok([1,2,3].includes(raw[6]) && raw[7]===0);
  const start=raw[6]===1 ? 10+raw.readUInt16LE(8) : 12+raw.readUInt32LE(8);
  assert.equal(raw.length,start+N);
  const header=raw.subarray(raw[6]===1?10:12,start).toString("ascii");
  assert.match(header,/['"]descr['"]\s*:\s*['"]\|u1['"]/);
  assert.match(header,/['"]fortran_order['"]\s*:\s*False/);
  assert.match(header,/['"]shape['"]\s*:\s*\(\s*128,\s*128,\s*128,?\s*\)/);
  return new Uint8Array(raw.buffer,raw.byteOffset+start,N);
}

function stats(values) {
  const x=values.slice().sort((a,b)=>a-b);
  function quantile(p) {
    const z=(x.length-1)*p;
    const i=Math.floor(z);
    return x[i]+(x[Math.ceil(z)]-x[i])*(z-i);
  }
  return {min:x[0],p05:quantile(.05),median:quantile(.5),p95:quantile(.95),max:x[x.length-1]};
}

function check(cube,evaluate,first) {
  const hash=sha(cube);
  assert.ok(!seen.has(hash),"Repeated cube");
  seen.add(hash);
  let p,t0,base;
  const run=()=>{
    t0=performance.now();
    p=evaluate(cube);
    base=performance.now()-t0;
  };
  if (!first) run();
  let q;
  const times=[];
  for(let i=0;i<5;++i){
    t0=performance.now();
    const result=laminaStructure(cube);
    times.push(performance.now()-t0);
    if(q)assert.deepEqual(q,result);
    q=result;
  }
  if(first)run();
  assert.equal(sha(cube),hash,"Input changed");
  assert.equal(q.low_structure,q.gap<.10);
  assert.ok(q.gap>=0 && q.gap<=1);
  assert.equal(p.ambiguous,Math.abs(p.score)<.003);
  return {gap:q.gap,warning:q.low_structure,weak:p.ambiguous,axis:p.near_vertical_axis,
          base,extra:stats(times).median};
}

function collect(folder,n,evaluate) {
  const records=[];
  const files=fs.readdirSync(folder,{withFileTypes:true}).filter(t=>t.isFile() && /\.npy$/i.test(t.name));
  assert.equal(files.length,n);
  for (const handle of files) {
    const cube=checkNPY(fs.readFileSync(path.join(folder,handle.name)));
    records.push(check(cube,evaluate,seen.size%2===0));
  }
  return records;
}

function describe(rows) {
  const base=stats(rows.map(q=>q.base));
  const extra=stats(rows.map(q=>q.extra));
  const w=rows.filter(q=>q.warning),weak=rows.filter(q=>q.weak);
  return {count:rows.length,warnings:w.length,weak:weak.length,warning_and_weak:w.filter(q=>q.weak).length,
    warning_and_above:w.filter(q=>!q.weak).length,axis:rows.filter(q=>q.axis).length,
    warning_and_axis:w.filter(q=>q.axis).length,gap:stats(rows.map(q=>q.gap)),
    median_of_five_ms:extra,evaluate_ms:base,percent_of_base_medians:100*extra.median/base.median};
}

async function start() {
  const evaluate=await createLamina(wasm);
  const demo=new Uint8Array(N);
  let a=1029;
  for(let i=0;i<N;++i){
    a=(Math.imul(a,1664525)+1013904223)>>>0;
    demo[i]=a>>>24;
  }
  const t=performance.now();
  const q=laminaStructure(demo),cold_ms=performance.now()-t;
  assert.ok(q.low_structure);
  for (let i=0;i<5;++i) {
    assert.deepEqual(laminaStructure(demo),q);
    evaluate(demo);
  }
  const one=collect(path.join(__dirname,"..","conferma","anonimi"),75,evaluate);
  const two=collect(path.join(__dirname,"..","esterni","anonimi"),43,evaluate);
  const report={node:process.version,platform:process.platform,arch:process.arch,
    index_sha256:indexHash,plan_sha256:sha(read("PLAN.md")),wasm_sha256:sha(wasm),
    threshold:.1,cold_synthetic_ms:cold_ms,confirmation:describe(one),additional:describe(two),
    combined:describe(one.concat(two))};
  const json=JSON.stringify(report,null,2)+"\n";
  console.log(json);
  if(process.argv[2])fs.writeFileSync(process.argv[2],json,{flag:"wx"});
}
start().catch(e=>{console.error(e);process.exitCode=1;});
