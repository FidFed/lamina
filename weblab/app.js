'use strict';
const $=id=>document.getElementById(id);
const displays=[$('big'),$('one'),$('two')];
const planes=['XY','XZ','YZ'], axes=['Z','Y','X'], strides=[16384,128,1];
const basis=[[2,1],[2,0],[1,0]];
const examples=[...document.querySelectorAll('button[data-type]')];
const buffer=document.createElement('canvas');
buffer.width=buffer.height=128;
const flat=buffer.getContext('2d',{alpha:false});
const image=flat.createImageData(128,128);
const data=image.data;
const colors=new Uint8ClampedArray(768);
for(let k=0;k<256;k++){
  const t=k/255;
  colors[3*k]=8+248*Math.pow(t,.96);
  colors[3*k+1]=20+226*Math.pow(t,1.08);
  colors[3*k+2]=20+201*Math.pow(t,1.14);
}
const lang=()=>location.hash.toLowerCase()==='#it'?'it':'en';
let state={language:lang(),order:[0,1,2],positions:[64,64,64],kind:'base',task:0,waiting:true,err:null,item:null};
const w=k=>words[state.language][k];
const fmt=(x,n)=>Number(x).toFixed(n).replace('.',state.language==='it'?',':'.');
const valid=()=>state.item&&!state.item.prediction.ambiguous&&!state.item.prediction.near_vertical_axis;
let thread=null;
function setup(){
  try{
    const uri=URL.createObjectURL(new Blob([$('worker-code').textContent],{type:'text/javascript'}));
    thread=new Worker(uri);
    URL.revokeObjectURL(uri);
    thread.onmessage=e=>{
      if(e.data.task!==state.task)return;
      state.waiting=false;
      if(e.data.error){state.err=e.data.error}
      else {state.item=e.data;state.order=[0,1,2];state.positions=[64,64,64]}
      render()
    };
    thread.onerror=e=>{e.preventDefault();thread?.terminate();thread=null;state.err='engine';state.waiting=false;render()};
  }catch(err){state.err='engine';state.waiting=false;render()}
}
function use(kind,file){
  const task=++state.task;
  const cancel=state.waiting&&thread;
  if(cancel){thread.terminate();thread=null}
  state.kind=kind;state.item=null;state.err=null;
  state.waiting=true;
  if(kind==='file'&&!file){state.err='format';state.waiting=false;render();return}
  if(!thread)setup();
  render();
  if(thread)thread.postMessage({kind,file,task})
}
function describe(){
  const item=state.item;
  const ready=!!item;
  const answer=item?.prediction;
  const skip=!valid();
  const custom=state.kind==='file';
  $('source').textContent=custom?(ready?w('privateFile')+' · '+item.format:w('privateFile')):w('synthetic')+' · '+w(state.kind);
  $('error').hidden=!state.err;
  $('error').textContent=state.err?w(state.err):'';
  $('decision').textContent=w(state.waiting?'waiting':!ready?'failed':skip?'nosignal':'yes');
  $('meaning').textContent=ready?w(answer.near_vertical_axis?'near':skip?'no':'normal'):(state.waiting?w('reading'):'');
  $('advisory').hidden=!item?.structure?.low_structure;
  $('advisory').textContent=item?.structure?.low_structure?w('check')+' '+w('gap')+' '+fmt(item.structure.gap,4)+'.':'';
  $('vector').hidden=skip;
  $('score').textContent=ready?fmt(Math.abs(answer.score),6):'—';
  $('signal').hidden=!ready;
  $('threshold').textContent=w('threshold')+' '+fmt(.003,3);
  $('fill').style.width=(ready?Math.min(100,Math.max(0,100*Math.log10(Math.abs(answer.score)/.00025)/Math.log10(4000))):0)+'%';
  $('why').textContent=w(custom?'custom':'label');
  $('remark').textContent=w(custom?'customNote':state.kind==='weak'?'low':state.kind==='flip'?'mirror':'demo');
  $('explain').hidden=!!state.err;
  $('lab').dataset.state=state.waiting?'busy':!ready?'error':skip?'skip':'ready';
  if(skip)for(const key of ['x','y','z']){
    $(key+'n').textContent='';
    $(key+'r').style.width='0';
  }
  if(!skip)for(const [i,n] of answer.normal_zyx.entries()){
    const k=axes[i].toLowerCase();
    $(k+'n').textContent=(n>=0?'+':'−')+fmt(Math.abs(n),4);
    $(k+'r').style.left=(Math.min(0,n)*50+50)+'%';
    $(k+'r').style.width=(Math.abs(n)*50)+'%';
  }
  $('save').disabled=!ready;
  $('arrow').disabled=skip;
  for(const btn of examples)btn.setAttribute('aria-pressed',String(state.kind===btn.dataset.type));
  for(const name of ['first','second','depth','reset'])$(name).disabled=!ready;
}
function draw(canvas,face){
  const context=canvas.getContext('2d',{alpha:false});
  const size=canvas.width;
  context.fillStyle='#192e2a';context.fillRect(0,0,size,size);
  if(!state.item)return;
  const val=state.positions[face], [a,b]=basis[face], start=strides[face]*val;
  const cube=state.item.cube;
  for(let y=0,d=0;y<128;y++)for(let x=0;x<128;x++,d+=4){
    let u=3*cube[start+x*strides[a]+y*strides[b]];
    data[d]=colors[u]; data[d+1]=colors[u+1];data[d+2]=colors[u+2];data[d+3]=255;
  }
  flat.putImageData(image,0,0);context.imageSmoothingEnabled=true;
  context.imageSmoothingQuality='medium';
  context.drawImage(buffer,0,0,size,size);
  if(!$('arrow').checked||!valid())return;
  const n=state.item.prediction.normal_zyx, X=n[a],Y=n[b];
  const r=Math.hypot(X,Y),scale=size/512;
  context.save();context.translate(size/2,size/2);
  context.rotate(Math.atan2(Y,X));context.scale(scale,scale);
  const reach=171*r;
  const large=size>=500;
  context.lineCap='round';context.lineJoin='round';
  context.beginPath();
  if(reach>19){
    context.moveTo(-reach*.59,0); context.lineTo(reach,0);
    context.moveTo(reach-16,-11);context.lineTo(reach,0);context.lineTo(reach-16,11);
    context.lineWidth=large?9:13;context.strokeStyle='#11231fea';context.stroke();
    context.lineWidth=large?5:7;context.strokeStyle='#ffe18a';context.stroke();
  }
  context.beginPath();context.arc(0,0,large?8:11,0,2*Math.PI);
  context.fillStyle='#ffe18a';context.fill();context.strokeStyle='#0f2725';context.lineWidth=large?4:5;context.stroke();
  context.restore()
}
function repaint(){
  const main=state.order[0],value=state.positions[main];
  $('coord').textContent=w('slice')+' '+axes[main];
  $('depth').value=value; $('at').textContent=value;
  $('axis').textContent=planes[main][0]+' →   '+planes[main][1]+' ↓';
  $('minus').disabled=value===0||!state.item;
  $('plus').disabled=value===127||!state.item;
  ['biglabel','onelabel','twolabel'].forEach((label,i)=>{
    const face=state.order[i],text=planes[face]+' · '+axes[face]+state.positions[face];
    $(label).textContent=text;
    displays[i].setAttribute('aria-label',text);
    if(i)displays[i].parentNode.setAttribute('aria-label',w('zoom')+' '+planes[face]);
    draw(displays[i],face)
  });
}
function render(){
  document.documentElement.lang=state.language;
  document.title='Lamina · '+w('brand');
  document.querySelectorAll('[data-i]').forEach(x=>{x.textContent=w(x.dataset.i)});
  $('examples').setAttribute('aria-label',w('try'));
  for(const key of ['en','it'])$(key).setAttribute('aria-pressed',String(key===state.language));
  describe();repaint();
}
function move(v){
  if(!state.item)return;
  state.positions[state.order[0]]=Math.max(0,Math.min(127,v));
  repaint()
}
function exportResult(){
  const result=state.item;if(!result)return;
  const ans=result.prediction;
  const out={method:'Lamina: single-cube orientation / curved',version:1,
    input:{kind:result.kind==='file'?'local':('synthetic_'+result.kind),format:result.format,shape_zyx:[128,128,128]},
    threshold_abs_score:.003,threshold_abs_z:.90,
    decision:valid()?'suggest':'abstain',normal_zyx:valid()?ans.normal_zyx:null,
    texture_quality:{...result.structure,warning_threshold:.10},score:ans.score,weak_signal:ans.ambiguous,near_vertical_axis:ans.near_vertical_axis,
    convention:'Candidate direction of increasing layer index. Verify independently. No claim about ink or writing.'};
  try{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)+'\n'],{type:'application/json'}));
    a.download='lamina-orientation.json';
    document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }catch{state.err='saveError';render()}
}
for(const key of ['en','it'])$(key).onclick=()=>{state.language=key;render()};
for(const b of examples)b.onclick=()=>use(b.dataset.type);
$('save').onclick=exportResult;
$('depth').oninput=e=>move(Number(e.currentTarget.value));
$('minus').onclick=()=>move(state.positions[state.order[0]]-1);
$('plus').onclick=()=>move(state.positions[state.order[0]]+1);
$('arrow').onchange=repaint;
$('reset').onclick=()=>{state.positions=[64,64,64];repaint()};
for(let i=1;i<=2;i++)$(i===1?'first':'second').onclick=()=>{
  [state.order[0],state.order[i]]=[state.order[i],state.order[0]];
  repaint()
};
$('pick').onclick=()=>$('filepick').click();
$('filepick').onchange=e=>{const f=e.target.files[0];if(f)use('file',f);e.target.value=''};
let drag=0;
addEventListener('dragover',e=>{e.preventDefault();e.dataTransfer.dropEffect='copy'});
addEventListener('dragenter',e=>{e.preventDefault();if(e.dataTransfer.types.includes('Files')){drag++;$('drop').hidden=false}});
addEventListener('dragleave',()=>{drag=Math.max(0,drag-1);if(!drag)$('drop').hidden=true});
addEventListener('drop',e=>{e.preventDefault();drag=0;$('drop').hidden=true;
  use('file',e.dataTransfer.files.length===1?e.dataTransfer.files[0]:null)});
addEventListener('pagehide',e=>{if(!e.persisted){thread?.terminate();thread=null;state.item=null}});
use('base');
