"""Suggest whether to reverse the layers of a local tifxyz patch.

Use a 3D scan and a mesh in its voxel coordinates, at the same level. Supply
the scan, the tifxyz directory and a NEW JSON path. Optionally select a
rectangle of mesh cells with --cells TOP LEFT HEIGHT WIDTH. The scan, mesh
and renderer are never modified. Returns abstain when evidence is weak.
"""
from pathlib import Path
from chunk_guard import MissingChunk, local_directory, require_chunks
import numpy as np
from PIL import Image
import json,argparse,subprocess,hashlib
from order_io import open_source

def read_xyz(directory):
    xyz=[]
    for axis in 'xyz':
        paths=[directory/(axis+ext) for ext in ('.tif','.tiff') if (directory/(axis+ext)).is_file()]
        if len(paths)!=1:raise ValueError('Expected exactly one TIFF for each of x, y and z')
        with Image.open(paths[0]) as im:
            if im.n_frames!=1 or im.mode!='F':raise ValueError('Expected one single-channel floating TIFF per coordinate')
            a=np.asarray(im,dtype='d')
        if a.ndim!=2 or min(a.shape)<2:raise ValueError('Mesh needs at least one full cell')
        xyz.append(a)
    return np.stack(xyz,axis=-1)

def valid_cells(grid):
    v=np.all(np.isfinite(grid)&(grid>=0),axis=-1)
    return v[:-1,:-1]&v[:-1,1:]&v[1:,:-1]&v[1:,1:]

def rectangle(grid,box=None):
    if grid.ndim!=3 or grid.shape[2]!=3:raise ValueError('Expected H,W,3 coordinate mesh')
    valid=valid_cells(grid)
    if box is None:
        good=np.where(valid)
        if not len(good[0]):raise ValueError('No valid cells')
        top,left=[int(np.min(z)) for z in good]
        height,width=[int(np.max(z)-np.min(z)+1) for z in good]
    else:
        top,left,height,width=map(int,box)
        if min(top,left)<0 or min(height,width)<1 or top+height>valid.shape[0] or left+width>valid.shape[1]:
            raise ValueError('Invalid cell rectangle')
    return top,left,height,width

def indices(box):
    y,x,h,w=box
    return [(y+h*i//4,x+w*j//4) for i in (1,2,3) for j in (1,2,3)]

def geometry(grid,i,j):
    q=grid[i:i+2,j:j+2]
    if q.shape!=(2,2,3) or not np.isfinite(q).all() or np.min(q)<0:return None
    col=.5*((q[0,1]-q[0,0])+(q[1,1]-q[1,0]))
    row=.5*((q[1,0]-q[0,0])+(q[1,1]-q[0,1]))
    normal=np.cross(col,row)
    norm=np.linalg.norm(normal)
    if not np.isfinite(norm) or norm<=1.e-7:return None
    return q.mean(axis=(0,1),dtype='d')[::-1],normal/norm

def native_predict(exe):
    path=Path(exe).resolve(strict=True)
    def predict(x):
        r=subprocess.run([str(path)],input=x.tobytes(order='C'),timeout=30,capture_output=True,check=True)
        return json.loads(r.stdout)
    return predict

def edge_predict(x):
    """Optional sign estimator for scrolls. Its margin has a different scale."""
    from edge_order import estimate
    q=estimate(x)
    return dict(q,ambiguous=q['abstain'])

def ballot(counts):
    reverse,keep=counts
    n=reverse+keep
    if n<5:return 'abstain','insufficient_votes'
    if 5*max(reverse,keep)<4*n:return 'abstain','mixed_votes'
    return ('reverse' if reverse>keep else 'keep'),'ok'

def observe(src,grid,i,j,predict,seen,sp,org):
    rec=dict(cell_yx=[int(i),int(j)],vote=None)
    def decline(reason):return {**rec,'status':reason}
    geom=geometry(grid,i,j)
    if geom is None:return decline('invalid_cell')
    pt,n=geom
    rec.update(point_zyx=pt.tolist(),surface_normal_xyz=n.tolist())
    if np.any(pt<63) or np.any(pt>=np.array(src.shape)-64):return decline('outside_scan')
    o=np.floor(pt).astype('int64')-63
    key=tuple(int(k) for k in o)
    rec.update(origin_zyx=o.tolist(),center_xyz_vox=(o+63.5)[::-1].tolist(),
               center_zyx_um=(org+sp*(o+63.5)).tolist())
    if key in seen:return decline('duplicate_crop')
    seen.add(key)
    x=np.asarray(src[tuple(slice(k,k+128) for k in key)])
    if x.shape!=(128,)*3 or x.dtype.kind!='u' or x.dtype.itemsize not in (1,2):raise ValueError('Invalid CT data')
    raw=np.ascontiguousarray(x,dtype='u1') if x.dtype.itemsize==1 else np.rint(x.astype('f')/257).astype('u1')
    rec['ct_sha256']=hashlib.sha256(raw.tobytes()).hexdigest()
    if raw.max()==raw.min():return decline('constant_ct')
    prediction=predict(raw)
    orientation=np.asarray(prediction['normal_zyx'],dtype='d')[::-1]
    strength=float(prediction['score'])
    if orientation.shape!=(3,) or not np.isfinite(strength) or not np.isfinite(orientation).all() or abs(np.linalg.norm(orientation)-1.)>.0002:
        raise ValueError('Invalid orientation estimate')
    dot=float(np.clip(n@orientation/np.linalg.norm(orientation),-1.,1.))
    rec.update(cosine=dot,score=strength,local_normal_xyz=orientation.tolist())
    cutoff=.001 if predict is edge_predict else .003
    if predict is edge_predict:
        rec.update(method='edge',near_vertical_axis=prediction['near_vertical_axis'])
    if abs(strength)<cutoff or prediction['ambiguous']:return decline('weak_signal')
    if abs(dot)<.50:return decline('inconsistent_axes')
    return {**rec,'status':'ok','vote':'reverse' if dot<0 else 'keep'}

def recommend(src,grid,predict,*,sp,org,box=None,points=None):
    box=rectangle(grid,box)
    chosen=indices(box) if points is None else list(points)
    if len(chosen)!=9:raise ValueError('This protocol samples nine locations')
    seen=set()
    rows=[observe(src,grid,i,j,predict,seen,np.asarray(sp),np.asarray(org)) for i,j in chosen]
    counts=[sum(r['vote']==k for r in rows) for k in ('reverse','keep')]
    result,status=ballot(counts)
    return dict(decision=result,status=status,reverse=counts[0],keep=counts[1],abstentions=9-sum(counts),
                add_flip_normals={'reverse':True,'keep':False,'abstain':None}[result],
                normal_convention='inward',mesh_normal='dP/dU cross dP/dV in XYZ',rectangle_yxhw=list(box),
                spacing_um=np.broadcast_to(np.asarray(sp),(3,)).tolist(),samples=rows)

def run(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('mesh',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--level',type=int,default=0)
    p.add_argument('--um',type=float)
    p.add_argument('--cells',type=int,nargs=4,metavar=('TOP','LEFT','HEIGHT','WIDTH'))
    impl=p.add_mutually_exclusive_group()
    impl.add_argument('--edge',action='store_true',help='Use the experimental scroll texture estimator')
    impl.add_argument('--native',type=Path,help='Optional locally compiled Lamina C++ executable')
    p.add_argument('--require-chunks',action='store_true',help='Abstain if a sampled CT chunk is absent')
    args=p.parse_args(argv)
    if args.require_chunks:args.source=local_directory(args.source)
    dest=args.output.resolve()
    if dest.exists() or dest.suffix.lower()!='.json' or any(a.resolve() in dest.parents for a in (args.mesh,args.source)):
        raise ValueError('Specify a new JSON file outside both inputs')
    src,sp,org=open_source(args.source,args.level,args.um)
    if args.require_chunks:src=require_chunks(src)
    grid=read_xyz(args.mesh)
    if args.edge:predict=edge_predict
    elif args.native:predict=native_predict(args.native)
    else:
        from local_order import estimate
        predict=estimate
    try:
        result=recommend(src,grid,predict,sp=sp,org=org,box=args.cells)
    except MissingChunk as e:
        print('abstain missing_chunk',e)
        return 3
    if args.edge:result['method']='edge'
    result['level']=args.level
    with dest.open('x',encoding='utf-8') as out:json.dump(result,out,indent=2,allow_nan=False)
    print(result['decision'],result['status'],'reverse',result['reverse'],'keep',result['keep'],'excluded',result['abstentions'])
    if result['decision']=='abstain':print('Inspect by hand. Do not select a layer order automatically.')
    else:print('Review flag for vc_render_tifxyz:', '--flip-normals' if result['add_flip_normals'] else 'omit --flip-normals')
if __name__=='__main__':raise SystemExit(run())
