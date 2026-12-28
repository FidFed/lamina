"""Synthetic checks of axis convention, archive disagreement and coverage."""
from build import *
import unittest
def example():
    row,col=np.indices((8,8))
    g=np.stack((56+16*col,np.full_like(col,112),56+16*row),-1).astype('<f4')
    n=np.zeros_like(g);n[...,1]=-1
    a=np.array([[112.,-1400.,0.],[112.,-1400.,224.]])
    return g,n,a
class Synthetic(unittest.TestCase):
    def test_native(self):
        g,n,a=example()
        out=evidence(g,n,a)
        self.assertEqual((out['expected'],out['archive_expected']),('keep','keep'))
        check_mirror(g,n,a,out)
        self.assertTrue(complete(g,a))
    def test_archive_conflict(self):
        g,n,a=example()
        out=evidence(g,-n,a)
        self.assertEqual((out['expected'],out['archive_expected']),('keep','reverse'))
        check_mirror(g,-n,a,out)
    def test_axis_change(self):
        g,n,a=example();a[:,1]=1500
        out=evidence(g,n,a)
        self.assertEqual((out['expected'],out['archive_expected']),('reverse','keep'))
    def test_abstain_secondary(self):
        g,n,a=example();n[:3]*=-1
        self.assertIsNone(evidence(g,n,a)['archive_expected'])
        self.assertEqual(evidence(g,n,a)['expected'],'keep')
    def test_vote_locations(self):
        g,n,a=example()
        o=voted(g)
        self.assertEqual(len(np.unique(o,axis=0)),9)
        np.testing.assert_equal(o[4],[49,49,49])
        p,u=field(g)
        self.assertEqual(p.shape,(112*112,3))
        np.testing.assert_allclose(u[:,1],-1)
    def test_drop_sparse(self):
        g,n,a=example()
        g[-1,:,2]+=100
        self.assertFalse(complete(g,a))
    def test_axis_alignment(self):
        g,n,a=example()
        a[:,0]=[1300,1400];a[:,1]=115
        with self.assertRaises(ValueError):evidence(g,n,a)
if __name__=='__main__':unittest.main()
