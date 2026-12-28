"""Write 17 ordered TIFF images from one small, locally coherent tifxyz patch.

Coordinates of the mesh must already index voxels at the specified Zarr level.
Output pixels sample mesh cell interiors, at the centres of equally spaced
subcells. Images have independent bilinear surface geometry and trilinear CT
sampling. This is a local renderer, separate from Volume Cartographer.
"""
from pathlib import Path
from chunk_guard import MissingChunk, local_directory, require_chunks
import numpy as np
from PIL import Image
import argparse,hashlib,json,io
from orient_mesh import read_xyz,rectangle,recommend,native_predict,open_source
from local_order import estimate

def spacing(folder,requested):
    f=folder/'meta.json'
    if requested is None and not f.is_file():raise ValueError('Provide mesh scale metadata or --pixels-per-cell')
    if requested is None:
        scales=np.asarray(json.loads(f.read_bytes())['scale'],dtype='d')
        if scales.shape!=(2,) or not np.isfinite(scales).all() or np.any(scales<=0):raise ValueError('Invalid mesh scale')
        if abs(scales[0]-scales[1])>1.e-7:raise ValueError('Explicit square sampling required for unequal scales')
        requested=int(np.rint(1/scales[0]))
        if abs(requested*scales[0]-1)>1.e-5:raise ValueError('Choose an integer --pixels-per-cell')
    if not 1<=requested<=128:raise ValueError('Expected 1..128 samples per cell')
    return requested

def surface(grid,box,pitch):
    t,l,h,w=box
    if max(h,w)*pitch>512:raise ValueError('Choose a small --cells patch no larger than 512 by 512 output pixels')
    g=np.asarray(grid[t:t+h+1,l:l+w+1],dtype='d')
    if not np.isfinite(g).all() or np.min(g)<0:raise ValueError('Choose a connected rectangular mesh patch without missing vertices')
    y,x=np.indices((h*pitch,w*pitch))
    i,j=y//pitch,x//pitch
    u=((x%pitch+.5)/pitch)[...,None]
    v=((y%pitch+.5)/pitch)[...,None]
    a,b,c,d=g[i,j],g[i,j+1],g[i+1,j],g[i+1,j+1]
    p=((1-u)*a+u*b)*(1-v)+((1-u)*c+u*d)*v
    n=np.cross((b-a)*(1-v)+(d-c)*v,(c-a)*(1-u)+(d-b)*u)
    length=np.linalg.norm(n,axis=-1,keepdims=True)
    if np.min(length)<1.e-7:raise ValueError('Degenerate surface')
    n/=length
    mean=n.mean(axis=(0,1))
    if np.linalg.norm(mean)<.1 or np.min(n@(mean/np.linalg.norm(mean)))<.5:
        raise ValueError('Normals vary too much. Choose a smaller region')
    return p[...,::-1],n[...,::-1]

def gather(src,report):
    chunks=[]
    for r in report['samples']:
        if 'ct_sha256' not in r:continue
        origin=np.asarray(r['origin_zyx'],dtype='int64')
        a=np.asarray(src[tuple(slice(k,k+128) for k in origin)])
        if a.shape!=(128,)*3:raise ValueError('Truncated CT data')
        check=a if a.dtype.itemsize==1 else np.rint(a.astype('f')/257).astype('u1')
        if hashlib.sha256(check.tobytes()).hexdigest()!=r['ct_sha256']:raise ValueError('CT changed during reading')
        chunks.append((origin,a))
    return chunks

def layer(points,cubes):
    # Require the full interpolation neighbourhood to be inside a crop
    # already inspected during orientation. Never extrapolate missing areas.
    dst=np.zeros(points.shape[:-1],'d')
    idx=np.floor(points).astype('int64')
    f=points-idx
    need=np.ones(dst.shape,bool)
    for o,raw in cubes:
        valid=need&np.all((idx>=o)&(idx<o+127),axis=-1)
        if not valid.any():continue
        z,y,x=(idx[valid]-o).T
        a,b,c=f[valid].T
        def yy(i):
            return ((1-b)*((1-c)*raw[z+i,y,x]+c*raw[z+i,y,x+1])+
                     b*((1-c)*raw[z+i,y+1,x]+c*raw[z+i,y+1,x+1]))
        dst[valid]=(1-a)*yy(0)+a*yy(1)
        need[valid]=False
        if not need.any():break
    if np.any(need):raise ValueError('Patch exceeds the inspected CT. Choose a smaller --cells rectangle')
    return np.rint(dst).astype(cubes[0][1].dtype.newbyteorder('='))

def render(src,grid,predict,sp,org,pitch,box=None):
    bbox=rectangle(grid,box)
    p,n=surface(grid,bbox,pitch)
    report=recommend(src,grid,predict,sp=sp,org=org,box=bbox)
    if report['decision']=='abstain':return report,None
    chunks=gather(src,report)
    order=1 if report['decision']=='keep' else -1
    layers=np.stack([layer(p+n*(order*z),chunks) for z in range(-8,9)])
    report['render']=dict(shape=list(layers.shape),pixels_per_cell=pitch,
        voxel_offsets=list(range(-8,9)),sample_offset='half of a pixel',
        interpolation='bilinear surface, trilinear CT, nearest-even integer output',
        orientation='increasing layer index towards the estimated inward side',
        value_type=layers.dtype.name)
    return report,layers

def export(directory,report,layers):
    if layers is None:raise ValueError('No decision to export')
    if directory.exists():raise FileExistsError('Refusing to overwrite an existing destination')
    directory.parent.resolve(strict=True)
    data={}
    for i,img in enumerate(layers):
        buf=io.BytesIO()
        Image.fromarray(img).save(buf,format="TIFF")
        raw=buf.getvalue()
        with Image.open(io.BytesIO(raw)) as im:
            if not np.array_equal(img,np.asarray(im)):raise IOError('TIFF round trip failed')
        data[f'{i:02}.tif']=raw
    hashes={k:hashlib.sha256(v).hexdigest() for k,v in data.items()}
    body=dict(report,tiff_sha256=hashes)
    # Reserve the output path only after preparing all images. The JSON
    # manifest is always written last as a completion marker.
    data['order.json']=json.dumps(body,allow_nan=False,indent=2).encode('utf-8')
    directory.mkdir()
    for name,b in data.items():
        with (directory/name).open('xb') as f:f.write(b)

def run(argv=None):
    c=argparse.ArgumentParser(description=__doc__)
    for k in ('source','mesh','output'):c.add_argument(k,type=Path)
    c.add_argument('--um',type=float)
    c.add_argument('--level',type=int,default=0)
    c.add_argument('--cells',type=int,nargs=4,metavar=('TOP','LEFT','HEIGHT','WIDTH'))
    c.add_argument('--pixels-per-cell',type=int)
    impl=c.add_mutually_exclusive_group()
    impl.add_argument('--edge',action='store_true',help='Use the experimental scroll texture estimator')
    impl.add_argument('--native',type=Path)
    c.add_argument('--require-chunks',action='store_true',help='Abstain if a sampled CT chunk is absent')
    a=c.parse_args(argv)
    if a.require_chunks:a.source=local_directory(a.source)
    d=a.output.resolve()
    if d.exists() or any(p.resolve() in d.parents for p in (a.source,a.mesh)):
        raise ValueError('Choose a new folder outside the source and mesh')
    spc=spacing(a.mesh,a.pixels_per_cell)
    src,sp,origin=open_source(a.source,a.level,a.um)
    if a.require_chunks:src=require_chunks(src)
    grid=read_xyz(a.mesh)
    if a.edge:
        from orient_mesh import edge_predict
        predict=edge_predict
    else:predict=native_predict(a.native) if a.native else estimate
    try:
        report,arr=render(src,grid,predict,sp,origin,spc,a.cells)
    except MissingChunk as e:
        print('abstain missing_chunk',e)
        return 3
    if a.edge:report['method']='edge'
    report['level']=a.level
    print(report['decision'],report['status'],'keep',report['keep'],'reverse',report['reverse'],'excluded',report['abstentions'])
    if arr is None:
        print('No images written. Inspect the layer order by hand.')
        return 3
    export(d,report,arr)
    print('Saved 17 ordered images and order.json',arr.shape,arr.dtype)
    return 0
if __name__=='__main__':raise SystemExit(run())
