/* Replay anonymised cubes obtained separately from the public sources. No network. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {parseArgs}=require('node:util');
const {load,hash,evaluator,publicDigest,compare,stats,save}=require('./check-common.cjs');
const {values}=parseArgs({options:{
  ordered:{type:'string'},hx:{type:'string'},out:{type:'string'}
}});
const records=[
 ['ordered','prova-native','orientamenti-nuovi','4f1163f4c861827189066847e7fb765cf563f755a9900fb7bb619879d23ab189','2e19c6611bae414867f57795ce4379887e542b5c36694b264f51c164ef28713f',18,272,2720000],
 ['hx','prova-hx','orientamenti-hx','096f8284982fbcdef251d90e83a304ceac6e41196b63128f3da6c5927228b35c','417c9596d311c2d4caa672092751091173ccdf8159209fc6a9a6aaba86fae47f',17,255,3198720]
];
async function main(){
 assert.ok(values.ordered||values.hx,'Pass --ordered or --hx with a directory of numbered inputs.');
 const evaluate=await evaluator(),result={node:process.version,render_sha256:publicDigest()};
 for(const [label,exper,src,lock,key,n,files,npx] of records){
  if(!values[label])continue;
  const dir=path.resolve(values[label]),root='../studies/'+label+'/';
  const ref=JSON.parse(load(root+exper+'/calcolo/decisions.json',lock)).areas;
  // Only the spacing is read from the separate key, for coordinate units.
  const refList=JSON.parse(load(root+src+'/privato/riferimenti.json',key)).cases;
  const spacing=new Map(refList.map(v=>[v.id,v.pitch_um??v.spacing_um]));
  const summary=stats(),seen=new Set();
  for(const q of ref){
   assert.match(q.id,/^[0-9]{3}$/);assert.ok(!seen.has(q.id));seen.add(q.id);
   const get=f=>fs.readFileSync(path.join(dir,q.id,f));
   const input={scan:get('ct.npy'),x:get('mesh/x.tif'),y:get('mesh/y.tif'),z:get('mesh/z.tif'),
                meta:get('mesh/meta.json'),um:spacing.get(q.id)};
   assert.ok(Number.isFinite(input.um));
   const info=LaminaRender.inspect(input);
   assert.deepEqual(info.shape,q.shape_zyx);
   assert.equal(info.pitch,label==='ordered'?20:16);
   assert.equal(hash(input.scan.subarray(-info.shape.reduce((a,b)=>a*b))),q.ct_sha256);
   const size=info.vertices[0]*info.vertices[1],buf=Buffer.alloc(size*3*4);
   for(const [i,t] of [input.x,input.y,input.z].entries()){
    assert.equal(t.length,134+size*4);
    for(let k=0;k<size;k++)t.copy(buf,(k*3+i)*4,134+k*4,138+k*4);
   }
   assert.equal(hash(buf),q.mesh_sha256);
   const actual=await LaminaRender.render(input,evaluate);
   compare(actual,q.edge,summary);
  }
  assert.equal(summary.patches,n);assert.equal(seen.size,n);assert.equal(summary.samples,9*n);
  assert.equal(summary.tiff_digests,files);assert.equal(summary.pixels,npx);assert.equal(summary.abstain,2);
  result[label]=summary;
 }
 save(values.out,result);
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
