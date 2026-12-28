/* Minimal ZIP32, store only. Entry names are fixed by the caller. */
(function(root){
  'use strict';
  const enc=new TextEncoder();
  const table=Uint32Array.from({length:256},(_,b)=>{
    for(let i=0;i<8;i++)b=(b&1)?(b>>>1)^0xedb88320:b>>>1;
    return b>>>0;
  });
  const crc=buf=>{
    let c=0xffffffff;
    for(const n of buf)c=(c>>>8)^table[(c^n)&255];
    return (~c)>>>0;
  };
  const vv=n=>new DataView(new ArrayBuffer(n));
  const short=(arr,o,x)=>arr.setUint16(o,x,true);
  const long=(arr,o,x)=>arr.setUint32(o,x,true);
  function zip(files){
    if(!Array.isArray(files)||files.length<1||files.length>32)throw Error('entry count');
    const data=[],dir=[],seen=new Set();let offset=0,len=0;
    for(const [name,source] of files){
      if(!/^(?:\d{2}\.tif|order\.json|[xyz]\.tif|meta\.json|ct\.npy)$/.test(name)||seen.has(name))throw Error('entry name');
      seen.add(name);
      const n=enc.encode(name),f=typeof source==='string'?enc.encode(source):source;
      if(!(f instanceof Uint8Array)||!f.length||f.length>140000000)throw Error('entry size');
      const hash=crc(f),local=vv(30),hdr=vv(46);
      long(local,0,0x04034b50);short(local,4,20);short(local,12,0x5d9c);
      long(local,14,hash);long(local,18,f.length);long(local,22,f.length);short(local,26,n.length);
      long(hdr,0,0x02014b50);short(hdr,4,20);
      new Uint8Array(hdr.buffer).set(new Uint8Array(local.buffer,4,26),6);
      long(hdr,42,offset);
      data.push(local.buffer,n,f);dir.push(hdr.buffer,n);
      offset+=30+n.length+f.length;len+=46+n.length;
      if(offset>145000000)throw Error('ZIP limit');
    }
    const end=vv(22);
    long(end,0,0x06054b50);short(end,8,data.length/3);short(end,10,dir.length/2);
    long(end,12,len);long(end,16,offset);
    return new Blob([...data,...dir,end.buffer],{type:'application/zip'});
  }
  root.makeLocalZIP=zip;
})(globalThis);
