"""Geometry only, every integer offset, seven scrolls, disjoint holdouts."""
from source import *
from itertools import product
from collections import Counter

from finestre import field,windows
TARGET=16
def coords(g,s,y,x,w):
    yr=(np.arange(y,y+w)+0.5)*s['scale'][1]
    xr=(np.arange(x,x+w)+0.5)*s['scale'][0]
    yy=yr.astype(int)[:,None]; xx=xr.astype(int)[None,:]
    check(yy.max()+1<g.shape[0] and xx.max()+1<g.shape[1] and min(y,x)>=0,'yx bounds')
    a=(yr[:,None]-yy)[...,None]; b=(xr[None,:]-xx)[...,None]
    u,v,l,r=(g[yy+i,xx+j].astype('d') for i,j in product((0,1),repeat=2))
    check(min(t.min() for t in (u,v,l,r))>=0,'mesh missing')
    p=((1-b)*u+b*v)*(1-a)+((1-b)*l+b*r)*a
    tcol=(v-u)*(1-a)+(r-l)*a
    trow=(l-u)*(1-b)+(r-v)*b
    n=np.cross(tcol,trow)  # use ZYX. An independent stack fixes the sign.
    d=np.linalg.norm(n,axis=-1,keepdims=True)
    check(float(d.min())>1e-8,'zero tangent')
    return p,n/d
def support(g,s,y,x,w):
    # All potential bilinear control vertices, including fringe sites.
    sc=np.asarray(s['scale'][::-1])
    start=np.floor((np.array([y,x])+0.5)*sc).astype(int)
    end=np.floor((np.array([y,x])+w-0.5)*sc).astype(int)+2
    if np.any(end>g.shape[:2]):return None
    region=g[start[0]:end[0],start[1]:end[1]]
    valid=(region>=0).all(-1)
    if not valid.any():return None
    check((region[~valid]==-1).all(),'unexpected missing coordinates')
    # Missing vertices (-1,-1,-1) are outside the evaluated window.
    # Convex interpolation cannot increase a high z bound beyond the max.
    # Every layer and both interpolation neighbours, plus one spare voxel.
    pts=region[valid].astype(float)
    radius=(s['render'][0]-1)*.5
    return (np.floor(pts.min(0)-radius).astype(int)-1,np.floor(pts.max(0)+radius).astype(int)+3)
def bounds(q,origin):
    check(q['level']==0,'native only')
    return np.array(origin),np.array(origin)+128
def gap(b,c):
    return int(np.max(np.maximum(b[0]-c[1],c[0]-b[1])))
def clear(b,old):
    return int(np.min(np.max(np.maximum(b[0]-old[:,1],old[:,0]-b[1]),axis=1)))
def history(q):
    boxes=[bounds(q,r['origin']) for r in q['old']]
    boxes.extend(np.asarray(r['box']) for r in q['old_tiles'])
    return np.asarray(boxes,dtype=np.int64)
def candidates(q,sid,g):
    old=history(q)
    s=q['segs'][sid];n,h,w=s['render']
    check(np.all(np.isfinite(g)),'mesh')
    check(np.all((g>=0).all(-1)|(g==-1).all(-1)),'sentinels')
    chosen={}
    sweep=product(range(0,h-127,128),range(0,w-127,128))
    if len(q['segs'])>=10 or q['vid']=='20250728140407':
        def order(t):
            return digest((sid+'-'+str(t[0])+'-'+str(t[1])+'-riserve').encode())
        sweep=sorted(sweep,key=order)[:160]
    for y0,x0 in sweep:
        b=support(g,s,y0,x0,128)
        if b is None:continue
        if not (np.all(b[0]>0) and np.all(b[1]<q['shape_0']) and b[1][0]<=q['safe_z0']):continue
        if keyStack(s,(y0,x0)) in s['old_stack_objects'] or clear(b,old)<0:continue
        points,normals,valid=field(g,s,y0,x0)
        for dy,dx,start,margin in windows(points,normals,valid):
            y,x=y0+dy,x0+dx
            ct=bounds(q,start)
            if ct[1][0]>q['safe_z0'] or not np.all(ct[1]<=q['shape_0']) or not np.all(ct[0]>=0):continue
            rank=(margin,-y,-x)
            index=(start,y0,x0)
            if index in chosen and rank<=chosen[index][0]:continue
            if clear(ct,old)<0:continue
            row=dict(sid=sid,yx=[y,x],side=64,origin=list(start),control_zyx=None,
                     points_l0=4096,margin_milli=margin,envelope_l0=np.asarray(ct).tolist(),
                     tile_guard_max_exclusive=int(b[1][0]),tile_box=np.asarray(b).tolist())
            chosen[index]=(rank,row)
    return [v[1] for v in chosen.values()]
def select(q,groups):
    chosen=[];usedtiles=set()
    starts=np.array([r['origin'] for r in q['old']])
    blocked=[]
    for spacing in (512,384,256,192,128):
        while len(chosen)<TARGET:
            before=len(chosen)
            for sid,rows in sorted(groups.items()):
                if len(chosen)==TARGET:break
                options=[]
                for r in rows:
                    o=np.array(r['origin'])
                    near=int(np.min(((starts-o)**2).sum(axis=1)))
                    if near<spacing**2:continue
                    tile=keyStack(q['segs'][sid],r['yx'])
                    if tile in usedtiles:continue
                    if blocked and min(clear(np.array(r['tile_box']),np.array(blocked)),clear(np.array(r['envelope_l0']),np.array(blocked)))<0:continue
                    if any(z['sid']==sid and np.max(np.abs(np.asarray(z['yx'])-r['yx']))<max(64,spacing//2) for z in chosen):continue
                    options.append(((near,r['margin_milli'],-r['yx'][0],-r['yx'][1]),r,tile))
                if not options:continue
                _,best,tile=max(options,key=lambda pair:pair[0])
                chosen.append(best);usedtiles.add(tile)
                starts=np.vstack((starts,best['origin']))
                blocked.extend((best['envelope_l0'],best['tile_box']))
            if len(chosen)==before:break
    return chosen
def compute(src,settings):
    rows=[]
    for name in SAMPLES:
        q=settings[name]
        check(q['old'] and q['old_ct_objects'] and q['old_tiles'],'historical footprint')
        grids={sid:src.mesh(s) for sid,s in q['segs'].items()}
        groups={sid:candidates(q,sid,g) for sid,g in grids.items()}
        selected=select(q,groups)
        available=set(tuple(r['origin']) for a in groups.values() for r in a)
        print(name,'pairs',{k:len(v) for k,v in groups.items()},'distinct CT',len(available),'selected',len(selected),'by segment',dict(Counter(v['sid'] for v in selected)),flush=True)
        check(len(selected)<=min(TARGET,len(available)),'capacity')
        for r in selected:
            r['name']=name
            rows.append(r)
    def stable(r):
        return digest(json.dumps([r['name'],r['origin'],r['yx'],'verso-riserve-28'],separators=(',',':')).encode())
    rows.sort(key=stable)
    for i,r in enumerate(rows,1):r['id']=f'{i:03d}'
    return rows
if __name__=='__main__':
    import sys
    settings=load(ROOT/'sources.json')
    rows=compute(Source(ROOT/'cache'),settings)
    size=0
    for r in rows:
        q=settings[r['name']]
        size+=128**3+q['segs'][r['sid']]['render'][0]*128**2
    print('Payload (new bytes)',size)
    check(size<275_000_000 and len(rows)<=96,'inspect candidates')
    if '--lock' in sys.argv:
        check((ROOT/'PIANO.md').exists(),'protocol')
        save(ROOT/'selection.json',rows)
        print('plan',digest((ROOT/'selection.json').read_bytes()))
