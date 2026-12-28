"""Reproduce the PHerc 0172 comparisons locally with the released Lamina code.

The default mode prints expected transfer sizes only. A replay uses an external
cache. It never uses network access unless --fetch is explicitly supplied.
"""
import argparse,hashlib,http.client,json,os,re,ssl,sys,tempfile,time
from pathlib import Path
for x in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[x]='1'
R=Path(__file__).resolve().parent
ORDERED=R.parent/'ordered'
HOST='vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com'
def check(b,d):
    if not b:raise ValueError(d)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((R/n).read_bytes())
def at(n,uid,key=None):
    rows=load(n)
    if key:rows=rows[key]
    return next(r for r in rows if r['id']==uid)
def needed(q,r):
    s=q['segs'][r['sid']]
    from itertools import product
    files=[s[d]+a+'.tif' for d in ('direct','native')for a in 'xyz']
    offsets=[range(i//128,j//128) for i,j in zip(r['start'],r['stop'])]
    check(r['stop'][0]<=q['safe_z0'] and len(offsets)==3,'depth guard')
    keys=[q['volume']+'0/'+'/'.join(map(str,idx)) for idx in product(*offsets)]
    check(len(keys)==8 and s['depth']==33 and not s['compressed'],'layout')
    refs=[s['stack']+'0/0/'+str(y//128)+'/'+str(x//128) for y,x in r['tiles']]
    return files+keys+refs
def retrieve(cache,files,keys,fetch):
    cache.mkdir(parents=True,exist_ok=True)
    for k in sorted(keys):
        check(re.fullmatch(r'PHerc0172/(segments|volumes)/[A-Za-z0-9._/-]+',k) and '..' not in k,'key')
        n=files[k]['size'];h=files[k]['sha256']
        check(0<n<=5_000_000,'size cap')
        p=cache/sha(k.encode())
        if not p.exists():
            check(fetch,'Not cached. To get public data add --fetch.')
            conn=http.client.HTTPSConnection(HOST,timeout=40,context=ssl.create_default_context())
            try:
                conn.request('GET','/'+k,headers={'Accept-Encoding':'identity'})
                with conn.getresponse() as resp:
                    check(resp.status==200,('GET',resp.status,k))
                    buf=resp.read(n+1)
            finally:conn.close()
            check(len(buf)==n and sha(buf)==h,'public data changed')
            with p.open('xb') as f:f.write(buf)
            time.sleep(.15)
        check(p.is_file() and p.stat().st_size==n and sha(p.read_bytes())==h,'cache digest')
def perform(cache,q,r,folder):
    import numpy as np
    from PIL import Image
    from numcodecs import blosc
    sys.path[:0]=[str(ORDERED/'orientamenti-nuovi'/'privato'),str(ORDERED/'prova-native'),str(R)]
    import choose,judge,native,reference,build,corners
    blosc.set_nthreads(1)
    uid=r['id'];s=q['segs'][r['sid']]
    ref=at('reference.json',uid,'cases')
    record=at('decisions.json',uid,'areas')
    def data(k):return (cache/sha(k.encode())).read_bytes()
    g=native.planes(data,s['native']);t=native.planes(data,s['direct'])
    check(max(g[:,:,2].max(),t[:,:,2].max())<q['safe_z0'],'mesh depth')
    i,j=r['y'],r['x']
    orig=g[i:i+6,j:j+6]
    lo=np.array(r['lo']);hi=np.array(r['hi'])
    patch=(orig.astype(float)-lo[::-1]).astype('<f4')
    check(np.array_equal(patch.astype(float)+lo[::-1],orig),'exact offset')
    ct=np.empty(tuple(hi-lo),dtype='u1')
    total=0
    cubes,stacks=reference.keys(q,r)
    for k,n in cubes:
        raw=data(k)
        check(n==128**3 and int.from_bytes(raw[4:8],'little')==n and int.from_bytes(raw[12:16],'little')==len(raw),'CT layout')
        chunk=np.frombuffer(blosc.decompress(raw),'u1').reshape(128,128,128)
        off=128*np.array([int(t)for t in k.split('/')[-3:]])
        a=np.maximum(lo,off);b=np.minimum(hi,off+128)
        def local(o):return tuple(slice(x,y)for x,y in zip(a-o,b-o))
        ct[local(lo)]=chunk[local(off)]
        total+=int(np.prod(b-a))
    check(total==ct.size,'CT coverage')
    check(sha(ct.tobytes())==record['ct_sha256']==ref['ct_sha256'],'CT')
    check(sha(patch.tobytes())==record['mesh_sha256']==ref['mesh_sha256'],'grid')
    build.write_one(folder,uid,ct,patch)
    src=folder/'anonimi'/uid
    dest=folder/'ordered'/uid
    dest.parent.mkdir(exist_ok=True)
    fresh=choose.run_area(src,dest)
    for key in ('base','edge','reversed_columns'):
        check(fresh[key]['decision']==record[key]['decision'],'changed decision')
        check([s['vote']for s in fresh[key]['samples']]==[s['vote']for s in record[key]['samples']],'changed votes')
    tiles={tuple(yx):np.frombuffer(data(k),'u1').reshape(33,128,128) for (k,_),yx in zip(stacks,r['tiles'])}
    values=reference.reference(ct,lo,orig,t,np.array(r['seed']),s,tiles)
    check(values['expected']==ref['expected']==fresh['edge']['decision'] and not values['reasons'],'order')
    for key in ('direction_r','center_r','transfer_keep','transfer_reverse','parity','control_sign'):
        check(np.allclose(values[key],ref[key],atol=1.e-8,rtol=0),key)
    check(corners.verify_one(g,t,r,ref)==at('exact.json',uid),'geometry')
    check(judge.outcheck(dest,fresh,ct,patch,ref['expected'])['same']==170000,'independent pixels')
    actual=fresh['edge']
    check(actual['pixel_sha256']==record['edge']['pixel_sha256'],'pixels differ from original run')
    check(actual['tiff_sha256']==record['edge']['tiff_sha256'],'TIFFs differ from original run')
    _,_,_,_,yx,_,_=reference.match(orig,t,np.array(r['seed']),s,reference.native_uv())
    target=reference.read_positions(tiles,yx,33)[8:25]
    def layer(i):
        with Image.open(dest/f'{i:02}.tif')as im:return np.array(im).reshape(-1)
    out=np.stack([layer(i)for i in range(17)])
    uncorrected=out if ref['expected']=='keep' else out[::-1]
    fig=at('profiles.json',uid)
    check(uncorrected.sum(1).tolist()==fig['native_layer_sums'],'native profile')
    check((2*target).sum(1).tolist()==fig['reference_layer_sums_x2'],'reference profile')
    def corr(a):
        u=a.astype('d')-a.mean(0)
        v=target-target.mean(0)
        return float((u*v).sum()/np.sqrt((u*u).sum()*(v*v).sum()))
    check(abs(corr(out)-fig['r_result'])<5.2e-9 and abs(corr(uncorrected)-fig['r_native'])<5.2e-9,'profile correlation')
    from view import write_view
    write_view(folder/('view-'+uid+'.html'),fig,uncorrected,target)
    print(uid,'17 TIFFs matched. Profile correlation',round(corr(out),6),flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--site',help='single three-digit site, e.g. 006')
    group.add_argument('--all',action='store_true',help='all twelve sites')
    parser.add_argument('--cache',type=Path,help='existing or new local directory for data, outside this project')
    parser.add_argument('--keep',type=Path,help='retain private input and output examples in a new directory outside the project')
    parser.add_argument('--fetch',action='store_true',help='allow downloading missing files from the public S3 collection')
    opt=parser.parse_args()
    q=load('volume.json')
    plan=load('selection.json')
    files=load('files.json')
    selection=[r for r in plan if not opt.site or r['id']==opt.site]
    if not selection:parser.error('unknown site')
    keys={k for r in selection for k in needed(q,r)}
    cost=sum(files[k]['size'] for k in keys)
    check(0<cost<=229956781,'transfer limit')
    print(len(keys),'public sources, up to',cost,'bytes',flush=True)
    if not opt.cache or not (opt.all or opt.site):
        if opt.fetch or opt.keep:parser.error('--cache and --site or --all required')
        print('Preview only. Choose --site 006 or --all and supply --cache to run.')
        return
    for p in (opt.cache,opt.keep):
        if p:check(not p.resolve().is_relative_to(R.parents[1]),'select a private directory outside the repository')
    if opt.keep:
        check(not opt.keep.exists() and not opt.cache.resolve().is_relative_to(opt.keep.resolve()),'select a new private destination')
    try:import numpy,PIL,numcodecs
    except ImportError:parser.error('Install NumPy, Pillow and numcodecs for a replay.')
    retrieve(opt.cache,files,keys,opt.fetch)
    if opt.keep:
        opt.keep.mkdir(parents=True)
        for r in selection:perform(opt.cache,q,r,opt.keep)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            for r in selection:perform(opt.cache,q,r,Path(tmp))
if __name__=='__main__':main()
