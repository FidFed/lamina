"""Independent offline check. Uses no local analysis module. Outputs no labels."""
from pathlib import Path
from itertools import product
from PIL import Image
from numcodecs import blosc
import numpy as np
import argparse,hashlib,json
blosc.set_nthreads(1)
BASE=Path(__file__).resolve().parent
CACHE=BASE/'cache'
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k):return (CACHE/sha(k.encode())).read_bytes()
def req(test,text):
    if not test:raise RuntimeError(text)
def interp(ct,p):
    left=p.astype(int)
    req((left>=0).all() and (left+1<ct.shape).all(),'CT support')
    weights=p-left;out=np.zeros(len(left),'d')
    for corner in product((0,1),repeat=3):
        at=left+corner
        out+=ct[tuple(at.T)]*np.prod(np.where(corner,weights,1-weights),axis=-1)
    return out
def xyzn(grid,uv):
    ij=uv.astype(int);i,j=ij.T
    dv,du=(uv-ij).T[...,None]
    o=grid[i,j].astype(float)
    a=grid[i,j+1]-o;b=grid[i+1,j]-o
    c=grid[i+1,j+1]-o-a-b
    x=o+du*a+dv*b+du*dv*c
    d1=a+c*dv;d2=b+c*du
    n=np.cross(d1,d2);n/=np.linalg.norm(n,axis=1)[:,None]
    return x,n,d1,d2
def pearson(a,b):
    if not np.ptp(a) or not np.ptp(b):return 0.
    return float(np.corrcoef(a.ravel(),b.ravel())[0,1])
def grid_at(folder):
    coords=[]
    for ax in 'xyz':
        with Image.open(folder/(ax+'.tif')) as im:coords.append(np.array(im))
    return np.dstack(coords)
def cached_grid(key):
    coords=[]
    for ax in 'xyz':
        with Image.open(CACHE/sha((key+ax+'.tif').encode())) as im:coords.append(np.array(im))
    return np.dstack(coords)
def audit_case(folder,r,plan,q):
    grid=grid_at(folder/'mesh')
    ct=np.load(folder/'ct.npy',allow_pickle=False)
    req(ct.dtype==np.uint8 and ct.ndim==3 and sha(ct.tobytes())==r['ct_sha256'],'CT digest')
    req(grid.shape==(6,6,3) and sha(grid.astype('<f4').tobytes())==r['mesh_sha256'],'grid digest')
    s=q['segs'][plan['sid']]
    offset=np.array(plan['lo'])
    step=s['stride'] if plan['mode']=='native' else 1
    original=cached_grid(s['native'] if plan['mode']=='native' else s['direct'])[::step,::step]
    y,x=plan['y'],plan['x']
    req(np.array_equal(grid.astype(float)+offset[::-1],original[y:y+6,x:x+6]),'translation')
    origins=[]
    for i,j in product((1,2,3),repeat=2):
        center=np.mean(grid[i:i+2,j:j+2].astype(float),axis=(0,1))[::-1]
        a=np.floor(center).astype(int)-63
        req((a>=0).all() and (a+128<=ct.shape).all(),'vote support')
        origins.append(tuple(a))
    req(len(set(origins))==9,'vote origins')
    uv=(np.mgrid[:100,:100].reshape(2,-1).T+.5)/20
    a,n,_,_=xyzn(grid,uv)
    low=(a-np.abs(n)*8)[:,::-1];high=(a+np.abs(n)*8)[:,::-1]
    covered=np.zeros(len(uv),bool)
    for o in map(np.array,origins):covered|=((low>=o)&(high<o+127)).all(-1)
    req(covered.all(),'17-layer coverage')
    t=cached_grid(s['direct']).astype(float)-offset[::-1]
    v=np.tile(plan['seed'],(len(uv),1))
    for _ in range(5):
        h,m,u,w=xyzn(t,v)
        z=a-h
        # The two scalar reciprocal basis vectors solve the local projection.
        nu=np.cross(m,u);nv=np.cross(w,m)
        v+=np.column_stack(((z*nu).sum(1)/(w*nu).sum(1),(z*nv).sum(1)/(u*nv).sum(1)))
    i=np.floor(v/np.array(s['target_scale'][::-1])).astype(int)
    h,m,_,_=xyzn(t,(i+.5)*np.array(s['target_scale'][::-1]))
    pixels=np.empty((s['depth'],len(v)),float)
    count=np.zeros(len(v),np.uint8)
    for y,x in plan['tiles']:
        k=s['stack']+'0/'+s['sep'].join(map(str,(0,y//128,x//128)))
        raw=get(k)
        if s['compressed']:raw=blosc.decompress(raw)
        stack=np.frombuffer(raw,'u1').reshape(-1,128,128)
        choose=((i>=[y,x])&(i<[y+128,x+128])).all(1)
        yy,xx=i[choose].T
        pixels[:,choose]=stack[:,yy-y,xx-x]
        count[choose]+=1
    req(np.all(count==1),'registered layer source')
    c=(s['depth']-1)/2.
    j,k=int(np.floor(c)),int(np.ceil(c))
    def sample(t):return interp(ct,(h+(t-c)*m)[:,::-1])
    center=pearson(pixels[j]+pixels[k],sample(j)+sample(k))
    diff=[pearson(pixels[k+l]-pixels[j-l],sample(k+l)-sample(j-l)) for l in [1,2,4,6]]
    req(abs(center-r['center_r'])<1e-8 and np.max(np.abs(np.array(diff)-r['direction_r']))<1e-8,'control correlations')
    ref=np.stack([(pixels[j+t]+pixels[k+t])*.5 for t in range(-8,9)])
    curve=np.stack([interp(ct,(a+n*z)[:,::-1]) for z in range(-8,9)])
    curve-=curve.mean(0);ref-=ref.mean(0)
    scores=[pearson(ref,curve),pearson(ref[::-1],curve)]
    req(max(abs(scores[0]-r['transfer_keep']),abs(scores[1]-r['transfer_reverse']))<1e-8,'native correlations')
    sign=1 if scores[0]>scores[1] else -1
    req(max(scores)>=.5 and abs(scores[0]-scores[1])>=.1,'direct order')
    req(center>=.9 and (sign*np.sign(diff[0])*(n*m).sum(1)>.94).all() and min(z*np.sign(diff[0]) for z in diff)>=.5,'geometric order')
    req((r['expected']=='keep')==(sign==1),'label')
def audit(out):
    manifest=read(BASE/'objects.json')
    for k,item in manifest.items():
        b=get(k);req(sha(b)==item['sha256'] and len(b)==item['bytes'],'object digest')
    q=read(BASE/'sources.json');plan={a['id']:a for a in read(BASE/'selection.json')}
    refs=read(out/'privato/riferimenti.json')
    req(sorted(r['id'] for r in refs['cases']+refs['excluded'])==sorted(plan),'case inventory')
    for name in q:
        p=q[name];seen=set()
        old={tuple(u) for u in p['old_ct']}
        for row in plan.values():
            if row['name']!=name:continue
            for b in product(*(range(a,c,128) for a,c in zip(row['start'],row['stop']))):
                req(b not in old and b not in seen and b[0]+128<=2*p['shape_0'][0]//3-128,'reserved or repeated CT')
                seen.add(b)
    for r in refs['cases']:
        k=r['id'];audit_case(out/'anonimi'/k,r,plan[k],q[r['sample']])
    print('Independent coordinate, voting support and registered layer conventions verified')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--cache',type=Path)
    args=p.parse_args()
    if args.cache:CACHE=args.cache.resolve(strict=True)
    audit(args.out)
