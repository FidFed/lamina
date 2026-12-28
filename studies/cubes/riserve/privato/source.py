"""Anonymous HTTPS read-through cache for this non-commercial research check.
Only the seven named public volumes and their metadata/geometry/CT/surface stacks.
Never import, evaluate or execute server content. No credentials. No redirects.
"""
from pathlib import Path
import hashlib, http.client, json, os, re, ssl
import numpy as np
from PIL import Image
from io import BytesIO

ROOT=Path(__file__).resolve().parent
LIMIT=349_000_000
HOST='vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com'
SAMPLES=('PHerc0306B','PHerc0343','PHerc0800','PHerc0211','PHerc1447','PHerc0172','PHerc0139')
def check(ok,msg):
    if not ok: raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def save(path,data):
    with Path(path).open('xb') as f:
        f.write((json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
def valid(key):
    check(key.split('/',1)[0] in SAMPLES and '..' not in key and re.fullmatch(r'[A-Za-z0-9._/-]+',key),key)
    check(key.split('/')[1] in ('segments','volumes') and not any(w in key for w in ('prediction','ink','label')),key)
    check(key.endswith(('.zarray','/meta.json','/x.tif','/y.tif','/z.tif')) or re.search(r'/[02]/\d+[./]\d+[./]\d+$',key),key)
    check('/segments/' not in key or any(w in key for w in ('/mesh/','/surface-volumes/')),key)
class Source:
    def __init__(self,cache,download=False,known=None):
        self.cache=Path(cache)
        self.download=download
        self.known=known
        self.used={}
        self.log=self.cache/'requests.jsonl'
        if download:self.cache.mkdir(exist_ok=True,parents=True)
        self.total=sum(json.loads(s)['bytes'] for s in self.log.read_bytes().splitlines()) if self.log.exists() else 0
    def path(self,key):return self.cache/digest(key.encode())
    def data(self,key,cap=20_000):
        valid(key)
        check(0<cap<=6_000_000,cap)
        file=self.path(key)
        if self.known is not None:
            detail=self.known[key]
            check(detail['bytes']<=cap,key)
            cap=detail['bytes']
        if file.is_file():
            check(file.stat().st_size<=cap,key)
            raw=file.read_bytes()
        else:
            check(self.download,'Cache missing '+key)
            check(self.total+cap<=LIMIT,(self.total,cap))
            conn=http.client.HTTPSConnection(HOST,timeout=32,context=ssl.create_default_context())
            try:
                conn.request('GET','/'+key,headers={'Accept-Encoding':'identity'})
                with conn.getresponse() as response:
                    check(response.status==200,(response.status,key))
                    n=int(response.getheader('Content-Length',0))
                    check(0<n<=cap,(n,cap,key))
                    with self.log.open('ab') as log:
                        log.write((json.dumps(dict(key=key,bytes=n))+'\n').encode())
                    self.total+=n
                    raw=response.read(n+1)
                    check(len(raw)==n,key)
            finally:conn.close()
        detail=dict(sha256=digest(raw),bytes=len(raw))
        if self.known is not None:check(detail==self.known[key],'Hash mismatch '+key)
        if not file.exists():
            with file.open('xb') as f:f.write(raw)
        self.used[key]=detail
        return raw
    def obj(self,key):return json.loads(self.data(key))
    def mesh(self,seg):
        planes=[]
        for axis in 'zyx':
            with Image.open(BytesIO(self.data(seg['geom']+axis+'.tif',6_000_000))) as im:
                arr=np.array(im)
            check(arr.ndim==2 and arr.dtype==np.float32,'geometry')
            planes.append(arr)
        return np.stack(planes,-1)
def array_meta(src,key):
    t=src.obj(key+'.zarray')
    check(t['order']=='C' and (t['compressor'] is None or t['compressor'].get('id')=='blosc' and t['compressor'].get('cname') in ('zstd','lz4')) and t['dtype']=='|u1' and t.get('filters') in (None,[]),t)
    return t
def keyCT(q,origin,level=None):
    if level is None:level=q['level']
    p=np.asarray(origin,dtype=np.int64)
    check(np.all(p>=0)&np.all(p%128==0),origin)
    check(np.all((p+128)*2**level<=q['shape_0']) and (p[0]+128)*2**level<=q['safe_z0'],origin)
    return q['volume']+str(level)+'/'+'/'.join(str(i) for i in p//128)
def keyStack(seg,yx):
    y,x=yx
    check(y>=0 and x>=0 and y//128*128+128<=seg['render'][1] and x//128*128+128<=seg['render'][2],yx)
    return seg['stack']+'0/'+seg['sep'].join(str(i) for i in [0,y//128,x//128])

def read_chunk(src,key,n):
    folder=key.split('.zarr/0/',1)[0]+'.zarr/0/'
    m=array_meta(src,folder)
    check(int(np.prod(m['chunks']))==n,'wrong expansion size')
    if m['compressor'] is None:
        raw=src.data(key,n)
    else:
        from numcodecs import blosc
        blosc.set_nthreads(1)
        packed=src.data(key,n+64)
        check(len(packed)>=16 and int.from_bytes(packed[4:8],'little')==n and int.from_bytes(packed[12:16],'little')==len(packed),'Blosc block')
        raw=blosc.decompress(packed)
    check(len(raw)==n,'array size mismatch')
    return raw
