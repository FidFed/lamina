"""Deterministic calibration controls. This program never opens a real CT file."""
from pathlib import Path
import hashlib
import json
import os
for v in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[v]='1'
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
SHAPE=(128,)*3
Z,Y,X=np.ogrid[:128,:128,:128]

def digest(x):
    return hashlib.sha256(x).hexdigest()

def reference(x):
    # Independent NumPy implementation for comparison with the JS quality index.
    v=x.astype('f')
    for axis in range(3):
        v=.25*(2*v+np.roll(v,-1,axis)+np.roll(v,1,axis))
    g=np.stack([(np.roll(v,-1,i)-np.roll(v,1,i))[4:124:2,4:124:2,4:124:2] for i in range(3)])
    g=g.astype('d').reshape(3,-1)
    w=np.linalg.eigvalsh(g@g.T)
    if w.sum()==0: return 0.
    return float((w[-1]-w[-2])/w.sum())

def vox(x):
    return np.ascontiguousarray(np.broadcast_to(np.clip(np.rint(x),0,255).astype('u1'),SHAPE))

def random_field(rng,sz,sy,sx):
    spec=np.fft.rfftn(rng.standard_normal(SHAPE,dtype=np.float32))
    for k,s in enumerate((sz,sy,sx)):
        f=np.fft.rfftfreq(128) if k==2 else np.fft.fftfreq(128)
        h=np.exp(-(2*np.pi*s*f)**2/2).astype('f')
        spec*=h.reshape(tuple(-1 if i==k else 1 for i in range(3)))
    v=np.fft.irfftn(spec,s=SHAPE,axes=(0,1,2))
    return vox(128+18*v/v.std())

def controls():
    for seed in range(64):
        yield 'uniform_noise',seed,np.random.default_rng(seed).integers(0,256,SHAPE,dtype='u1')
    for seed in range(8):
        rng=np.random.default_rng(1000+seed)
        yield 'normal_noise',seed,vox(128+18*rng.standard_normal(SHAPE,dtype='f'))
        yield 'binary_noise',seed,rng.integers(0,2,SHAPE,dtype='u1')*255
        yield 'sparse_noise',seed,vox(180*(rng.random(SHAPE,dtype='f')<.001))
        for sig in (1,3,6):
            yield 'blur_'+str(sig),seed,random_field(rng,sig,sig,sig)
        # Stress case outside isotropy. Smoothing in XY leaves a Z preference.
        yield 'anisotropic_blur',seed,random_field(rng,.25,1.4,1.4)
    for seed in range(4):
        rng=np.random.default_rng(500+seed)
        n=rng.standard_normal(SHAPE,dtype='f')
        t=2*np.pi*(X+.28*Y-.18*Z+.0015*(Y-63.5)**2)/24
        fibres=18*np.sin(Y*.731)*(1+np.cos(t))+17*np.sin(Z*.804)*(1-np.cos(t))
        yield 'fibrous_sheet',seed,vox(128+56*np.sin(t)+fibres+7*n)
        yield 'fibreless_sheet',seed,vox(128+56*np.sin(t)+7*n)
        for amp in (4,8,12,16,24):
            yield 'noisy_sheet_'+str(amp),seed,vox(128+amp*np.sin(t)+18*n)
    yield 'constant',0,vox(np.asarray(61))
    yield 'ramp',0,vox(Z)
    yield 'symmetric_axes',0,vox(100+30*np.sin(X*np.pi/8)+30*np.sin(Y*np.pi/8))
    # A true direction of variation exists in each of these, even without papyrus.
    yield 'intensity_step',0,vox(30+150*(Y>64))
    yield 'periodic_alias',0,vox(50+150*(X%2))

def check():
    engine=subprocess.Popen(['node',str(HERE/'probe.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    rows=[]
    try:
        for cls,seed,x in controls():
            assert x.shape==SHAPE and x.dtype==np.uint8
            buf=x.tobytes()
            engine.stdin.write(buf)
            engine.stdin.flush()
            q=json.loads(engine.stdout.readline())
            expected=reference(x)
            err=abs(q['gap']-expected)
            assert err < 1e-12,(cls,seed,err)
            assert q['low_structure']==(q['gap']<.10)
            rows.append(dict(kind=cls,seed=seed,sha256=digest(buf),diff=err,**q))
            if cls=='uniform_noise' and seed==42:
                print('Seed 42',rows[-1],flush=True)
    finally:
        engine.stdin.close()
        if engine.wait(timeout=15):
            raise RuntimeError('Node probe failed')
    groups={}
    for name in dict.fromkeys(q['kind'] for q in rows):
        a=[q for q in rows if q['kind']==name]
        n=sum(q['ambiguous'] is False for q in a)
        u=sum(q['ambiguous'] is False and q['low_structure'] for q in a)
        gaps=[q['gap'] for q in a]
        groups[name]=dict(count=len(a),minimum=min(gaps),maximum=max(gaps),
                          warnings=sum(q['low_structure'] for q in a),strong=n,warned_strong=u)
        print(name,groups[name])
    data=dict(threshold=.1,code_sha256=digest((HERE/'structure.js').read_bytes()),
              numpy=np.__version__,max_abs_diff=max(q['diff'] for q in rows),groups=groups,items=rows)
    if len(sys.argv)>1:
        with open(sys.argv[1],'x',encoding='utf-8') as f: json.dump(data,f,indent=2,allow_nan=False)
    return data

if __name__=='__main__': check()
