"""Independent aggregate comparison with the original NumPy tensor eigenvalues."""
from pathlib import Path
import json
import os
for v in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[v]='1'
import sys
import numpy as np
from hashlib import sha256

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'evidence'/'entry'))
import local_order

def check(folder,expected):
    gaps=[]
    for path in folder.glob('*.npy'):
        x=np.load(path,allow_pickle=False)
        assert x.dtype==np.uint8 and x.shape==(128,128,128)
        eigen=local_order._basis(x)[2]
        gap=(eigen[2]-eigen[1])/eigen.sum() if eigen.sum()>0 else 0.
        gaps.append(float(gap))
    assert len(gaps)==expected['count']
    warnings=sum(q<.10 for q in gaps)
    assert warnings==expected['warnings']
    summary=dict(zip(('min','p05','median','p95','max'),map(float,np.quantile(gaps,[0,.05,.5,.95,1]))))
    err=max(abs(summary[k]-expected['gap'][k]) for k in summary)
    assert err<1e-12
    return dict(count=len(gaps),warnings=warnings,gap=summary,max_summary_difference=err)

if __name__=='__main__':
    expected=json.loads((HERE/'verified.json').read_text(encoding='utf-8'))
    out=dict(numpy=np.__version__,reference_sha256=sha256(Path(local_order.__file__).read_bytes()).hexdigest())
    for key,name in [('confirmation','conferma'),('additional','esterni')]:
        out[key]=check(HERE.parent/name/'anonimi',expected[key])
    print(json.dumps(out,indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],'x',encoding='utf-8') as fp:
            json.dump(out,fp,allow_nan=False,indent=2)
