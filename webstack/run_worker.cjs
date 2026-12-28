/* Run the exact embedded worker inside Node and emit only synthetic ZIPs. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {Worker}=require('node:worker_threads');
const args=process.argv.slice(2);
assert.equal(args.length,2,'node run_worker.cjs path/to/index.html new-directory');
const page=fs.readFileSync(args[0],'utf8');
const dest=path.resolve(args[1]);
const script=page.match(/<script type="text\/plain" id="engine">([\s\S]*)?<\/script>\s*<script type="text\/plain" id="notice">/)[1];
assert.ok(script.includes('LaminaRender.render')&&script.includes('laminaPhantom(mode)'));
const setup='const {parentPort}=require("node:worker_threads");globalThis.postMessage=(d,a)=>parentPort.postMessage(d,a);globalThis.onmessage=null;\n';
const driver='\nparentPort.on("message",m=>onmessage({data:m}));';
async function run(mode,extra){
 const w=new Worker(setup+script+driver,{eval:true});
 let read=false,n=0;
 try{
  return await new Promise((ok,no)=>{
   w.on('error',no);
   w.on('message',m=>{
    try{
     if(m.type==='error')throw Error('worker '+m.code);
     if(m.type==='read'){assert.ok(!read);read=true;}
     if(m.type==='progress'){
      const i=++n;
      assert.deepEqual([m.stage,m.done,m.total],i<=9?['vote',i,9]:['layer',i-9,17]);
     }
     if(m.type==='finished'){
      assert.ok(read);
      assert.equal(n,m.report.decision==='abstain'?9:26);
      assert.equal(m.report.decision==='abstain',m.output===null);
      ok(m);
     }
    }catch(e){no(e)}
   });
   w.postMessage({mode,...extra});
  });
 }finally{await w.terminate()}
}
async function main(){
 fs.mkdirSync(dest);
 const save=async(name,blob)=>fs.writeFileSync(path.join(dest,name),Buffer.from(await blob.arrayBuffer()),{flag:'wx'});
 for(const [mode,decision] of [['demo','keep'],['flip','reverse'],['weak','abstain']]){
  const m=await run(mode);
  assert.equal(m.report.decision,decision);
  assert.equal(m.report[decision==='abstain'?'abstentions':decision],9);
  await save(mode+'-inputs.zip',m.example);
  if(m.output)await save(mode+'-result.zip',m.output);
  fs.writeFileSync(path.join(dest,mode+'.json'),m.manifest,{flag:'wx'});
  assert.equal(JSON.parse(m.manifest).browser.example,mode);
 }
 console.log('Verified three embedded-worker runs. Created five fresh ZIPs.');
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
