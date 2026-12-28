"""Estimate the positive slice direction of one papyrus patch using NumPy.
The input is one uint8 (128,128,128) CT crop in ZYX order. No I/O, no
model weights. This module has no surface, label, centreline or origin input.
"""
from functools import lru_cache
import numpy as np

def _basis(x):
    y=x.astype('f')
    for axis in range(3):y=(np.roll(y,-1,axis)+np.roll(y,1,axis)+2*y)*.25
    g=np.stack([np.roll(y,-1,i)-np.roll(y,1,i) for i in range(3)])
    h=g[:,4:-4:2,4:-4:2,4:-4:2].reshape(3,-1).astype('d')
    values,Q=np.linalg.eigh(h@h.T)
    n=Q[:,-1]
    n*=np.sign(-n[np.argmax(abs(n))])
    first=np.eye(3)[0 if abs(n[0])<.9 else 2]
    u=first-n*(first@n)
    u/=np.linalg.norm(u)
    frame=np.stack((n,u,np.cross(n,u))).astype('f')
    g[:,:2]=g[:,-2:]=g[:,:,:2]=g[:,:,-2:]=g[:,:,:,:2]=g[:,:,:,-2:]=0.
    ten=np.empty((32,32,32,6),'f')
    for i,(a,b) in enumerate(((0,0),(0,1),(0,2),(1,1),(1,2),(2,2))):
        ten[...,i]=(g[a]*g[b]).reshape(32,4,32,4,32,4).mean(axis=(1,3,5))
    return frame,ten,values

def _linear(y,x,axis):
    # Interpolate precomputed coordinates along one dimension.
    p=np.asarray(x,'f').clip(0,y.shape[axis]-1)
    j=np.minimum(p.astype('i'),y.shape[axis]-2)
    a=p-j.astype('f')
    shape=[1]*y.ndim
    shape[axis]=len(p)
    u=a.reshape(shape)
    return (1-u)*np.take(y,j,axis=axis)+u*np.take(y,j+1,axis=axis)

def _sample(a,coords):
    # Trilinear interpolation. The volume is always cubic and the same
    # stencil also supports the six independent entries of a tensor.
    s=a.shape[0]
    idx=[];ws=[]
    for p in coords:
        p=p.clip(0,s-1)
        j=np.minimum(p.astype('i'),s-2)
        t=p-j.astype('f')
        idx.append(j);ws.append(t if a.ndim==3 else t[...,None])
    v=(idx[0]*s+idx[1])*s+idx[2]
    flat=a.reshape((-1,)+a.shape[3:])
    def interp(row):return (1-ws[2])*flat[row]+ws[2]*flat[row+1]
    def layer(start):return (1-ws[1])*interp(start)+ws[1]*interp(start+s)
    return (1-ws[0])*layer(v)+ws[0]*layer(v+s*s)

@lru_cache(maxsize=1)
def _constants():
    k=np.arange(32)
    eig=2.-2.*np.cos(k*np.pi/32)
    basis=np.sqrt(np.where(k,2.,1.)/32)*np.cos((k[:,None]+.5)*(k[None,:]*np.pi/32))
    den=.08*eig[:,None,None]+eig[None,:,None]+eig[None,None,:]+.002
    x=np.arange(32,dtype='f')*4-62
    grid=np.stack(np.meshgrid(x,x,x,indexing='ij'),axis=-1)
    return grid,basis,den

def _surface(frame,ten):
    grid,B,den=_constants()
    field=_sample(ten,np.moveaxis((grid@frame+62)*.25,-1,0))
    for _ in range(2):
        for axis in range(3):
            y=np.moveaxis(field,axis,0)
            z=y.copy()
            z[1:]+=y[:-1]
            z[:-1]+=y[1:]
            z[1:-1]/=3
            z[0]*=.5
            z[-1]*=.5
            field=np.moveaxis(z,0,axis)
    n=frame[0]
    # Matrix-vector product of the smoothed structure tensor with the
    # estimated normal. The tilt is regularised in weakly anisotropic areas.
    a,b,c,d,e,h=np.moveaxis(field,-1,0)
    v=np.stack((a*n[0]+b*n[1]+c*n[2],b*n[0]+d*n[1]+e*n[2],c*n[0]+e*n[1]+h*n[2]),-1)
    response=v@n
    contrast=1.5*response-.5*(a+d+h)
    scale=-np.clip((contrast/(response+1)-.15)*3.,0.,1.)/np.maximum(contrast,10.)
    tilt=(v@frame[1:].T)*scale[...,None]
    tilt/=np.maximum(np.linalg.norm(tilt,axis=-1,keepdims=True)/.65,1.)
    rhs=np.zeros((32,)*3,'d')
    for axis in (1,2):
        s=np.moveaxis(tilt[...,axis-1],axis,0)
        t=(s[1:]+s[:-1])*2
        y=np.moveaxis(rhs,axis,0)
        y[:-1]-=t
        y[1:]+=t
    def transform(q,mat):
        for axis in range(3):
            q=np.moveaxis(np.moveaxis(q,axis,-1)@mat,-1,axis)
        return q
    return transform(transform(rhs,B)/den,B.T).astype('f')*.65

def _view(x,f,surface):
    side=np.arange(96,dtype='f')-47.5
    k=(side+62)*.25
    s=_linear(_linear(surface,k,2),k,1).reshape(32,-1)
    t=np.arange(s.shape[1],dtype='i')[None,:]
    u,v=side[None,:,None],side[None,None,:]
    view=np.empty((129,96,96),'f')
    for start in range(0,129,24):
        end=min(start+24,129)
        w=np.arange(start-64,end-64,dtype='f')[:,None]
        z=w
        for _ in range(4):
            q=((z+62)*.25).clip(0,31)
            j=np.minimum(q.astype('i'),30)
            h=q-j.astype('f')
            z=w+((1-h)*s[j,t]+h*s[j+1,t])
        z=z.reshape((-1,96,96))
        def axis(i):
            r=np.abs(f[0,i]*z+f[1,i]*u+f[2,i]*v+63.5)
            if r.max()>=254:r%=254.
            return np.minimum(r,254-r)
        view[start:end]=_sample(x,[axis(j) for j in range(3)])
    return view

def _statistic(v):
    mu,sd=np.mean(v,dtype='d'),max(float(np.std(v,dtype='d')),1.e-5)
    v=((v-mu)/sd).clip(-3,3).astype('f')
    def edge(axis,h):
        slices=[slice(16,113,2),slice(10,86,2),slice(10,86,2)]
        a=slices[axis]
        def shifted(i):
            slices[axis]=slice(a.start+i,a.stop+i,2)
            return v[tuple(slices)]
        return shifted(h)-shifted(-h)
    gw,gu,gv=(edge(i,1)**2 for i in range(3))
    return float(np.mean((gv-gu)/(.25+gu+gv+gw)*edge(0,3),dtype='d'))

def estimate(x):
    x=np.asarray(x)
    if x.shape!=(128,128,128) or x.dtype!=np.uint8:raise ValueError('Expected exactly one uint8 128x128x128 crop in ZYX order')
    if x.min()==x.max():raise ValueError('A constant crop has no identifiable direction')
    frame,ten,_=_basis(x)
    value=_statistic(_view(x,frame,_surface(frame,ten)))
    return dict(normal_zyx=((1 if value>=0 else -1)*frame[0]).tolist(),score=value,
                ambiguous=abs(value)<.003,near_vertical_axis=bool(abs(frame[0,0])>.9))
