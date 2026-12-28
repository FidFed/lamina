(()=>{
const $=id=>document.getElementById(id);
let lang=location.hash==='#it'?'it':'en';
const msg=k=>words[k]?.[lang==='it'?1:0]||'';
const say=(id,v)=>{$(id).textContent=v};
const press=(el,on)=>el.setAttribute('aria-pressed',String(!!on));
const number=(n,d=3)=>Number(n).toFixed(d).replace('.',lang==='it'?',':'.');
const fmt=i=>String(i).padStart(2,'0');
const keys=['scan','x','y','z','meta'];
let files={},mode='demo',phase='idle',result=null,info=null,job=null,fault='',sample=4,depth=6,full=false;
let stage='reading',done=0,total=0;
function refreshInput(){
 $('names').replaceChildren(...keys.map((k,i)=>{
  const el=document.createElement('span');
  el.className='file'+(files[k]?' set':'');
  el.textContent=(files[k]?'✓ ':'· ')+['*.npy','x.tif','y.tif','z.tif','meta.json'][i];
  return el
 }));
}
function paint(c,a){
 const {width:w,height:h,dtype}=info;
 const [lo,hi]=full?[0,dtype==='uint16'?65535:255]:result.range;
 if(c.width!==w)c.width=w;
 if(c.height!==h)c.height=h;
 const ctx=c.getContext('2d',{alpha:false}),img=ctx.createImageData(w,h),bytes=img.data;
 for(let i=0,k=0;i<a.length;i++,k+=4){
  const v=(a[i]-lo)*255/(hi-lo);
  bytes[k]=v;bytes[k+1]=v;bytes[k+2]=v;bytes[k+3]=255;
 }
 ctx.putImageData(img,0,0);
}
function showDepth(n,move=true){
 if(!result?.layers)return;
 depth=Math.max(0,Math.min(16,n));
 paint($('view'),result.layers[depth]);
 const delta=depth-8;
 const where=!delta?msg('center'):number(Math.abs(delta)*info.um,2)+' µm '+msg(delta<0?'outside':'inside');
 $('depth').value=depth;
 $('depth').setAttribute('aria-valuetext',fmt(depth)+' · '+where);
 $('view').setAttribute('aria-label',msg('depth')+' '+fmt(depth)+' · '+where);
 $('back').disabled=depth===0;$('next').disabled=depth===16;
 say('depthText',fmt(depth)+' / 16');say('position',where);
 const row=$('film');
 Array.from(row.children).forEach((el,i)=>{
  press(el,i===depth);
  el.setAttribute('aria-label',msg('depth')+' '+fmt(i));
  if(move&&depth===i&&row.scrollWidth>row.clientWidth){
    const shift=el.getBoundingClientRect().left-row.getBoundingClientRect().left;
    if(shift<3||shift+el.clientWidth>row.clientWidth-3)row.scrollLeft+=shift-(row.clientWidth-el.clientWidth)/2;
  }
 });
}
function displayLayers(){
 const has=!!result?.layers;
 for(const id of ['depth','back','next','fullrange'])$(id).disabled=!has;
 $('modal').hidden=has;
 press($('fullrange'),full);say('fullrange',msg(full?'auto':'display'));
 const row=$('film');row.replaceChildren();
 if(!has){
  $('view').width=100;$('view').height=100;$('view').removeAttribute('aria-label');
  $('depth').value=0;$('depth').removeAttribute('aria-valuetext');
  say('depthText','— / 16');say('position','—');return
 }
 result.layers.forEach((a,i)=>{
   const b=document.createElement('button'),c=document.createElement('canvas'),s=document.createElement('span');
   paint(c,a);s.textContent=fmt(i);b.append(c,s);
   b.onclick=()=>showDepth(i);row.append(b);
 });
 showDepth(depth);
}
function focusVote(i){
 if(!result?.report)return;
 sample=i;
 const v=result.report.samples[sample];
 Array.from($('nine').children).forEach((b,k)=>press(b,k===i));
 say('spot',msg('point')+' '+(i+1)+' · '+msg('cell')+' '+v.cell_yx.join(', '));
 say('verdict',msg((v.vote||'none')+'Short'));
 const measures=[];
 for(const [tag,k,places] of [['signal','score',5],['cos','cosine',3]]){
  if(Number.isFinite(v[k])){
    const span=document.createElement('span');span.textContent=msg(tag)+' '+number(v[k],places);measures.push(span)
  }
 }
 $('measure').replaceChildren(...measures);say('signal',msg(v.status));
}
function displayVotes(){
 $('ballot').hidden=!result;
 const block=$('nine'),counts=$('tallies');block.replaceChildren();counts.replaceChildren();
 $('warning').hidden=true;say('warning','');say('spot','');say('signal','');say('verdict','');$('measure').replaceChildren();
 if(!result)return;
 const r=result.report;
 for(const v of r.samples){
  const i=block.childElementCount,b=document.createElement('button');
  b.className=v.vote||'none';b.textContent=v.vote==='keep'?'↑':v.vote==='reverse'?'↓':'·';
  b.title=msg('point')+' '+(i+1)+' · '+msg(b.className+'Short')+' · '+msg(v.status);
  b.setAttribute('aria-label',b.title);b.onclick=()=>focusVote(i);block.append(b)
 }
 for(const [k,n] of [['keep',r.keep],['reverse',r.reverse],['none',r.abstentions]]){
  const line=document.createElement('div'),num=document.createElement('b');
  num.textContent=n;
  line.append(num,document.createTextNode(msg(k+'Short')));counts.append(line);
 }
 focusVote(sample);
 const notes=[];
 if(result?.manifest){
  const registration=JSON.parse(result.manifest).browser.registration;
  if(registration){
   say('output',$('output').textContent+' '+msg('bundleOK'));
   if(registration.chunk_policy==='allow_implicit_fill')notes.push(msg('filled'))
  }
 }
 if(r.samples.some(v=>v.near_vertical_axis))notes.push(msg('warning'));
 if(notes.length){$('warning').hidden=false;say('warning',notes.join(' '))}
}
function progress(){
 const s=stage==='reading'?msg('reading'):msg(stage)+' · '+done+' / '+total;
 $('progress').value=stage==='reading'?0:(stage==='layer'?9:0)+done;
 say('modaltext',s);say('why',s);
}

function display(){
 $('lab').dataset.state=phase;
 const available=!!result?.output;
 $('download').disabled=!available;$('report').disabled=!result;$('example').disabled=!result?.example;
 $('problem').hidden=!fault;say('problem',fault?msg(fault+'Error')||msg('engineError'):'');
 $('progress').hidden=phase!=='loading';
 $('open').setAttribute('aria-expanded',String(!$('input').hidden));
 for(const b of document.querySelectorAll('[data-mode]'))press(b,mode===b.dataset.mode);
 say('material',mode==='file'?msg('file'):msg('sim')+' · '+msg(mode));
 say('size',!info?'':info.width+' × '+info.height+' · '+info.dtype+' · '+number(info.um)+' µm');
 for(const id of ['examples','depth','back','next','nine'])$(id).setAttribute('aria-label',msg(id==='examples'?'try':id));
 say('output',result?msg(available?'outputFull':'outputSmall'):'');
 if(result){
  const r=result.report;
  say('state',msg(available?'success':'insufficient'));
  say('decision',msg(r.decision));
  say('why',msg(available?r.decision+'Why':r.status));
  say('modaltitle',msg('noStack'));say('modaltext',msg('noStackHint'));
 }else{
  const header=msg(phase==='idle'?'waiting':phase);
  say('modaltitle',header);say('state',header);
  say('decision',phase==='loading'?msg(stage):msg(phase==='idle'?'waiting':'error'));
  if(phase==='loading')progress();
  else{
   const detail=msg(phase==='idle'?'idle':'please');say('why',detail);say('modaltext',detail)
  }
 }
 refreshInput();displayVotes();displayLayers();
}
function locale(l){
 lang=l;
 document.documentElement.lang=l;
 document.title='Lamina · '+msg('brand');
 for(const el of document.querySelectorAll('[data-i]'))el.textContent=msg(el.dataset.i);
 for(const id of ['en','it'])press($(id),id===l);
 $('pitch').placeholder='meta.json';$('spacing').placeholder=l==='it'?'7,5 – 10,5':'7.5 – 10.5';
 display();
}
function stop(){
 if(job){job.worker?.terminate();URL.revokeObjectURL(job.url);job=null}
}
function wipe(status,code=''){
 stop();full=false;depth=6;sample=4;result=null;info=null;
 stage='reading';done=0;total=0;phase=status;fault=code;display();
}
function fail(code){wipe('error',code)}
function newJob(choice){
 mode=choice;
 if(mode!=='file')$('input').hidden=true;
 wipe('loading');
 const spacing=Number($('spacing').value.trim().replace(',','.')),p=$('pitch').value.trim();
 if(mode==='file'){
  if(!['scan','x','y','z'].every(k=>files[k]))return fail('scan');
  if(!/^[0-9]+([.,][0-9]+)?$/.test($('spacing').value.trim())||!Number.isFinite(spacing)||spacing<7.5||spacing>10.5)return fail('spacing');
  if(p===''&&!files.meta)return fail('meta');
  if(p!==''&&(!/^[0-9]+$/.test(p)||Number(p)<1||Number(p)>128))return fail('pitch');
 }
 try{
  const source=new Blob([$('engine').textContent],{type:'text/javascript'});
  job={url:URL.createObjectURL(source)};
  const w=new Worker(job.url);job.worker=w;
  w.onerror=e=>{e.preventDefault();if(job?.worker===w)fail('engine')};
  w.onmessageerror=()=>{if(job?.worker===w)fail('engine')};
  w.onmessage=e=>{
   if(job?.worker!==w)return;
   const data=e.data;
   if(data.type==='read'){info=data.info;display()}
   else if(data.type==='progress'){
    stage=data.stage;done=data.done;total=data.total;say('decision',msg(stage));progress();
   }else if(data.type==='finished'){
    stop();result=data;info=result.info;phase=result.report.decision;display()
   }else fail(data.code||'engine');
  };
  w.postMessage({mode,spacing,pitch:p===''?null:Number(p),files:mode==='file'?files:null});
 }catch{fail('engine')}
}
function select(items){
 mode='file';$('input').hidden=false;
 const selected={...files};
 if(!items.length||items.length>5)return fail('type');
 for(const f of items){
  const name=f.name.toLowerCase(),k=name.endsWith('.npy')?'scan':name==='meta.json'?'meta':/^[xyz]\.tiff?$/.test(name)?name[0]:'';
  if(!k)return fail('type');
  if(selected[k])return fail('duplicate');
  if(!f.size||f.size>(k==='scan'?134283276:k==='meta'?65536:2097152))return fail('size');
  selected[k]=f;
 }
 files=selected;
 wipe('idle');
}
function download(blob,name){
 if(!blob)return;
 const url=URL.createObjectURL(blob),el=document.createElement('a');
 el.href=url;el.download=name;document.body.appendChild(el);el.click();el.remove();
 setTimeout(()=>URL.revokeObjectURL(url),2000);
}
for(const id of ['en','it'])$(id).onclick=()=>{locale(id);try{history.replaceState(null,'','#'+id)}catch{}};
for(const el of document.querySelectorAll('[data-mode]'))el.onclick=()=>newJob(el.dataset.mode);
$('open').onclick=()=>{$('input').hidden=!$('input').hidden;$('open').setAttribute('aria-expanded',String(!$('input').hidden))};
$('browse').onclick=()=>$('files').click();
$('files').onchange=()=>{const a=Array.from($('files').files);$('files').value='';if(a.length)select(a)};
$('clear').onclick=()=>{files={};for(const k of ['spacing','pitch','files'])$(k).value='';mode='file';wipe('idle')};
$('go').onclick=()=>newJob('file');
for(const id of ['pitch','spacing'])$(id).oninput=()=>{if(mode==='file'&&(result||fault||job))wipe('idle')};
for(const type of ['dragover','drop'])document.addEventListener(type,e=>{if(e.dataTransfer?.types.includes('Files'))e.preventDefault()});
const zone=$('input');
zone.ondragover=e=>{e.preventDefault();zone.classList.add('drag')};
zone.ondragleave=()=>zone.classList.remove('drag');
zone.ondrop=e=>{e.preventDefault();zone.classList.remove('drag');select(Array.from(e.dataTransfer.files))};
$('depth').oninput=e=>showDepth(+e.target.value);
$('back').onclick=()=>showDepth(depth-1);$('next').onclick=()=>showDepth(depth+1);
$('fullrange').onclick=()=>{full=!full;displayLayers()};
$('download').onclick=()=>download(result?.output,'lamina-'+mode+'-stack.zip');
$('report').onclick=()=>{if(result)download(new Blob([result.manifest],{type:'application/json'}),'lamina-'+mode+'-order.json')};
$('example').onclick=()=>download(result?.example,'lamina-'+mode+'-input.zip');
addEventListener('pagehide',stop);
addEventListener('pageshow',e=>{if(e.persisted&&phase==='loading')newJob(mode)});
locale(lang);newJob('demo');
})();
