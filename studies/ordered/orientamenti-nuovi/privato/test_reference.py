"""Synthetic checks of winding, registration and layer-direction conventions."""
import unittest
from reference import *
def example(depth,direction):
    rng=np.random.default_rng(4137)
    a=rng.integers(0,256,(160,192,192),dtype=np.uint8)
    c=(depth-1)/2.
    z=80.+c-int(c)
    y,x=np.mgrid[:9,:9]
    atlas=np.stack((31.5+20*x,31.5+20*y,np.full_like(x,z,dtype=float)),-1).astype('<f4')
    patch=atlas[1:7,1:7].copy()
    inds=(z+direction*(np.arange(depth)-c)).astype(int)
    tiles={(0,0):a[inds,32:160,32:160]}
    return a,np.zeros(3),patch,atlas,np.array([3.5,3.5]),dict(target_scale=[.05,.05],depth=depth),tiles
class Test(unittest.TestCase):
    def test_orders(self):
        for depth in (28,31):
            for direction in (-1,1):
                fixture=example(depth,direction)
                expected='keep' if direction==1 else 'reverse'
                a=reference(*fixture)
                self.assertEqual(a['reasons'],[])
                self.assertEqual(a['expected'],expected)
                self.assertEqual(a['center_r'],1.)
                self.assertEqual(a['transfer_'+expected],1.)
                mirror_check(*fixture,a)
    def test_reflect_partner_and_rotate(self):
        ct,o,g,t,uv,s,tiles=example(31,1)
        # Native cell order is transposed, then it is rotated by 180 degrees.
        for patch,expected in [(g.transpose(1,0,2),'reverse'),(g[::-1,::-1],'keep')]:
            a=reference(ct,o,patch,t,uv,s,tiles)
            self.assertEqual(a['reasons'],[])
            self.assertEqual(a['expected'],expected)
        # Reflect the partner grid as well, updating its pixel coordinates.
        # The physical order of the published stack stays unchanged.
        t2=t[:,:8][:,::-1].copy()
        full=ct[np.arange(65,96),32:160,32:172][:,:,::-1]
        tiles2={(0,0):full[:,:,:128]}
        a=reference(ct,o,g,t2,uv,s,tiles2)
        self.assertEqual(a['expected'],'keep')
        self.assertEqual(a['control_sign'],-1)
        self.assertEqual(a['parity'],-1)
        self.assertEqual(a['reasons'],[])
    def test_bad_correspondence(self):
        ct,o,g,t,uv,s,tiles=example(31,1)
        g+=np.array([0,0,5])
        with self.assertRaises(ValueError):reference(ct,o,g,t,uv,s,tiles)
    def test_unreliable(self):
        ct,o,g,t,uv,s,tiles=example(31,1)
        tiles[(0,0)].fill(90)
        self.assertTrue(reference(ct,o,g,t,uv,s,tiles)['reasons'])
    def test_coverage(self):
        _,_,patch,*_=example(31,1)
        p,n,_,_=field(patch,native_uv())
        self.assertTrue(envelope(p,n,8,cubes(patch)))
        self.assertFalse(envelope(p,n,90,cubes(patch)))
if __name__=='__main__':unittest.main()
