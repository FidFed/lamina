// Offline comparison. Node built-ins only. No labels enter the estimators.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { createInterface } = require("node:readline");
const { Worker } = require("node:worker_threads");
const { parseArgs } = require("node:util");
const assert = require("node:assert/strict");
const { performance } = require("node:perf_hooks");
const { values } = parseArgs({options:{
  real:{type:"boolean"}, legacy:{type:"boolean"}, worker:{type:"boolean"},
  python:{type:"string"}, out:{type:"string"}
}});
const count = 128**3;
const digest = data => crypto.createHash("sha256").update(data).digest("hex");
function load(name, sha) {
  const b = fs.readFileSync(path.join(__dirname, name));
  if (sha) assert.equal(digest(b),sha,name);
  return b;
}
const binary = load("lamina.wasm");
require("./lamina.js");
const create = globalThis.createLamina;

// Keep the eight synthetic probes used by the original browser implementation.
function synthetic(kind) {
  const cube = new Uint8Array(count);
  const sine = Array.from({length:128}, (_,i) => Math.sin(i*1.12));
  const cosine = Array.from({length:128}, (_,i) => Math.cos(i*1.24));
  let seed = 33017;
  for (let i=0; i<count; ++i) {
    const z=i>>14, y=(i>>7)&127, x=i&127;
    if (kind==="ramp") { cube[i]=z; continue; }
    if (kind==="noise") {
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      cube[i]=seed>>>24;
      continue;
    }
    let u=z, v=x, w=y-.025*x;
    if (kind==="reverse") w=127-y-.025*x;
    if (kind==="axial") { w=z+.18*y-.025*x; u=x; v=y; }
    if (kind==="near_x") { w=x-.08*z; u=z; v=y; }
    if (kind==="oblique") { w=.65*z+.47*y-.57*x; u=y; }
    if (kind==="curved") w+=.002*(x-64)**2-.001*(z-64)**2;
    const phase=2*Math.PI*w/21;
    const a=Math.sin(phase);
    cube[i]=88+31*Math.cos(phase)+6*(sine[u]*(1+a)+cosine[v]*(1-a));
  }
  return cube;
}

async function reference() {
  const child = spawn(values.python, ["-I","-B","-u",path.join(__dirname,"reference.py")],
    {stdio:["pipe","pipe","inherit"],windowsHide:true});
  const exited = once(child,"close");
  const rows = createInterface({input:child.stdout})[Symbol.asyncIterator]();
  async function read() {
    const {value,done} = await rows.next();
    assert.ok(!done,"Python reference stopped");
    return JSON.parse(value);
  }
  return {version:await read(), predict:async cube=>{
    if (!child.stdin.write(cube)) await once(child.stdin,"drain");
    return read();
  },close:async()=>{
    child.stdin.end();
    assert.equal((await exited)[0],0);
  }};
}

async function original() {
  const old = load("../webcpu/lamina.wasm","27bf2315010adce271b6c89bdb4568b0dc7b80b1cc3fb195e39cda1d96281fd2");
  load("../webcpu/lamina.js","343fb07dc370f7cf09d9812313dfc64ed289808954d2c4590a9fefdb81db7f99");
  await assert.rejects(create(old), /paired/);
  require("../webcpu/lamina.js");
  const fn = await globalThis.createLamina(old);
  globalThis.createLamina = create;
  return fn;
}

function median(t) {
  const v=t.slice().sort((a,b)=>a-b);
  return (v[Math.floor(v.length/2)] + v[Math.floor((v.length-1)/2)])/2;
}
const metrics = ["density","edge_1","edge_2","curvature","score","confidence"];
function group() {
  return {count:0,legacy_equal:0,python_matches:0,legacy_abstentions:0,
    edge_abstentions:0,sign_changes:0,edge_axis_warnings:0,
    max_abs_error:Object.fromEntries([...metrics,"normal_component","angle_deg"].map(k=>[k,0])),
    paired_ms:[],legacy_ms:[]};
}
function finish(stats) {
  const {paired_ms,legacy_ms,...report}=stats;
  report.median_paired_ms=median(paired_ms);
  if(legacy_ms.length) report.median_legacy_ms=median(legacy_ms);
  if(!stats.python_matches) delete report.max_abs_error;
  return report;
}
function checkShape(r) {
  const {edge:e,...base}=r;
  assert.deepEqual(Object.keys(base).sort(),["ambiguous","near_vertical_axis","normal_zyx","score"]);
  assert.deepEqual(Object.keys(e).sort(),[...metrics,"normal_zyx","abstain","near_vertical_axis"].sort());
  for(const n of [base.normal_zyx,e.normal_zyx]) {
    assert.equal(n.length,3);
    assert.ok(Math.abs(Math.hypot(...n)-1)<1e-12);
  }
  assert.equal(base.ambiguous, Math.abs(base.score)<.003);
  assert.equal(base.near_vertical_axis, Math.abs(base.normal_zyx[0])>.9);
  for(const k of metrics) assert.ok(Number.isFinite(e[k]));
  assert.equal(e.confidence,Math.abs(e.score));
  assert.equal(e.abstain,Math.abs(e.score)<.001);
  assert.equal(e.density,base.score);
  assert.equal(e.score,(e.density+e.edge_1+e.edge_2+.25*e.curvature)/3.25);
  const sign=(e.score<0)===(base.score<0)?1:-1;
  assert.deepEqual(e.normal_zyx,base.normal_zyx.map(v=>v*sign));
}
function compare(e, q, stats) {
  const a=e.normal_zyx, b=q.normal_zyx;
  const dot=a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const cross=Math.hypot(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]);
  const angle=Math.atan2(cross,dot)*180/Math.PI;
  assert.equal(e.abstain,q.abstain);
  assert.equal(e.near_vertical_axis,q.near_vertical_axis);
  assert.ok(dot>0 && angle<.001,"reoriented normal mismatch");
  const err=stats.max_abs_error;
  err.angle_deg=Math.max(err.angle_deg,angle);
  err.normal_component=Math.max(err.normal_component,...a.map((v,k)=>Math.abs(v-b[k])));
  for(const key of metrics) {
    err[key]=Math.max(err[key], Math.abs(e[key]-q[key]));
    assert.ok(err[key]<1e-5,key+" exceeded tolerance");
  }
  ++stats.python_matches;
}

function screening(evaluate) {
  let rejected=0;
  for (const wrong of [null,undefined,[],new ArrayBuffer(count),new Int8Array(count),
                        new Uint16Array(count/2),new Uint8ClampedArray(count)]) {
    assert.throws(()=>evaluate(wrong),TypeError); ++rejected;
  }
  for (const wrong of [new Uint8Array(),new Uint8Array(count-1),new Uint8Array(count+1),
                       new Uint8Array(count),new Uint8Array(count).fill(255)]) {
    assert.throws(()=>evaluate(wrong),RangeError); ++rejected;
  }
  return rejected;
}

async function workerProbe(assess,report) {
  const template = load("../weblab/worker.js","acc535257bb5df70deb0d27841ba9c47b400b300955fcf16ee60d24d989384ab").toString();
  const bundle = template.replace("@@INTERFACE@@",()=>load("lamina.js").toString())
    .replace("@@STRUCTURE@@",()=>load("../noise/structure.js","38df25ec34627aeebdc8a2e92ec3865613f85628685ba8d3c4f632979c253581").toString())
    .replace("@@MATERIALS@@",()=>load("../weblab/materials.js","827210658b6dd908f5196e3cafdcea47cc80a0b1bb5ec6ef0781a00fda61a76e").toString())
    .replace("@@WASM@@",binary.toString("base64"));
  const prelude = "const {parentPort}=require('node:worker_threads');\n"+
    "globalThis.onmessage=null;globalThis.postMessage=(...args)=>parentPort.postMessage(...args);\n";
  const worker = new Worker(prelude+bundle+"\nparentPort.on('message', data=>onmessage({data}));",{eval:true});
  const stats=group();
  try {
    let task=0;
    for (const kind of ["demo","flip","weak"]) {
      worker.postMessage({kind,task:++task});
      const [m]=await once(worker,"message");
      assert.equal(m.task,task);
      assert.equal(m.error,undefined);
      assert.ok(Number.isFinite(m.structure.gap));
      const q=await assess(m.cube,stats);
      assert.deepEqual(m.prediction,q);
    }
    report.worker=finish(stats);
  } finally {await worker.terminate();}
}

const datasets = [
  ["conferma","predictions.json",75,"c26056c05a6693768d08cac197b30d5ce109578226f4a0995c299a8ecc8b524f"],
  ["esterni","extra_predictions.json",43,"f1f692df108306dc3fa16236d2210e14447eaf496561b3b9e4aaac9427672a5b"]
];
async function realCases(assess,report) {
  const seen=new Set();
  for(const [name,file,total,sha] of datasets) {
    const records=Object.entries(JSON.parse(load("../evidence/riprovare/"+file,sha)).items);
    assert.equal(records.length,total);
    const stats=group();
    for(const [id,q] of records) {
      assert.match(id,/^[0-9]{3}$/);
      const f=load("../evidence/"+name+"/anonimi/"+id+".npy");
      assert.equal(f.subarray(0,8).toString("latin1"),"\x93NUMPY\x01\x00");
      const off=10+f.readUInt16LE(8);
      assert.equal(f.subarray(10,off).toString("ascii").trim(),
        "{'descr': '|u1', 'fortran_order': False, 'shape': (128, 128, 128), }");
      const cube=f.subarray(off);
      assert.equal(cube.length,count);
      assert.equal(digest(cube),q.sha256);
      assert.ok(!seen.has(q.sha256));
      seen.add(q.sha256);
      const r=await assess(cube,stats);
      assert.equal(r.ambiguous,q.base_ambiguous);
      assert.ok(Math.abs(r.score-q.score)<1e-5);
      if(stats.count%10===0) console.log(name,stats.count,"/",total);
    }
    report[name]={manifest_sha256:sha,...finish(stats)};
    console.log(name,report[name]);
  }
  assert.equal(seen.size,118);
}

async function main() {
  if(values.real && (!values.python||!values.legacy)) throw Error("--real requires --legacy and --python");
  const wasm=new WebAssembly.Module(binary);
  const imports=WebAssembly.Module.imports(wasm);
  assert.deepEqual(imports,[]);
  const evaluate=await create(binary);
  const old=values.legacy?await original():null;
  const oracle=values.python?await reference():null;
  const report={node:process.version,platform:process.platform,arch:process.arch,
    wasm_sha256:digest(binary),js_sha256:digest(load("lamina.js")),bytes:binary.length,
    memory:new WebAssembly.Instance(wasm).exports.memory.buffer.byteLength,imports,
    reference:oracle?.version};
  async function assess(cube,stats) {
    const sha=digest(cube);
    let r,prior;
    function run() {
      const t=performance.now();
      r=evaluate(cube); stats.paired_ms.push(performance.now()-t);
    }
    function previous() {
      const t=performance.now();
      prior=old(cube); stats.legacy_ms.push(performance.now()-t);
    }
    if(old && stats.count%2===0) previous();
    run();
    if(old && stats.count%2!==0) previous();
    checkShape(r);
    if(old) {
      const {edge,...base}=r;
      assert.deepEqual(base,prior);
      ++stats.legacy_equal;
    }
    if(oracle) compare(r.edge,await oracle.predict(cube),stats);
    assert.equal(digest(cube),sha);
    ++stats.count;
    stats.legacy_abstentions+=Number(r.ambiguous);
    stats.edge_abstentions+=Number(r.edge.abstain);
    stats.edge_axis_warnings+=Number(r.edge.near_vertical_axis);
    stats.sign_changes+=Number((r.score<0)!==(r.edge.score<0));
    return r;
  }
  try {
    report.rejected=screening(evaluate);
    const cases={}, stats=group();
    for(const k of ["tilted","reverse","curved","axial","near_x","oblique","ramp","noise"]) {
      cases[k]=await assess(synthetic(k),stats);
    }
    assert.ok(cases.tilted.normal_zyx[1]*cases.reverse.normal_zyx[1]<-.9);
    assert.ok(cases.axial.near_vertical_axis && !cases.near_x.near_vertical_axis);
    assert.ok(cases.ramp.ambiguous && cases.ramp.edge.abstain);
    const first=cases.tilted;
    const padded=new Uint8Array(count+12);
    padded.set(synthetic("tilted"),7);
    assert.deepEqual(evaluate(padded.subarray(7,count+7)),first);
    const other=await create(binary.buffer.slice(binary.byteOffset,binary.byteOffset+binary.byteLength));
    assert.deepEqual(other(synthetic("tilted")),first);
    assert.throws(()=>evaluate(new Uint8Array(count)),RangeError);
    assert.deepEqual(evaluate(synthetic("tilted")),first);
    report.synthetic=finish(stats);
    console.log("synthetic",report.synthetic);
    if(values.worker) {
      await workerProbe(assess,report);
      console.log("worker",report.worker);
    }
    if(values.real) await realCases(assess,report);
  } finally {if(oracle) await oracle.close();}
  if(values.out) fs.writeFileSync(values.out,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
}
main().catch(error=>{console.error(error);process.exitCode=1;});
