"""Enumerate every integer 64x64 subwindow of a 128x128 registered tile."""
import numpy as np
from itertools import product
from numpy.lib.stride_tricks import sliding_window_view

def sums(a):
    s=np.pad(a,((1,0),(1,0),(0,0))).cumsum(0).cumsum(1)
    return (s[64:,64:]-s[64:,:-64])-(s[:-64,64:]-s[:-64,:-64])

def extreme(a,func):
    return func(sliding_window_view(func(sliding_window_view(a,64,axis=1),axis=-1),64,axis=0),axis=-1)

def field(g,s,y,x,w=128):
    yr=(np.arange(y,y+w)+0.5)*s['scale'][1]
    xr=(np.arange(x,x+w)+0.5)*s['scale'][0]
    yy=yr.astype(int)[:,None]; xx=xr.astype(int)[None,:]
    if yy.max()+1>=g.shape[0] or xx.max()+1>=g.shape[1]:raise ValueError('grid boundary')
    a=(yr[:,None]-yy)[...,None]; b=(xr[None,:]-xx)[...,None]
    u,v,l,r=(g[yy+i,xx+j].astype('d') for i,j in product((0,1),repeat=2))
    valid=(u[...,0]>=0)&(v[...,0]>=0)&(l[...,0]>=0)&(r[...,0]>=0)
    p=((1-b)*u+b*v)*(1-a)+((1-b)*l+b*r)*a
    tcol=(v-u)*(1-a)+(r-l)*a
    trow=(l-u)*(1-b)+(r-v)*b
    n=np.cross(tcol,trow)
    norm=np.linalg.norm(n,axis=-1,keepdims=True)
    valid&=norm[...,0]>1e-8
    return p,n/np.maximum(1e-8,norm),valid

def windows(p,n,valid):
    allvalid=sums(valid.astype(np.int32)[...,None])[...,0]==4096
    if not allvalid.any():return
    # Stay within one 128^3 origin with >=12 voxels on every side.
    lo=np.stack([extreme(p[...,i],np.min) for i in range(3)],-1)
    hi=np.stack([extreme(p[...,i],np.max) for i in range(3)],-1)
    origin=(lo//128).astype(int)*128
    margin=np.minimum((lo-origin).min(-1),127-(hi-origin).max(-1))
    ok=allvalid&(margin>=12)
    if not ok.any():return
    ok&=np.linalg.norm(sums(n),axis=-1)>=.80*4096
    for dy,dx in zip(*np.nonzero(ok)):
        yield int(dy),int(dx),tuple(origin[dy,dx].tolist()),int(1000*margin[dy,dx])
