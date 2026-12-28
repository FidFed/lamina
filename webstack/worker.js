'use strict';
@@WASMAPI@@
@@RENDER@@
@@PHANTOM@@
@@ZIP@@
const ready=createLamina(Uint8Array.from(atob('@@WASM@@'),c=>c.charCodeAt(0)));
ready.catch(()=>{});

function bad(code='mismatch'){throw Object.assign(Error(),{code})}
async function inspectBundle(input,info){
 if(!input.meta)return null;
 let wrapper;
 try{wrapper=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(input.meta))}
 catch{bad('meta')}
 if(!wrapper||typeof wrapper!=='object'||Array.isArray(wrapper))bad('meta');
 if(!Object.hasOwn(wrapper,'lamina'))return null;
 const p=wrapper.lamina;
 const vect=(v,n,cond)=>Array.isArray(v)&&v.length===n&&v.every(cond);
 const natural=n=>Number.isSafeInteger(n)&&n>=0;
 const vec=v=>vect(v,3,natural);
 if(p==null||p.version!==1||p.level!==0||!p.sha256||p.dtype!==info.dtype||!vec(p.shape_zyx)||
    !vec(p.source_shape_zyx)||!vec(p.origin_zyx)||!vec(p.stop_zyx_exclusive)||
    !vect(p.cells_yxhw,4,natural)||!vect(p.source_origin_zyx_um,3,Number.isFinite)||
    !vect(p.crop_origin_zyx_um,3,Number.isFinite)||!vect(p.vote_origins_zyx,9,vec)||
    !['require_files','allow_implicit_fill'].includes(p.chunk_policy))bad();
 if(!Number.isFinite(p.spacing_um)||Math.abs(p.spacing_um-info.um)>1e-6)bad('wrongSpacing');
 if(p.pixels_per_cell!==info.pitch||p.cells_yxhw[2]+1!==info.vertices[0]||
    p.cells_yxhw[3]+1!==info.vertices[1]||!vect(wrapper.scale,2,a=>Number.isFinite(a)&&Math.abs(info.pitch*a-1)<1e-7))bad();
 for(let i=0;i<3;i++){
  const n=info.shape[i],origin=p.origin_zyx[i],end=p.stop_zyx_exclusive[i];
  if(p.shape_zyx[i]!==n||origin+n!==end||end>p.source_shape_zyx[i]||
     Math.abs(p.source_origin_zyx_um[i]+origin*p.spacing_um-p.crop_origin_zyx_um[i])>1e-6)bad();
 }
 for(const [name,b] of [['ct.npy',input.scan],['x.tif',input.x],['y.tif',input.y],['z.tif',input.z]]){
  let bytes;
  try{bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',b))}catch{bad('crypto')}
  const digest=Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('');
  if(p.sha256[name]!==digest)bad();
 }
 return p;
}
function registration(p,report){
 const positions=report.samples.map((s,i)=>{
  if(!s.origin_zyx||s.origin_zyx.some((x,k)=>x!==p.vote_origins_zyx[i][k]))bad();
  return s.origin_zyx.map((x,k)=>x+p.origin_zyx[k])
 });
 return {version:1,level:0,source_shape_zyx:p.source_shape_zyx,origin_zyx:p.origin_zyx,
  source_origin_zyx_um:p.source_origin_zyx_um,crop_origin_zyx_um:p.crop_origin_zyx_um,
  cells_yxhw:p.cells_yxhw,spacing_um:p.spacing_um,vote_origins_source_zyx:positions,
  chunk_policy:p.chunk_policy,matching_input_digests:true};
}
onmessage=async e=>{
 const {mode,files,spacing,pitch}=e.data;
 try{
  let input;
  if(mode==='file'){
   input={um:spacing,pitch};
   for(const name of ['scan','x','y','z','meta']){
    if(name==='meta'&&!files.meta)continue;
    const f=files[name],max=LaminaRender.limits[name==='scan'?'maxScanBytes':name==='meta'?'maxMetaBytes':'maxTiffBytes'];
    if(!f||!f.size||f.size>max)throw Object.assign(Error(),{code:'size'});
    input[name]=new Uint8Array(await f.arrayBuffer());
   }
  }else input=laminaPhantom(mode);
  const info=LaminaRender.inspect(input);
  postMessage({type:'read',info});
  const receipt=await inspectBundle(input,info);
  const evaluate=await ready;
  const result=await LaminaRender.render(input,evaluate,v=>postMessage({type:'progress',...v}));
  const {layers,tiffs,report}=result;
  const synthetic=mode!=='file';
  const example=synthetic?makeLocalZIP([['ct.npy',input.scan],['x.tif',input.x],['y.tif',input.y],['z.tif',input.z],['meta.json',input.meta]]):null;
  const full={...report,browser:{scan_shape_zyx:info.shape,vertex_shape_yx:info.vertices,dtype:info.dtype,pixels_per_cell:info.pitch,example:synthetic?mode:null,
    coordinate_system:'local crop, voxel indices; XYZ mesh; ZYX NPY; voxel origin (0,0,0)',purpose:'Local review. No physical orientation or ink is certified.'}};
  if(receipt)full.browser.registration=registration(receipt,report);
  const manifest=JSON.stringify(full,null,2)+'\n';
  const output=tiffs?makeLocalZIP([...tiffs.map((b,k)=>[String(k).padStart(2,'0')+'.tif',b]),['order.json',manifest]]):null;
  let range=null;
  if(layers){
   const hist=new Uint32Array(info.dtype==='uint16'?65536:256);
   for(const img of layers)for(let i=0;i<img.length;i++)hist[img[i]]++;
   const total=layers.length*info.width*info.height;
   function quant(p){let c=0;for(let i=0;i<hist.length;i++){c+=hist[i];if(c>=p*total)return i}return hist.length-1}
   range=[quant(.01),quant(.99)];
   if(range[1]<=range[0])range=[0,hist.length-1];
  }
  postMessage({type:'finished',info,report,example,output,layers,range,manifest},layers?layers.map(a=>a.buffer):[]);
 }catch(f){
  postMessage({type:'error',code:typeof f.code==='string'?f.code:'engine'});
 }
};
