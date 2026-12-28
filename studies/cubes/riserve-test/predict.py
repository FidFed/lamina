"""Frozen single-crop predictions. Takes anonymous uint8 files and no reference key."""
from pathlib import Path
import numpy as np
import os,json,hashlib,sys,importlib,math,argparse,ctypes
D=Path(__file__).resolve().parent
LAB=D.parent
BASE='f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987'
def require(ok,where):
    if not ok:raise ValueError(where)
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(p):return sha(p.read_bytes())
def read(p):return json.loads(p.read_bytes())
def save(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write('\n')
def sources(fixed):
    for name,value in fixed['sources'].items():
        require(digest(LAB/name)==value,name)
    require(fixed['sources']['entry/local_order.py']==BASE and
            'riserve-test/predict.py' in fixed['sources'] and 'riserve-test/OBIETTIVO.md' in fixed['sources'],'not frozen')
    return fixed
def check(out):
    n=np.asarray(out['normal_zyx'])
    require(n.shape==(3,) and abs(n@n-1.)<2e-5,'normal')
    require(math.isfinite(out['confidence']) and out['confidence']>=0.,'confidence')
    for k in ('abstain','near_vertical_axis'):require(type(out[k]) is bool,k)
    return out
def load_methods(fixed):
    src=LAB/fixed['challenger']
    sys.path[0:0]=[str(LAB/'entry'),str(src.parent)]
    import local_order
    alt=importlib.import_module(src.stem)
    require(Path(local_order.__file__).resolve()==LAB/'entry'/'local_order.py','primary implementation')
    require(Path(alt.__file__).resolve()==src.resolve(),'challenger implementation')
    require(fixed['challenger'] in fixed['sources'],'unlisted challenger')
    def vote(x):
        a=local_order.estimate(x.copy())
        a.update(confidence=abs(a['score']),abstain=bool(a['ambiguous']))
        b=alt.estimate(x.copy())
        return {'base':check(a),'candidate':check(b)}
    return vote
def run(anon,target,frozen):
    if sys.platform=='win32':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x40)
    require(not target.exists(),'new filename required')
    fixed=sources(read(frozen))
    vote=load_methods(fixed)
    files=sorted(anon.glob('*.npy'))
    require(0<len(files)<=100,'no inputs or too many')
    items={}
    for file in files:
        idx=file.stem
        require(idx.isdigit() and 1<=int(idx)<=100 and idx==f'{int(idx):03d}',file.name)
        x=np.load(file,allow_pickle=False)
        require(x.shape==(128,128,128) and x.dtype==np.uint8,'crop format')
        x=np.ascontiguousarray(x)
        items[idx]={'sha256':sha(x.tobytes()),**vote(x)}
    require(len(items)==len({i['sha256'] for i in items.values()}),'duplicates')
    save(target,{'protocol':digest(frozen),'items':items})
    print('anonymous inputs',len(items),'sha256',digest(target))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('anon',type=Path)
    cli.add_argument('target',type=Path)
    cli.add_argument('--protocol',type=Path,default=D/'frozen.json')
    args=cli.parse_args()
    run(args.anon,args.target,args.protocol)
