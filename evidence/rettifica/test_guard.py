"""NumPy-only tests, including inert input, sign covariance and CLI contract."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
import numpy as np
from guard import decide, estimate, broad_evidence
from local_order import estimate as original

def synthetic():
    z,y,x=np.ogrid[:128,:128,:128]
    phase=(x+32)*np.pi/12
    raw=120.+55*np.sin(phase)
    raw=raw+14.*(1+np.cos(phase))*np.sin(z*np.pi/4)
    raw=raw+14.*(1-np.cos(phase))*np.sin(y*np.pi/4)
    return raw.astype('u1')

class Veto(unittest.TestCase):
    def test_decision_is_conservative(self):
        for s in np.linspace(-.03,.03,81):
            for b in np.linspace(-.06,.06,101):
                m,r=decide(s,b,False)
                self.assertEqual(decide(-s,-b,False),(m,r))
                self.assertGreaterEqual(m,abs(s)-.006000001)
                self.assertLessEqual(m,abs(s))
                if s*b>=0:
                    self.assertEqual(m,abs(s))
                if r=='ok':
                    self.assertGreaterEqual(m,.003)
                    self.assertGreaterEqual(abs(s),.003)
                if abs(s)<.003:
                    self.assertEqual(r,'weak_signal')
                self.assertEqual(decide(s,b,True)[1],'near_vertical_axis')

    def test_endpoints(self):
        self.assertEqual(decide(.003,0.,False),(.003,'ok'))
        self.assertEqual(decide(.005,-.004,False),(.003,'ok'))
        self.assertEqual(decide(.005,-.005,False)[1],'scale_conflict')
        self.assertEqual(decide(-.012,1.,False),(.006,'ok'))
        self.assertEqual(decide(-.002,1.,False)[1],'weak_signal')

    def test_broad_symmetry(self):
        v=np.random.default_rng(42).standard_normal((129,96,96),dtype=np.float32)
        s=broad_evidence(v)
        self.assertGreater(abs(s),1e-8)
        self.assertAlmostEqual(s,-broad_evidence(v[::-1]),places=7)
        self.assertAlmostEqual(s,-broad_evidence(v.transpose(0,2,1)),places=7)
        self.assertAlmostEqual(s,broad_evidence(v[:,::-1]),places=7)
        self.assertAlmostEqual(s,broad_evidence(v[:,:,::-1]),places=7)
        self.assertEqual(broad_evidence(np.full(v.shape, 81, 'f')),0.)

    def test_invalid_inputs(self):
        for x in [np.zeros((128,128,127),'u1'),np.zeros((128,)*3,'u2'),np.full((128,)*3,7,'u1')]:
            with self.assertRaises(ValueError):
                estimate(x)

    def test_original_is_unmodified(self):
        raw=synthetic()
        old=raw.copy()
        q=estimate(raw)
        b=original(raw)
        for k in ('normal_zyx','score','near_vertical_axis'):
            self.assertEqual(q[k],b[k])
        self.assertEqual(q['base_ambiguous'],b['ambiguous'])
        self.assertFalse(q['ambiguous'])
        self.assertTrue(np.array_equal(raw,old))
        back=estimate(raw[:,:,::-1])
        self.assertFalse(back['ambiguous'])
        n=np.asarray(q['normal_zyx'])
        self.assertGreater(float((n * [1,1,-1]) @ back['normal_zyx']),.99)

    def test_cli(self):
        x=synthetic()
        cmd=[sys.executable,'-B',str(Path(__file__).with_name('guard.py')),'--stdin']
        for bad in (b'',bytes(128**3+1),bytes(128**3)):
            p=subprocess.run(cmd,input=bad,capture_output=True,timeout=30)
            self.assertNotEqual(p.returncode,0)
            self.assertFalse(p.stdout)
        p=subprocess.run(cmd,input=x.tobytes(),capture_output=True,check=True,timeout=30)
        self.assertEqual(len(p.stdout.splitlines()),1)
        self.assertEqual(json.loads(p.stdout),estimate(x))

if __name__=='__main__':
    unittest.main()
