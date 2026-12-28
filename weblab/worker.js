'use strict';
@@INTERFACE@@
@@STRUCTURE@@
@@MATERIALS@@
const ready = createLamina(Uint8Array.from(atob('@@WASM@@'), c=>c.charCodeAt(0)));
ready.catch(()=>{});
onmessage = async function(e){
  const {task,kind,file}=e.data;
  try {
    let q;
    if(kind==='file'){
      if(!file || file.size<COUNT || file.size>2*COUNT+65548)throw Error('shape');
      try{q=readVoxels(await file.arrayBuffer(),file.name)}
      catch(err){throw Error(['npy','shape'].includes(err.message)?err.message:'readError')}
    }else q={cube:phantom(kind),format:'uint8'};
    const judge=await ready;let prediction;
    try{prediction=judge(q.cube)}
    catch(err){if(err instanceof RangeError&&err.message.startsWith('A constant'))throw Error('constant');throw err}
    const cube=q.cube.byteOffset||q.cube.buffer.byteLength!==COUNT?q.cube.slice():q.cube;
    const structure=laminaStructure(cube);
    postMessage({task,kind,format:q.format,prediction,structure,cube},[cube.buffer]);
  }catch(err){
    const reason=['shape','npy','readError','constant'].includes(err.message)?err.message:'engine';
    postMessage({task,error:reason});
  }
};
