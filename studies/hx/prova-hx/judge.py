"""After saving predicted TIFF manifests, score and independently sample their voxels."""
from pathlib import Path
import math,json,sys,itertools,collections,argparse
from PIL import Image
import numpy as np
from choose import D,LAB,read,digest,require,sha,check,save

def envelope(g):
    # Evaluate each cell as an affine patch plus a mixed term. Work in XYZ
    # until conversion to array indices after moving along the unit normal.
    height,width=g.shape[:2]
    ys=(np.arange(112)+.5)/16
    a,b=np.meshgrid(ys,ys,indexing='ij')
    i,j=a.astype(int),b.astype(int)
    v=(a-i)[...,None];u=(b-j)[...,None]
    p=g[i,j];u0=g[i,j+1]-p;v0=g[i+1,j]-p
    h=g[i+1,j+1]-p-u0-v0
    xyz=p+u*u0+v*v0+(u*v)*h
    a1,a2,a3=np.moveaxis(u0+v*h,-1,0)
    b1,b2,b3=np.moveaxis(v0+u*h,-1,0)
    d=np.stack([a2*b3-a3*b2,a3*b1-a1*b3,a1*b2-a2*b1],axis=2)
    d=d/np.sqrt(np.einsum('ijk,ijk->ij',d,d))[...,None]
    require(np.isfinite(d).all(),'normal')
    return xyz,d

def sample(ct,xyz):
    pos=xyz[...,::-1]
    k=np.floor(pos).astype(int)
    require(np.min(k)>=0 and np.all(k+1<ct.shape),'support')
    v=pos-k
    h=np.zeros(pos.shape[:-1])
    for offset in itertools.product(range(2),repeat=3):
        val=ct[tuple(np.moveaxis(k+offset,-1,0))]
        w=np.where(offset,v,1-v).prod(-1)
        h+=val*w
    return np.rint(h).astype('uint8')

def loadgrid(mesh):
    a=[]
    for k in 'xyz':
        with Image.open(mesh/(k+'.tif')) as r:
            require(r.size==(8,8) and r.mode=='F',k)
            a.append(np.array(r,dtype='float64'))
    return np.stack(a,axis=2)
def outcheck(path,entry,ct,grid,expect):
    r=entry['edge']
    record=read(path/'order.json')
    require(record=={k:v for k,v in r.items() if k!='pixel_sha256'},'altered manifest')
    require(len(list(path.glob('*.tif')))==17,'count')
    images=[]
    for i in range(17):
        name=f'{i:02}.tif';src=path/name
        require(digest(src)==r['tiff_sha256'][name],name)
        with Image.open(src) as f:
            im=np.array(f)
            require(im.shape==(112,112) and im.dtype==np.uint8 and f.n_frames==1,name)
            images.append(im)
    arr=np.array(images)
    require(sha(arr.tobytes())==r['pixel_sha256'],'pixel digest')
    xyz,normal=envelope(grid)
    sign={'keep':1,'reverse':-1}[expect]
    expected=np.stack([sample(ct,xyz+normal*(sign*i)) for i in range(-8,9)])
    m=lambda x:np.abs(x.astype(int)-arr)
    err=m(expected); flipped=m(expected[::-1])
    return dict(pixels=int(arr.size),same=int((err==0).sum()),maximum=int(err.max()),
                opposite_mean=float(flipped.mean()),opposite_maximum=int(flipped.max()),
                emitted_maximum=int((err if expect==r['decision'] else flipped).max()),
                exact_files=len(images))

def decision(samples,cutoff):
    counts=collections.Counter()
    require(len(samples)==9,'number of samples')
    for s in samples:
        if s['status'] in ('invalid_cell','outside_scan','duplicate_crop','constant_ct'):
            require(s['vote'] is None,'invalid marked as valid')
            continue
        a=s['surface_normal_xyz']
        b=s['local_normal_xyz']
        c=sum(i*j for i,j in zip(a,b))/(math.hypot(*a)*math.hypot(*b))
        require(abs(c-s['cosine'])<1.e-6,'cosine')
        bad=abs(s['score'])<cutoff or abs(c)<.5
        vote=None if bad else ('reverse' if c<0 else 'keep')
        require(vote==s['vote'],'sample')
        if vote:counts[vote]+=1
    n=sum(counts.values())
    if n>=5 and max(counts.values())/n>=.80:return counts.most_common(1)[0][0]
    return 'abstain'

def summary(rows,key):
    n=len(rows)
    def count(fn):return sum(int(bool(fn(r))) for r in rows)
    keep=count(lambda r:r['expected']=='keep')
    pred=lambda r:r[key]
    good=count(lambda r:pred(r)==r['expected'])
    bad=count(lambda r:pred(r) in {'keep','reverse'} and pred(r)!=r['expected'])
    skip=count(lambda r:pred(r)=='abstain')
    err=count(lambda r:pred(r)=='error')
    rightkeep=count(lambda r:pred(r)==r['expected']=='keep')
    return dict(n=n,keep=keep,reverse=n-keep,correct=good,wrong=bad,skip=skip,error=err,
                coverage=(good+bad)/n if n else None,correct_keeps=rightkeep,correct_reversals=good-rightkeep)

def stats(rows):
    a=summary(rows,'base')
    b=summary(rows,'edge')
    n=len(rows)
    groups=sorted(set(r['sample'] for r in rows))
    valid=[r['output'] for r in rows if r.get('output') is not None]
    pixels=sum(q['pixels'] for q in valid)
    reliable=(b['error']==0 and len(valid)==b['correct']+b['wrong'] and
              all(q['emitted_maximum']<=1 and q['exact_files']==17 and q['pixels']==213248 for q in valid))
    strips={g:summary([r for r in rows if r['strip']==g],'edge') for g in sorted(set(r['strip'] for r in rows))}
    mixed=sum(min(r['keep'],r['reverse'])>=1 for r in strips.values())
    oracle=sum(max(r['keep'],r['reverse']) for r in strips.values())
    archive=[r for r in rows if r.get('archive_expected') in ('keep','reverse')]
    archive_truth=[dict(r,expected=r['archive_expected']) for r in archive]
    checks=dict(group=n>=12 and len(groups)>=2 and min(b['keep'],b['reverse'])>=4 and mixed>=3,
                answered=(n>0 and 5*(b['correct']+b['wrong'])>=4*n),
                radial_agreement=(b['correct']>0 and b['correct']>=9*b['wrong']),files=reliable,
                gain=b['correct']-max(b['keep'],b['reverse'])>=2,
                balanced=min(b['correct_keeps'],b['correct_reversals'])>=2)
    return dict(strips=strips,strip_oracle=oracle,archive_radial=summary(archive,'archive_expected'),edge_archive=summary(archive_truth,'edge'),base=a,edge=b,checks=checks,passed=all(checks.values()),
                tiff_files=sum(q['exact_files'] for q in valid),pixels=pixels,same=sum(q['same'] for q in valid),
                mirrored=sum(r.get('mirror_ok',False) for r in rows),
                groups={g:{k:summary([r for r in rows if r['sample']==g],k) for k in ('base','edge')} for g in groups})

def compute(opt):
    info=check(D/'frozen.json')
    require(digest(opt.source/'decisions.json')==opt.predicted_sha256,'predictions')
    require(digest(opt.key)==opt.reference_sha256,'reference')
    src=read(opt.source/'decisions.json')
    require(src['method']==digest(D/'frozen.json'),'protocol')
    ref=read(opt.key)
    chosen=opt.key.parent/'selection.json'
    require(digest(chosen)==info['preparation']['selection.json'],'selection')
    plan=read(chosen)
    labels={r['id']:r for r in ref['cases']}
    excluded=[{k:v[k] for k in ('id','sample','reasons')} for v in ref['excluded']]
    require(len(labels)==len(ref['cases'])==len(src['areas']) and set(labels)=={r['id'] for r in src['areas']},'area list')
    require(len(labels)+len(excluded)==len(set(labels)|{r['id'] for r in excluded})==info['planned'],'plan count')
    require({r['id'] for r in plan}==set(labels)|{r['id'] for r in excluded},'plan identifiers')
    rows=[]
    for r in src['areas']:
        uid=r['id'];t=labels[uid];folder=opt.anonymous/uid
        expected=t['expected'];require(expected in ('keep','reverse'),uid)
        ct=np.load(folder/'ct.npy',allow_pickle=False)
        grid=loadgrid(folder/'mesh')
        require(sha(ct.tobytes())==r['ct_sha256']==t['ct_sha256'],uid+' ct')
        require(sha(grid.astype('<f4').tobytes())==r['mesh_sha256']==t['mesh_sha256'],uid+' mesh')
        out={k:t[k] for k in ('id','sample','expected','strip','volume','archive_expected')}
        for m,cut in [('base',.003),('edge',.001)]:
            v=r[m]
            if v['decision']!='error':
                require(decision(v['samples'],cut)==v['decision'],uid+' ballot')
                out[m+'_votes']=[v['keep'],v['reverse'],v['abstentions']]
            out[m]=v['decision']
        a=out['edge']
        mirror=r.get('reversed_columns',{}).get('decision','error')
        out['mirror_ok']=mirror==dict(keep='reverse',reverse='keep',abstain='abstain',error='-')[a]
        if a in ('keep','reverse'):out['output']=outcheck(opt.source/uid,r,ct,grid,expected)
        elif a=='abstain':require(not (opt.source/uid).exists(),'output on abstention')
        rows.append(out)
        print(uid,out['sample'],expected,out['base'],a,out.get('output',{}).get('maximum','-'),flush=True)
    ans=dict(all=stats(rows),rows=rows,excluded=excluded)
    print(ans['all']['edge'],ans['all']['checks'],ans['all']['passed'])
    if opt.save:save(opt.save,ans)
    return ans
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('anonymous',type=Path);ap.add_argument('source',type=Path)
    ap.add_argument('key',type=Path);ap.add_argument('predicted_sha256');ap.add_argument('reference_sha256')
    ap.add_argument('--save',type=Path)
    compute(ap.parse_args())
