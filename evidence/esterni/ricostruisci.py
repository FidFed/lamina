"""Rebuild or verify the 51 blinded sample pairs. No network by default."""
import argparse, csv
from itertools import product,combinations
from io import StringIO
from fetch import ROOT,HOST,LOCK,Source,frozen,metadata,verify_plan,keys,check,digest,save,load,np
from select_holdout import coords,clear,bounds,support,compute

def lost_case(q,r,entry):
    check(entry['status']==404 and entry['key'] in {key for key,n in keys(q,r)},'missing item')
    return dict(id=r['id'],file=None,sample=r['name'],volume=q['vid'],segment=r['sid'],
                level=q['level'],spacing_um=q['spacing_um'],origin_zyx=r['origin'],
                ref_origin_yx=r['yx'],normal_zyx=None,ct_sha256=None,missing=entry,
                reasons=['HTTP 404 for required public object'])
def trilinear(x,p):
    i=np.floor(p).astype(int);d=p-i
    check(i.min()>=0 and np.all(i+1<x.shape),'coordinates')
    a=np.zeros(len(i),'d')
    for b in product((0,1),repeat=3):
        a+=np.prod(np.where(b,d,1-d),axis=1)*x[tuple((i+b).T)]
    return a
def pearson(a,b):
    a=np.asarray(a,'d').ravel(); b=np.asarray(b,'d').ravel()
    x=a-a.mean(); y=b-b.mean()
    den=float(np.linalg.norm(x)*np.linalg.norm(y))
    if not den>0:return 0.
    return round(float(x@y)/den,12)
def evaluate(q,r,g,src):
    seg=q['segs'][r['sid']]
    resources=keys(q,r)
    payload=[src.data(k,n) for k,n in resources]
    full=np.frombuffer(payload[0],np.uint8).reshape((128,)*3)
    stack=np.frombuffer(payload[1],np.uint8).reshape(seg['render'][0],128,128)
    y,x=r['yx'];w=r['side'];d=2**q['level'];o=np.asarray(r['origin'])
    p,n=coords(g,seg,y,x,w)
    a=(p-(d-1)*.5)/d-o
    visible=int(min(a.min(),127-a.max())*1000)
    check(visible==r['margin_milli'] and visible>=(22000 if d==4 else 12000),'margin')
    n=n.reshape(-1,3)
    mean=n.mean(axis=0)
    coherence=float(np.linalg.norm(mean))
    nbar=mean/max(1e-14,coherence)
    p=p.reshape(-1,3)
    check(y%128+w<=128 and x%128+w<=128,'subwindow')
    ref=stack[:,y%128:y%128+w,x%128:x%128+w].reshape(len(stack),-1)
    pool=None
    if d==4:
        l0=np.frombuffer(payload[2],np.uint8).reshape((128,)*3)
        native=np.asarray(r['control_zyx'])
        p-=native
        inside=np.all((p>=8)&(p<119),axis=-1)
        check(int(inside.sum())==r['points_l0'] and int(inside.sum())>=1600,'insufficient calibration region')
        p=p[inside]; n=n[inside];ref=ref[:,inside]
        j=native//4-o
        check(j.min()>=0 and j.max()+32<=128,'L0 outside parent')
        sub=full[tuple(slice(k,k+32) for k in j)]
        pool=pearson(l0.reshape(32,4,32,4,32,4).mean(axis=(1,3,5)),sub)
    else:
        p-=o;l0=full
        check(len(n)==4096 and r['control_zyx'] is None,'reference size')
    lo=(len(ref)-1)//2;hi=len(ref)//2
    eps=(hi-lo)*.5
    corr=pearson((ref[lo].astype('d')+ref[hi])*.5,
                 .5*(trilinear(l0,p-eps*n)+trilinear(l0,p+eps*n)))
    diffs=[]
    for step in (1,2,4,6):
        obs=ref[hi+step].astype('d')-ref[lo-step]
        delta=trilinear(l0,p+(step+eps)*n)-trilinear(l0,p-(step+eps)*n)
        diffs.append(pearson(obs,delta))
    sign=1 if sum(diffs)>0 else -1
    reasons=[]
    if corr<.90:reasons.append('central correlation below .90')
    if min(v*sign for v in diffs)<.50:reasons.append('weak or discordant directional evidence')
    if coherence<.80:reasons.append('incoherent tangent normals')
    if pool is not None and pool<.98:reasons.append('cross-resolution alignment too weak')
    if not full.max()>full.min():reasons.append('constant CT')
    idx=r['id']; file=idx+'.npy'
    record=dict(id=idx,file=file if not reasons else None,sample=r['name'],volume=q['vid'],
      segment=r['sid'],level=q['level'],spacing_um=q['spacing_um'],origin_zyx=o.tolist(),
      center_zyx=(o+63.5).tolist(),normal_zyx=[round(float(t),14) for t in (nbar*sign)] if not reasons else None,
      normal_increasing=True if not reasons else None,
      native_xyz_sign=-sign if not reasons else None,
      native_xyz_normal_zyx=[round(float(t),14) for t in -nbar] if not reasons else None,
      control_l0_zyx=r['control_zyx'],
      ref_origin_yx=[y,x],ref_width=w,ref_count=len(n),ref_depth=len(ref),
      registration_r=corr,direction_r=diffs,sign=sign if not reasons else None,
      normal_coherence=round(coherence,12),interlevel_r=pool,safe_z0_exclusive=q['safe_z0'],
      margin_l2_or_l0=visible/1000.,ct_sha256=digest(full.tobytes()),reasons=reasons,
      ct_source=resources[0][0],stack_source=resources[1][0],mesh_source=seg['geom'],
      control_source=resources[2][0] if d==4 else None)
    if not reasons and d==4:
        # Diagnostic only. The preregistered reference uses the entire window.
        nb=n.mean(axis=0)
        record['subset_consistency_cos']=round(float(nb@nbar/np.linalg.norm(nb)),12)
    return record,full
def records_csv(items):
    output=StringIO(newline='')
    wr=csv.writer(output,lineterminator='\n')
    wr.writerow(['id','file','sample','volume','segment','level','spacing_um','origin_z','origin_y','origin_x','normal_z','normal_y','normal_x','registration_r','min_signed_delta_r','interlevel_r','ct_sha256','sign','native_xyz_sign','native_normal_z','native_normal_y','native_normal_x'])
    for a in items:
        wr.writerow([a[k] for k in ('id','file','sample','volume','segment','level','spacing_um')]+a['origin_zyx']+a['normal_zyx']+
                    [a['registration_r'],min(z*a['sign'] for z in a['direction_r']),a['interlevel_r'],a['ct_sha256'],a['sign'],a['native_xyz_sign']]+a['native_xyz_normal_zyx'])
    return output.getvalue().encode('utf-8')
def locked_outputs(directory,plan):
    refs=load(directory/'riferimenti.json');items=refs['cases'];ex=refs['excluded']
    check(refs['source']=='https://'+HOST+'/' and refs['plan']==LOCK,'settings')
    missing=load(ROOT/'missing.json')
    check({r['id']:r['missing'] for r in ex if 'missing' in r}==missing,'missing objects')
    manifest=load(ROOT/'objects.json')
    check(all(a['ct_sha256']==manifest[a['ct_source']]['sha256'] for a in items),'object hashes')
    check((directory/'riferimenti.csv').read_bytes()==records_csv(items),'CSV')
    allrows=sorted(items+ex,key=lambda r:r['id'])
    check([r['id'] for r in allrows]==[r['id'] for r in plan],'locked plan')
    hashes=[r['ct_sha256'] for r in allrows if r['ct_sha256'] is not None]
    check(len(set(hashes))==len(hashes),'repeated CT')
    check({f.name for f in (directory/'anonimi').iterdir()}=={r['file'] for r in items},'anonymous content')
    for a,r in zip(allrows,plan):
        check(a['origin_zyx']==r['origin'] and a['sample']==r['name'] and a['ref_origin_yx']==r['yx'],'location')
        if a['reasons']:
            check(a['file'] is None and a['normal_zyx'] is None and a in ex,'failed case used')
            continue
        check(a['file']==r['id']+'.npy' and a['normal_increasing'],'identifier')
        path=directory/'anonimi'/a['file']
        x=np.load(path,allow_pickle=False)
        check(x.dtype==np.uint8 and x.shape==(128,)*3 and x.flags.c_contiguous,'CT shape')
        check(digest(x.tobytes())==a['ct_sha256'],'CT hash')
        check(abs(np.linalg.norm(a['normal_zyx'])-1)<1e-12,'normal length')
        check(a['sign'] in (-1,1) and a['native_xyz_sign']==-a['sign'],'basis sign')
        check(np.array_equal(a['normal_zyx'],np.asarray(a['native_xyz_normal_zyx'])*a['native_xyz_sign']),'native direction')
        check(a['registration_r']>=.90 and min(v*a['sign'] for v in a['direction_r'])>=.50,'registration')
        check(a['normal_coherence']>=.80 and (a['level']==0 or a['interlevel_r']>=.98),'reference quality')
    for name in sorted(set(r['sample'] for r in allrows)):
        c=[r for r in items if r['sample']==name]
        summary=[min(f(r) for r in c) for f in (lambda r:r['registration_r'],lambda r:min(z*r['sign'] for z in r['direction_r']),lambda r:r['normal_coherence'],lambda r:r['interlevel_r'] if r['level']==2 else 1.)] if c else []
        print(name,len(c),'minima',summary)
    print('Accepted',len(items),'excluded',len(ex))
    for a in ex:print(a['id'],a['sample'],a['reasons'])
def verify_boundaries(settings,rows,grids):
    for name,q in settings.items():
        new=[]
        for r in rows:
            if r['name']!=name:continue
            b=bounds(q,r['origin'])
            check(np.array_equal(r['envelope_l0'],b) and q['level']==0,'native only')
            check(not new or clear(b,np.asarray(new))>=0,'new overlap')
            check(b[0].min()>=0 and b[1][0]<=q['safe_z0'] and np.all(b[1]<=q['shape_0']),'native bounds')
            new.append(b)
        print(name,'minimum gap in native voxels',min(clear(a,np.asarray([b])) for a,b in combinations(new,2)))
def main():
    from pathlib import Path
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    modes=cli.add_mutually_exclusive_group(required=True)
    modes.add_argument('--download',action='store_true',help='Use public HTTPS for missing objects only.')
    modes.add_argument('--local',action='store_true',help='Rebuild from the complete local object cache.')
    modes.add_argument('--verify',action='store_true',help='Local files only, no source data needed.')
    cli.add_argument('--cache',type=Path,help='Source objects, named with SHA-256 of their public keys.')
    cli.add_argument('--reselect',action='store_true',help='Reproduce geometry-based ranking and compare with frozen list.')
    a=cli.parse_args()
    settings,rows=frozen()
    directory=a.output
    if a.verify:
        locked_outputs(directory,rows);return
    cache=a.cache or directory/'cache'
    manifest=load(ROOT/'objects.json')
    src=Source(cache,a.download,manifest)
    grids=metadata(src,settings)
    verify_plan(settings,rows,grids)
    verify_boundaries(settings,rows,grids)
    if a.reselect:
        check(compute(src,settings)==rows,'selection mismatch')
        print('Selection reproduced from geometry')
    directory.mkdir(exist_ok=True,parents=True)
    anon=directory/'anonimi'
    check(not any((directory/f).exists() for f in ('riferimenti.json','riferimenti.csv','anonimi')),'use a new output directory')
    items=[];excluded=[];missing=load(ROOT/'missing.json')
    for r in rows:
        if r['id'] in missing:
            excluded.append(lost_case(settings[r['name']],r,missing[r['id']]))
            continue
        rec,volume=evaluate(settings[r['name']],r,grids[r['sid']],src)
        (items if not rec['reasons'] else excluded).append(rec)
    check(src.used==manifest,'source objects not fully consumed')
    anon.mkdir()
    for rec in items:
        raw=src.data(rec['ct_source'],128**3)
        with (anon/rec['file']).open('xb') as f:np.save(f,np.frombuffer(raw,'u1').reshape((128,)*3),allow_pickle=False)
    save(directory/'riferimenti.json',dict(schema=2,source='https://'+HOST+'/',plan=LOCK,
          order='unit normal in ZYX pointing toward increasing ordered stack index',
          sign_basis='sign multiplies the cross product of column and row derivatives expressed directly in ZYX',
          native_basis='native_xyz_sign multiplies the XYZ column cross row normal, stored as native_xyz_normal_zyx in ZYX order',
          units='voxel coordinates at the indicated level. origin is the first included voxel',
          cases=items,excluded=excluded))
    with (directory/'riferimenti.csv').open('xb') as f:f.write(records_csv(items))
    locked_outputs(directory,rows)
if __name__=='__main__':main()
