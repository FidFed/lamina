"""Compute a private local viewer from authenticated local copies of the reference arrays.
No network access or file output except requested destinations. Private measurement only.
"""
from pathlib import Path
import numpy as np
from PIL import Image
import sys,os,base64,json,hashlib,ctypes,argparse
from choose import sha,digest,require,read,D,LAB
from judge import envelope,sample
P=LAB/'orientamenti-nuovi'/'privato'
src=P/'distribuzione' if (P/'distribuzione').is_dir() else P
sys.path.insert(0,str(src))
import reference as ref

def vector_corr(a,b):
    v=a.astype('d').reshape((17,-1));w=b.astype('d').reshape(v.shape)
    v-=v.mean(axis=0);w-=w.mean(axis=0)
    return ref.correlation(v,w)
def encode(a):
    require(a.dtype==np.uint8 and a.shape==(17,100,100),'dimensions')
    return base64.b64encode(a.tobytes()).decode('ascii')
def obtain(r,expected,record,raw):
    q=sources[r['name']];s=q['segs'][r['sid']]
    g,t=ref.grids(s,r['mode']);a,b=r['y'],r['x']
    patch=g[a:a+6,b:b+6]
    ct,tiles=ref.stitch(q,r)
    require(sha(ct.tobytes())==expected['ct_sha256']==record['ct_sha256'],'CT integrity')
    origin=np.array(r['lo'],float)
    local=patch.astype(float)-origin[::-1]
    require(sha(local.astype('<f4').tobytes())==expected['mesh_sha256']==record['mesh_sha256'],'mesh integrity')
    _,_,_,_,yx,_,_=ref.match(patch,t,np.array(r['seed']),s,ref.native_uv())
    act=ref.read_positions(tiles,yx,s['depth'])
    b,c=(len(act)-1)//2,len(act)//2
    reg=(act[b-8:b+9]+act[c-8:c+9])*.5
    require(reg.shape==(17,10000),'reference depths')
    xyz,normal=envelope(local)
    standard=np.stack([sample(ct,xyz+normal*i) for i in range(-8,9)])
    v=[vector_corr(arr,reg) for arr in (standard,standard[::-1])]
    require(min(abs(v[0]-expected['transfer_keep']),abs(v[1]-expected['transfer_reverse']))<.005,'unexpected scores')
    require(np.max(np.abs(np.array(v)-[expected['transfer_keep'],expected['transfer_reverse']]))<.005,'difference from float interpolation')
    true='keep' if v[0]>v[1] else 'reverse'
    require(expected['expected']==true,'native order')
    result=record['edge'];uid=r['id']
    if result['decision']=='abstain':
        require(not (raw/uid).exists(),'abstained')
        r_emit=None
    else:
        folder=raw/uid
        x=[]
        for i in range(17):
            file=folder/f'{i:02}.tif'
            require(digest(file)==result['tiff_sha256'][file.name],'manifest')
            with Image.open(file) as im:x.append(np.array(im))
        produced=np.stack(x)
        require(sha(produced.tobytes())==result['pixel_sha256'],'output pixels')
        require(np.array_equal(produced,standard if result['decision']=='keep' else standard[::-1]),'storage order')
        r_emit=vector_corr(produced,reg)
    # The visualization retains the exact half levels in the reference by using
    # a sum of the neighbours as a little-endian 9-bit integer (range 0..510).
    half=(reg*2).astype('<u2')
    require(np.array_equal(half.astype(float),reg*2),'half steps')
    def vote(which):
        z=record[which]
        return dict(answer=z['decision'],ballots=[p['vote'] for p in z['samples']],reasons=[p['status'] for p in z['samples']])
    def kind(f):
        for label in ('tifxyz_original','tifxyz_flattened'):
            if label in f:return label
        return 'registered'
    value=dict(id=uid,sample=r['name'],segment=r['sid'],kind=kind(expected['mesh_source']),
         pitch=q['spacing_um'],origin=r['lo'],expected=true,base=vote('base'),edge=vote('edge'),
         matched_pixels=int(r['registered_pixels']),central=expected['center_r'],maxres=expected['max_surface_residual_vox'],
         correlations=[round(f,8) for f in v],output=None if r_emit is None else round(r_emit,8),
         scale=[int(np.percentile(standard,1)),int(np.percentile(standard,99))],even=c!=b)
    require(value['scale'][1]>value['scale'][0],'contrast')
    display={'native':encode(standard),'control':base64.b64encode(half.tobytes()).decode('ascii')}
    return value,display

def build(opt):
    global sources
    ref.local_cache(opt.cache)
    sources,plan=ref.frozen()
    label=read(opt.key)
    records={r['id']:r for r in read(opt.raw/'decisions.json')['areas']}
    fixed={r['id']:r for r in label['cases']}
    require(len(records)==len(fixed)==18 and set(fixed)==set(records),'count')
    rows=[];images={}
    for r in plan:
        uid=r['id']
        if uid not in fixed:continue
        row,pixels=obtain(r,fixed[uid],records[uid],opt.raw)
        rows.append(row);images[uid]=pixels
    order=np.array([r['output'] for r in rows if r['output'] is not None])
    print('Exact TIFFs compared to public stack profiles, n/min/mean/max',len(order),order.min(),order.mean(),order.max())
    print('Compared to fixed native and fixed reverse on the same 16 sites',np.mean([r['correlations'] for r in rows if r['output'] is not None],axis=0))
    factual=dict(rows=rows,removed=[dict(id=r['id'],sample=r['sample']) for r in label['excluded']])
    obj=json.dumps(factual,indent=2,ensure_ascii=False,allow_nan=False).encode()+b'\n'
    if opt.metrics:
        if opt.metrics.exists():require(opt.metrics.read_bytes()==obj,'inconsistent values')
        else:opt.metrics.write_bytes(obj)
    if opt.arrays:
        data=json.dumps(images,allow_nan=False,separators=(',',':')).encode()
        if opt.arrays.exists():require(opt.arrays.read_bytes()==data,'inconsistent content')
        else:opt.arrays.write_bytes(data)
        print(sha(data),len(data),'bytes of private scientific measurements')
if __name__=='__main__':
    if sys.platform=='win32':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x40)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache',type=Path,default=P/'cache')
    ap.add_argument('--key',type=Path,default=P/'riferimenti.json')
    ap.add_argument('--raw',type=Path,default=D/'calcolo')
    ap.add_argument('--metrics',type=Path)
    ap.add_argument('--arrays',type=Path)
    build(ap.parse_args())
