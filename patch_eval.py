"""Verify the standalone renderer on 8 small real surfaces including both windings.
A wholly separate sampler evaluates all 17 layers in the fixed radial order.
No pixels leave the local temporary directory. Result contains numbers only.
"""
import numpy as np
from pathlib import Path
from PIL import Image
import io,json,tempfile,argparse,hashlib
from render_patch import read_xyz,open_source,render,export,native_predict,estimate,spacing
from orient_mesh import geometry

def target(src,g,origin,s,ppc=16):
    # Independent bilinear coefficient polynomial a + b*u + c*v + d*u*v,
    # then central finite differences (exact for the bilinear polynomial).
    a=g[:-1,:-1]
    b=g[:-1,1:]-a
    c=g[1:,:-1]-a
    d=g[1:,1:]-a-b-c
    H,W=np.array(a.shape[:2])*ppc
    row,col=np.indices((H,W))
    i,j=row//ppc,col//ppc
    y,x=(row%ppc+.5)[...,None]/ppc,(col%ppc+.5)[...,None]/ppc
    def p(v,u):return a[i,j]+b[i,j]*u+c[i,j]*v+d[i,j]*u*v
    e=.25
    n=np.cross(p(y,x+e)-p(y,x-e),p(y+e,x)-p(y-e,x))
    n=n/np.linalg.norm(n,axis=-1,keepdims=True)
    loc=p(y,x)[None]+s*np.arange(-8,9)[:,None,None,None]*n[None]
    pts=loc[...,::-1]
    lo=np.floor(pts.min(axis=(0,1,2))).astype(int)
    hi=np.floor(pts.max(axis=(0,1,2))).astype(int)+2
    raw=np.array(src[tuple(slice(l,h) for l,h in zip(lo,hi))])
    t=pts-lo
    a=np.floor(t).astype(int)
    out=np.zeros(t.shape[:-1])
    for h in range(8):
        shift=(h&1,(h>>1)&1,h>>2)
        weight=np.prod(1-np.abs(t-(a+shift)),axis=-1)
        out+=weight*raw[tuple(np.moveaxis(a+shift,-1,0))]
    return np.rint(out).astype('u1')

def evaluate(d,fn):
    read=lambda p:json.loads(p.read_bytes())
    ref=read(d/'riferimento.json')
    scans={'PHerc0358':'ABCD','PHerc0826':'EFGH'}
    examples=[]
    for group,names in scans.items():
        src,sp,org=open_source(d/group/'volume.zarr/0',0,9.362)
        for k in names:
            mesh=d/group/(k+'.tifxyz')
            g=read_xyz(mesh)
            p=spacing(mesh,None)
            assert p==16
            report,arr=render(src,g,fn,sp,org,p)
            inv,rev=render(src,g[:,::-1],fn,sp,org,p)
            status=report['decision']
            item=dict(roll=group,id=k,order=status,keep=report['keep'],reverse=report['reverse'],
                      swapped=inv['decision'],mirror_votes=inv['keep']+inv['reverse'])
            if arr is not None:
                assert arr.shape==(17,64,64)
                with tempfile.TemporaryDirectory() as work:
                    out=Path(work)/'preview'
                    export(out,report,arr)
                    stats=read(out/'order.json')
                    assert len(stats['tiff_sha256'])==17
                    for i in range(17):
                        path=out/f'{i:02}.tif'
                        with Image.open(io.BytesIO(path.read_bytes())) as im:assert np.array_equal(np.array(im),arr[i])
                        assert hashlib.sha256(path.read_bytes()).hexdigest()==stats['tiff_sha256'][path.name]
                expected=target(src,g,org,ref[k+'01']['radial_sign_xyz'],p)
                item.update(pixels=int(arr.size),same_as_proxy=int((arr==expected).sum()),
                            same_as_other=int((arr==expected[::-1]).sum()),sha256=hashlib.sha256(arr.tobytes()).hexdigest())
                if rev is not None:item.update(mirror_equal=int((arr==rev[:,:,::-1]).sum()))
            examples.append(item)
            print(k,status,'swapped',inv['decision'],item.get('same_as_proxy'),item.get('mirror_equal'),flush=True)
    return dict(records=examples,decided=sum('pixels' in r for r in examples),
                exported_files=17*sum('pixels' in r for r in examples),
                pixels=sum(r.get('pixels',0) for r in examples),
                matches=sum(r.get('same_as_proxy',0) for r in examples),
                changes=sum(r.get('pixels',0)-r.get('same_as_other',0) for r in examples))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('samples',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('--native',type=Path)
    q=a.parse_args()
    if q.out.exists():raise FileExistsError('Refusing to overwrite an existing report')
    result=evaluate(q.samples,native_predict(q.native) if q.native else estimate)
    print({k:v for k,v in result.items() if k!='records'})
    with q.out.open('x',encoding='utf-8') as fp:json.dump(result,fp,allow_nan=False,indent=2)
