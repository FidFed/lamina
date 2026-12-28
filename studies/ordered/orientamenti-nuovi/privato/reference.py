"""Numerical references from independently published layer stacks. No prediction."""
from fetch import *
from numcodecs import blosc
blosc.set_nthreads(1)
def stitch(q,r):
    lo=np.array(r['lo']);hi=np.array(r['hi'])
    ct=np.empty(tuple(hi-lo),dtype='u1')
    occupied=0
    cubes0,stacks=keys(q,r)
    for k,n in cubes0:
        data=destination(k).read_bytes();check(len(data)==128**3,'raw CT')
        part=np.frombuffer(data,'u1').reshape((128,)*3)
        off=128*np.array([int(t) for t in k.split('/')[-3:]])
        a=np.maximum(lo,off);b=np.minimum(hi,off+128)
        def local(o):return tuple(slice(x,y) for x,y in zip(a-o,b-o))
        ct[local(lo)]=part[local(off)]
        occupied+=int(np.prod(b-a))
    check(occupied==ct.size,'gaps in CT')
    s=q['segs'][r['sid']]
    target={}
    for (k,_),yx in zip(stacks,r['tiles']):
        b=destination(k).read_bytes()
        n=s['depth']*128*128
        if s['compressed']:
            check(int.from_bytes(b[4:8],'little')==n and int.from_bytes(b[12:16],'little')==len(b),'Blosc size')
            b=blosc.decompress(b)
        check(len(b)==n,'stack dimensions')
        target[tuple(yx)]=np.frombuffer(b,'u1').reshape(s['depth'],128,128)
    return ct,target
def tri(x,p):
    z,y,w=p.T
    i,j,k=np.floor(p).astype(int).T
    check((p>=0).all() and (p<np.array(x.shape)-1).all(),'trilinear support')
    def lerp(a,b,t):return a*(1.-t)+b*t
    def horizontal(i,j):return lerp(x[i,j,k],x[i,j,k+1],w-k)
    def plane(i):return lerp(horizontal(i,j),horizontal(i,j+1),y-j)
    return lerp(plane(i),plane(i+1),z-i)
def correlation(x,y):
    a=x.astype(float).ravel();b=y.astype(float).ravel()
    a-=a.mean();b-=b.mean()
    den=np.linalg.norm(a)*np.linalg.norm(b)
    return float((a@b)/den) if den>1.e-10 else 0.
def read_positions(tiles,yx,depth):
    result=np.empty((depth,len(yx)),dtype='d')
    filled=np.zeros(len(yx),dtype=np.int8)
    for k,x in tiles.items():
        subset=((yx//128)*128==k).all(1)
        local=yx[subset]%128
        result[:,subset]=x[:,local[:,0],local[:,1]]
        filled[subset]+=1
    check(np.all(filled==1),'control coverage')
    return result
def reference(ct,offset,patch,t,seed,s,tiles):
    p,n,a,h,yx,distance,dots=match(patch,t,seed,s,native_uv())
    act=read_positions(tiles,yx,s['depth'])
    b,c=(len(act)-1)//2,len(act)//2
    eps=(c-b)*.5
    def atlas(step):return tri(ct,(a+step*h)[:,::-1]-offset)
    center=correlation((act[b]+act[c])*.5,(atlas(-eps)+atlas(eps))*.5)
    diff=[correlation(act[c+j]-act[b-j],atlas(j+eps)-atlas(-j-eps)) for j in (1,2,4,6)]
    sign=1 if sum(diff)>0 else -1
    parity=int(np.sign(dots[0]))
    check(np.all(dots*parity>.94),'point correspondence')
    choice=parity*sign
    # Second check uses native points and normals throughout. No resampling
    # or translation onto the partner's surface during CT interpolation.
    observed=(act[b-8:b+9]+act[c-8:c+9])*.5
    candidate=np.stack([tri(ct,(p+j*n)[:,::-1]-offset) for j in range(-8,9)])
    observed-=observed.mean(0)
    candidate-=candidate.mean(0)
    keep=correlation(observed,candidate)
    reverse=correlation(observed,candidate[::-1])
    reasons=[]
    if center<.90:reasons.append('central registration below .90')
    if min(z*sign for z in diff)<.50:reasons.append('directional evidence below .50 or inconsistent')
    if max(keep,reverse)<.50:reasons.append('native transfer below .50')
    if abs(keep-reverse)<.10:reasons.append('native transfer margin below .10')
    if (keep-reverse)*choice<=0:reasons.append('native transfer disagrees with control order')
    return dict(center_r=round(center,12),direction_r=[round(x,12) for x in diff],control_sign=sign,
                parity=parity,transfer_keep=round(keep,12),transfer_reverse=round(reverse,12),
                min_abs_orientation=round(float(np.abs(dots).min()),10),
                max_surface_residual_vox=round(float(distance.max()),10),
                expected='keep' if choice>0 else 'reverse',reasons=reasons)
def mirror_check(ct,offset,patch,t,seed,s,tiles,out):
    for mirrored in [patch[:,::-1],patch[::-1,:]]:
        inv=reference(ct,offset,mirrored,t,seed,s,tiles)
        check(inv['expected']!=out['expected'] and inv['parity']==-out['parity'],'orientation equivariance')
        check(inv['control_sign']==out['control_sign'] and inv['reasons']==out['reasons'],'control invariant')
        check(max(abs(inv['transfer_keep']-out['transfer_reverse']),abs(inv['transfer_reverse']-out['transfer_keep']))<1.e-7,'scores equivariance')
def evaluate(q,r,mirror=True):
    s=q['segs'][r['sid']]
    g,t=grids(s,r['mode']);a,b=r['y'],r['x']
    patch=g[a:a+6,b:b+6]
    ct,tiles=stitch(q,r)
    off=np.array(r['lo']);seed=np.array(r['seed'])
    local=(patch.astype(float)-off[::-1]).astype('<f4')
    check(np.array_equal(local.astype(float)+off[::-1],patch),'translation precision')
    check(local.min()>=0 and np.all(local<np.array(ct.shape)[::-1]),'mesh bounds')
    locs=cubes(local)
    check(np.array_equal(locs+off,cubes(patch)) and len(np.unique(locs,axis=0))==9,'vote origins')
    check((locs>=0).all() and (locs+128<=ct.shape).all(),'vote bounds')
    valid=True
    for v in locs:
        z=ct[tuple(slice(x,x+128) for x in v)]
        check(z.shape==(128,)*3,'vote shape')
        if np.ptp(z)==0:valid=False
    out=reference(ct,off,patch,t,seed,s,tiles)
    if mirror:mirror_check(ct,off,patch,t,seed,s,tiles,out)
    if not valid:out['reasons'].append('constant voting volume')
    out.update(id=r['id'],sample=r['name'],segment=r['sid'],volume=q['vid'],
               ct_sha256=digest(ct.tobytes(order='C')),mesh_sha256=digest(local.tobytes(order='C')),
               ct_origin_zyx=off.tolist(),mesh_source=s['native'] if r['mode']=='native' else s['direct'],
               registered_mesh=s['direct'],stack_source=s['stack'],ct_source=q['volume'],pitch_um=q['spacing_um'],
               mesh_row_col=[a,b],source_stride=s['stride'] if r['mode']=='native' else 1)
    if out['reasons']:out['expected']=None
    return ct,local,out
