"""Deterministic geometry-only selection for the private 28 December audit.

The input contains no CT signal or prediction. The frozen exclusions are
snapshots of the previous programme's material, including full control tiles.
"""
from source import *
from itertools import product
from collections import Counter

TARGET=20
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
def box(g,s,y,x,w):
    sc=np.asarray(s['scale'][::-1])
    start=np.floor((np.array([y,x])+0.5)*sc).astype(int)
    end=np.floor((np.array([y,x])+w-0.5)*sc).astype(int)+2
    if np.any(end>g.shape[:2]):return None
    region=g[start[0]:end[0],start[1]:end[1]]
    if not np.all(np.isfinite(region)) or region.min()<0:return None
    return region.min(axis=(0,1)).astype('d'),region.max(axis=(0,1)).astype('d')
def support(g,s,y,x,w):
    val=box(g,s,y,x,w)
    if val is None:return None
    # Extra conservatism for the chosen registered stack and interpolation support.
    pad=(s['render'][0]+1)//2+2
    return (np.floor(val[0]-pad).astype(int),np.ceil(val[1]+pad+1).astype(int))
def bounds(q,origin):
    origin=np.asarray(origin); d=2**q['level']
    return d*origin,d*(origin+128)
def gap(b,c):
    return int(np.max(np.maximum(b[0]-c[1],c[0]-b[1])))
def clear(b,old):
    return int(np.min(np.max(np.maximum(b[0]-old[:,1],old[:,0]-b[1]),axis=1)))
def envelope(areas):
    a=np.asarray(areas)
    return (a[:,0,:].min(0),a[:,1,:].max(0))
def control(p):
    pts=p.reshape(-1,3)
    inside=np.all((pts%128>=8)&(pts%128<119),axis=-1)
    if not np.any(inside):return None
    cells,counts=np.unique(np.floor(pts[inside]/128).astype(int),axis=0,return_counts=True)
    k=int(np.argmax(counts))
    if counts[k]<1600:return None
    return (128*cells[k]).tolist(), int(counts[k])
def oldBoxes(q,grids):
    boxes=[]
    for r in q['old']:
        boxes.append(bounds(q,r['origin']))
    for k in q['old_ct_objects']:
        parts=k[len(q['volume']):].split('/')
        level=int(parts[0]); n=128*2**level
        start=np.array(list(map(int,parts[1:])))*n
        boxes.append((start,start+n))
    for sid,s in q['segs'].items():
        g=grids[sid]
        items=set()
        for key in s['old_stack_objects']:
            c=key[len(s['stack']+'0/'):].split(s['sep'])
            items.add((128*int(c[1]),128*int(c[2]),128))
        for r in q['old_tiles']+q['old']:
            if r['sid']==sid:items.add((*r['yx'],256 if q['level'] else 64))
        for y,x,w in sorted(items):
            area=support(g,s,y,x,w)
            check(area is not None,('old geometry not verifiable',sid,y,x,w))
            boxes.append(area)
    return np.array(boxes,dtype=np.int64)
def candidates(q,sid,g,old):
    s=q['segs'][sid];n,h,w=s['render'];d=2**q['level']
    side=128 if d==4 else 64
    min_margin=22 if d==4 else 12
    stride=4 if len(q['segs'])>1 else 8
    offsets=[(0,0)] if d==4 else list(product(range(0,65,stride),repeat=2))
    chosen={}
    for y0,x0 in product(range(0,h-127,128),range(0,w-127,128)):
        b=support(g,s,y0,x0,128)
        if b is None:continue
        if not (np.all(b[0]>0) and np.all(b[1]<q['shape_0']) and b[1][0]<=q['safe_z0']):continue
        if d==4 and clear(b,old)<0:continue
        if keyStack(s,(y0,x0)) in s['old_stack_objects']:continue
        for dy,dx in offsets:
            y,x=y0+dy,x0+dx
            lo,hi=box(g,s,y,x,side)
            lo=(lo-(d-1)*.5)/d; hi=(hi-(d-1)*.5)/d
            origin=((lo+hi)/256).astype(int)*128
            # Cheap bound. A strict check of all pixels follows.
            if np.min(lo-origin)<min_margin-21/d or 127-np.max(hi-origin)<min_margin-21/d:continue
            # On the scrolls all 64x64 analysed pixels stay within the CT even
            # at the outermost calibration offset (+/- 6.5 native voxels).
            # No signal outside this subwindow is examined in the reference tile.
            ct=bounds(q,origin); full=envelope([ct,b]) if d==4 else ct
            if full[1][0]>q['safe_z0'] or not np.all(full[1]<=q['shape_0']) or not np.all(full[0]>=0):continue
            if clear(full,old)<0:continue
            if keyCT(q,origin) in q['old_ct_objects']:continue
            center=(lo+hi)*.5-origin
            if np.max(abs(center-63.5))>(22 if d==4 else 27):continue
            try:p,nrm=coords(g,s,y,x,side)
            except ValueError:continue
            a=(p-(d-1)*.5)/d-origin
            margin=int(1000*min(np.min(a),127-np.max(a)))
            if margin<1000*min_margin:continue
            if np.linalg.norm(nrm.mean(axis=(0,1)))<.80:continue
            control_zyx=None; valid_points=0
            if d==4:
                aux=control(p)
                if aux is None:continue
                control_zyx,valid_points=aux
                if keyCT(q,control_zyx,0) in q['old_ct_objects']:continue
            row=dict(sid=sid,yx=[y,x],side=side,origin=origin.tolist(),control_zyx=control_zyx,
                     points_l0=valid_points,margin_milli=margin,old_gap_l0=clear(full,old),
                     envelope_l0=np.asarray(full).tolist())
            rank=(margin,valid_points,-y,-x)
            index=tuple(origin)
            if index not in chosen or rank>chosen[index][0]:chosen[index]=(rank,row)
    return [v[1] for v in chosen.values()]
def select(q,groups):
    chosen=[]; start=np.array([r['origin'] for r in q['old']])
    for spacing in (512,384,256,192,128):
        while len(chosen)<TARGET:
            before=len(chosen)
            for sid,rows in groups.items():
                if len(chosen)==TARGET:break
                options=[]
                for r in rows:
                    o=np.array(r['origin'])
                    near=int(np.min(((start-o)**2).sum(axis=1)))
                    if near<spacing**2:continue
                    box1=np.asarray(r['envelope_l0'])
                    if any(gap(box1,np.asarray(z['envelope_l0']))<0 for z in chosen):continue
                    if any(z['sid']==sid and (np.max(np.abs(np.asarray(z['yx'])-r['yx']))<max(r['side'],spacing//2) or np.array_equal(np.asarray(z['yx'])//128,np.asarray(r['yx'])//128)) for z in chosen):continue
                    options.append(((near,r['margin_milli'],r['points_l0'],-r['yx'][0],-r['yx'][1]),r))
                if not options:continue
                best=max(options,key=lambda pair:pair[0])[1]
                chosen.append(best);start=np.vstack((start,best['origin']))
            if len(chosen)==before:break
    return chosen
def compute(src,settings):
    rows=[]
    for name,q in settings.items():
        grids={sid:src.mesh(s) for sid,s in q['segs'].items()}
        old=oldBoxes(q,grids)
        groups={sid:candidates(q,sid,g,old) for sid,g in grids.items()}
        selected=select(q,groups)
        print(name,'candidates',{k:len(v) for k,v in groups.items()},'selected',len(selected),'by segment',dict(Counter(v['sid'] for v in selected)),flush=True)
        for r in selected:
            r['name']=name
            rows.append(r)
    def stable(r):
        return digest(json.dumps([r['name'],r['origin'],r['yx'],'verso-28'],separators=(',',':')).encode())
    rows.sort(key=stable)
    for i,r in enumerate(rows,1):r['id']=f'{i:03d}'
    return rows
if __name__=='__main__':
    settings=load(ROOT/'sources.json')
    rows=compute(Source(ROOT/'cache'),settings)
    size=0
    for r in rows:
        q=settings[r['name']]
        size+=(1+(q['level']==2))*(128**3)+q['segs'][r['sid']]['render'][0]*128**2
    print('Payload (new bytes)',size)
    check(size<375_000_000 and len(rows)==80,'inspect candidates')
    save(ROOT/'selection.json',rows)
    print('plan',digest((ROOT/'selection.json').read_bytes()))
