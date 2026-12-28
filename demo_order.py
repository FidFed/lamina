"""Tiny offline drill: build two opposite tifxyz patches and a uniform CT control.
No network, no arguments, no checkpoint and no real scrolls. A temporary folder
contains all test data and is automatically removed on exit.
"""
from pathlib import Path
import tempfile,json,hashlib
import zarr
import numpy as np
from PIL import Image
from orient_mesh import run

def sample_grid():
    z,y,x=np.ogrid[:192,:192,:192]
    wave=np.sin(x*np.pi/12)
    raw=120+55*wave+14*(1+np.cos(x*np.pi/12))*np.sin(z*np.pi/4)+14*(1-np.cos(x*np.pi/12))*np.sin(y*np.pi/4)
    r,c=np.indices((9,9))
    return raw.astype('u1'),np.stack((np.full(r.shape,95.5),64+8*c,64+8*r),axis=-1).astype('f')

def audit(native=None):
    raw,g=sample_grid()
    outcome=[]
    with tempfile.TemporaryDirectory() as loc:
        root=Path(loc)
        for tag,scan,xyz,expected in [('first',raw,g,'reverse'),('mirrored',raw,g[:,::-1],'keep'),
                           ('blank',np.full_like(raw,70),g,'abstain')]:
            volume=root/(tag+'.zarr')
            grid=root/(tag+'.tifxyz')
            grid.mkdir()
            zarr.open_array(str(volume),mode='w-',shape=scan.shape,chunks=(96,96,96),dtype='u1',zarr_format=2)[:]=scan
            for k,name in enumerate('xyz'):Image.fromarray(xyz[...,k]).save(grid/(name+'.tif'))
            report=root/(tag+'.json')
            argv=[str(volume),str(grid),str(report),'--um','9.362']
            if native:argv+=['--native',str(native)]
            run(argv)
            x=json.loads(report.read_bytes())
            assert x['decision']==expected and x['add_flip_normals']=={'keep':False,'reverse':True,'abstain':None}[expected]
            assert np.array_equal(scan,zarr.open_array(str(volume),mode='r')[:])
            original=hashlib.sha256(report.read_bytes()).digest()
            try:run(argv)
            except ValueError:pass
            else:raise AssertionError('Refusing to overwrite is mandatory')
            assert hashlib.sha256(report.read_bytes()).digest()==original
            outcome.append(x['decision'])
    print('Offline check passed. Layer order decisions:',', '.join(outcome))
    return outcome
if __name__=='__main__':audit()
