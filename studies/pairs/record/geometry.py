"""Local and anonymous geometric measurements. No source names or labels."""
from choose import get,save,read,sha,digest,D,require,check
import numpy as np
from pathlib import Path
import sys
def axes(g):
    g=g.astype(np.float64)
    u=.5*((g[:-1,1:]-g[:-1,:-1])+(g[1:,1:]-g[1:,:-1]))
    v=.5*((g[1:,:-1]-g[:-1,:-1])+(g[1:,1:]-g[:-1,1:]))
    w=np.cross(u,v)
    w/=np.linalg.norm(w,axis=-1,keepdims=True)
    require(np.isfinite(w).all() and w.shape==(5,5,3),'grid')
    return {f'{name}_{c}':float(np.median(z[...,i])) for name,z in [('col',u),('row',v),('normal',w)] for i,c in enumerate('xyz')}
def main():
    loc=Path(sys.argv[1])
    check(D/'frozen.json')
    pred=read(Path(sys.argv[2]))
    values={}
    for entry in pred['areas']:
        uid=entry['id']
        arr,g,p=get(loc/uid)
        require(sha(g.astype('<f4').tobytes())==entry['mesh_sha256'],'mesh')
        values[uid]=axes(g)
    out=Path(sys.argv[3])
    save(out,dict(decisions=digest(Path(sys.argv[2])),values=values))
    print(len(values),digest(out))
if __name__=='__main__':main()
