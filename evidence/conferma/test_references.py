"""Synthetic orientation and rejection controls, no files or network required."""
import unittest
from ricostruisci import evaluate,np
from source import keyCT
class Fixtures:
    def __init__(self,layers,direction,flat=False):
        a=np.random.default_rng(42).integers(256,size=(128,)*3,dtype=np.uint8)
        m=.5*(layers-1);z=63+(m-int(m))
        b=np.arange(layers)-m
        t=a[(z+b*direction).astype(int)]
        if flat:t=np.full_like(t,127)
        self.ct=a; self.stack=np.roll(t,(-32,-32),axis=(1,2))
        y,x=np.mgrid[0:17,0:17]
        self.grid=np.stack([np.full_like(x,z,dtype='d'),31.5+4*y,31.5+4*x],axis=-1).astype('f')
        seg=dict(scale=[.25,.25],render=[layers,128,128],stack='S/',sep='/',geom='G/')
        self.q=dict(segs={'a':seg},level=0,volume='V/',vid='sample',
                    shape_0=[1024]*3,safe_z0=500,spacing_um=9.,old_ct_objects=[])
        seg['old_stack_objects']=[]
        self.r=dict(id='001',name='synthetic',origin=[0,0,0],yx=[0,0],side=64,
                    sid='a',margin_milli=32000,control_zyx=None)
    def data(self,key,n):
        return (self.stack if key[0]=='S' else self.ct).tobytes()
    def result(self):
        return evaluate(self.q,self.r,self.grid,self)[0]
class ReferenceTests(unittest.TestCase):
    def test_orders(self):
        for depth in (28,31):
            for direction in (-1,1):
                with self.subTest(depth=depth,direction=direction):
                    m=Fixtures(depth,direction).result()
                    self.assertFalse(m['reasons'])
                    np.testing.assert_allclose(m['normal_zyx'],[direction,0,0])
                    self.assertEqual(m['registration_r'],1.)
                    np.testing.assert_equal(np.asarray(m['direction_r'])*m['sign'],np.ones(4))
    def test_no_signal(self):
        a=Fixtures(31,1,flat=True).result()
        self.assertIn('weak or discordant directional evidence',a['reasons'])
        self.assertIsNone(a['normal_zyx'])
    def test_exclusion(self):
        a=Fixtures(31,1)
        with self.assertRaises(ValueError):keyCT(a.q,[384,0,0])
        with self.assertRaises(ValueError):keyCT(a.q,[-128,0,0])
        with self.assertRaises(ValueError):keyCT(a.q,[0,3,0])
if __name__=='__main__':unittest.main()
