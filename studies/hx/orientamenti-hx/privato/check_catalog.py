"""Audit pinned public metadata. Network access only with --download."""
import argparse
from catalog import ROOT,HOST,REPO,REV,HF,metadata,load,check,sha,json

def main(folder, downloading):
    desc = load(ROOT / 'metadata.json')
    settings = load(ROOT / 'settings.json')
    seen = set()
    def get(name):
        suffix = '/datasets/'+REPO+'/raw/'+REV+'/'+name
        key = 'https://'+HOST+suffix
        seen.add(key)
        b = metadata(HOST,suffix) if downloading else (folder/sha((HOST+suffix).encode())).read_bytes()
        check(desc[key]==dict(bytes=len(b),sha256=sha(b)),'catalog hash')
        return b
    check(b'license: cc-by-nc-4.0' in get('README.md'),'licence')
    for name,q in settings.items():
        prefix = 'old/'+name+'/'+q['segment']+'/'
        a = json.loads(get(prefix+'segment.json'))
        b = json.loads(get(prefix+'tifxyz/meta.json'))
        p = a['provenance']
        check(q['mesh']==HF+prefix+'tifxyz/' and a['sample']==b['sample']==name and
              a['id']==b['name']==q['segment'] and a['volume_id']==b['volume_id']==q['vid'],
              'same scan and sheet')
        check(q['shape']==a['volume_shape_zyx'] and q['pitch']==a['voxel_um'] and
              q['volume']==a['volume_url']+'/' and p['umbilicus']=='published: '+q['axis'],'volume and axis')
        check(a['step_vox']==16 and b['scale']==[1/16,1/16] and b['format']=='tifxyz'
              and q['grid_shape']==[(k-1)//16+1 for k in a['render_shape']],'scale and shape')
        check(p['herculex_commit']=='eace0b23ac4e9f95d10d185f08be743f0d0af961' and
              p['herculex_repo']=='https://github.com/adambetka2/HerculeX' and
              a['normals_towards']=='umbilicus' and a['kind']==b['kind']=='winding'
              and a['method']=='herculex' and q['pieces']==p['pieces']
              and q['mosaics']==p['mosaics'],'declared provenance')
    check(seen==set(desc),'catalog inventory')
    print('Seven pinned public metadata files verified.')

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    both=args.add_mutually_exclusive_group()
    both.add_argument('--download',action='store_true')
    both.add_argument('--meta',type=type(ROOT),default=ROOT/'meta')
    opts=args.parse_args()
    main(opts.meta,opts.download)
