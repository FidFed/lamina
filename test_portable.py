"""NumPy-specific tests, including wrong shapes and ambiguous examples."""
import unittest
import numpy as np
from local_order import _sample,_statistic,_surface,_basis,estimate
from demo_order import sample_grid

class Portable(unittest.TestCase):
    def test_api(self):
        for x in [np.zeros((128,128,127),'u1'),np.zeros((128,)*3,'u2'),np.full((128,)*3,7,'u1')]:
            with self.assertRaises(ValueError):estimate(x)

    def test_affine(self):
        z,y,x=np.indices((9,)*3,dtype='f')
        a=4*x+3*y-2*z
        u,v,w=np.random.default_rng(16).uniform(0,8,size=(3,51,13)).astype('f')
        np.testing.assert_allclose(_sample(a,[u,v,w]),4*w+3*v-2*u,atol=8.e-6)
        np.testing.assert_allclose(_sample(a,[u*0-1,v*0+99,w*0+8]),56,atol=1.e-6)

    def test_sign(self):
        crop=sample_grid()[0][32:160,32:160,32:160]
        c=crop.copy()
        q=estimate(crop)
        self.assertFalse(q['ambiguous'])
        self.assertAlmostEqual(np.linalg.norm(q['normal_zyx']),1.,places=5)
        self.assertTrue(np.array_equal(crop,c))
        self.assertLess(float(np.dot(q['normal_zyx'],estimate(crop[:,:,::-1])['normal_zyx'])),-.95)

    def test_threshold(self):
        v=np.broadcast_to(np.arange(128,dtype='u1'),(128,)*3)
        self.assertTrue(estimate(v)['ambiguous'])
        self.assertEqual(_statistic(np.ones((129,96,96),'f')),0.)

    def test_finite(self):
        raw=sample_grid()[0][:128,:128,:128]
        f,m,v=_basis(raw)
        self.assertTrue(np.all(np.diff(v)>=0))
        np.testing.assert_allclose(f@f.T,np.eye(3),atol=1.e-6)
        a=_surface(f,m)
        self.assertEqual(a.shape,(32,32,32))
        self.assertTrue(np.isfinite(a).all())
if __name__=='__main__':unittest.main()
