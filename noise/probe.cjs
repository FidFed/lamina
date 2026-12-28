// Read unlabelled, fixed-size local cubes on stdin. One JSON line per cube.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { performance } = require("node:perf_hooks");
require("./structure.js");
require("../webcpu/lamina.js");

async function probe() {
  const wasm = fs.readFileSync(path.join(__dirname, "../webcpu/lamina.wasm"));
  const evaluate = await globalThis.createLamina(wasm);
  const x = new Uint8Array(128**3);
  for (;;) {
    let n=0;
    while (n<x.length) {
      const k=fs.readSync(0,x,n,x.length-n,null);
      if (!k && !n) return;
      if (!k) throw Error("Truncated cube");
      n += k;
    }
    const start=performance.now();
    const {gap,low_structure}=globalThis.laminaStructure(x);
    const ms=performance.now()-start;
    let score=null,ambiguous=null,near_vertical_axis=null;
    try {
      ({score,ambiguous,near_vertical_axis}=evaluate(x));
    } catch (e) {
      if (!(e instanceof RangeError && e.message.startsWith("A constant"))) throw e;
    }
    fs.writeSync(1,JSON.stringify({gap,low_structure,ms,score,ambiguous,near_vertical_axis})+"\n");
  }
}
probe().catch(e=>{console.error(e);process.exitCode=1;});
