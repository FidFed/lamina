/* Independent recalculation of the paired comparison. No numerical packages.
   Optional directory with anonymous NPY files reruns the browser estimator
   (add --rotations to test the four right-angle in-plane rotations).
*/
'use strict';
const fs=require('fs'),path=require('path'),crypto=require('crypto'),a=require('assert/strict');
const D=__dirname, root=path.dirname(D);
const data=f=>fs.readFileSync(path.resolve(D,f));
const load=f=>JSON.parse(data(f).toString('utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const eq=(x,y,tol=2e-10)=>a.ok(Math.abs(x-y)<=tol,'Expected '+y+', got '+x);
const key='../riserve/privato/riferimenti.json',pred='predictions.json';
a.equal(sha(data('frozen.json')),'5c91939a26538fcb84ed206656decd660c022978806bd3f26146a8dc0576dcf4');
a.equal(sha(data(pred)),'3ec755a885afb8e975e133ef3153da6816ff116142f6850944dc6f607e126f2f');
a.equal(sha(data(key)),'40ff000a304957a9ee37892860ccb9ccf034cc9aa5ebc65a20320c98d57c8035');
for(const [f,h] of Object.entries(load('frozen.json').sources))a.equal(sha(fs.readFileSync(path.resolve(root,f))),h);
const refs=load(key), y=load(pred).items, q=load('outcome.json');
const byid=new Map(q.rows.map(r=>[r.id,r]));
const all=refs.cases;
a.equal(all.length,82);
a.equal(new Set([...all,...refs.excluded].map(r=>r.id)).size,89);
a.equal(Object.keys(y).length,82);
a.equal(byid.size,82);
a.deepEqual(refs.excluded.map(r=>r.id),q.excluded.map(r=>r.id));
const dot=(u,v)=>u.reduce((s,x,i)=>s+x*v[i],0)/(Math.hypot(...u)*Math.hypot(...v));
const names=['base','candidate'];
const votes=['correct','wrong','abstain'];
function assess(m){
 const base=m==='base',limit=base?.003:.001;
 return all.map(r=>{
  const p=y[r.id][m],u=byid.get(r.id);
  a.equal(u.sample,r.sample);a.equal(y[r.id].sha256,r.ct_sha256);
  a.equal(r.native_xyz_sign,-1);
  a.ok(r.registration_r>=.9&&r.normal_coherence>=.8&&r.direction_r.every(d=>r.sign*d>=.5));
  const truth=-dot(p.normal_zyx,r.native_xyz_normal_zyx);
  eq(truth,u[m].cosine); eq(Math.abs(p.score),u[m].confidence);
  const local=(base?p.score:(4*p.density+4*p.edge_1+4*p.edge_2+p.curvature)/13);
  eq(p.score,local);
  const skip=Math.abs(local)<limit;
  a.equal(skip,p.abstain);
  const near=base?y[r.id][m].near_vertical_axis:Math.abs(p.normal_zyx[0])>.9;
  a.equal(near,u[m].near);
  const i=skip?2:Number(truth<=0);
  a.equal(votes[i],u[m].result);
  return {id:r.id,group:r.sample,i,near,truth,rating:Math.abs(local)};
 });
}
const z=names.map(assess),groups=[...new Set(all.map(r=>r.sample))].sort();
a.equal(groups.length,7);
for(const g of ['all',...groups]){
 const out=g==='all'?q.all:q.groups[g];
 const subset=z.map(xs=>xs.filter(x=>g==='all'||x.group===g));
 const counts=subset.map(xs=>xs.filter(x=>x.i!==2).length),n=Math.min(...counts);
 const paired=Array.from({length:3},()=>[0,0,0]);
 subset[0].forEach((r,j)=>{a.equal(subset[1][j].id,r.id);paired[r.i][subset[1][j].i]++;});
 votes.forEach((v,i)=>votes.forEach((w,j)=>a.equal(paired[i][j],out.paired[v][w])));
 names.forEach((m,j)=>{
  const raw=subset[j],sel=raw.filter(t=>t.i<2), ordered=raw.slice().sort((x,y)=>y.rating-x.rating||x.id.localeCompare(y.id));
  for(const [which,arr] of [['',sel],['matched',ordered.slice(0,n)],['forced',raw],['no_vertical',sel.filter(r=>!r.near)]]){
   const rec=which?out[m][which]:out[m];
   const agree=arr.filter(r=>r.truth>0).length;
   a.deepEqual([rec.selected,rec.correct,rec.wrong,rec.abstain,rec.keep,rec.reverse],[arr.length,agree,arr.length-agree,raw.length-arr.length,0,arr.length]);
   eq(rec.coverage,arr.length/raw.length);
   if(arr.length)eq(rec.agreement,agree/arr.length);else a.equal(rec.agreement,null);
  }
 });
}
a.equal(q.passed,true);
a.ok(groups.filter(g=>q.groups[g].base.n>=4).length>=4);
a.ok(q.all.candidate.coverage>=.8&&q.all.candidate.agreement>=.95&&q.all.candidate.correct-q.all.base.correct>=Math.ceil(.05*all.length));
a.ok(q.all.candidate.wrong<=q.all.base.wrong&&groups.every(g=>q.groups[g].candidate.wrong-q.groups[g].base.wrong<=1));
console.log('PASS | 89 planned, 82 paired, all groups and four reporting modes checked.');
const rot=v=>[v[0],v[2],-v[1]];
function rotate(x){
 const y=new Uint8Array(x.length);
 for(let o=0;o<x.length;o+=128*128)for(let r=0;r<128;r++)for(let c=0;c<128;c++)y[o+c*128+127-r]=x[o+r*128+c];
 return y;
}
async function replay(src,rotations){
 require('../webrilievo/lamina.js');
 const calc=await createLamina(data('../webrilievo/lamina.wasm'));
 const changes=[];
 const result={n:0,turns:rotations?4:1,max_score:0,max_term:0,min_direction:1,max_rotated_score:0,changed_decision:0,changed_sign:0};
 for(const r of all){
  const f=fs.readFileSync(path.resolve(src,r.id+'.npy'));
  a.ok(f[0]===147&&f.subarray(1,6).toString()==='NUMPY');
  let buf=f.subarray(-(128**3));
  a.equal(sha(buf),r.ct_sha256);
  let u=y[r.id].base.normal_zyx,v=y[r.id].candidate.normal_zyx;
  for(let turn=0;turn<result.turns;turn++){
   const p=calc(buf);
   for(const [m,w,ref] of [['base',p,u],['candidate',p.edge,v]]){
    const t=y[r.id][m],d=dot(w.normal_zyx,ref),err=Math.abs(w.score-t.score);
    result.min_direction=Math.min(result.min_direction,Math.abs(d));
    const same=(m==='base'?w.ambiguous:w.abstain)===t.abstain;
    if(turn===0){
     result.max_score=Math.max(result.max_score,err);
     if(m==='candidate')for(const s of ['density','edge_1','edge_2','curvature'])result.max_term=Math.max(result.max_term,Math.abs(t[s]-w[s]));
     a.ok(same&&w.near_vertical_axis===t.near_vertical_axis&&d>.9999999&&err<.000002,r.id+' '+m);
    }else{
     if(!same||d<0) changes.push({id:r.id,m,turn,d,original:t.score,rotated:w.score,initial_skip:t.abstain,rotated_skip:same?t.abstain:!t.abstain});
     result.changed_decision+=Number(!same);result.changed_sign+=Number(d<0);
     result.max_rotated_score=Math.max(result.max_rotated_score,Math.abs(Math.abs(w.score)-Math.abs(t.score)));
    }
   }
   if(turn+1<result.turns){buf=rotate(buf);u=rot(u);v=rot(v);}
  }
  result.n++;
 }
 console.log(JSON.stringify({...result,changes}));
}
if(process.argv[2])replay(process.argv[2],process.argv.includes('--rotations')).catch(e=>{console.error(e);process.exitCode=1;});
