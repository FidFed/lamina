"""Data paths and read-only geometry downloads for the public archive."""
from catalog import *
import struct,itertools,re,io
import numpy as np
from urllib.request import build_opener,HTTPSHandler,HTTPRedirectHandler,Request
from urllib.parse import urlparse
from PIL import Image
CACHE=ROOT/'cache'
REC=ROOT/'records.jsonl'
NAMES=('PHerc0358','PHerc0826','PHerc0125','PHerc0813')
DEFAULT_ROWS=dict(PHerc0358=300,PHerc0826=430,PHerc0125=1118,PHerc0813=1372)
LIMIT=449_000_000
def entries(p):
    return [json.loads(e) for e in p.read_bytes().splitlines()] if p.is_file() else []
def used():return sum(x['bytes'] for p in (ROOT/'catalog.jsonl',REC,ROOT/'ct.jsonl') for x in entries(p) if not x.get('reuse'))
def dest(key):return CACHE/sha(key.encode())
def descriptor(b):return dict(bytes=len(b),sha256=sha(b))
def cached(key):
    b=dest(key).read_bytes()
    check(any(row['key']==key and row['sha256']==sha(b) for row in entries(REC)),'cached geometry hash')
    return b
def store(key,b,reuse=False):
    CACHE.mkdir(exist_ok=True)
    file=dest(key)
    if not file.exists():
        with file.open('xb') as f:f.write(b)
        with REC.open('ab') as log:log.write((json.dumps(dict(key=key,reuse=reuse,**descriptor(b)))+'\n').encode())
    else:check(cached(key)==b,'changed object')
    return b
def check_url(url):
    p=urlparse(url)
    check(p.scheme=='https' and p.hostname in ('huggingface.co','cas-bridge.xethub.hf.co','us.aws.cdn.hf.co','cdn-lfs.hf.co',S3) and p.port in (None,443) and p.username is None,'public TLS route')
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        check_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def request(url,lo,hi):
    check_url(url)
    check(url.startswith((HF,AWS)) and '..' not in url,'published source')
    check(0<=lo<=hi and hi-lo+1<=3_000_000,'size')
    size=hi-lo+1;check(used()+size<=LIMIT,'budget')
    client=build_opener(Redirect,HTTPSHandler(context=ssl.create_default_context()))
    req=Request(url,headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'})
    with client.open(req,timeout=45) as r:
        check_url(r.geturl())
        check(r.status==206 and r.getheader('Content-Range','').startswith(f'bytes {lo}-{hi}/'),'partial response')
        raw=r.read(size+1)
        check(len(raw)==size,'response bytes')
        return raw
def fetch_range(url,lo,hi):
    key=url+f'|{lo}-{hi}'
    if dest(key).exists():return cached(key)
    for project,log in [('miste',W/'miste/log.jsonl'),('radial',W/'radial/requests.jsonl')]:
        for row in entries(log):
            lookup=row.get('key',row.get('alias'))
            if lookup!=key and AWS+lookup!=key:continue
            raw=(W/project/'cache'/sha(lookup.encode())).read_bytes()
            check(descriptor(raw)==dict(bytes=row['bytes'],sha256=row['sha256']),'prior digest')
            return store(key,raw,True)
    return store(key,request(url,lo,hi))
def surface_bounds(q,startrow,lines=9):
    w=q['grid_shape'][1];off=272+startrow*w*4
    return off,off+lines*w*4-1
def check_head(b,q):
    check(b[:10]==bytes.fromhex('49492a00080000000f00'),'public TIFF')
    tags={tag:val for tag,kind,count,val in (struct.unpack_from('<HHII',b,10+12*i) for i in range(15))}
    h,w=q['grid_shape']
    check([tags[i] for i in (256,257,258,259,273,277,278,279,339)]==[w,h,32,1,272,1,h,h*w*4,3],'raw float32 TIFF structure')
def origins(name):
    old=load(W/'radial/chosen.json')[name]
    taken={tuple(r['origin']) for r in old}
    oldhx=[]
    for r in load(W/'miste/selezione.json'):
        if r['name']!=name:continue
        lo=np.array(r['lo'])//128
        hi=(np.array(r['hi'])-1)//128
        taken.update(tuple(128*i for i in p) for p in itertools.product(*(range(a,b+1) for a,b in zip(lo,hi))))
        oldhx.append(dict(row=r['row'],col=r['col'],mid=r['mid']))
    check(len(taken)==(40 if oldhx else 8),'prior sample count')
    return [list(z) for z in sorted(taken)],oldhx
def catalog(name):
    rplan=load(W/'radial/plan.json')[name]
    prefix='old/'+name+'/'+name+'-hx4-'+rplan['vid']+'/'
    def obj(key):return json.loads(metadata(HOST,'/datasets/'+REPO+'/raw/'+REV+'/'+prefix+key))
    p=obj('segment.json');m=obj('tifxyz/meta.json')
    check(p['step_vox']==16 and m['scale']==[.0625,.0625] and p['normals_towards']=='umbilicus','sheet')
    check(p['volume_url']+'/'==AWS+rplan['volume'] and p['volume_shape_zyx']==rplan['shape'] and p['voxel_um']==rplan['spacing'],'volume identity')
    check(p['provenance']['umbilicus']=='published: '+AWS+rplan['axis'],'published axis')
    archive=[x['rfilename'] for x in hf()['siblings'] if x['rfilename'].startswith(prefix)]
    check(set(z[len(prefix):] for z in archive)=={'segment.json','tifxyz/meta.json'}|{'tifxyz/'+k+'.tif' for k in ('x','y','z','nx','ny','nz')},'unexpected archive inventory')
    g=[(a-1)//16+1 for a in p['render_shape']]
    axis=AWS+rplan['axis']
    logs=[r for r in entries(W/'radial/requests.jsonl') if r['alias'].startswith(rplan['axis']+'|0-')]
    axis_end=max(i['bytes']-1 for i in logs)
    prior_ct,prior_hw=origins(name)
    return dict(name=name,vid=rplan['vid'],volume=AWS+rplan['volume'],shape=rplan['shape'],pitch=rplan['spacing'],axis=axis,
                axis_end=axis_end,guard=rplan['shape'][0]*2//3-128,mesh=HF+prefix+'tifxyz/',segment=p['id'],grid_shape=g,
                pieces=p['provenance']['pieces'],mosaics=p['provenance']['mosaics'],license=rplan['license'],old_ct=prior_ct,old_hx=prior_hw)
def line(q):
    b=fetch_range(q['axis'],0,q['axis_end'])
    pts=[json.loads(i) for i in re.findall(rb'\{[^{}]*\}',b)]
    a=np.array([[p[k] for k in 'xyz'] for p in pts],float)
    check(np.all(np.diff(a[:,2])>0) and a[-1,2]<q['guard'],'axis bounds')
    return a
def plane(q,c,row):
    url=q['mesh']+c+'.tif'
    check_head(fetch_range(url,0,271),q)
    b=fetch_range(url,*surface_bounds(q,row))
    a=np.frombuffer(b,dtype='<f4').reshape(9,-1)
    if c=='z':check(np.all((a<q['guard'])|~np.isfinite(a)),'upper third')
    return a
