"""Synthetic orientation and rejection controls, no files or network required."""
import unittest
from ricostruisci import evaluate,np
from source import keyCT
from select_holdout import support,coords,clear
from finestre import windows,field
class Fixtures:
    def __init__(self,layers,direction,flat=False):
        a=np.random.default_rng(42).integers(256,size=(128,)*3,dtype=np.uint8)
        m=.5*(layers-1);z=63+(m-int(m))
        b=np.arange(layers)-m
        t=a[(z+b*direction).astype(int)]
        if flat:t=np.full_like(t,127)
        self.ct=a; self.stack=np.roll(t,(-32,-32),axis=(1,2))
        self.used={'V/0/0/0/0':{'sha256':'synthetic'}}
        y,x=np.mgrid[0:17,0:17]
        self.grid=np.stack([np.full_like(x,z,dtype='d'),31.5+4*y,31.5+4*x],axis=-1).astype('f')
        seg=dict(scale=[.25,.25],render=[layers,128,128],stack='S/',sep='/',geom='G/')
        self.q=dict(segs={'a':seg},level=0,volume='V/',vid='sample',
                    shape_0=[1024]*3,safe_z0=500,spacing_um=9.,old_ct_objects=[])
        seg['old_stack_objects']=[]
        self.r=dict(id='001',name='synthetic',origin=[0,0,0],yx=[0,0],side=64,
                    sid='a',margin_milli=32000,control_zyx=None)
    def obj(self,key):
        x=self.stack if key[0]=='S' else self.ct
        return dict(order='C',dtype='|u1',compressor=None,chunks=x.shape)
    def data(self,key,n):
        return (self.stack if key[0]=='S' else self.ct).tobytes()
    def result(self):
        return evaluate(self.q,self.r,self.grid,self)[0]
class PackedFixtures(Fixtures):
    def obj(self,key):
        meta=super().obj(key)
        meta['compressor']=dict(id='blosc',cname='zstd')
        return meta
    def data(self,key,n):
        from numcodecs import blosc
        blosc.set_nthreads(1)
        return blosc.compress(super().data(key,n),typesize=1,cname=b'zstd',clevel=3,shuffle=1)

class ReferenceTests(unittest.TestCase):
    def test_compression(self):
        for depth,sign in ((28,-1),(31,1)):
            a=Fixtures(depth,sign).result()
            b=PackedFixtures(depth,sign).result()
            self.assertEqual(a,b)
    def test_distinct_areas(self):
        box=np.array([[0,0,0],[128,128,128]])
        old=np.array([box])
        self.assertEqual(clear(box+[128,0,0],old),0)
        self.assertEqual(clear(box+[127,0,0],old),-1)
        self.assertEqual(clear(box+[0,30,150],old),22)
        other=np.array([[32,45,77],[50,66,103]])
        self.assertLess(clear(other,old),0)

    def test_independent_registration(self):
        import independent_check
        from unittest.mock import patch
        for direction in [-1,1]:
            for n in [28,31]:
                for bad in [True,False]:
                    data=Fixtures(n,direction,flat=bad)
                    record=data.result()
                    def get(_,key):
                        return data.data(key,0)
                    with patch.object(independent_check,'raw_chunk',get):
                        independent_check.independent(record,data.q,None,data.grid[...,::-1])
    def test_orders(self):
        for depth in (28,31):
            for direction in (-1,1):
                with self.subTest(depth=depth,direction=direction):
                    m=Fixtures(depth,direction).result()
                    self.assertFalse(m['reasons'])
                    np.testing.assert_allclose(m['normal_zyx'],[direction,0,0])
                    self.assertEqual(m['registration_r'],1.)
                    self.assertEqual(m['native_xyz_sign'],direction)
                    self.assertEqual(m['sign'],-direction)
                    np.testing.assert_allclose(m['native_xyz_normal_zyx'],[1,0,0])
                    np.testing.assert_equal(np.asarray(m['direction_r'])*m['sign'],np.ones(4))
    def test_no_signal(self):
        a=Fixtures(31,1,flat=True).result()
        self.assertIn('weak or discordant directional evidence',a['reasons'])
        self.assertIsNone(a['normal_zyx'])
    def test_tile_guard(self):
        y,x=np.mgrid[0:34,0:34]
        grid=np.stack([np.full_like(x,12789.25,dtype=float),256+4*y,256+4*x],-1)
        s=dict(scale=[.25,.25],render=[28,128,128])
        grid[0,0]=-1
        self.assertEqual(support(grid,s,0,0,128)[1][0],12805)
        with self.assertRaises(ValueError):coords(grid,s,0,0,64)
        self.assertEqual(coords(grid,s,32,32,64)[0].shape,(64,64,3))
        grid[1,1,0]=12789.6
        self.assertEqual(support(grid,s,0,0,128)[1][0],12806)
    def test_best_windows(self):
        y,x=np.mgrid[0:34,0:34]
        grid=np.stack([np.full_like(x,63.5,dtype=float),4*y,4*x],-1)
        s=dict(scale=[.25,.25],render=[28,128,128])
        viable=list(windows(*field(grid,s,0,0)))
        self.assertEqual(max(m for y,x,p,m in viable),31500)
        self.assertTrue(all(x>=12 and y>=12 and x<=51 and y<=51 for y,x,p,m in viable))
    def test_exclusion(self):
        a=Fixtures(31,1)
        with self.assertRaises(ValueError):keyCT(a.q,[384,0,0])
        with self.assertRaises(ValueError):keyCT(a.q,[-128,0,0])
        with self.assertRaises(ValueError):keyCT(a.q,[0,3,0])
if __name__=='__main__':unittest.main()
