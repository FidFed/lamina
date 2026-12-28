// Lamina edge voting and local rendering. Classic scripts and workers, no I/O.
(function (root) {
  "use strict";
  const limits = Object.freeze({
    maxVoxels: 67108864, maxScanBytes: 134283276, maxTiffBytes: 2097152,
    maxMetaBytes: 65536, maxSide: 512
  });
  const CUBE=128, PLANE=128*128, COUNT=128**3;
  const fail=(code,message)=>{throw Object.assign(new Error(message),{code});};
  const tag=x=>Object.prototype.toString.call(x);
  const isBytes=x=>ArrayBuffer.isView(x) && tag(x)==="[object Uint8Array]";
  function bytes(x,maximum,code) {
    if(!isBytes(x) || !x.length || tag(x.buffer)!=="[object ArrayBuffer]") {
      fail(code,"Provide a nonempty Uint8Array in private memory.");
    }
    if(x.byteLength>maximum) fail("size","An input file exceeds the local size limit.");
    return new DataView(x.buffer,x.byteOffset,x.byteLength);
  }
  function text(b,code) {
    try {return new TextDecoder("utf-8",{fatal:true}).decode(b);}
    catch {fail(code,"Expected UTF-8 text.");}
  }
  function even(x) {
    const n=Math.floor(x), f=x-n;
    return n+Number(f>.5 || (f===.5 && (n&1)));
  }

  // Strict subset of the Python-literal NPY dictionary. No code evaluation.
  function readScan(b) {
    const v=bytes(b,limits.maxScanBytes,"scan");
    const bad=()=>fail("npy","Expected a C-order 3D uint8 or uint16 NPY array, Z,Y,X.");
    if(b.length<12 || ![0x93,78,85,77,80,89].every((x,i)=>b[i]===x) ||
       b[6]<1 || b[6]>3 || b[7]!==0) bad();
    const off=b[6]===1?10:12, size=off===10?v.getUint16(8,true):v.getUint32(8,true);
    const start=off+size;
    if(size<36 || size>65536 || start>=b.length || start%16 || b[start-1]!==10) bad();
    const h=text(b.subarray(off,start),"npy");
    let pos=0,descr,shape;
    const space=()=>{while(pos<h.length && " \t\r\n".includes(h[pos])) ++pos;};
    function eat(c) {space(); if(h[pos]!==c) bad(); ++pos;}
    function quoted() {
      space();
      const quote=h[pos++];
      if(quote!=="'" && quote!=='"') bad();
      const end=h.indexOf(quote,pos);
      if(end<pos || end-pos>20) bad();
      const s=h.slice(pos,end); pos=end+1; return s;
    }
    function dim() {
      space();
      const begin=pos;
      while(pos<h.length && h[pos]>="0" && h[pos]<="9") ++pos;
      if(pos===begin || pos-begin>9 || h[begin]==="0") bad();
      return Number(h.slice(begin,pos));
    }
    const seen=new Set();
    eat("{");
    for(let i=0;i<3;i++) {
      if(i) eat(",");
      const k=quoted();
      if(seen.has(k)) bad();
      seen.add(k); eat(":"); space();
      if(k==="descr") descr=quoted();
      else if(k==="fortran_order") {
        if(!h.startsWith("False",pos)) bad();
        pos+=5;
      } else if(k==="shape") {
        eat("("); const z=dim(); eat(","); const y=dim(); eat(","); const x=dim();
        space(); if(h[pos]===",") ++pos;
        eat(")"); shape=[z,y,x];
      } else bad();
    }
    space(); if(h[pos]===",") ++pos;
    eat("}"); space();
    if(pos!==h.length || !/^(?:[|<>=]?u1|[<>]u2)$/.test(descr)) bad();
    const wide=descr.endsWith("2"), n=shape[0]*shape[1]*shape[2];
    if(!Number.isSafeInteger(n) || n>limits.maxVoxels || Math.min(...shape)<128) {
      fail("size","Each scan axis must have at least 128 samples. The scan exceeds the supported geometry or voxel limit.");
    }
    if(b.length!==start+n*(wide?2:1)) bad();
    return {shape,dtype:wide?"uint16":"uint8",wide,le:descr[0]==="<",v,start,b};
  }

  // Classic TIFF, single-channel IEEE float32, ordinary uncompressed strips.
  // Validate all offsets and lengths before allocating any coordinate plane.
  function readMap(b) {
    const v=bytes(b,limits.maxTiffBytes,"tiff"), n=b.length;
    const bad=()=>fail("tiff","Expected a single, uncompressed grayscale float32 TIFF with valid strips.");
    if(n<14 || !((b[0]===73 && b[1]===73)||(b[0]===77 && b[1]===77))) bad();
    const le=b[0]===73, u16=p=>v.getUint16(p,le), u32=p=>v.getUint32(p,le);
    const base=u32(4);
    if(u16(2)!==42 || base<8 || base>n-6) bad();
    const count=u16(base), last=base+2+12*count;
    if(count>128 || last>n-4 || u32(last)!==0) bad();
    const tags=new Map(), reserved=[[0,8],[base,last+4]];
    for(let k=base+2;k<last;k+=12) {
      const t=u16(k);
      if(tags.has(t) || [320,322,323,324,325,330,338].includes(t)) bad();
      tags.set(t,k);
    }
    function values(t,max=1) {
      const k=tags.get(t);
      if(k===undefined) bad();
      const type=u16(k+2), nr=u32(k+4);
      if((type!==3 && type!==4) || nr<1 || nr>max) bad();
      const step=type===3?2:4, length=nr*step;
      const ptr=length>4?u32(k+8):k+8;
      if(ptr>n-length) bad();
      if(length>4) reserved.push([ptr,ptr+length]);
      return Array.from({length:nr},(_,i)=>(type===3?u16:u32)(ptr+step*i));
    }
    const one=(key,df)=>tags.has(key)?values(key)[0]:df;
    const w=one(256), h=one(257);
    if(w===undefined || h===undefined || w<2 || h<2) bad();
    if(w>limits.maxSide+1 || h>limits.maxSide+1) fail("size","The mesh has too many vertices.");
    if(one(258)!==32 || one(339)!==3 || one(259,1)!==1 || one(262)!==1 ||
       one(277,1)!==1 || one(284,1)!==1 || one(274,1)!==1 || one(317,1)!==1 ||
       one(266,1)!==1 || one(254,0)!==0) bad();
    const rows=one(278,h);
    if(!rows) bad();
    const nStrips=Math.ceil(h/rows);
    const offsets=values(273,nStrips), lengths=values(279,nStrips);
    if(offsets.length!==nStrips || lengths.length!==nStrips) bad();
    for(let i=0;i<nStrips;i++) {
      const len=4*w*Math.min(rows,h-i*rows), start=offsets[i];
      if(lengths[i]!==len || start>n-len) bad();
      reserved.push([start,start+len]);
    }
    reserved.sort((a,b)=>a[0]-b[0]);
    for(let i=1;i<reserved.length;++i) if(reserved[i][0]<reserved[i-1][1]) bad();
    const coords=new Float32Array(w*h);
    for(let i=0,j=0;i<nStrips;i++) {
      for(let k=offsets[i],stop=k+lengths[i];k<stop;k+=4) coords[j++]=v.getFloat32(k,le);
    }
    return {w,h,coords};
  }

  function spacing(meta,pitch) {
    if(pitch==null) {
      bytes(meta,limits.maxMetaBytes,"meta");
      let scale;
      try {scale=JSON.parse(text(meta,"meta")).scale;}
      catch {fail("meta","Provide a valid meta.json with a scale pair or enter the sampling pitch.");}
      if(!Array.isArray(scale) || scale.length!==2 ||
         scale.some(v=>!Number.isFinite(v) || v<=0)) fail("meta","Expected two positive mesh scales.");
      pitch=even(1/scale[0]);
      if(Math.abs(scale[0]-scale[1])>1e-7 || Math.abs(pitch*scale[0]-1)>1e-5) {
        fail("pitch","Use an explicit integer sampling pitch for this mesh.");
      }
    }
    if(!Number.isInteger(pitch) || pitch<1 || pitch>128) fail("pitch","Choose 1 to 128 pixels per cell.");
    return pitch;
  }

  function parse(input) {
    if(!input || typeof input!=="object") fail("scan","Provide a scan and three mesh planes.");
    const {um}=input;
    if(!Number.isFinite(um)||um<7.5||um>10.5) fail("spacing","Expected isotropic spacing between 7.5 and 10.5 micrometres.");
    const scan=readScan(input.scan),pitch=spacing(input.meta,input.pitch);
    const planes=[input.x,input.y,input.z].map(readMap);
    const {w,h}=planes[0], width=(w-1)*pitch, height=(h-1)*pitch;
    if(planes.some(p=>p.w!==w||p.h!==h)) fail("tiff","The three coordinate planes must have identical dimensions.");
    if(Math.max(width,height)>limits.maxSide) fail("size","Select a smaller patch. Output is limited to 512 by 512 pixels.");
    const grid=planes.map(p=>p.coords);
    for(let k=0;k<3;k++) {
      const max=scan.shape[2-k]-1;
      for(const value of grid[k]) if(!Number.isFinite(value)||value<0||value>max) {
        fail("geometry","Every mesh vertex must be finite and inside this scan.");
      }
    }
    const info={shape:scan.shape.slice(),dtype:scan.dtype,vertices:[h,w],pitch,width,height,um};
    return {scan,info,grid};
  }

  // Match Image.fromarray(...).save(..., format="TIFF") for unsigned L / I;16.
  function writeTiff(layer,width,height) {
    if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||
       Math.max(width,height)>limits.maxSide) fail("size","Invalid TIFF dimensions.");
    const wide=ArrayBuffer.isView(layer)&&tag(layer)==="[object Uint16Array]";
    if((!wide&&!isBytes(layer)) || layer.length!==width*height) fail("tiff","Supply one unsigned layer of the requested size.");
    const data=new Uint8Array(122+layer.byteLength), v=new DataView(data.buffer);
    data[0]=data[1]=73; v.setUint16(2,42,true); v.setUint32(4,8,true); v.setUint16(8,9,true);
    let p=10;
    function field(key,type,value) {
      v.setUint16(p,key,true);v.setUint16(p+2,type,true);
      v.setUint32(p+4,1,true);v.setUint32(p+8,value,true);p+=12;
    }
    field(256,4,width);field(257,4,height);field(258,3,wide?16:8);
    field(259,3,1);field(262,3,1);field(273,4,122);
    field(278,4,height);field(279,4,layer.byteLength);field(284,3,1);
    if(wide) {
      for(let i=0;i<layer.length;i++) v.setUint16(122+2*i,layer[i],true);
    } else data.set(layer,122);
    return data;
  }

  function geometry(grid,w,j,u,v,du,dv,out,p,mid) {
    for(let k=0;k<3;++k) {
      const m=grid[k],a=m[j],b=m[j+1],c=m[j+w],d=m[j+w+1];
      out[p+k]=mid ? (a+b+c+d)*.25 : ((1-u)*a+u*b)*(1-v)+((1-u)*c+u*d)*v;
      du[k]=(b-a)*(1-v)+(d-c)*v;
      dv[k]=(c-a)*(1-u)+(d-b)*u;
    }
    const x=du[1]*dv[2]-du[2]*dv[1], y=du[2]*dv[0]-du[0]*dv[2], z=du[0]*dv[1]-du[1]*dv[0];
    const len=Math.sqrt(x*x+y*y+z*z);
    if(len<1e-7 || (mid&&len===1e-7)) return false;
    out[p+3]=x/len;out[p+4]=y/len;out[p+5]=z/len;
    return true;
  }
  function surface(grid,{width,height,pitch,vertices}) {
    const xyz=new Float64Array(6*width*height), w=vertices[1];
    const du=new Float64Array(3),dv=new Float64Array(3);
    let nx=0,ny=0,nz=0,p=0;
    for(let y=0;y<height;y++) {
      const i=Math.floor(y/pitch)*w, v=(y%pitch+.5)/pitch;
      for(let x=0;x<width;x++,p+=6) {
        const j=i+Math.floor(x/pitch),u=(x%pitch+.5)/pitch;
        if(!geometry(grid,w,j,u,v,du,dv,xyz,p,false)) fail("geometry","Degenerate mesh cell.");
        nx+=xyz[p+3];ny+=xyz[p+4];nz+=xyz[p+5];
      }
    }
    const count=width*height;
    nx/=count;ny/=count;nz/=count;
    const norm=Math.sqrt(nx*nx+ny*ny+nz*nz);
    const varied=()=>fail("geometry","Surface normals vary too much. Use a smaller regular patch.");
    if(norm<.1) varied();
    nx/=norm;ny/=norm;nz/=norm;
    for(let p=0;p<xyz.length;p+=6) if(xyz[p+3]*nx+xyz[p+4]*ny+xyz[p+5]*nz<.5) varied();
    return xyz;
  }

  // Keep the original precision for interpolation. Only the predictor sees bytes.
  function crop(scan,origin) {
    const [z,y,x]=origin,sy=scan.shape[1],sx=scan.shape[2];
    const data=scan.wide?new Uint16Array(COUNT):new Uint8Array(COUNT);
    for(let i=0,k=0;i<CUBE;i++) for(let j=0;j<CUBE;j++,k+=CUBE) {
      const pos=(((z+i)*sy+y+j)*sx+x);
      if(scan.wide) {
        let p=scan.start+pos*2;
        for(let l=0;l<CUBE;l++,p+=2) data[k+l]=scan.v.getUint16(p,scan.le);
      } else {
        const start=scan.start+pos;
        data.set(scan.b.subarray(start,start+CUBE),k);
      }
    }
    return data;
  }

  function prepare(input) {
    const {info,grid,scan}=parse(input);
    const xyz=surface(grid,info), [h,w]=info.vertices;
    const sampled=[],seen=new Set(),crops=[];
    const du=new Float64Array(3),dv=new Float64Array(3),t=new Float64Array(6);
    for(let i=1;i<=3;i++) for(let j=1;j<=3;j++) {
      const y=Math.floor((h-1)*i/4),x=Math.floor((w-1)*j/4);
      const rec={cell_yx:[y,x],vote:null};
      const entry={rec};
      sampled.push(entry);
      if(!geometry(grid,w,y*w+x,.5,.5,du,dv,t,0,true)) {
        rec.status="invalid_cell"; continue;
      }
      const pt=rec.point_zyx=[t[2],t[1],t[0]];
      rec.surface_normal_xyz=[t[3],t[4],t[5]];
      if(pt.some((a,d)=>a<63||a>=info.shape[d]-64)) {
        rec.status="outside_scan"; continue;
      }
      const origin=rec.origin_zyx=pt.map(a=>Math.floor(a)-63);
      rec.center_xyz_vox=origin.map(a=>a+63.5).reverse();
      rec.center_zyx_um=origin.map(a=>info.um*(a+63.5));
      const key=origin.join(",");
      if(seen.has(key)) {rec.status="duplicate_crop";continue;}
      seen.add(key);
      const data=crop(scan,origin);
      crops.push({origin,data});
      entry.data=data;
    }
    return {info,xyz,sampled,crops};
  }

  async function digest(data) {
    try {
      const hash=await root.crypto.subtle.digest("SHA-256",data);
      return Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,"0")).join("");
    } catch {fail("crypto","SHA-256 requires Web Crypto in a secure local context.");}
  }
  async function observe({rec,data},evaluate) {
    if(!data) return;
    let raw=data;
    if(data.BYTES_PER_ELEMENT===2) {
      raw=new Uint8Array(COUNT);
      // The odd divisor means a half-integer cannot occur here.
      for(let i=0;i<COUNT;i++) raw[i]=Math.round(data[i]/257);
    }
    rec.ct_sha256=await digest(raw);
    let k=1;
    while(k<COUNT && raw[0]===raw[k]) ++k;
    if(k===COUNT) {rec.status="constant_ct";return;}
    let e;
    try {e=evaluate(raw).edge;} catch {fail("engine","Lamina could not evaluate this CT crop.");}
    if(!e || !Array.isArray(e.normal_zyx)||e.normal_zyx.length!==3 ||
       !e.normal_zyx.every(Number.isFinite)||!Number.isFinite(e.score) ||
       typeof e.abstain!=="boolean" || typeof e.near_vertical_axis!=="boolean") {
      fail("engine","Expected a finite Lamina edge estimate.");
    }
    const [z,y,x]=e.normal_zyx, length=Math.sqrt(x*x+y*y+z*z);
    if(Math.abs(length-1)>.0002) fail("engine","Expected a unit orientation vector.");
    const n=rec.surface_normal_xyz;
    const dot=Math.max(-1,Math.min(1,(n[0]*x+n[1]*y+n[2]*z)/length));
    Object.assign(rec,{cosine:dot,score:e.score,local_normal_xyz:[x,y,z],
                       method:"edge",near_vertical_axis:e.near_vertical_axis});
    if(Math.abs(e.score)<.001 || e.abstain) {rec.status="weak_signal";return;}
    if(Math.abs(dot)<.50) {rec.status="inconsistent_axes";return;}
    rec.status="ok"; rec.vote=dot<0?"reverse":"keep";
  }

  function ballot(samples,info) {
    const reverse=samples.filter(r=>r.vote==="reverse").length;
    const keep=samples.filter(r=>r.vote==="keep").length;
    const n=reverse+keep;
    const status=n<5?"insufficient_votes":5*Math.max(reverse,keep)<4*n?"mixed_votes":"ok";
    const decision=status!=="ok"?"abstain":reverse>keep?"reverse":"keep";
    return {decision,status,reverse,keep,abstentions:9-n,
      add_flip_normals:decision==="abstain"?null:decision==="reverse",
      normal_convention:"inward",mesh_normal:"dP/dU cross dP/dV in XYZ",
      rectangle_yxhw:[0,0,info.vertices[0]-1,info.vertices[1]-1],
      spacing_um:[info.um,info.um,info.um],samples,method:"edge",level:0};
  }

  function draw(xyz,crops,step,wide) {
    const size=xyz.length/6;
    const out=wide?new Uint16Array(size):new Uint8Array(size);
    let last=0;
    for(let k=0,p=0;k<size;k++,p+=6) {
      const x=xyz[p]+xyz[p+3]*step,y=xyz[p+1]+xyz[p+4]*step,z=xyz[p+2]+xyz[p+5]*step;
      const ix=Math.floor(x),iy=Math.floor(y),iz=Math.floor(z);
      const a=z-iz,b=y-iy,c=x-ix;
      // All eight neighbours must lie inside a single inspected cube.
      let n=0, t=-1;
      for(;n<crops.length;n++) {
        const o=crops[last].origin, dx=ix-o[2],dy=iy-o[1],dz=iz-o[0];
        if(dx>=0&&dx<127&&dy>=0&&dy<127&&dz>=0&&dz<127) {
          t=(dz*CUBE+dy)*CUBE+dx; break;
        }
        if(++last===crops.length) last=0;
      }
      if(t<0) fail("coverage","The inspected CT cubes do not cover the stack. Use a smaller patch.");
      const d=crops[last].data,j=t+PLANE;
      const lo=(1-b)*((1-c)*d[t]+c*d[t+1])+b*((1-c)*d[t+128]+c*d[t+129]);
      const hi=(1-b)*((1-c)*d[j]+c*d[j+1])+b*((1-c)*d[j+128]+c*d[j+129]);
      out[k]=even((1-a)*lo+a*hi);
    }
    return out;
  }

  async function render(input,evaluate,onProgress) {
    if(typeof evaluate!=="function") fail("engine","Pass the evaluator returned by createLamina.");
    // Take all snapshots before the first await or progress callback.
    const {info,xyz,sampled,crops}=prepare(input);
    const {width,height,pitch,dtype}=info;
    for(let i=0;i<9;i++) {
      await observe(sampled[i],evaluate);
      if(onProgress) onProgress({stage:"vote",done:i+1,total:9});
    }
    const report=ballot(sampled.map(x=>x.rec),info);
    if(report.decision==="abstain") return {info,report,layers:null,tiffs:null};
    const order=report.decision==="keep"?1:-1,layers=[],tiffs=[],hashes={};
    for(let i=0;i<17;i++) {
      const plane=draw(xyz,crops,(i-8)*order,dtype==="uint16");
      const tiff=writeTiff(plane,width,height);
      hashes[String(i).padStart(2,"0")+".tif"]=await digest(tiff);
      layers.push(plane); tiffs.push(tiff);
      if(onProgress) onProgress({stage:"layer",done:i+1,total:17});
    }
    report.render={shape:[17,height,width],pixels_per_cell:pitch,
      voxel_offsets:Array.from({length:17},(_,i)=>i-8),sample_offset:"half of a pixel",
      interpolation:"bilinear surface, trilinear CT, nearest-even integer output",
      orientation:"increasing layer index towards the estimated inward side",value_type:dtype};
    report.tiff_sha256=hashes;
    return {info,report,layers,tiffs};
  }

  root.LaminaRender=Object.freeze({limits,inspect:input=>parse(input).info,render,writeTiff});
})(globalThis);
