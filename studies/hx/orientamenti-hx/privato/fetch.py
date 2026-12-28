"""Frozen archive and public CT transfer, sequential and without credentials."""
from mesh_selection import *
import sys
LOCK='6003469c9b84b504ce8f994849fa19777771b77e135ce63d4bfc8c9bf5fa850a'
CTLOG=ROOT/'ct.jsonl'
def cache_path(p):
    import stores
    stores.CACHE=Path(p).resolve(strict=True)
    check(stores.CACHE.is_dir(),'source cache')
def frozen():
    path=ROOT/'freeze.json'
    check(sha(path.read_bytes().replace(b'\r\n',b'\n'))==LOCK,'commitment')
    lock=load(path)
    for k,h in lock.items():check(sha((ROOT/k).read_bytes().replace(b'\r\n',b'\n'))==h,'locked '+k)
    s=load(ROOT/'settings.json');r=load(ROOT/'selection.json')
    check([a['id'] for a in r]==[f'{i:03d}' for i in range(1,19)],'number of cases')
    return s,r
def transfer(items,prior=None):
    CACHE.mkdir(exist_ok=True)
    remote=http.client.HTTPSConnection(S3,timeout=40,context=ssl.create_default_context())
    total=used()
    missing={items[z['key']]:dict(key=z['key'],status=404) for z in entries(CTLOG) if z.get('status')==404 and z['key'] in items}
    try:
        for i,(key,idx) in enumerate(items.items(),1):
            if idx in missing:continue
            check(key.startswith(AWS) and '..' not in key,'public object')
            path=dest(key)
            if not path.exists():
                for attempt in range(2):
                    try:
                        check(total+128**3<=LIMIT,'budget')
                        remote.request('GET','/'+key[len(AWS):],headers={'Accept-Encoding':'identity'})
                        with remote.getresponse() as r:
                            n=int(r.getheader('Content-Length',0))
                            if r.status==404 and n==0:
                                # S3 can return error XML under chunked transfer.
                                b=r.read(4097)
                                check(prior is None and len(b)<=4096,'required immutable object missing')
                                total+=len(b)
                                with CTLOG.open('ab') as log:
                                    log.write((json.dumps(dict(key=key,status=r.status,bytes=len(b)))+'\n').encode())
                                missing[idx]=dict(key=key,status=404)
                                break
                            check(r.status in (200,404) and 0<n<=128**3,('response length',r.status,n))
                            total+=n
                            with CTLOG.open('ab') as log:
                                log.write((json.dumps(dict(key=key,status=r.status,bytes=n))+'\n').encode())
                            b=r.read(n+1);check(len(b)==n,'transfer length')
                            if r.status==404:
                                check(prior is None,'retired required object')
                                missing[idx]=dict(key=key,status=404);break
                            check(n==128**3,'raw native shape')
                            if prior is not None:check(descriptor(b)==prior[key],'object hash')
                            with path.open('xb') as f:f.write(b)
                            break
                    except (OSError,http.client.HTTPException):
                        remote.close()
                        if attempt==1:raise
            if idx not in missing and prior is not None:check(descriptor(path.read_bytes())==prior[key],'CT bytes')
            if i%20==0 or i==len(items):print('verified transfers',i,'of',len(items),'remote bytes',total,flush=True)
    finally:remote.close()
    return missing
def acquire():
    s,r=frozen()
    check(not (ROOT/'objects.json').exists(),'acquisition complete')
    check(compute(s)==r,'geometry mismatch')
    inventory_keys=inventory(s,r);geom=geometry_keys(s)
    for key in geom:cached(key)
    missing=transfer(inventory_keys)
    needed=geom+[k for k,idx in inventory_keys.items() if idx not in missing]
    prior={k:descriptor(dest(k).read_bytes()) for k in needed}
    save(ROOT/'missing.json',missing)
    save(ROOT/'objects.json',prior)
    print('acquisition verified',used(),'bytes')
def refill():
    s,r=frozen()
    prior=load(ROOT/'objects.json')
    geom=geometry_keys(s);missing=load(ROOT/'missing.json')
    for key in geom:
        if '|' in key:
            url,ran=key.rsplit('|',1)
            a,b=map(int,ran.split('-'))
            raw=fetch_range(url,a,b)
        else:
            check(key.startswith(AWS) and key.endswith('0/.zarray'),'volume metadata')
            raw=cached(key) if dest(key).exists() else store(key,metadata(S3,'/'+key[len(AWS):]),True)
        check(descriptor(raw)==prior[key],'source grid hash')
    check(compute(s)==r,'source replay')
    requested={k:v for k,v in inventory(s,r).items() if v not in missing}
    check(set(prior)==set(geom)|set(requested),'source inventory')
    transfer(requested,prior)
if __name__=='__main__':
    if sys.argv[1:]==['--initial-download']:acquire()
    elif sys.argv[1:]==['--download']:refill()
    else:raise SystemExit('Pass --download for the public immutable inventory.')
