// Deterministic two-sided fibre phantom in local coordinates. No scroll data.
(function (root) {
  "use strict";
  const enc=new TextEncoder();
  const trig=Float64Array.from({length:4096},(_,i)=>Math.sin(i*Math.PI/2048));
  const wave=x=>trig[Math.floor(x*4096)&4095];
  const tilt=(y,z)=>.185*y-.105*z+.0008*y*z+1.4*wave(y/145+z/155)+.60*wave(y/79-z/116);

  function plane(f,width) {
    const b=new Uint8Array(134+4*f.length), view=new DataView(b.buffer);
    b[0]=b[1]=73; view.setUint16(2,42,true);view.setUint32(4,8,true);view.setUint16(8,10,true);
    let p=10;
    for(const [key,kind,val] of [[256,4,width],[257,4,width],[258,3,32],[259,3,1],
        [262,3,1],[273,4,134],[278,4,width],[279,4,4*f.length],[284,3,1],[339,3,3]]) {
      view.setUint16(p,key,true);view.setUint16(p+2,kind,true);
      view.setUint32(p+4,1,true);view.setUint32(p+8,val,true);p+=12;
    }
    for(let i=0;i<f.length;++i) view.setFloat32(134+4*i,f[i],true);
    return b;
  }

  function volume(n,wide,weak) {
    const b=new Uint8Array(128+n**3*(wide?2:1));
    const view=new DataView(b.buffer);
    const header="{'descr': '"+(wide?"<u2":"|u1")+"', 'fortran_order': False, 'shape': ("+n+", "+n+", "+n+"), }";
    b.set([147,78,85,77,80,89,1,0,118,0]);b.set(enc.encode(header.padEnd(117," ")+"\n"),10);
    const mid=(n-1)/2;
    let seed=36501;
    const noise=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296-.5;};
    for(let z=0,k=0;z<n;z++) for(let y=0;y<n;y++) {
      const yy=y-mid,zz=z-mid,base=mid+tilt(yy,zz);
      const warp=.39*wave(zz/16+yy/49);
      for(let x=0;x<n;x++,k++) {
        let value;
        if(weak) {
          // A nonconstant slab with depth contrast but no in-plane fibres.
          value=126+54*wave(.25+(mid-x)/23.6);
        } else {
          const t=base-x+.3*wave(zz/47-(mid-x)/45+yy/98);
          const u=.25+t/23.6+.024*wave(t/40+yy/64);
          const s=wave(u),c=wave(u+.25);
          const zFibres=.72*wave((zz+warp)/8+t/83)+.32*wave(zz/4.7-t/39+yy/91);
          const yFibres=.77*wave((yy-warp)/8.6-t/52)+.24*wave(yy/4.3+t/40-zz/64);
          value=121+55*s+18*(1+c)*zFibres+19*(1-c)*yFibres+
                4*wave(t/4.2+yy/29)+(noise()+noise()+noise())*14;
        }
        if(wide) view.setUint16(128+2*k,Math.max(0,Math.min(65535,Math.round(value*257))),true);
        else b[128+k]=Math.max(0,Math.min(255,Math.round(value)));
      }
    }
    return b;
  }

  root.laminaPhantom=function laminaPhantom(mode="demo", options={}) {
    if(!["demo","flip","weak"].includes(mode)) throw new RangeError("Choose demo, flip or weak.");
    const {cells=5,pitch=(cells===5?20:16),uint16=false}=options;
    if(!Number.isInteger(cells)||cells<4||cells>8 || !Number.isInteger(pitch) ||
       pitch<8 || pitch*cells>128 || typeof uint16!=="boolean") throw new RangeError("Unsupported phantom dimensions.");
    const w=cells+1, n=cells*pitch>100?224:192, mid=(n-1)/2;
    const x=[],y=[],z=[];
    for(let i=0;i<w;i++) for(let j=0;j<w;j++) {
      const yy=((mode==="flip"?cells-j:j)-cells/2)*pitch,zz=(i-cells/2)*pitch;
      x.push(mid+tilt(yy,zz));y.push(mid+yy);z.push(mid+zz);
    }
    const meta=enc.encode(JSON.stringify({scale:[1/pitch,1/pitch]}));
    return {scan:volume(n,uint16,mode==="weak"),x:plane(x,w),y:plane(y,w),z:plane(z,w),meta,um:9.362};
  };
})(globalThis);
