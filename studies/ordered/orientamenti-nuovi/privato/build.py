"""Build local anonymous data and a physically separate private reference key."""
from reference import *
import argparse
def packed_grid(folder):
    check({f.name for f in folder.iterdir()}=={'meta.json','x.tif','y.tif','z.tif'},'grid files')
    xyz=[]
    for d in 'xyz':
        with Image.open(folder/(d+'.tif')) as im:
            check(im.mode=='F' and im.n_frames==1 and im.size==(6,6),'TIFF layout')
            xyz.append(np.array(im))
    return np.stack(xyz,-1).astype('<f4')
def write_one(root,idx,ct,g):
    folder=root/'anonimi'/idx;mesh=folder/'mesh'
    mesh.mkdir(parents=True)
    with (folder/'ct.npy').open('xb') as f:np.save(f,ct,allow_pickle=False)
    for i,axis in enumerate('xyz'):
        with (mesh/(axis+'.tif')).open('xb') as f:
            Image.fromarray(g[:,:,i].copy()).save(f,format='TIFF',compression='raw')
    save(mesh/'meta.json',dict(type='seg',format='tifxyz',scale=[.05,.05],uuid=idx,
         bbox=[g.min(axis=(0,1)).tolist(),g.max(axis=(0,1)).tolist()]))
    check(np.array_equal(packed_grid(mesh),g),'grid roundtrip')
def verify(out,qs,rows):
    refs=load(out/'privato'/'riferimenti.json');items=refs['cases'];ex=refs['excluded']
    check(refs['lock']==LOCK and all(r['reasons'] for r in ex),'consistent exclusions')
    check(sorted(r['id'] for r in items+ex)==[r['id'] for r in rows],'inventory')
    check({f.name for f in (out/'anonimi').iterdir()}=={r['id'] for r in items},'anonymous folders')
    seen=set()
    for r in items:
        check(r['expected'] in ('keep','reverse') and not r['reasons'],'label')
        directory=out/'anonimi'/r['id']
        check({p.name for p in directory.iterdir()}=={'mesh','ct.npy'},'anonymous layout')
        ct=np.load(directory/'ct.npy',allow_pickle=False)
        grid=packed_grid(directory/'mesh')
        check(ct.ndim==3 and ct.dtype==np.uint8 and ct.flags.c_contiguous,'CT format')
        check(digest(ct.tobytes())==r['ct_sha256'] and digest(grid.tobytes())==r['mesh_sha256'],'array digest')
        check(r['ct_sha256'] not in seen,'duplicate input')
        seen.add(r['ct_sha256'])
        check(load(directory/'mesh/meta.json')['scale']==[.05,.05],'scale')
        p,n,_,_=field(grid,native_uv())
        origins=cubes(grid)
        check(len(np.unique(origins,axis=0))==9 and (origins>=0).all() and (origins+128<=ct.shape).all(),'vote coverage')
        check(envelope(p,n,8,origins),'full 17 layers')
    print('anonymous layout, 9 votes, 17 layers and hashes verified')
def create(out,qs,rows):
    dest=out/'privato'
    check(not (out/'anonimi').exists() and not (dest/'riferimenti.json').exists(),'new output only')
    manifest=load(ROOT/'objects.json');missing=load(ROOT/'missing.json')
    for key,v in manifest.items():check(descriptor(destination(key).read_bytes())==v,'immutable source')
    listing=validate(qs,rows)
    check(set(manifest)==set(geometry_keys(qs))|{k for k,(n,i) in listing.items() if i not in missing},'manifest')
    dest.mkdir(exist_ok=True,parents=True)
    results=[];excluded=[]
    for r in rows:
        q=qs[r['name']]
        if r['id'] in missing:
            excluded.append(dict(id=r['id'],sample=r['name'],segment=r['sid'],volume=q['vid'],reasons=['HTTP 404'],missing=missing[r['id']]))
            continue
        ct,g,v=evaluate(q,r)
        if v['reasons']:excluded.append(v)
        else:
            write_one(out,r['id'],ct,g)
            results.append(v)
    save(dest/'riferimenti.json',dict(schema=1,lock=LOCK,
          expected_basis='keep for increasing layer index along native XYZ column cross row; reverse for its negative',
          mesh_digest='H,W,3 XYZ interleaved little-endian float32 C order after integer translation',
          ct_digest='ZYX uint8 C order, raw array without file header',cases=results,excluded=excluded))
    verify(out,qs,rows)
    print('private reference SHA-256',digest((dest/'riferimenti.json').read_bytes()))
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('out',type=Path)
    args.add_argument('--cache',type=Path,help='Read-only cache of immutable public source material.')
    args.add_argument('--verify',action='store_true')
    args.add_argument('--reselect',action='store_true')
    opts=args.parse_args()
    if opts.cache:local_cache(opts.cache)
    settings,plan=frozen()
    if opts.reselect:check(compute(settings)==plan,'geometry replay')
    if opts.verify:verify(opts.out,settings,plan)
    else:create(opts.out,settings,plan)
