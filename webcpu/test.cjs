// Optional offline tests. Node 18.3+ built-ins only.
// Run without arguments for synthetic tests. --real requires the named frozen
// internal NumPy records. --python runs NumPy on the synthetic cubes as well.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { execFileSync } = require("node:child_process");
const { parseArgs } = require("node:util");
const assert = require("node:assert/strict");
const { performance } = require("node:perf_hooks");
require("./lamina.js");

const { values } = parseArgs({options:{
  real:{type:"boolean"}, python:{type:"string"}, native:{type:"string"}, out:{type:"string"}
}});
const count = 128 ** 3;
const digest = data => crypto.createHash("sha256").update(data).digest("hex");
const load = name => fs.readFileSync(path.join(__dirname, name));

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

function python(cube) {
  const py = [
    "import numpy as np,sys,json,local_order",
    "x = np.frombuffer(sys.stdin.buffer.read(),dtype=np.uint8).reshape((128,)*3)",
    "print(json.dumps(local_order.estimate(x),allow_nan=False))"
  ].join("\n");
  const env = {...process.env,OPENBLAS_NUM_THREADS:"1",MKL_NUM_THREADS:"1",OMP_NUM_THREADS:"1"};
  return JSON.parse(execFileSync(values.python, ["-B","-c",py], {
    cwd:path.join(__dirname,"..",fs.existsSync(path.join(__dirname,"..","local_order.py"))?"":"entry"),
    input:cube,env,timeout:60000
  }));
}

const nativeChecks=[];
function checked(evaluate,cube) {
  const hash=digest(cube);
  const t0=performance.now();
  const r=evaluate(cube);
  const ms=performance.now()-t0;
  assert.equal(digest(cube),hash,"caller input changed");
  assert.deepEqual(Object.keys(r).sort(),["ambiguous","near_vertical_axis","normal_zyx","score"]);
  assert.ok(Array.isArray(r.normal_zyx) && r.normal_zyx.length===3);
  assert.ok(Math.abs(Math.hypot(...r.normal_zyx)-1)<1e-12);
  assert.ok(Number.isFinite(r.score));
  assert.equal(r.ambiguous, Math.abs(r.score)<.003);
  assert.equal(r.near_vertical_axis, Math.abs(r.normal_zyx[0])>.9);
  if (values.native) {
    const q=JSON.parse(execFileSync(values.native,[],{input:cube,timeout:60000}));
    assert.equal(q.ambiguous,r.ambiguous);
    const diff=Math.max(Math.abs(r.score-q.score),
      ...r.normal_zyx.map((v,k)=>Math.abs(v-q.normal_zyx[k])));
    assert.ok(diff<1e-12);
    nativeChecks.push(diff);
  }
  return {r,ms};
}

function compare(r,q) {
  const a=r.normal_zyx,b=q.normal_zyx;
  const dot=a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const cross=Math.hypot(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]);
  return {score_error:Math.abs(r.score-q.score), angle_deg:Math.atan2(cross,dot)*180/Math.PI,
    direction_match:dot>0, ambiguous_match:r.ambiguous===(q.base_ambiguous??q.ambiguous),
    axis_flag_match:r.near_vertical_axis===q.near_vertical_axis};
}

function real(evaluate) {
  const raw=load("../evidence/riprovare/predictions.json");
  const sha=digest(raw);
  assert.equal(sha,"c26056c05a6693768d08cac197b30d5ce109578226f4a0995c299a8ecc8b524f");
  const cases=Object.entries(JSON.parse(raw).items);
  assert.equal(cases.length,75);
  const details=[];
  for (const [id,q] of cases) {
    assert.match(id,/^[0-9]{3}$/);
    const file=load("../conferma/anonimi/"+id+".npy");
    assert.equal(file.subarray(0,8).toString("latin1"),"\x93NUMPY\x01\x00");
    const start=10+file.readUInt16LE(8);
    assert.equal(file.subarray(10,start).toString("ascii").trim(),
      "{'descr': '|u1', 'fortran_order': False, 'shape': (128, 128, 128), }");
    const cube=file.subarray(start);
    assert.equal(cube.length,count);
    assert.equal(digest(cube),q.sha256);
    const {r,ms}=checked(evaluate,cube);
    details.push({id,...compare(r,q),ms,ambiguous:r.ambiguous});
  }
  const times=details.map(t=>t.ms).sort((a,b)=>a-b);
  const sum=k=>details.reduce((s,t)=>s+Number(t[k]),0);
  const max=k=>Math.max(...details.map(t=>t[k]));
  return {predictions_sha256:sha,count:details.length,median_ms:times[37],low_ms:times[0],high_ms:times[74],
    direction_matches:sum("direction_match"),ambiguous_matches:sum("ambiguous_match"),
    axis_flag_matches:sum("axis_flag_match"),weak_signal:sum("ambiguous"),
    max_angle_deg:max("angle_deg"),max_score_error:max("score_error"),details};
}

async function main() {
  const binary=load("lamina.wasm");
  const module=await WebAssembly.compile(binary);
  assert.deepEqual(WebAssembly.Module.imports(module),[]);
  const wasm=new WebAssembly.Instance(module);
  const evaluate=await createLamina(binary);
  const second=await createLamina(binary.buffer.slice(binary.byteOffset,binary.byteOffset+binary.byteLength));
  const report={node:process.version,platform:process.platform,arch:process.arch,
    wasm_sha256:digest(binary),js_sha256:digest(load("lamina.js")),bytes:binary.length,
    memory:wasm.exports.memory.buffer.byteLength,imports:WebAssembly.Module.imports(module),
    synthetic:{},rejections:0};
  for (const wrong of [null,undefined,[],new ArrayBuffer(count),new Int8Array(count),
                        new Uint16Array(count/2),new Uint8ClampedArray(count)]) {
    assert.throws(()=>evaluate(wrong),TypeError); ++report.rejections;
  }
  for (const wrong of [new Uint8Array(),new Uint8Array(count-1),new Uint8Array(count+1),
                       new Uint8Array(count),new Uint8Array(count).fill(255)]) {
    assert.throws(()=>evaluate(wrong),RangeError); ++report.rejections;
  }
  for (const key of ["tilted","reverse","curved","axial","near_x","oblique","ramp","noise"]) {
    const cube=synthetic(key);
    const {r}=checked(evaluate,cube);
    report.synthetic[key]={...r,sha256:digest(cube)};
    if(values.python) report.synthetic[key].comparison=compare(r,python(cube));
  }
  const s=report.synthetic;
  assert.ok(s.tilted.normal_zyx[1]*s.reverse.normal_zyx[1]<-.9);
  assert.ok(s.axial.near_vertical_axis && !s.near_x.near_vertical_axis);
  assert.ok(s.ramp.ambiguous);
  const original=synthetic("tilted");
  const padded=new Uint8Array(count+12);
  padded.set(original,7);
  const first=evaluate(original);
  assert.deepEqual(evaluate(padded.subarray(7,count+7)),first);
  assert.deepEqual(second(original),first);
  assert.throws(()=>evaluate(new Uint8Array(count)),RangeError);
  assert.deepEqual(evaluate(original),first);
  if(values.real) report.real=real(evaluate);
  if(values.native) {
    report.native={count:nativeChecks.length,max_component_or_score_difference:Math.max(...nativeChecks)};
    console.log("Compared native C++ CLI",report.native);
  }
  if(values.out) fs.writeFileSync(values.out,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
  console.log("Rejected",report.rejections,"malformed or constant inputs. Passed repeat and offset tests.");
  for(const [name,v] of Object.entries(s)) console.log(name,v.score,v.ambiguous,v.comparison||"");
  if(report.real) {
    const {details,...summary}=report.real;
    console.log(summary);
    assert.equal(summary.direction_matches,75);
    assert.equal(summary.ambiguous_matches,75);
    assert.equal(summary.axis_flag_matches,75);
    assert.ok(summary.max_score_error<1e-5 && summary.max_angle_deg<.001);
  }
  for(const item of Object.values(s)) if(item.comparison) {
    const t=item.comparison;
    assert.ok(t.ambiguous_match && t.axis_flag_match && t.score_error<1e-5);
    assert.ok(t.direction_match||item.ambiguous);
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
