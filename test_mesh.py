"""Self-contained checks for orientation voting and tifxyz geometry."""
from pathlib import Path
import tempfile,unittest
import numpy as np
from PIL import Image
from orient_mesh import run,recommend,geometry,rectangle,read_xyz,indices,ballot

def synthetic():
    r,c=np.mgrid[:10,:10].astype('d')
    return np.stack((90+c*4,90+r*4,90+0*r),axis=-1)

class Source:
    shape=(200,)*3
    def __init__(self):
        self.x=np.arange(128,dtype=np.uint8)[None,None,:]+np.zeros((128,128,128),dtype='u1')
    def __getitem__(self,slices):
        assert len(slices)==3 and all(s.stop-s.start==128 and 0<=s.start<s.stop<=200 for s in slices)
        return self.x

def guess(x):return dict(normal_zyx=[-1.,0.,0.],ambiguous=False,score=.02)
def trial(grid,fn=guess):return recommend(Source(),grid,fn,sp=np.array([9.]*3),org=np.arange(3))

class TestMesh(unittest.TestCase):
    def test_cells(self):
        grid=synthetic()
        self.assertEqual(indices(rectangle(grid)),[(i,j) for i in [2,4,6] for j in [2,4,6]])
        p,n=geometry(grid,2,4)
        np.testing.assert_array_equal(p,[90.,100.,108.])
        np.testing.assert_array_equal(n,[0,0,1.])
        with self.assertRaises(ValueError):rectangle(grid,[8,8,2,2])
        with self.assertRaises(ValueError):rectangle(grid*0-1)
        self.assertIsNone(geometry(grid*0,0,0))

    def test_padded(self):
        grid=synthetic()
        a=trial(grid)
        self.assertEqual(a['decision'],'reverse')
        self.assertTrue(a['add_flip_normals'])
        self.assertEqual(a['reverse'],9)
        self.assertEqual(a['samples'][0]['center_zyx_um'],[90.5*9,100.5*9+1,100.5*9+2])
        b=trial(np.pad(grid,((2,7),(5,12),(0,0)),constant_values=-1))
        self.assertEqual(a['decision'],b['decision'])
        self.assertEqual([x['origin_zyx'] for x in a['samples']],[x['origin_zyx'] for x in b['samples']])
        c=trial(grid[:,::-1])
        self.assertEqual(c['decision'],'keep')
        self.assertFalse(c['add_flip_normals'])

    def test_boundaries(self):
        for j,k,expected in [(4,0,'abstain'),(4,1,'reverse'),(1,4,'keep'),(5,2,'abstain'),(7,2,'abstain'),(8,1,'reverse')]:
            self.assertEqual(ballot((j,k))[0],expected)

    def test_repeated_and_weak(self):
        grid=synthetic()
        for g in (grid[:2,:2],grid/3,grid+180):
            self.assertIsNone(trial(g)['add_flip_normals'])
        for kw in [dict(ambiguous=True),dict(score=.002),dict(normal_zyx=[0.,0.,-1.])]:
            self.assertEqual(trial(grid,lambda x:{**guess(x),**kw})['decision'],'abstain')
        flat=Source();flat.x[:]=20
        self.assertEqual(recommend(flat,grid,guess,sp=9,org=0)['status'],'insufficient_votes')

    def test_format(self):
        with tempfile.TemporaryDirectory() as loc:
            path=Path(loc)
            grid=synthetic()
            for j,axis in enumerate('xyz'):
                Image.fromarray(grid[...,j].astype('f')).save(path/(axis+'.tif'))
            np.testing.assert_array_equal(grid,read_xyz(path))
            Image.fromarray(grid[...,0].astype('f')).save(path/'x.tiff')
            with self.assertRaises(ValueError):read_xyz(path)
            with self.assertRaises(ValueError):run([loc,loc,str(path/'output.json')])

if __name__=='__main__':unittest.main()
