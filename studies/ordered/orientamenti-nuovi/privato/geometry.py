"""Local candidate geometry and coverage. No CT or ordered layers opened."""
from base import *
from itertools import product
from collections import Counter
def grids(s,mode):
    t=planes(geo_file,s['direct'])
    if mode=='direct':return t,t
    step=s['stride']
    g=planes(geo_file,s['native'])[::step,::step]
    return np.ascontiguousarray(g),t
def extent(g,s,y,x):
    i,j=np.floor((np.array([y,x])+.5)*s['target_scale'][::-1]).astype(int)
    k,l=np.floor((np.array([y,x])+127.5)*s['target_scale'][::-1]).astype(int)+2
    if i<0 or j<0 or k>g.shape[0] or l>g.shape[1]:return None
    h=g[i:k,j:l]
    valid=(h>=0).all(-1)
    if not valid.any() or not (h[~valid]==-1).all():return None
    pts=h[valid].astype(float)[:,::-1]
    r=(s['depth']-1)*.5
    return np.array([np.floor(pts.min(0)-r).astype(int)-1,np.floor(pts.max(0)+r).astype(int)+3])
def cubes(g):
    a,b,c,d=g[:-1,:-1],g[:-1,1:],g[1:,:-1],g[1:,1:]
    p=((a.astype(float)+b+c+d)*.25)[1:4,1:4,::-1].reshape(-1,3)
    return np.floor(p).astype(int)-63
def separated(a,b):
    return not np.any(((a[0]<b[:,1,:])&(a[1]>b[:,0,:])).all(-1))
def previous(q):
    old=np.array(q['old_ct'])
    return np.stack((old,old+128),axis=1),np.array([r['box'] for r in q['old_tiles']])
def available(q,g):
    m,n,ok=normals(g)
    a,b,c,d=g[:-1,:-1],g[:-1,1:],g[1:,:-1],g[1:,1:]
    for e in (b-a,c-a,d-b,d-c):
        mag=np.linalg.norm(e,axis=-1);ok&=(mag>=12.)&(mag<=28.)
    ys,xs=np.where(np.lib.stride_tricks.sliding_window_view(ok,(5,5)).all((-1,-2)))
    old,tiles=previous(q)
    def split(k):
        y,x=ys[k:k+2048],xs[k:k+2048]
        s=y[:,None]+np.arange(5).repeat(5)
        t=x[:,None]+np.tile(np.arange(5),5)
        nm=n[s,t]
        means=nm.mean(1)
        means/=np.maximum(np.linalg.norm(means,axis=-1,keepdims=True),1.e-10)
        coherence=np.min((nm*means[:,None,:]).sum(-1),axis=1)
        pts=m[s,t][:,[6,7,8,11,12,13,16,17,18],::-1]
        lower=np.floor(pts.min(1)).astype(int)-63
        upper=np.floor(pts.max(1)).astype(int)+65
        cl=lower//128*128;ch=(upper+127)//128*128
        inside=(cl>=0).all(-1)&(ch<=q['shape_0']).all(-1)&(ch[:,0]<=q['safe_z0'])
        def free(lo,hi,boxes):
            return ~np.any(((lo[:,None,:]<boxes[:,1,:])&(hi[:,None,:]>boxes[:,0,:])).all(-1),axis=1)
        safe=inside&(coherence>=.94)&free(lower,upper,old)
        ids=np.where(safe)[0]
        if len(ids)==0:return
        fo=free(cl[ids],ch[ids],old);ft=free(lower[ids],upper[ids],tiles);ftc=free(cl[ids],ch[ids],tiles)
        for ii,i in enumerate(ids):
            yield dict(y=int(y[i]),x=int(x[i]),cosine=float(coherence[i]),lo=lower[i].tolist(),hi=upper[i].tolist(),start=cl[i].tolist(),stop=ch[i].tolist(),
                       cost=int(np.prod((ch[i]-cl[i])//128)),free_ct=bool(fo[ii]),free_tile=bool(ft[ii]),free_both=bool(ftc[ii] and fo[ii]))
    for k in range(0,len(xs),2048):yield from split(k)
def scan():
    d=load(ROOT/'sources.json')
    for name,q in d.items():
        for sid,s in q['segs'].items():
            for mode in (('native','direct') if name=='PHerc0800' else ['native']):
                g,t=grids(s,mode)
                candidates=list(available(q,g))
                kinds=('free_both','free_ct','free_tile')
                print(name,sid,mode,len(candidates),[(k,sum(v[k] for v in candidates),sum(v[k] and v['cost']==8 for v in candidates)) for k in kinds],flush=True)
if __name__=='__main__':scan()
