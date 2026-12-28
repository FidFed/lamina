"""Scripted examples for the new protocol. Uses only synthetic outcomes."""
from measure import *
from copy import deepcopy
import unittest
def setup(n=40):
    rows=[]
    for i in range(n):
        choices={}
        for k in CANDS:
            c=1. if k=='candidate' or i>1 else -1.
            choices[k]=dict(cosine=c,confidence=.1,near=False,result='correct' if c>0 else 'wrong')
        rows.append(dict(id=f'{i+1:03d}',origin_zyx=[i*128,0,0],sample=str(i%4),
                         volume='demo',segment='demo',native_xyz_sign=-1,**choices))
    return rows
def change(rows,idx,which,val):
    d=rows[idx][which]
    d.update(result=val,cosine=-1. if val=='wrong' else 1.)
class Protocol(unittest.TestCase):
    def test_exact_gain(self):
        rows=setup()
        a=analyze(rows,[])
        self.assertTrue(a['passed'])
        self.assertEqual(a['all']['candidate']['correct'],40)
        self.assertEqual(a['all']['paired']['wrong']['correct'],2)
        self.assertEqual(a['all']['base']['reverse'],40)
        self.assertEqual(a['macro']['base']['agreement'],.95)
        self.assertFalse(analyze(setup(41),[])['passed'])
        self.assertFalse(analyze(setup(39),[])['passed'])
    def test_exact_95(self):
        rows=setup()
        for i in range(2,6):change(rows,i,'base','wrong')
        for i in range(2):change(rows,i,'candidate','wrong')
        self.assertTrue(analyze(rows,[])['passed'])
        change(rows,2,'candidate','wrong')
        a=analyze(rows,[])
        self.assertFalse(a['criteria']['agreement'])
    def test_exact_80_and_tie(self):
        rows=setup()
        for i in range(2,10):change(rows,i,'base','wrong')
        for i in range(32,40):change(rows,i,'candidate','abstain')
        a=analyze(rows,[])
        self.assertTrue(a['passed'])
        self.assertEqual(a['all']['base']['matched']['correct'],22)
        self.assertEqual(a['all']['candidate']['forced']['correct'],40)
        change(rows,31,'candidate','abstain')
        a=analyze(rows,[])
        self.assertFalse(a['criteria']['coverage'])
    def test_guard_per_group(self):
        rows=setup()
        for i in [3,7,11,15,19]:change(rows,i,'base','wrong')
        for i in [2,6]:change(rows,i,'candidate','wrong')
        a=analyze(rows,[])
        self.assertFalse(a['passed'])
        self.assertEqual([k for k,v in a['criteria'].items() if not v],['per_scroll'])
    def test_abstain_all(self):
        rows=setup()
        for r in rows:r['candidate'].update(result='abstain')
        a=analyze(rows,[])
        self.assertFalse(a['passed'])
        self.assertEqual(a['macro']['candidate']['defined'],0)
        self.assertIsNone(a['all']['base']['matched']['agreement'])
    def test_near(self):
        rows=setup()
        rows[0]['candidate']['near']=True
        a=analyze(rows,[])
        self.assertEqual(a['all']['candidate']['no_vertical']['selected'],39)
        self.assertEqual(a['all']['candidate']['selected'],40)
    def test_overlap(self):
        rows=setup()
        rows[4]['origin_zyx']=[127,0,0]
        self.assertRaises(ValueError,analyze,rows,[])
        rows[4]['origin_zyx']=[128,0,0]
        self.assertTrue(analyze(rows,[])['passed'])
    def test_identity(self):
        rows=setup()
        self.assertRaises(ValueError,analyze,rows+[deepcopy(rows[0])],[])
        self.assertRaises(ValueError,analyze,[],[])
    def test_higher_confidence(self):
        rows=setup(5)
        rows[0]['base']['confidence']=.01
        rows[1]['base']['confidence']=.2
        self.assertEqual(rates(rows,'base',top=4)['correct'],3)
        self.assertEqual(rates(rows,'base',top=1)['correct'],0)
    def test_extra_errors(self):
        rows=setup()
        for i in range(4):change(rows,i,'base','abstain')
        change(rows,5,'candidate','wrong')
        a=analyze(rows,[])
        self.assertFalse(a['passed'])
        self.assertEqual([k for k,v in a['criteria'].items() if not v],['total_errors'])
if __name__=='__main__':unittest.main()
