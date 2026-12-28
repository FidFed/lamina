"""Surface and reference positions. Geometry only, no intensities or predictions."""
from geometry import *
def field(g,uv):
    z=np.floor(uv).astype(np.int32)
    check((z>=0).all() and (z+1<g.shape[:2]).all(),'boundary')
    y,x=z.T
    a,b,c,d=[g[y+i,x+j].astype(float) for i,j in product((0,1),repeat=2)]
    check(min(t.min() for t in (a,b,c,d))>=0,'hole')
    v,u=(uv-z).T[...,None]
    p=((1-u)*a+u*b)*(1-v)+((1-u)*c+u*d)*v
    col=(1-v)*(b-a)+v*(d-c)
    row=(1-u)*(c-a)+u*(d-b)
    normals=np.cross(col,row)
    length=np.linalg.norm(normals,axis=-1,keepdims=True)
    check(length.min()>1.,'degenerate')
    return p,normals/length,row,col
def native_uv():
    return (np.indices((100,100)).reshape(2,-1).T+.5)/20.
def increments(g,p,uv):
    x,n,a,b=field(g,uv)
    def dot(u,v):return np.sum(u*v,axis=1)
    aa=dot(a,a);bb=dot(b,b);ab=dot(a,b)
    va=dot(a,p-x);vb=dot(b,p-x)
    det=aa*bb-ab*ab
    check(det.min()>1.,'singular')
    return np.column_stack(((va*bb-vb*ab)/det,(vb*aa-va*ab)/det))
def project(g,p,seed):
    uv=np.broadcast_to(seed,(len(p),2))
    for k in range(5):uv=uv+increments(g,p,uv)
    return uv
def seeds(g):
    m,n,ok=normals(g)
    return m[ok],np.argwhere(ok).astype(float)+.5
def seed_for(g,refs):
    off=field(g,np.array([[2.5,2.5]]))[0]
    d=((refs[0]-off)**2).sum(1)
    check(d.min()<=24**2,'not on registered surface')
    return refs[1][d.argmin()]
def envelope(p,n,offset,boxes):
    lo=(p-offset*np.abs(n))[:,::-1];hi=(p+offset*np.abs(n))[:,::-1]
    yes=np.zeros(len(p),bool)
    for o in boxes:yes|=((lo>=o)&(hi<o+127)).all(axis=1)
    return yes.all()
def match(g,t,seed,s,uv):
    p,n,_,_=field(g,uv)
    v=project(t,p,seed)
    x,m,_,_=field(t,v)
    distance=np.linalg.norm(x-p,axis=1)
    cos=np.sum(m*n,axis=1)
    check(distance.max()<3.,'projection residual')
    check((cos>.94).all() or (cos<-.94).all(),'parity mismatch')
    yx=np.floor(v/np.array(s['target_scale'][::-1])).astype(int)
    w=(yx+.5)*np.array(s['target_scale'][::-1])
    y,h,_,_=field(t,w)
    dots=np.sum(h*n,axis=1)
    check((np.sign(dots)==np.sign(cos)).all() and np.abs(dots).min()>.94,'target normal')
    return p,n,y,h,yx,distance,dots
def fit(g,t,seed,s,q,check_full=True):
    uv=native_uv()
    if not check_full:uv=uv.reshape((100,100,2))[::12,::12].reshape(-1,2)
    p,n,y,h,yx,distance,dots=match(g,t,seed,s,uv)
    hn=n.mean(0);hn/=np.linalg.norm(hn)
    check(min(n@hn)>.90,'normal dispersion')
    count=len(np.unique(yx[:,0]*s['width']+yx[:,1]))
    check(count>=.65*len(uv),'projection collapse')
    boxes=cubes(g)
    check(len(np.unique(boxes,axis=0))==9,'repeated vote')
    check(envelope(p,n,8,boxes),'native stack coverage')
    check(envelope(y,h,8.5,boxes),'registered stack coverage')
    check(envelope(y,n,8.5,boxes),'transfer stack coverage')
    tiles=np.unique(yx//128,axis=0)*128
    check(len(tiles)<=4,'control count')
    avoid={(old['sid'],*old['yx']) for old in q['old_tiles']}
    extents=[]
    for i,j in tiles:
        check((s['sid'],int(i),int(j)) not in avoid,'old control')
        check(i+128<=s['height'] and j+128<=s['width'],'tile edge')
        b=extent(t,s,i,j)
        check(b is not None and b[0].min()>0 and (b[1]<q['shape_0']).all() and b[1,0]<=q['safe_z0'],'tile reserve')
        extents.append(b.tolist())
    return dict(seed=seed.tolist(),tiles=tiles.tolist(),tile_boxes=extents,
                max_residual_um=round(float(distance.max())*q['spacing_um'],7),
                mean_residual_um=round(float(distance.mean())*q['spacing_um'],7),
                min_abs_cosine=round(float(np.abs(dots).min()),8),
                registered_pixels=count)
def probe():
    qs=load(ROOT/'sources.json')
    for name,q in qs.items():
        for sid,s in q['segs'].items():
            s=dict(s,sid=sid)
            for mode in (('native','direct') if name=='PHerc0800' else ['native']):
                g,t=grids(s,mode)
                refs=seeds(t)
                rows=[r for r in available(q,g) if r['cost']==8 and r['free_tile']]
                stats=Counter()
                for r in rows[::max(1,len(rows)//50)]:
                    a,b=r['y'],r['x']
                    patch=g[a:a+6,b:b+6]
                    try:
                        seed=seed_for(patch,refs)
                        info=fit(patch,t,seed,s,q,False)
                        stats['valid']+=1
                    except ValueError as ex:stats[str(ex)]+=1
                print(name,sid,mode,len(rows),dict(stats),flush=True)
if __name__=='__main__':probe()
