"""Build the blinded volumes and the private radial proxy. No prediction."""
from fetch import *
import argparse
def evidence(g,archive,axis):
    a,b,c,d=cells(g.astype(float))
    m=(a+b+c+d)*.25
    n=np.cross((b-a+d-c)*.5,(c-a+d-b)*.5)
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    toward,radius=radial(m,axis)
    dr=(n[...,:2]*toward).sum(-1)
    check((dr>=.92).all() or (dr<=-.92).all(),'radial ambiguity')
    sign=1 if dr.min()>0 else -1
    p,v=field(g)
    direct,rad=radial(p,axis)
    scores=(v[:,:2]*direct).sum(1)
    check((scores*sign>=.90).all() and rad.min()>=800,'dense proxy')
    result=dict(expected='keep' if sign==1 else 'reverse',min_cell_dot=round(float((sign*dr).min()),10),
                min_pixel_dot=round(float((sign*scores).min()),10),min_radius=round(float(rad.min()),5),
                archive_expected=None,archive_min_cosine=None,archive_axis_mean=None)
    if not np.isfinite(archive).all() or np.linalg.norm(archive,axis=-1).min()<1.e-7:return result
    absnorm=archive.astype(float)
    normals=sum(cells(absnorm))*.25
    length=np.linalg.norm(normals,axis=-1)
    if length.min()<1.e-7:return result
    normals/=length[...,None]
    align=(normals*n).sum(-1)
    result['archive_min_cosine']=round(float(np.abs(align).min()),10)
    result['archive_axis_mean']=round(float((normals[...,:2]*toward).sum(-1).mean()),10)
    if (align>=.8).all():result['archive_expected']='keep'
    elif (align<=-.8).all():result['archive_expected']='reverse'
    return result
def check_mirror(g,archive,axis,out):
    for sl in (np.s_[::-1,:],np.s_[:,::-1]):
        v=evidence(g[sl],archive[sl],axis)
        check(v['expected']!=out['expected'],'radial equivariance')
        check(v['archive_expected']!=out['archive_expected'] if out['archive_expected'] is not None else v['archive_expected'] is None,'archived normal equivariance')
        check(abs(v['min_pixel_dot']-out['min_pixel_dot'])<1.e-8,'mirrored coverage')
def stitch(q,r):
    lo=np.array(r['lo']);hi=np.array(r['hi'])
    ct=np.empty((SIDE,SIDE,SIDE),dtype='u1')
    occupied=0
    for key in blockkeys(q,r):
        b=dest(key).read_bytes()
        source=np.frombuffer(b,dtype='u1').reshape(128,128,128)
        origin=128*np.array([int(t) for t in key.split('/')[-3:]])
        a=np.maximum(lo,origin);z=np.minimum(hi,origin+128)
        def sl(o):return tuple(slice(x,y) for x,y in zip(a-o,z-o))
        ct[sl(lo)]=source[sl(origin)]
        occupied+=int(np.prod(z-a))
    check(occupied==ct.size,'full crop')
    return ct
def one(q,r,axis,bands):
    i,j=r['row']-r['band'],r['col']
    g=extract(bands,i,j)
    normals=np.stack([bands['n'+k][i:i+8,j:j+8] for k in 'xyz'],-1)
    check(complete(g,axis),'coverage')
    out=evidence(g,normals,axis)
    check_mirror(g,normals,axis,out)
    check((out['expected']=='keep')==(r['sign']==1),'radial convention')
    off=np.array(r['lo'])
    ct=stitch(q,r)
    local=(g.astype(float)-off[::-1]).astype('<f4')
    check(np.array_equal(g,local.astype(float)+off[::-1]),'lossless translation')
    check(local.min()>=0 and local.max()<SIDE,'local bounds')
    origins=voted(local)
    check(np.array_equal(origins+off,voted(g)) and len(np.unique(origins,axis=0))==9,'vote origins')
    check(origins.min()>=0 and origins.max()+128<=SIDE,'votes covered')
    good=True
    for o in origins:
        v=ct[tuple(slice(x,x+128) for x in o)]
        if np.ptp(v)==0:good=False
    out.update(id=r['id'],sample=r['name'],volume=q['vid'],segment=q['segment'],strip=f"{r['name']}-{r['band']:04d}",
               archive_source=q['mesh'],axis_source=q['axis'],ct_source=q['volume'],
               ct_origin_zyx=off.tolist(),mesh_row_col=[r['row'],r['col']],
               ct_sha256=sha(ct.tobytes()),mesh_sha256=sha(local.tobytes()),
               pitch_um=q['pitch'],reasons=[] if good else ['constant voting CT'])
    return ct,local,out
def write(destdir,idx,ct,g):
    folder=destdir/'anonimi'/idx;mesh=folder/'mesh'
    mesh.mkdir(parents=True)
    with (folder/'ct.npy').open('xb') as f:np.save(f,ct,allow_pickle=False)
    for i,axis in enumerate('xyz'):
        with (mesh/(axis+'.tif')).open('xb') as f:Image.fromarray(g[:,:,i].copy()).save(f,format='TIFF',compression='raw')
    save(mesh/'meta.json',dict(type='seg',format='tifxyz',scale=[.0625,.0625],uuid=idx,
         bbox=[g.min(axis=(0,1)).tolist(),g.max(axis=(0,1)).tolist()]))
def verify(out,settings,rows):
    refs=load(out/'privato/riferimenti.json');items=refs['cases'];ex=refs['excluded']
    check(refs['lock']==LOCK and all(r['reasons'] for r in ex),'consistent exclusions')
    check(sorted(r['id'] for r in items+ex)==[r['id'] for r in rows],'inventory')
    check({f.name for f in (out/'anonimi').iterdir()}=={r['id'] for r in items},'anonymous folders')
    seen=set()
    for r in items:
        check(r['expected'] in ('keep','reverse') and not r['reasons'],'label')
        directory=out/'anonimi'/r['id']
        check({p.name for p in directory.iterdir()}=={'mesh','ct.npy'},'anonymous layout')
        ct=np.load(directory/'ct.npy',allow_pickle=False)
        mesh=directory/'mesh'
        check({f.name for f in mesh.iterdir()}=={'meta.json','x.tif','y.tif','z.tif'},'grid files')
        xyz=[]
        for d in 'xyz':
            with Image.open(mesh/(d+'.tif')) as im:
                check(im.mode=='F' and im.n_frames==1 and im.size==(8,8),'TIFF layout')
                xyz.append(np.array(im))
        grid=np.stack(xyz,-1).astype('<f4')
        check(ct.shape==(224,224,224) and ct.dtype==np.uint8 and ct.flags.c_contiguous,'CT format')
        check(sha(ct.tobytes())==r['ct_sha256'] and sha(grid.tobytes())==r['mesh_sha256'],'array digest')
        check(r['ct_sha256'] not in seen,'duplicate input')
        seen.add(r['ct_sha256'])
        check(load(mesh/'meta.json')['scale']==[.0625,.0625],'scale')
        p,n=field(grid)
        origins=voted(grid)
        check(len(np.unique(origins,axis=0))==9 and (origins>=0).all() and (origins+128<=ct.shape).all(),'vote coverage')
        covered=np.zeros(len(p),bool)
        for o in origins:covered|=(((p-8*np.abs(n))[:,::-1]>=o)&((p+8*np.abs(n))[:,::-1]<o+127)).all(-1)
        check(covered.all(),'17 layers')
    print('anonymous layout, 9 votes, 17 layers and hashes verified')
def create(out,settings,rows):
    storage=out/'privato'
    check(not (out/'anonimi').exists() and not (storage/'riferimenti.json').exists(),'new output only')
    manifest=load(ROOT/'objects.json');missing=load(ROOT/'missing.json')
    for key,v in manifest.items():check(descriptor(dest(key).read_bytes())==v,'immutable source')
    listing=inventory(settings,rows)
    check(set(manifest)==set(geometry_keys(settings))|{k for k,i in listing.items() if i not in missing},'manifest')
    storage.mkdir(exist_ok=True,parents=True)
    results=[];excluded=[]
    for r in rows:
        name=r['name'];row=r['band'];q=settings[name]
        if r['id'] in missing:
            excluded.append(dict(id=r['id'],sample=name,segment=q['segment'],volume=q['vid'],
                strip=f'{name}-{row:04d}',reasons=['HTTP 404'],missing=missing[r['id']]))
            continue
        axis,b=read_bands(dict(q,row=row),with_normals=True)
        ct,g,v=one(q,r,axis,b)
        if v['reasons']:excluded.append(v)
        else:
            write(out,r['id'],ct,g)
            results.append(v)
    save(storage/'riferimenti.json',dict(schema=1,lock=LOCK,
          reference='LOCAL RADIAL PROXY ONLY. Not an ordered stack or anatomical face.',
          expected_basis='keep if native XYZ column cross row points to the official axis on the same Z section; reverse if away',
          archive_basis='secondary comparison with mean normals supplied in the hx4 archive; null when incoherent',
          mesh_digest='H,W,3 XYZ interleaved little-endian float32 C order after integer translation',
          ct_digest='ZYX uint8 C order, raw array without file header',cases=sorted(results,key=lambda r:r['id']),excluded=sorted(excluded,key=lambda r:r['id'])))
    verify(out,settings,rows)
    print('private reference SHA-256',sha((storage/'riferimenti.json').read_bytes()))
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('out',type=Path)
    args.add_argument('--cache',type=Path)
    args.add_argument('--verify',action='store_true')
    args.add_argument('--reselect',action='store_true')
    opts=args.parse_args()
    if opts.cache:cache_path(opts.cache)
    settings,plan=frozen()
    if opts.reselect:check(compute(settings)==plan,'geometry replay')
    if opts.verify:verify(opts.out,settings,plan)
    else:create(opts.out,settings,plan)
