"""Density, edge energy and curvature vote for one papyrus scroll CT cube.

The input is a (128,128,128) uint8 ndarray, ZYX with X fastest.
No source, identifier, label, mesh or geometry is read by estimate().
"""
from pathlib import Path
import sys
if __name__ == '__main__':
    import os
    for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        os.environ[key]='1'
import numpy as np

HERE=Path(__file__).resolve().parent
for loc in (HERE,HERE.parent,HERE.parent/'entry'):
    if (loc/'local_order.py').is_file():
        sys.path.insert(0,str(loc))
        break
import local_order as base

THRESHOLD=0.001

def gradients(v):
    """Two first-derivative votes and one directional second-derivative vote."""
    z=slice(16,112)
    mid=slice(12,84,2)
    def depth(h):
        return v[16+h:112+h,mid,mid]
    forward=depth(3)-depth(1)
    backward=depth(-1)-depth(-3)
    difference=backward**2-forward**2
    scores=[]
    for h in (1,2):
        a,b=slice(12+h,84+h,2),slice(12-h,84-h,2)
        gu=(v[z,a,mid]-v[z,b,mid])**2
        gv=(v[z,mid,a]-v[z,mid,b])**2
        gw=(depth(h)-depth(-h))**2
        texture=(gv-gu)/(.25+gu+gv+gw)
        scores.append(float(np.mean(texture*difference,dtype=np.float64)))
    # a and b are centred offsets of two at the end of the loop.
    center=2*depth(0)
    cu=v[z,a,mid]+v[z,b,mid]-center
    cv=v[z,mid,a]+v[z,mid,b]-center
    cw=depth(2)+depth(-2)-center
    mixed=(v[z,a,a]-v[z,a,b]-v[z,b,a]+v[z,b,b])*.25
    directional=(cv*cv-cu*cu)/(.25+cu*cu+cv*cv+cw*cw+2*mixed*mixed)
    curvature=float(np.mean(directional*(depth(4)-depth(-4)),dtype=np.float64))
    return scores[0],scores[1],curvature

def responses(x):
    x=np.asarray(x)
    if x.shape!=(128,128,128) or x.dtype!=np.uint8:
        raise ValueError('Expected one 128x128x128 uint8 CT block in ZYX order')
    if x.min()==x.max():
        raise ValueError('A constant crop has no identifiable direction')
    frame,ten,_=base._basis(x)
    view=base._view(x,frame,base._surface(frame,ten))
    density=base._statistic(view)
    mean=np.mean(view,dtype=np.float64)
    sd=max(float(np.std(view,dtype=np.float64)),1.e-5)
    v=((view-mean)/sd).clip(-3,3).astype(np.float32)
    return frame[0],density,*gradients(v)

def estimate(cube):
    """Estimate increasing depth in ZYX. Confidence is a margin, not a probability."""
    n,density,edge1,edge2,curvature=responses(cube)
    score=(density+edge1+edge2+.25*curvature)/3.25
    normal=n.astype(np.float64)
    normal*=(-1. if score<0 else 1.)/np.linalg.norm(normal)
    return dict(normal_zyx=normal.tolist(),confidence=abs(score),abstain=abs(score)<THRESHOLD,
                near_vertical_axis=bool(abs(n[0])>.9),score=score,density=density,
                edge_1=edge1,edge_2=edge2,curvature=curvature)

if __name__=='__main__':
    import argparse,json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stdin',action='store_true',required=True)
    parser.parse_args()
    buf=sys.stdin.buffer.read(128**3+1)
    if len(buf)!=128**3:
        parser.error('Expected exactly 2097152 bytes')
    try:
        result=estimate(np.frombuffer(buf,np.uint8).reshape((128,)*3))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result,allow_nan=False))
