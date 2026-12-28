"""Choose on anonymised CT cubes before reading any reference. Standard library + NumPy."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
HOME=Path(__file__).resolve().parent
LAB=HOME.parent
FILES={'guard.py':'338609b53fc84beaef483df275ab9c74793702c609abf06f6a45ac4d3023b36b',
       'PIANO.md':'4fe5276a7dfbda8f8a8d820176d32fcd16d1c990184c075714a7f325dbf14815',
       'local_order.py':'f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987'}
SEL='c4c133d570206d53ac5d92feee24b5023406f249cdbfb3102aef464fb673f34f'
def sha(x):return hashlib.sha256(x).hexdigest()
def require(ok,where):
    if not ok:raise ValueError(where)
def linked():
    paths={}
    for name,want in FILES.items():
        p=next(x for x in (LAB/'rettifica'/name,LAB/'entry'/name,LAB/name,HOME/name) if x.is_file())
        require(sha(p.read_bytes())==want,str(p))
        paths[name]=p
    sys.path.insert(0,str(paths['local_order.py'].parent))
    sys.path.insert(0,str(paths['guard.py'].parent))
    import guard,local_order
    require(Path(guard.__file__).resolve()==paths['guard.py'],'module')
    require(Path(local_order.__file__).resolve()==paths['local_order.py'],'module')
    return guard,local_order
def run():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('anon',type=Path)
    cli.add_argument('predictions',type=Path)
    cli.add_argument('--check-every',action='store_true',help='Also rerun the original fine estimator separately on each cube')
    a=cli.parse_args()
    require(not a.predictions.exists(),'Use a new predictions filename')
    guard,fine=linked()
    result={}
    files=list(sorted(a.anon.glob('*.npy')))
    require(0<len(files)<=80,'missing or duplicate files')
    for f in files:
        require(f.stem.isdigit() and 1<=int(f.stem)<=80 and f.stem==f'{int(f.stem):03}',f.name)
        x=np.load(f,allow_pickle=False)
        require(x.dtype==np.uint8 and x.shape==(128,128,128),f.name)
        x=np.ascontiguousarray(x)
        row=guard.estimate(x)
        if a.check_every or len(result)%8==0:
            baseline=fine.estimate(x)
            require(row['base_ambiguous']==baseline['ambiguous'] and row['near_vertical_axis']==baseline['near_vertical_axis'] and row['normal_zyx']==baseline['normal_zyx'] and baseline['score']==row['score'],'fine estimate mismatch')
        require(not row['base_ambiguous'] or row['ambiguous'],'decision expanded')
        result[f.stem]=dict(sha256=sha(x.tobytes()),**row)
    require(len({x['sha256'] for x in result.values()})==len(result),'duplicate CT')
    report=dict(method=FILES,selection=SEL,checked_every=a.check_every,items=result)
    with a.predictions.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(report,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(len(result),'anonymous crops',sha(a.predictions.read_bytes()))
if __name__=='__main__':run()
