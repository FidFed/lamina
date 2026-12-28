"""Verify the candidate-cell parity certificate with exact dyadic coordinates."""
import numpy as np
from itertools import product
def controls(h):
    return np.stack((h[:-1,:-1],h[:-1,1:],h[1:,:-1],h[1:,1:]),axis=-2).reshape(-1,4,3)
def check(b,d):
    if not b:raise ValueError(d)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def corners(patch):
    a,b,c,d=patch
    col0=sub(b,a);col1=sub(d,c);row0=sub(c,a);row1=sub(d,b)
    return (cross(col0,row0),cross(col0,row1),cross(col1,row0),cross(col1,row1))
def exact_array(g):
    # All positive native inputs here are larger than one voxel. 2^24 maps
    # their float32 dyadic coordinates to exact integers with ample headroom.
    check(np.all(np.isfinite(g)) and g.min()>=1 and g.max()<=25000,'native bounds')
    f=g.astype('f8')*(1<<24)
    i=f.astype(np.int64)
    check(np.all(i==f),'dyadic equality')
    return i
def verify_one(g,t,r,reference):
    i,j=r['y'],r['x']
    n=exact_array(controls(g[i:i+6,j:j+6]))
    raw=controls(t)
    raw=raw[np.all(raw>=0,axis=(1,2))]
    # A box enlarged by 3 on each axis contains every pair up to Euclidean distance 3.
    a=exact_array(raw)
    lo=a.min(1);hi=a.max(1);span=3*(1<<24)
    mask=np.all(lo<=n.max((0,1))+span,axis=1)&np.all(hi>=n.min((0,1))-span,axis=1)
    target=a[mask];lo=lo[mask];hi=hi[mask]
    count=0;products=0
    for x in n:
        valid=np.all(lo<=x.max(0)+span,axis=1)&np.all(hi>=x.min(0)-span,axis=1)
        choice=target[valid]
        check(len(choice)>0,'nonempty correspondence')
        nc=corners(x.tolist())
        for y in choice:
            mc=corners(y.tolist())
            count+=1
            for u,v in product(nc,mc):
                check(reference['parity']*dot(u,v)>0,'possible opposite orientation')
                products+=1
    return dict(id=r['id'],pairs=count,products=products)
