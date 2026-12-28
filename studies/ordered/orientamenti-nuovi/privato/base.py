"""Build local geometry cache for matching archived native surfaces to ordered stacks."""
from native import *
GROUPS=('PHerc0800','PHerc1447','PHerc0343','PHerc0211')
def prior():
    q=load(BASE/'sources.json')
    for r in load(BASE/'selection.json'):
        a=q[r['name']]
        a['old'].append(dict(origin=r['origin']))
        a['old_tiles'].append(dict(sid=r['sid'],yx=[v//128*128 for v in r['yx']],box=r['tile_box']))
    return q
def target_key(sg,kind,vid):
    keys=[d['origins'][0]['path'] for d in sg['data'] if d['type']==kind and d['parameters']['target_volume']==vid and '-t2.' not in d['origins'][0]['path']]
    check(len(keys)==1,'unique source')
    return keys[0]
def localize(key):
    b=existing(key)
    p=CACHE/digest(key.encode())
    if not p.exists():
        with p.open('xb') as f:f.write(b)
    else:check(p.read_bytes()==b,'local')
def geo_file(key):
    path=CACHE/digest(key.encode())
    check(path.is_file(),'missing geometry')
    return path.read_bytes()
def assemble():
    db=metadata()['samples']
    settings=prior()
    new={}
    for name in GROUPS:
        q=settings[name];vid=q['vid']
        c={k:q[k] for k in ('vid','volume','spacing_um','license','shape_0','safe_z0')}
        check(c['license']['name']=='CC BY-NC 4.0','license')
        c['old_ct']=[x['origin'] for x in q['old']]
        c['old_tiles']=q['old_tiles']
        c['segs']={}
        m=load(BASE/'cache'/digest((c['volume']+'0/.zarray').encode()))
        check(m['dtype']=='|u1' and m['shape']==c['shape_0'] and m['chunks']==[128,128,128] and m['compressor'] is None,'CT')
        for sid,sg in sorted(db[name]['segments'].items()):
            if sid not in q['segs'] and not (name=='PHerc1447' and sid=='20260928183143'):continue
            key,raw=candidate(name,sid,q,db)
            mesh=target_key(sg,'tifxyz-transformed',vid)
            stack=target_key(sg,'layers-zarr',vid)
            seg=dict(native=key,direct=mesh,stack=stack)
            m=json.loads(get(mesh+'meta.json'))
            check(m['bbox'][1][2]<c['safe_z0'],'target grid outside guard')
            za=json.loads(get(stack+'0/.zarray'));at=json.loads(get(stack+'.zattrs'))
            check(za['dtype']=='|u1' and za['chunks']==[za['shape'][0],128,128] and za['shape'][0] in (28,31),'stack')
            check(at.get('source_group',0)==0 and at.get('slice_step',1.)==1.,'stack calibration')
            seg['sep']=za.get('dimension_separator','.')
            seg['depth'],seg['height'],seg['width']=za['shape']
            seg['compressed']=za['compressor'] is not None
            if seg['compressed']:check(za['compressor']['id']=='blosc','compression')
            seg['stride']=int(round(raw['scale'][0]*20))
            check(seg['stride'] in (1,5) and np.max(np.abs(np.array(raw['scale'])-.05*seg['stride']))<1e-8 and np.max(np.abs(np.array(m['scale'])-.05))<1e-8,'grid scales')
            seg['target_scale']=m['scale']
            seg['native_scale']=raw['scale']
            seg['target_bbox']=m['bbox'];seg['native_bbox']=raw['bbox']
            if sid in q['segs']:
                for ax in 'xyz':localize(mesh+ax+'.tif')
            else:
                for ax in 'xyz':read(mesh+ax+'.tif',3_000_000)
            for ax in 'xyz':read(key+ax+'.tif',11_000_000)
            orig=planes(geo_file,key);direct=planes(geo_file,mesh)
            check(max(orig[...,2].max(),direct[...,2].max())<c['safe_z0'],'upper third')
            check(direct.shape[:2]==(seg['height']//20,seg['width']//20),'dimensions')
            print(name,sid,orig.shape,direct.shape,budget(),flush=True)
            c['segs'][sid]=seg
        new[name]=c
    save(ROOT/'sources.json',new)
if __name__=='__main__':assemble()
