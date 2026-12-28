"""Compare native and normalized coordinate grids, without CT or layer data."""
from meta import ROOT,HOST,metadata,used,get,digest
from pathlib import Path
from io import BytesIO
from PIL import Image
import json,re,http.client,ssl
import numpy as np
W=ROOT.parents[1]
CACHE=ROOT/'cache'
LOG=ROOT/'requests.jsonl'
BASE=W/'riserve/privato'
MAX=490_000_000
def load(p):return json.loads(Path(p).read_bytes())
def save(p,d):
    with Path(p).open('xb') as f:f.write((json.dumps(d,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
def check(test,msg):
    if not test:raise ValueError(msg)
def budget():
    return sum(json.loads(x)['bytes'] for x in LOG.read_bytes().splitlines()) if LOG.exists() else 0
def read(key,cap,allow=False):
    check(re.fullmatch(r'PHerc[0-9A-Za-z]+/(segments|volumes)/[A-Za-z0-9._/-]+',key) and '..' not in key,'key')
    check('/mesh/' in key and key.endswith(('/x.tif','/y.tif','/z.tif')) or allow and ('/surface-volumes/' in key or '/volumes/' in key) and re.search(r'/0/\d+[./]\d+[./]\d+$',key),'geometry only until lock')
    CACHE.mkdir(exist_ok=True)
    file=CACHE/digest(key.encode())
    if not file.exists():
        check(budget()+cap<=MAX,'data ceiling')
        c=http.client.HTTPSConnection(HOST,timeout=35,context=ssl.create_default_context())
        try:
            c.request('GET','/'+key,headers={'Accept-Encoding':'identity'})
            with c.getresponse() as r:
                check(r.status==200,(r.status,key))
                n=int(r.getheader("Content-Length",0))
                check(0<n<=cap,('length',n,key))
                b=r.read(n+1);check(len(b)==n,'truncated')
        finally:c.close()
        with file.open('xb') as f:f.write(b)
        with LOG.open('ab') as log:log.write((json.dumps(dict(key=key,bytes=n,sha256=digest(b)))+'\n').encode())
    raw=file.read_bytes()
    check(len(raw)<=cap and any(json.loads(x)['sha256']==digest(raw) for x in LOG.read_bytes().splitlines() if json.loads(x)['key']==key),'hash')
    return raw
def planes(fn,folder):
    vals=[]
    for a in 'xyz':
        with Image.open(BytesIO(fn(folder+a+'.tif'))) as f:
            check(f.mode=='F' and f.n_frames==1 and f.width*f.height<3_000_000,'coordinate grid')
            vals.append(np.asarray(f))
    return np.stack(vals,-1)
def existing(key):
    a=(BASE/'cache'/digest(key.encode())).read_bytes()
    check(digest(a)==load(BASE/'objects.json')[key]['sha256'],'local geometry')
    return a
def candidate(name,sid,goal,db):
    a=next(d for d in db[name]['segments'][sid]['data'] if d['type'] in ('tifxyz','tifxyz-flattened'))
    check(a['origins'][0]['access_roots'][0]['url']=='s3://vesuvius-challenge-open-data','AWS only')
    key=a['origins'][0]['path']
    obj=json.loads(get(key+'meta.json'))
    check(obj['bbox'][1][2]<goal['safe_z0'],'unsafe geometry')
    return key,obj
def normals(grid):
    z=grid.astype(float)
    a,b,c,d=z[:-1,:-1],z[:-1,1:],z[1:,:-1],z[1:,1:]
    m=.25*(a+b+c+d)
    du=.5*(b-a+d-c);dv=.5*(c-a+d-b)
    n=np.cross(du,dv);mag=np.linalg.norm(n,axis=-1)
    n/=np.maximum(mag,1.e-12)[...,None]
    ok=(mag>100)&(mag<700)
    for x in (a,b,c,d):ok&=(x>0).all(-1)
    return m,n,ok
def near(target,query):
    # At most 4.2 MB per inner product.
    bestd=np.full(len(query),np.inf);idx=np.zeros(len(query),int)
    for i in range(0,len(target),8192):
        pts=target[i:i+8192]
        norm=(pts*pts).sum(-1)
        for j in range(0,len(query),48):
            q=query[j:j+48]
            d=(q*q).sum(-1)[:,None]+norm[None,:]-2*(q@pts.T)
            k=d.argmin(-1);e=d[np.arange(len(q)),k]
            subset=np.s_[j:j+len(q)]
            pick=e<bestd[subset]
            idx[subset][pick]=i+k[pick];bestd[subset][pick]=e[pick]
    return np.sqrt(np.maximum(bestd,0)),idx
def survey(name,goal,sid,db):
    key,meta=candidate(name,sid,goal,db)
    origin=planes(lambda k:read(k,6_000_000),key)
    direct=planes(existing,goal['segs'][sid]['geom'])
    a,b,sel=normals(origin)
    u,v,t=normals(direct)
    idx=np.linspace(0,sel.sum()-1,180).astype(int)
    d,at=near(u[t],a[sel][idx])
    signs=(b[sel][idx]*v[t][at]).sum(-1)
    print(name,sid,origin.shape,direct.shape,int((d<20).sum()),'same',int(((d<20)&(signs>.95)).sum()),'opposite',int(((d<20)&(signs<-.95)).sum()),'bytes',budget(),flush=True)
if __name__=='__main__':
    import sys
    db=metadata()['samples']
    settings=load(BASE/'sources.json')
    for name in sys.argv[1:]:
        goal=settings[name]
        for sid in goal['segs']:survey(name,goal,sid,db)
