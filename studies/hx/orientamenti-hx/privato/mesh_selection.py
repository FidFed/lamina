"""Strictly geometric, locally balanced candidate selection. No CT or archived normals."""
from grid import *
TARGETS={'PHerc0358':[(300,2),(350,1)],'PHerc0826':[(360,1),(520,2)],'PHerc0125':[(1118,2),(1040,1)]}
def make_catalog():
    params={}
    for name,pairs in TARGETS.items():
        q=catalog(name)
        q['strips']=[dict(row=a,per_sign=b) for a,b in pairs]
        key=q['volume'].removeprefix(AWS)+'0/.zarray'
        b=(W/'radial/cache'/sha(key.encode())).read_bytes()
        check(any(a['alias']==key and a['sha256']==sha(b) for a in entries(W/'radial/requests.jsonl')),'catalog CT metadata')
        store(AWS+key,b,True)
        params[name]=q
    if not (ROOT/'settings.json').exists():save(ROOT/'settings.json',params)
    else:check(load(ROOT/'settings.json')==params,'locked source')
def geometry_keys(settings):
    keys=set()
    for q in settings.values():
        keys.add(q['volume']+'0/.zarray')
        keys.add(q['axis']+'|0-'+str(q['axis_end']))
        for g in q['strips']:
            start,end=surface_bounds(q,g['row'])
            for c in ('x','y','z','nx','ny','nz'):
                url=q['mesh']+c+'.tif'
                keys.add(url+'|0-271');keys.add(url+f'|{start}-{end}')
    return sorted(keys)
def fits(q,r,chosen):
    addr=set(blockkeys(q,r))
    for other in chosen:
        if addr.intersection(blockkeys(q,other)):return False
        if abs(r['col']-other['col'])<128:return False
        if np.linalg.norm(np.subtract(r['center'],other['center']))<600:return False
    return True
def compute(settings):
    combined=[]
    for name,q0 in settings.items():
        picks=[]
        for band in q0['strips']:
            q=dict(q0,row=band['row'])
            axis,b=read_bands(q)
            pool=list(suggested(q,axis,b))
            freq=Counter(r['sign'] for r in pool)
            ordered=sorted(pool,key=lambda r:(-r['min_radial'],-r['min_coherence'],r['row'],r['col']))
            for sign in sorted((-1,1),key=lambda j:(freq[j],j)):
                count=0
                for r in ordered:
                    if r['sign']!=sign or not fits(q,r,picks):continue
                    if not complete(extract(b,r['row']-q['row'],r['col']),axis):continue
                    count+=1
                    picks.append(dict(r,band=q['row']))
                    if count==band['per_sign']:break
                check(count==band['per_sign'],('too few candidates',name,band,sign,count))
        print(name,len(picks),'selected on disjoint blocks',flush=True)
        combined.extend(picks)
    combined.sort(key=lambda r:sha((r['name']+'/'+str(r['row'])+'/'+str(r['col'])+'/hx-control').encode()))
    for i,r in enumerate(combined,1):r['id']=f'{i:03d}'
    return combined
def inventory(settings,rows):
    objects={}
    for r in rows:
        q=settings[r['name']]
        check(np.array_equal(np.subtract(r['hi'],r['lo']),[SIDE]*3),'fixed shape')
        check(q['guard']==q['shape'][0]*2//3-128 and q['license']['name']=='CC BY-NC 4.0','source')
        m=load(dest(q['volume']+'0/.zarray'))
        check(m['shape']==q['shape'] and m['chunks']==[128,128,128] and m['dtype']=='|u1' and m['order']=='C' and m['compressor'] is None and m['dimension_separator']=='/','raw CT')
        keys=blockkeys(q,r);check(len(keys)==8,'CT count')
        for k in keys:
            a=np.array([128*int(v) for v in k.split('/')[-3:]])
            check((a>=0).all() and (a+128<=q['shape']).all() and a[0]+128<=q['guard'],'reserve')
            check(k not in objects and a.tolist() not in q['old_ct'],'old CT')
            objects[k]=r['id']
    check(len(objects)==144,'budget')
    return objects
if __name__=='__main__':
    import sys
    if not (ROOT/'settings.json').exists():make_catalog()
    s=load(ROOT/'settings.json')
    r=compute(s)
    obj=inventory(s,r)
    print('planned remote total',used()+128**3*len(obj),'geometry bytes for replay',sum(dest(k).stat().st_size for k in geometry_keys(s)))
    if '--lock' in sys.argv:
        check((ROOT/'PIANO.md').exists(),'missing plan')
        save(ROOT/'selection.json',r)
        print(sha((ROOT/'selection.json').read_bytes()))
