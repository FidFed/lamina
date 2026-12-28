"""Independent, offline geometry + intensity check. No local modules imported."""
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
import argparse, csv, hashlib, json
from collections import Counter

ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
def require(test,where):
    if not test:raise RuntimeError(where)
def loc(cache,key):return cache/sha(key.encode())
def interp(x,p):
    z,y,w=p.T
    i,j,k=np.floor(p).astype(int).T
    require(np.min(p)>=0 and np.max(p)<127,'boundary')
    def blend(x0,x1,u):return x0+(x1-x0)*u
    def rows(a,b):
        return blend(x[a,b,k],x[a,b,k+1],w-k)
    def plane(a):return blend(rows(a,j),rows(a,j+1),y-j)
    return blend(plane(i),plane(i+1),z-i)
def rel(x,y):return float(np.corrcoef(x,y)[0,1])
def independent(row,details,cache,grid):
    # Evaluate P = A + x B + y C + x*y D in Cartesian XYZ.
    sid=row['segment']; s=details['segs'][sid]
    side=row['ref_width']; y,x=row['ref_origin_yx']
    pos=np.mgrid[y:y+side,x:x+side].reshape(2,-1).T
    u=(pos[:,::-1]+.5)*s['scale']
    i,j=u.astype(int).T
    v,w=(u-np.floor(u)).T[...,None]
    A=grid[j,i].astype(float)
    B=grid[j,i+1]-A;C=grid[j+1,i]-A;D=grid[j+1,i+1]-A-B-C
    p=(A+B*v+C*w+D*(v*w))[:,::-1]
    unoriented=np.cross(C+D*v,B+D*w)[:,::-1]
    unoriented/=np.linalg.norm(unoriented,axis=1)[:,None]
    # The published direction may be opposite the raw geometry.
    normal=np.asarray(row['normal_zyx'])
    cartesian=np.cross(B+D*w,C+D*v)
    cartesian/=np.linalg.norm(cartesian,axis=1)[:,None]
    avg=cartesian.mean(0)[::-1]
    require(np.max(np.abs(avg/np.linalg.norm(avg)-row['native_xyz_normal_zyx']))<1e-10,'XYZ normal')
    require(row['native_xyz_sign']==-row['sign'] and row['native_xyz_sign'] in [-1,1],'XYZ sign')
    oriented=cartesian[:,::-1]*row['native_xyz_sign']
    require(np.max(abs(oriented-unoriented*row['sign']))<1e-10,'orientation equivalence')
    m=oriented.mean(axis=0)
    require(np.max(np.abs(m/np.linalg.norm(m)-normal))<1e-10,'mean normal')
    b=np.asarray(row['origin_zyx']);d=2**row['level']
    margins=np.abs((p+.5)/d-(b+64.))
    require(np.max(margins)<=(42. if d==4 else 52.),'patch margins')
    base=details['volume']+str(row['level'])+'/'
    key=base+'/'.join(str(l) for l in b//128)
    require(key==row['ct_source'] and np.all(b%128==0),'volume key')
    require(np.all(b>=0) and np.all((b+128)*d<=details['shape_0']) and (b[0]+128)*d<=2*details['shape_0'][0]//3-128,'volume upper third')
    stackkey=s['stack']+'0/'+s['sep'].join(('0',str(y//128),str(x//128)))
    require(stackkey==row['stack_source'] and stackkey not in s['old_stack_objects'],'render key')
    require(not any(k in details['old_ct_objects'] for k in (key,row['control_source'])),'CT reused')
    stack=np.fromfile(loc(cache,stackkey),dtype='u1').reshape(-1,128,128)
    ref=stack[:,pos[:,0]%128,pos[:,1]%128].astype(float)
    if d==4:
        native=np.asarray(row['control_l0_zyx'])
        l0key=details['volume']+'0/'+'/'.join(str(l) for l in native//128)
        require(l0key==row['control_source'] and np.all(native%128==0),'control')
        volume=np.fromfile(loc(cache,l0key),dtype='u1').reshape((128,)*3).astype(float)
        reduced=volume
        for axis in (0,1,2):reduced=np.add.reduceat(reduced,np.arange(0,128,4),axis=axis)/4.
        org=native//4-b
        require(np.all(org>=0) and np.all(org+32<=128),'outside CT')
        coarse=np.fromfile(loc(cache,key),dtype='u1').reshape((128,)*3)
        cut=coarse[tuple(slice(k,k+32) for k in org)]
        require(abs(rel(reduced.reshape(-1),cut.reshape(-1))-row['interlevel_r'])<1e-9,'resampling')
        p-=native
        inside=(p.min(1)>=8)&(p.max(1)<119)
        require(int(np.sum(inside))==row['ref_count'] and int(np.sum(inside))>=1600,'points')
        p=p[inside];oriented=oriented[inside];ref=ref[:,inside]
    else:
        volume=np.fromfile(loc(cache,key),dtype='u1').reshape((128,)*3).astype(float)
        p-=b
    center=.5*(len(stack)-1)
    left,right=int(np.floor(center)),int(np.ceil(center))
    def at(idx):return interp(volume,p+(idx-center)*oriented)
    rc=rel(ref[left]+ref[right],at(left)+at(right))
    require(rc>=.90 and abs(rc-row['registration_r'])<1e-9,'central registration')
    for j,k in enumerate([1,2,4,6]):
        r=rel(ref[right+k]-ref[left-k],at(right+k)-at(left-k))
        require(r>=.5 and abs(r-row['sign']*row['direction_r'][j])<1e-9,'direction')
def run(out,cache):
    res=read(out/'riferimenti.json'); cases=res['cases']
    settings=read(ROOT/'sources.json'); frozen=read(ROOT/'selection.json')
    for f,h in res['plan'].items():require(sha((ROOT/f).read_bytes().replace(b'\r\n',b'\n'))==h,f)
    manifest=read(ROOT/'objects.json')
    for k,item in manifest.items():
        b=loc(cache,k).read_bytes()
        require(len(b)==item['bytes'] and sha(b)==item['sha256'],k)
    require(set(r['id'] for r in cases).isdisjoint(r['id'] for r in res['excluded']),'inclusion')
    require(sorted(r['id'] for r in cases+res['excluded'])==[r['id'] for r in frozen],'completeness')
    require(len({r['ct_source'] for r in cases})==len({r['stack_source'] for r in cases})==len(cases),'distinct inputs')
    unavailable=read(ROOT/'missing.json')
    require({r['id']:r['missing'] for r in res['excluded'] if 'missing' in r}==unavailable,'availability')
    for name,q in settings.items():
        a=[r for r in frozen if r['name']==name]; d=2**q['level']
        require(len(a)==(3 if name=='PHerc0841' else 24),'candidates')
        for r in a:
            for z in q['old']:
                require(any(abs(i-j)>=128 for i,j in zip(r['origin'],z['origin'])),'old CT intersection')
        for u,v in combinations(a,2):
            require(any(abs(i-j)>=128 for i,j in zip(u['origin'],v['origin'])),'CT intersection')
        for sid,s in q['segs'].items():
            channels=[]
            for axis in 'xyz':
                with Image.open(loc(cache,s['geom']+axis+'.tif')) as img:channels.append(np.array(img))
            grid=np.dstack(channels)
            for candidate in a:
                if candidate['sid']!=sid:continue
                yy,xx=np.array(candidate['yx'])//128*128
                scale=np.array(s['scale'])[::-1]
                i0,j0=(np.array([yy+.5,xx+.5])*scale).astype(int)
                i1,j1=(np.array([yy+127.5,xx+127.5])*scale).astype(int)+2
                g=grid[i0:i1,j0:j1,:]
                require(g.shape[:2]==(i1-i0,j1-j0),'tile geometry')
                require(np.isfinite(g).all() and ((g==-1).all(-1)|(g>=0).all(-1)).all(),'sentinel')
                zmax=float(g[...,2].max())
                safe=int(np.floor(zmax+(s['render'][0]-1)/2))+3
                require(safe==candidate['tile_guard_max_exclusive']<=q['shape_0'][0]*2//3-128,'tile guard')
                y,x=candidate['yx']
                i0,j0=(np.array([y+.5,x+.5])*scale).astype(int)
                i1,j1=(np.array([y+63.5,x+63.5])*scale).astype(int)+2
                require(np.min(grid[i0:i1,j0:j1,:])>=0,'no void in selected support')
            for rec in cases:
                if rec['sample']!=name or rec['segment']!=sid:continue
                raw=loc(cache,rec['ct_source']).read_bytes()
                require(rec['file']==rec['id']+'.npy','numeric identifier')
                z=np.load(out/'anonimi'/rec['file'],allow_pickle=False)
                require(z.dtype==np.uint8 and z.shape==(128,128,128),'CT layout')
                require(z.tobytes()==raw and sha(raw)==rec['ct_sha256'],'CT bytes')
                independent(rec,q,cache,grid)
    print('Independent coordinate, signal and CT checks passed:',dict(Counter(r['sample'] for r in cases)))
    print('Objects',len(manifest),'public content bytes',sum(s['bytes'] for s in manifest.values()))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    cli.add_argument('--cache',type=Path)
    a=cli.parse_args()
    run(a.output,a.cache or a.output/'cache')
