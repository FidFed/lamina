import tempfile,unittest
from choose import *
from judge import stats,decision,outcheck,sample
from PIL import Image
from copy import deepcopy
def fictitious():
    return [dict(id=str(n),sample=str(n//4),strip=str(n%3),archive_expected=('keep' if n<6 else 'reverse'),expected=('keep' if n<6 else 'reverse'),
           base=('keep' if n<6 else 'reverse'),edge=('keep' if n<6 else 'reverse'),
           output=dict(pixels=213248,same=169999,maximum=1,emitted_maximum=1,exact_files=17)) for n in range(12)]
def omit(rows,n):
    rows[n]['edge']='abstain'
    rows[n].pop('output')
def fixture(reverse):
    u,v=np.meshgrid(np.arange(8)*16,np.arange(8)*16)
    g=np.stack((50+u,46+v,99+.012*u+.018*v+.00081*u*v),axis=-1).astype('f4').astype('d')
    return g[:,::-1].copy() if reverse else g
class Tests(unittest.TestCase):
    def test_threshold(self):
        rows=fictitious();omit(rows,0);omit(rows,11)
        self.assertTrue(stats(rows)['passed'])
        omit(rows,5);self.assertFalse(stats(rows)['passed'])
    def test_scope(self):
        a=fictitious()
        self.assertFalse(stats(a[:-1])['passed'])
        for r in a:r['sample']='x'
        self.assertFalse(stats(a)['passed'])
        a=fictitious()
        for r in a:r['strip']=r['expected']
        self.assertFalse(stats(a)['passed'])
    def test_wrong(self):
        a=fictitious();a[0]['edge']='reverse'
        self.assertTrue(stats(a)['passed'])
        a[1]['edge']='reverse'
        self.assertFalse(stats(a)['passed'])
    def test_missing(self):
        a=fictitious();a[0]['edge']='error'
        self.assertFalse(stats(a)['passed'])
        a=fictitious();a[0]['output']['exact_files']=16
        self.assertFalse(stats(a)['passed'])
    def test_one(self):
        a=fictitious();a[0]['output']['emitted_maximum']=2
        self.assertFalse(stats(a)['passed'])
    def test_quorum(self):
        for k,r,want in [(5,0,'keep'),(4,1,'keep'),(4,2,'abstain'),(0,4,'abstain'),(0,5,'reverse'),(1,8,'reverse'),(2,7,'abstain')]:
            rec=[]
            for i in range(9):
                sign=1 if i<k else -1
                live=i<k+r
                rec.append(dict(status='ok' if live else 'weak_signal',score=.001 if live else .000999,
                    cosine=sign,surface_normal_xyz=[0,0,1],local_normal_xyz=[0,0,sign],
                    vote=(('keep' if sign==1 else 'reverse') if live else None)))
            self.assertEqual(decision(rec,.001),want)
            self.assertEqual(volume.ballot([r,k])[0],want)
    def test_tiff(self):
        ct=np.random.default_rng(108).integers(0,255,size=(224,224,224),dtype='u1')
        for rev in [False,True]:
            grid=fixture(rev)
            with tempfile.TemporaryDirectory(dir=D) as tmp:
                folder=Path(tmp)/'mesh';folder.mkdir()
                for n,k in enumerate('xyz'):Image.fromarray(grid[...,n].astype('f4')).save(folder/(k+'.tif'))
                save(folder/'meta.json',dict(scale=[.0625,.0625]))
                np.save(Path(tmp)/'ct.npy',ct)
                x,g,spacing=get(Path(tmp))
                self.assertEqual(spacing,16)
                for flip in [-1,1]:
                    def fake(raw):return dict(normal_zyx=[flip,0.,0.],score=.2,ambiguous=False)
                    rep,arr=renderer.render(x,g,fake,np.ones(3),np.zeros(3),16)
                    expected='keep' if (not rev)==(flip==1) else 'reverse'
                    self.assertEqual(rep['decision'],expected)
                    dest=Path(tmp)/str(flip)
                    renderer.export(dest,rep,arr)
                    entry=dict(edge=dict(read(dest/'order.json'),pixel_sha256=sha(arr.tobytes())))
                    s=outcheck(dest,entry,ct,grid,expected)
                    self.assertEqual(s['pixels'],213248)
                    self.assertLessEqual(s['maximum'],1)
                    self.assertGreater(s['opposite_mean'],1)
                    s=outcheck(dest,entry,ct,grid,'keep' if expected=='reverse' else 'reverse')
                    self.assertGreater(s['maximum'],1)
                    self.assertLessEqual(s['emitted_maximum'],1)
                    entry['edge']['pixel_sha256']='bad'
                    with self.assertRaises(ValueError):outcheck(dest,entry,ct,grid,expected)
    def test_void(self):
        grid=fixture(False)
        s,arr=renderer.render(np.zeros((224,224,224),dtype='u1'),grid,volume.edge_predict,np.ones(3),np.zeros(3),20)
        self.assertEqual(s['decision'],'abstain')
        self.assertIsNone(arr)
if __name__=='__main__':unittest.main()
