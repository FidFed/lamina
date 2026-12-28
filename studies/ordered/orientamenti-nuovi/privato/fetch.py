"""Reproduce the geometry lock and acquire only the selected chunks."""
from select_mesh import *
import ssl,http.client,sys
LOCK={'PIANO.md':'e6ce13fc07708bb851fd71bd004b39cbd5e481be19b7e35e5fda479783ea3b30',
      'selection.json':'42c2607c49bf6057d6c66cb1ae763fbbdf1b39810d59810066696d4f44505b38',
      'sources.json':'43e2a4c9beee998bb9ea22580c1069c05fcf353f6ba515d19c38f4cb5b75b798',
      'native.py':'abb391b41084f7cc001092e394c4efc8256e5b31470dcde7f3e265a4582cd98a',
      'base.py':'7684e833d602f47c654f87cc8e6e31eb35c4e7bd96b1b21e0bec0b19b269ee6a',
      'geometry.py':'725f6ffea22fdb61f60485329cd3318e97dbad613d0b7f1a918907e2d21382d0',
      'registration.py':'c6d0c19e5af5cbc4ca6901011f6e0d2a7ecd25e0b3a0b1f0d094fb9c3a48dfe8',
      'select_mesh.py':'851d1acfdfe6c5cf563e48b26e9e2ff1293efb157cbe996c99c1c6a4a59dc7ed'}
CTLOG=ROOT/'transfers.jsonl'
def spent():
    return sum(json.loads(x)['bytes'] for x in CTLOG.read_bytes().splitlines()) if CTLOG.exists() else 0
def frozen():
    for name,h in LOCK.items():check(digest((ROOT/name).read_bytes().replace(b'\r\n',b'\n'))==h,'lock '+name)
    rows=load(ROOT/'selection.json');qs=load(ROOT/'sources.json')
    check([r['id'] for r in rows]==[f'{i:03d}' for i in range(1,25)],'fixed ids')
    return qs,rows
def geometry_keys(qs):
    return sorted({s[role]+ax+'.tif' for q in qs.values() for s in q['segs'].values() for role in ('native','direct') for ax in 'xyz'})
def validate(qs,rows):
    blocked={n:[] for n in qs};listing={}
    for r in rows:
        q=qs[r['name']];s=dict(q['segs'][r['sid']],sid=r['sid'])
        check(q['safe_z0']==q['shape_0'][0]*2//3-128 and q['license']['name']=='CC BY-NC 4.0','source')
        g,t=grids(s,r['mode'])
        a,b=r['y'],r['x']
        patch=g[a:a+6,b:b+6]
        boxes=cubes(patch)
        lo=boxes.min(0);hi=boxes.max(0)+128
        start=lo//128*128;stop=(hi+127)//128*128
        check(all(np.array_equal(v,r[k]) for k,v in [('lo',lo),('hi',hi),('start',start),('stop',stop)]),'input origin')
        check(start.min()>=0 and np.all(stop<=q['shape_0']) and stop[0]<=q['safe_z0'],'full source guard')
        cts,tiles=previous(q)
        check(separated(np.array([lo,hi]),tiles) and separated(np.array([start,stop]),cts),'past data')
        previous_boxes=blocked[r['name']]
        if previous_boxes:check(separated(np.array([start,stop]),np.array(previous_boxes)),'shared CT')
        previous_boxes.append([start,stop])
        data=fit(patch,t,np.array(r['seed']),s,q)
        check(all(r[k]==v for k,v in data.items()),'registration geometry')
        ca,ls=keys(q,r)
        check(len(ca)==8 and len(ls)<=4,'count')
        for k,cap in ca+ls:
            check(k not in listing and re.fullmatch(r'PHerc[0-9A-Za-z]+/(segments|volumes)/[A-Za-z0-9._/-]+',k) and '..' not in k,'resource')
            listing[k]=(cap,r['id'])
    check(len(listing)==270 and sum(n for n,idx in listing.values())==441533696,'payload')
    return listing
def local_cache(path):
    # All offline file access is read-only. Source geometry and binary blocks
    # are named by SHA-256 of their public object keys.
    import base
    global CACHE
    CACHE=Path(path).resolve(strict=True)
    check(CACHE.is_dir(),'cache not a directory')
    base.CACHE=CACHE
def destination(key):return CACHE/digest(key.encode())
def descriptor(data):return dict(bytes=len(data),sha256=digest(data))
def fetch(keys,manifest=None):
    CACHE.mkdir(exist_ok=True)
    total=used()+budget()+spent()
    requested={}
    if CTLOG.is_file():
        for line in CTLOG.read_bytes().splitlines():
            item=json.loads(line)
            if 'key' in item:requested[item['key']]=item
    remote=http.client.HTTPSConnection(HOST,timeout=45,context=ssl.create_default_context())
    missing={}
    try:
        for i,(key,(cap,idx)) in enumerate(keys.items(),1):
            if idx in missing:continue
            if key in requested and requested[key].get('status')==404:
                missing[idx]=dict(key=key,status=404);continue
            path=destination(key)
            if not path.exists():
                for attempt in range(2):
                    try:
                        check(total+cap<499_000_000,'budget')
                        remote.request('GET','/'+key,headers={'Accept-Encoding':'identity'})
                        with remote.getresponse() as r:
                            n=int(r.getheader('Content-Length',0))
                            check(r.status in (200,404) and 0<n<=cap,('status',r.status,n))
                            total+=n
                            with CTLOG.open('ab') as log:
                                log.write((json.dumps(dict(key=key,bytes=n,status=r.status))+'\n').encode())
                            b=r.read(n+1);check(len(b)==n,'payload length')
                            if r.status==404:
                                check(manifest is None and idx is not None,'required immutable object unavailable')
                                missing[idx]=dict(key=key,status=404);break
                            if manifest is not None:check(descriptor(b)==manifest[key],'new source hash')
                            with path.open('xb') as f:f.write(b)
                            break
                    except (OSError,http.client.HTTPException):
                        remote.close()
                        if attempt==1:raise
            if manifest is not None and idx not in missing:check(descriptor(path.read_bytes())==manifest[key],'manifest')
            if i%20==0 or i==len(keys):print('verified transfers',i,'of',len(keys),'remote bytes',total,flush=True)
    finally:remote.close()
    return missing
def acquire():
    qs,rows=frozen()
    check(compute(qs)==rows,'selection mismatch')
    listing=validate(qs,rows)
    manifest_path=ROOT/'objects.json'
    if manifest_path.exists():raise ValueError('initial acquisition already complete')
    missing=fetch(listing)
    active=geometry_keys(qs)+[k for k,(cap,idx) in listing.items() if idx not in missing]
    result={k:descriptor(destination(k).read_bytes()) for k in active}
    save(ROOT/'missing.json',missing)
    save(manifest_path,result)
    print('acquisition verified',spent()+used()+budget())
def refill():
    qs,rows=frozen()
    prior=load(ROOT/'objects.json')
    geometry=geometry_keys(qs)
    fetch({k:(prior[k]['bytes'],None) for k in geometry},prior)
    listing=validate(qs,rows)
    missing=load(ROOT/'missing.json')
    objects={k:(n,idx) for k,(n,idx) in listing.items() if idx not in missing}
    check(set(objects)|set(geometry)==set(prior),'approved inventory')
    fetch(objects,prior)
if __name__=='__main__':
    if sys.argv[1:]==['--initial-download']:acquire()
    elif sys.argv[1:]==['--download']:refill()
    else:raise SystemExit('Pass --download to retrieve the immutable inventory.')
