"""Pure geometry. No CT or other signal is opened by this module."""
from stores import *
from collections import Counter
import itertools
SIDE=224
CENTER=SIDE//2-1
def cells(grid):
    a=grid[:-1,:-1];b=grid[:-1,1:];c=grid[1:,:-1];d=grid[1:,1:]
    return a,b,c,d
def voted(g):
    a,b,c,d=cells(g.astype(float))
    c=.25*(a+b+c+d)
    p=c[1::2,1::2,::-1].reshape(-1,3)
    return np.floor(p).astype(int)-63
def read_bands(q,with_normals=False):
    base=q['mesh'];row=q['row']
    lo,hi=surface_bounds(q,row)
    a=q['axis']+'|0-'+str(q['axis_end'])
    pts=[json.loads(i) for i in re.findall(rb'\{[^{}]*\}',dest(a).read_bytes())]
    axis=np.array([[p[k] for k in 'xyz'] for p in pts],float)
    check(np.all(np.diff(axis[:,2])>0) and axis[-1,2]<q['guard'],'axis')
    bands={}
    for c in (('z','x','y','nx','ny','nz') if with_normals else ('z','x','y')):
        url=base+c+'.tif'
        check_head(dest(url+'|0-271').read_bytes(),q)
        b=np.frombuffer(dest(url+f'|{lo}-{hi}').read_bytes(),dtype='<f4').reshape((9,-1))
        if c=='z':check(np.all((b<q['guard'])|~np.isfinite(b)),'strip guard')
        bands[c]=b
    return axis,bands
def blockkeys(q,r):
    start=np.array(r['lo'])//128;stop=(np.array(r['hi'])-1)//128
    return [q['volume']+'0/'+'/'.join(str(i) for i in p) for p in itertools.product(*(range(i,j+1) for i,j in zip(start,stop)))]
def radial(p,axis):
    z=p[...,2]
    off=np.stack([np.interp(z,axis[:,2],axis[:,j])-p[...,j] for j in (0,1)],axis=-1)
    r=np.linalg.norm(off,axis=-1)
    return off/np.maximum(r[...,None],1.e-10),r
def extract(b,i,j):
    return np.stack([b[c][i:i+8,j:j+8] for c in 'xyz'],-1)
def field(g):
    y,x=(np.indices((112,112)).reshape(2,-1)+.5)/16
    i,j=y.astype(int),x.astype(int)
    a,b,c,d=[g[i+k,j+l].astype(float) for k,l in itertools.product((0,1),repeat=2)]
    v,u=(y-i)[:,None],(x-j)[:,None]
    p=(a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v
    n=np.cross((b-a)*(1-v)+(d-c)*v,(c-a)*(1-u)+(d-b)*u)
    length=np.linalg.norm(n,axis=-1)
    check(length.min()>1e-7,'degenerate')
    return p,n/length[:,None]
def complete(g,axis):
    p,n=field(g);origins=voted(g)
    check(len(np.unique(origins,axis=0))==9,'repeated vote')
    lo=(p-8*np.abs(n))[:,::-1];hi=(p+8*np.abs(n))[:,::-1]
    supported=np.zeros(len(p),bool)
    for o in origins:supported|=((lo>=o)&(hi<o+127)).all(-1)
    if not supported.all():return False
    inward,rad=radial(p,axis)
    d=np.sum(n[:,:2]*inward,axis=1)
    return (d.min()>=.90 or d.max()<=-.90) and rad.min()>=800
def suggested(q,axis,bands):
    old={tuple(x) for x in q['old_ct']}
    for start in range(0,q['grid_shape'][1]-7,2048):
        end=min(start+2048+7,q['grid_shape'][1])
        g=np.stack([bands[k][:,start:end] for k in 'xyz'],-1).astype(float)
        good=np.isfinite(g).all(-1)&(g>0).all(-1)&(g<np.array(q['shape'][::-1])).all(-1)
        good&=(g[...,2]>=axis[0,2])&(g[...,2]<=axis[-1,2])
        r0,rr=radial(g,axis)
        good&=(rr>=800)
        a,b,c,d=cells(g)
        m=.25*(a+b+c+d)
        tang=np.cross(.5*(b-a+d-c),.5*(c-a+d-b))
        area=np.linalg.norm(tang,axis=-1)
        n=tang/np.maximum(area[...,None],1.e-10)
        toward,rad=radial(m,axis)
        dot=(n[...,:2]*toward).sum(-1)
        valid=np.logical_and.reduce(cells(good))&(area>=100)&(area<=490)&(rad>=850)
        for e in (b-a,c-a,d-b,d-c):
            norm=np.linalg.norm(e,axis=-1)
            valid&=(norm>=8.)&(norm<=24.)
        for sign in (-1,1):
            ok=valid&(sign*dot>=.92)
            y,x=np.where(np.lib.stride_tricks.sliding_window_view(ok,(7,7)).all((-1,-2)))
            if not len(y):continue
            center=m[y+3,x+3,:][:,::-1]
            idx=y[:,None]+np.arange(1,7,2).repeat(3)
            jdx=x[:,None]+np.tile(np.arange(1,7,2),3)
            pts=m[idx,jdx,:][:,:,::-1]
            lower=np.floor(pts.min(1)).astype(int)-63
            upper=np.floor(pts.max(1)).astype(int)+65
            lo=np.clip(np.floor(center).astype(int)-CENTER,np.maximum(lower//128*128,upper-SIDE),np.minimum(lower,lower//128*128+256-SIDE))
            hi=lo+SIDE
            low=lo//128*128;high=(hi+127)//128*128
            keep=((high-low)==256).all(1)&(low>=0).all(1)&(high<=q['shape']).all(1)&(high[:,0]<=q['guard'])
            for k in np.flatnonzero(keep):
                i,j=int(y[k]),int(x[k])
                if any(abs(j+start-r['col'])<128 or np.linalg.norm(center[k]-r['mid'][::-1])<600 for r in q['old_hx']):continue
                if any(p in old for p in itertools.product(*(range(l,h,128) for l,h in zip(low[k],high[k])))):continue
                cut=np.s_[i:i+7,j:j+7]
                mean=n[cut].mean((0,1))
                coherence=float((n[cut]@(mean/np.linalg.norm(mean))).min())
                if coherence<.97:continue
                grid=g[i:i+8,j:j+8]
                origins=voted(grid)
                if (origins<lo[k]).any() or (origins+128>hi[k]).any():continue
                yield dict(name=q['name'],row=q['row']+i,col=start+j,sign=sign,lo=lo[k].tolist(),hi=hi[k].tolist(),
                           center=center[k].tolist(),min_radial=round(float(abs(dot[cut]).min()),8),
                           min_coherence=round(coherence,8),
                           min_radius=round(float(rad[cut].min()),5))
def quant(q):
    axis,bands=read_bands(q)
    candidates=list(suggested(q,axis,bands))
    print(q['name'],len(candidates),Counter(r['sign'] for r in candidates),flush=True)
