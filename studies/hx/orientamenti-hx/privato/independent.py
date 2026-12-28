"""Independent local audit of a frozen HX4 sample. No imports from the builder."""
import argparse
from hashlib import sha256
from pathlib import Path
from itertools import product
import json
import struct
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
LOCK = '6003469c9b84b504ce8f994849fa19777771b77e135ce63d4bfc8c9bf5fa850a'
REFERENCE = '417c9596d311c2d4caa672092751091173ccdf8159209fc6a9a6aaba86fae47f'

def must(cond, what):
    if not cond:
        raise ValueError(what)

def digest(b):
    return sha256(b).hexdigest()

def load(f):
    return json.loads(f.read_bytes())

def length(x):
    return np.sqrt(np.einsum('...i,...i->...', x, x))

def unit(x):
    r = length(x)
    must(np.isfinite(r).all() and (r >= 1e-7).all(), 'degenerate')
    return x / r[..., None]

def parse_axis(prefix, cap):
    text = prefix.decode('utf-8')
    start = text.index('[', text.index('"control_points"')) + 1
    decoder = json.JSONDecoder()
    points = []
    while start < len(text):
        start = text.find('{', start)
        if start < 0:
            break
        try:
            v, start = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            must('}' not in text[start:], 'axis parse')
            break
        points.append([v[k] for k in ('x','y','z')])
    axis = np.array(points, float)
    must(len(points) >= 2 and (np.diff(axis[:,2])>0).all() and axis[-1,2]<cap,'axis extent')
    return axis

def toward(p, axis):
    z = p[...,2]
    must((z>=axis[0,2]).all() and (z<=axis[-1,2]).all(), 'extrapolation')
    j = np.searchsorted(axis[:,2], z).clip(min=1)
    left, right = axis[j-1],axis[j]
    alpha = (z-left[...,2]) / (right[...,2]-left[...,2])
    delta = left + alpha[...,None]*(right-left) - p
    delta[...,2] = 0
    return unit(delta),length(delta)

def bilinear(grid, subdivisions=1):
    """Expand v0 + col*dcol + row*drow + col*row*twist at subcell centres."""
    coordinate = (np.arange(7*subdivisions)+0.5)/subdivisions
    row,col = np.meshgrid(coordinate, coordinate, indexing='ij')
    i,j = np.floor(row).astype(int), np.floor(col).astype(int)
    a = grid[i,j]
    b,c = grid[i,j+1]-a,grid[i+1,j]-a
    t = grid[i+1,j+1]-a-b-c
    f,g = (col-j)[...,None], (row-i)[...,None]
    p = a + b*f + c*g + t*(f*g)
    # Derivative in column direction cross derivative in row direction in XYZ.
    dc,dr = b + t*g, c + t*f
    n = np.stack([dc[...,1]*dr[...,2]-dc[...,2]*dr[...,1],
                  dc[...,2]*dr[...,0]-dc[...,0]*dr[...,2],
                  dc[...,0]*dr[...,1]-dc[...,1]*dr[...,0]],axis=-1)
    return p,n

def geometry(g, archived, axis, shape, r):
    must(g.shape==(8,8,3) and np.isfinite(g).all() and (g>0).all() and (g<shape[::-1]).all(),'grid')
    must(toward(g,axis)[1].min()>=800,'vertex radius')
    for axis_number in (0,1):
        distances = length(np.diff(g,axis=axis_number))
        must(distances.min()>=8 and distances.max()<=24, 'edge lengths')
    ctr, normal = bilinear(g)
    must(np.array_equal(ctr[3,3,::-1],r['center']), 'centre')
    must(length(normal).min()>=100 and length(normal).max()<=490, 'cell area')
    n = unit(normal)
    coherence = (n @ unit(n.mean(axis=(0,1)))).min()
    must(coherence>=.97 and abs(coherence-r['min_coherence'])<5.1e-9, 'coherence')
    radial, dist = toward(ctr,axis)
    must(dist.min()>=850 and abs(dist.min()-r['min_radius'])<5.1e-6,'centre radius')
    cos = np.sum(n*radial,axis=-1)
    sign = np.sign(cos[0,0])
    low = (sign*cos).min()
    must(low>=.92 and abs(low-r['min_radial'])<5.1e-9 and sign==r['sign'],'radial sign')
    p,dn = bilinear(g,16)
    inward, radius = toward(p,axis)
    dense_n = unit(dn)
    low_pix = (np.sum(inward*dense_n,axis=-1)*sign).min()
    must(low_pix>=.90 and radius.min()>=800 and p.shape==(112,112,3),'dense radial sign')
    # The extrema of a linear ray occur at its two ends. Require the complete
    # trilinear footprint inside one cube for the full interval [-8,8].
    e0,e1 = p - 8*dense_n, p + 8*dense_n
    lo = np.floor(np.minimum(e0,e1))[...,::-1]
    hi = np.floor(np.maximum(e0,e1))[...,::-1] + 1
    voted = np.floor(ctr[1::2,1::2,::-1]).astype(int).reshape(-1,3)-63
    must(len(set(map(tuple,voted)))==9, 'distinct votes')
    covered = np.zeros(p.shape[:2], dtype=bool)
    for k in voted:
        covered |= ((lo>=k)&(hi<k+128)).all(-1)
    must(covered.all() and (voted>=r['lo']).all() and (voted+128<=r['hi']).all(), 'voting support')
    archive_expected = None
    min_abs = alignment = None
    if np.isfinite(archived).all() and length(archived).min() >= 1e-7:
        mean_archived = bilinear(archived)[0]
        if length(mean_archived).min()>=1e-7:
            q = unit(mean_archived)
            dots = np.sum(n*q,axis=-1)
            min_abs = np.abs(dots).min()
            alignment = np.sum(q*radial,axis=-1).mean()
            if np.all(dots>=.80):
                archive_expected='keep'
            if np.all(dots<=-.80):
                archive_expected='reverse'
    return voted,dict(expected='keep' if sign==1 else 'reverse',
                      archive_expected=archive_expected, archive_min_cosine=min_abs,
                      archive_axis_mean=alignment, min_cell_dot=low, min_pixel_dot=low_pix,
                      min_radius=radius.min())

def audit(out,cache):
    for path,expected in [(HERE/'freeze.json',LOCK),(out/'privato/riferimenti.json',REFERENCE)]:
        must(digest(path.read_bytes().replace(b'\r\n',b'\n'))==expected,'commitment')
    for f,expected in load(HERE/'freeze.json').items():
        must(digest((HERE/f).read_bytes().replace(b'\r\n',b'\n'))==expected,'preselection')
    plan = load(HERE/'selection.json')
    settings = load(HERE/'settings.json')
    sources = load(HERE/'objects.json')
    missing = load(HERE/'missing.json')
    refs = load(out/'privato/riferimenti.json')
    full = {c['id']:c for c in refs['cases']}
    dropped = {c['id']:c for c in refs['excluded']}
    must(refs['lock']==LOCK and len(plan)==18 and set(full).isdisjoint(dropped),'classes')
    must(sorted(set(full)|set(dropped))==[k['id'] for k in plan],'all cases')
    must(set(full)=={p.name for p in (out/'anonimi').iterdir()}, 'anonymous folders')
    opened = set()
    def raw(url):
        b = (cache/digest(url.encode())).read_bytes()
        must(sources[url]=={'bytes':len(b),'sha256':digest(b)}, 'public object hash')
        opened.add(url)
        return b

    seen = set()
    history = sum(len(s['old_ct']) for s in settings.values())
    must(history==88, 'old block count')
    for name,q in settings.items():
        cuts = [d for d in plan if d['name']==name]
        must(len(cuts)==6 and sum(d['sign'] for d in cuts)==0, 'planned balance')
        limits = np.array(q['shape'])
        cap = int((2*limits[0])//3)-128
        must(q['guard']==cap, 'reserve')
        meta = json.loads(raw(q['volume']+'0/.zarray'))
        must(meta['shape']==q['shape'] and meta['chunks']==[128]*3 and meta['order']=='C'
             and meta['dtype']=='|u1' and meta['compressor'] is None and meta['dimension_separator']=='/',
             'native array layout')
        line = parse_axis(raw(q['axis']+'|0-'+str(q['axis_end'])), cap)
        previous = [(old['col'],old['mid'][::-1]) for old in q['old_hx']]
        for band in q['strips']:
            start = band['row']
            pool = [d for d in cuts if d['band']==start]
            must(len(pool)==2*band['per_sign'] and sum(d['sign'] for d in pool)==0, 'strip balance')
            h,w = q['grid_shape']
            source = {}
            for key in ('z','x','y','nx','ny','nz'):
                url = q['mesh']+key+'.tif'
                hdr = raw(url+'|0-271')
                off = int.from_bytes(hdr[4:8],'little')
                ntags = int.from_bytes(hdr[off:off+2],'little')
                tags = {t:v for t,kind,n,v in struct.iter_unpack('<HHII',hdr[off+2:off+2+ntags*12])}
                must(hdr[:4]==b'II*\0' and tags[256]==w and tags[257]==h and tags[258]==32
                     and tags[259]==1 and tags[339]==3 and tags[279]==4*h*w and tags[278]==h and tags[277]==1,'TIFF source')
                begin = tags[273]+4*w*start
                buf = raw(url+f'|{begin}-{begin+36*w-1}')
                source[key] = np.frombuffer(buf,dtype='<f4').reshape(9,w)
                if key=='z':
                    must((source[key][np.isfinite(source[key])]<cap).all(),'strip above guard')
            for d in pool:
                label = d['id']
                item = full.get(label,dropped.get(label))
                must(item['sample']==name and item['volume']==q['vid'] and item['segment']==q['segment']
                     and item['strip']==f'{name}-{start:04d}', 'identity')
                for col,centre in previous:
                    must(abs(d['col']-col)>=128 and length(np.subtract(d['center'],centre))>=600,
                         'distance to new/old mesh')
                previous.append((d['col'],d['center']))
                a,b = d['row']-start,d['col']
                def mesh(prefix):
                    return np.dstack([source[prefix+k][a:a+8,b:b+8] for k in 'xyz']).astype('f8')
                g,archived = mesh(''),mesh('n')
                votes,measure = geometry(g,archived,line,limits,d)
                start3,end3 = np.array(d['lo']),np.array(d['hi'])
                first = (start3//128)*128
                must((end3-start3==224).all() and (end3<=first+256).all() and
                     (first>=0).all() and (first+256<=limits).all() and first[0]+256<=cap, 'CT bounds')
                blocks = {}
                for idx in product(range(2),repeat=3):
                    ori = first + 128*np.array(idx)
                    key = q['volume']+'0/'+'/'.join(str(v) for v in ori//128)
                    must(key not in seen and ori.tolist() not in q['old_ct'], 'CT disjointness')
                    seen.add(key)
                    blocks[idx] = key
                if label in missing:
                    must(label in dropped and item['reasons']==['HTTP 404'] and item['missing']==missing[label]
                         and item['missing']['key'] in blocks.values() and item['missing']['status']==404,
                         'missing CT')
                    continue
                def chunk(z,y,x):
                    return np.frombuffer(raw(blocks[z,y,x]),dtype='u1').reshape(128,128,128)
                block = np.block([[[chunk(z,y,x) for x in range(2)] for y in range(2)] for z in range(2)])
                ct = block[tuple(slice(v,v+224) for v in start3-first)]
                uniform = any(np.ptp(ct[tuple(slice(k,k+128) for k in pos-start3)])==0 for pos in votes)
                if uniform:
                    must(label in dropped and item['reasons']==['constant voting CT'], 'uniform vote')
                    continue
                must(label in full and not item['reasons'],'valid accepted')
                folder = out/'anonimi'/label
                file = np.load(folder/'ct.npy',allow_pickle=False)
                must(file.dtype==np.uint8 and file.flags.c_contiguous and np.array_equal(file,ct)
                     and digest(file.tobytes())==item['ct_sha256'], 'CT equality')
                must(item['ct_origin_zyx']==d['lo'] and item['mesh_row_col']==[d['row'],b]
                     and item['pitch_um']==q['pitch'] and item['axis_source']==q['axis']
                     and item['archive_source']==q['mesh'] and item['ct_source']==q['volume'],'provenance')
                planes=[]
                for c in 'xyz':
                    with Image.open(folder/'mesh'/(c+'.tif')) as im:
                        must(im.mode=='F' and im.size==(8,8) and im.n_frames==1, 'coordinate TIFF')
                        planes.append(np.array(im))
                local = np.dstack(planes).astype('<f4')
                must(np.array_equal(local.astype('f8')+start3[::-1],g)
                     and digest(local.tobytes())==item['mesh_sha256'],'mesh equality')
                must(load(folder/'mesh/meta.json')=={'bbox':[local.min((0,1)).tolist(),local.max((0,1)).tolist()],
                     'uuid':label,'type':'seg','format':'tifxyz','scale':[1/16,1/16]}, 'mesh metadata')
                for k,v in measure.items():
                    if v is None or isinstance(v,str):
                        must(v==item[k],k)
                    else:
                        eps = 5.2e-6 if k=='min_radius' else 5.2e-11
                        must(abs(v-item[k])<eps,k)
                del file,ct,block
    must(len(seen)==144 and opened==set(sources),'complete coverage')
    print('Independent audit passed for every planned position and the full source inventory.')

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--cache',type=Path,default=HERE/'cache')
    arg=parser.parse_args()
    audit(arg.out,arg.cache)
