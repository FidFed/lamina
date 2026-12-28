"""Blind comparison on real native grids, no reference or label input."""
from pathlib import Path
import sys,json,hashlib,os,argparse,time,ctypes
D=Path(__file__).resolve().parent
LAB=D.parent
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS'):os.environ[var]='1'
import numpy as np
sys.path.insert(0,str(D/'method'))
import local_order as baseline
import orient_mesh as volume
import render_patch as renderer

KEYS=['base','edge']
def require(ok,where):
    if not ok:raise ValueError(where)
def encode(d):return (json.dumps(d,allow_nan=False,indent=2,ensure_ascii=False)+'\n').encode()
def save(p,d):
    with p.open('xb') as f:f.write(encode(d))
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def read(p):return json.loads(p.read_bytes())
def check(frozen):
    info=read(frozen)
    for k,h in info['frozen'].items():require(digest(D/k)==h,k)
    return info
def get(path):
    x=np.load(path/'ct.npy',allow_pickle=False)
    grid=volume.read_xyz(path/'mesh')
    pitch=renderer.spacing(path/'mesh',None)
    require(x.ndim==3 and 128<=min(x.shape)<=max(x.shape)<=512 and x.dtype==np.uint8,'data')
    require(grid.shape==(6,6,3) and np.isfinite(grid).all() and np.min(grid)>=0 and pitch==20,'mesh')
    return x,grid,pitch
def run_area(source,dest):
    start=time.monotonic()
    x,grid,pitch=get(source)
    entry={'id':source.name,'ct_sha256':sha(x.tobytes()),'shape_zyx':list(x.shape),
           'mesh_sha256':sha(grid.astype('<f4').tobytes())}
    sp=np.ones(3);org=np.zeros(3)
    # Mirror only reorders exactly the same nine cells. The primary method
    # sees all of them before this separate equivariance check.
    edge_cache={}
    for name,predict in [('base',baseline.estimate),('edge',volume.edge_predict)]:
        try:
            if name=='base':
                rep=volume.recommend(x,grid,predict,sp=sp,org=org)
            else:
                rep,stack=renderer.render(x,grid,predict,sp,org,pitch)
                rep['method']='edge'
                if stack is not None:
                    require(stack.shape==(17,100,100) and stack.dtype==np.uint8,'stack')
                    renderer.export(dest,rep,stack)
                    require(len(list(dest.glob('*.tif')))==17,'TIFFs')
                    rep=read(dest/'order.json')
                    rep['pixel_sha256']=sha(stack.tobytes())
                else:require(not dest.exists() and rep['decision']=='abstain','spurious output')
            entry[name]=rep
        except (ValueError,RuntimeError,IOError,ArithmeticError) as err:
            entry[name]=dict(decision='error',reason=type(err).__name__+': '+str(err))
    if entry['edge']['decision']!='error':
        rep=entry['edge']
        for s in rep['samples']:
            if 'local_normal_xyz' not in s:continue
            val=s['score']
            edge_cache[s['ct_sha256']]=dict(score=val,normal_zyx=s['local_normal_xyz'][::-1],
                ambiguous=abs(val)<.001,near_vertical_axis=s['near_vertical_axis'])
        # Recompute directly with the unmodified edge function for this separate check.
        try:
            rev=volume.recommend(x,grid[:,::-1].copy(),volume.edge_predict,sp=sp,org=org)
            for s in rev['samples']:
                if 'local_normal_xyz' in s:
                    saved=edge_cache[s['ct_sha256']]
                    require(saved['score']==s['score'] and saved['normal_zyx']==s['local_normal_xyz'][::-1],'reflected strength')
            entry['reversed_columns']=rev
        except (KeyError,ValueError,RuntimeError,IOError,ArithmeticError) as err:
            entry['reversed_columns']=dict(decision='error',reason=type(err).__name__)
    print(source.name,*(entry.get(k,{}).get('decision','-') for k in ['base','edge','reversed_columns']),round(time.monotonic()-start,2),flush=True)
    return entry
def main():
    if sys.platform=='win32':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x40)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('anonymous',type=Path)
    ap.add_argument('new_output',type=Path)
    args=ap.parse_args()
    f=D/'frozen.json'
    fixed=check(f)
    folders=sorted(t for t in args.anonymous.iterdir() if t.is_dir())
    require(0<len(folders)<=fixed['planned'],'case count')
    require(all(t.name==f'{int(t.name):03d}' and 1<=int(t.name)<=fixed['planned'] for t in folders),'ids')
    args.new_output.mkdir()
    entries=[]
    for src in folders:
        entries.append(run_area(src,args.new_output/src.name))
        save(args.new_output/(src.name+'.json'),entries[-1])
    require(len({e['ct_sha256'] for e in entries})==len(entries),'repeated area')
    out=args.new_output/'decisions.json'
    save(out,dict(method=digest(f),areas=entries))
    print(len(entries),'areas sha256',digest(out),flush=True)
if __name__=='__main__':main()
