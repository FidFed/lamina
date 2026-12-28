from unittest import TestCase,main
from pathlib import Path
import tempfile,hashlib,io,json
from PIL import Image
import numpy as np
from render_patch import spacing,surface,render,layer,export,run
from demo_order import sample_grid

def method(x):return dict(normal_zyx=[0,0,-1],score=.03,ambiguous=False)

class Patch(TestCase):
    def setUp(self):
        z,y,x=np.ogrid[:192,:192,:192]
        self.ct=(3*z+11*y+103*x).astype('<u2')
        self.g=sample_grid()[1]

    def render(self,grid=None,vote=method):
        return render(self.ct,self.g if grid is None else grid,vote,9.362,0,8)

    def test_linear(self):
        stats,packet=self.render()
        self.assertEqual(stats['decision'],'reverse')
        self.assertEqual(packet.shape,(17,64,64))
        self.assertEqual(packet.dtype,np.uint16)
        z,y,x=np.ogrid[:17,:64,:64]
        expected=np.rint(3*(64.5+y)+11*(64.5+x)+103*(103.5-z))
        np.testing.assert_array_equal(packet,expected)
        backward,mirrored=self.render(self.g[:,::-1])
        self.assertEqual(backward['decision'],'keep')
        np.testing.assert_array_equal(packet,mirrored[:,:,::-1])

    def test_invalid(self):
        g=self.g.copy()
        g[2,2,:]=-1
        with self.assertRaises(ValueError):self.render(g)
        with self.assertRaises(ValueError):self.render(self.g*0)
        with self.assertRaises(ValueError):surface(self.g,[0,0,8,8],70)
        with self.assertRaises(ValueError):layer(np.ones((3,3,3)),[(np.full(3,10),np.zeros((128,)*3,'u1'))])

    def test_abstain(self):
        a,b=self.render(vote=lambda x:dict(method(x),ambiguous=True))
        self.assertEqual(a['decision'],'abstain')
        self.assertIsNone(b)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'images'
            with self.assertRaises(ValueError):export(out,a,b)
            self.assertFalse(out.exists())

    def test_tiff(self):
        a,b=self.render()
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'layers'
            export(out,a,b)
            with self.assertRaises(FileExistsError):export(out,a,b)
            meta=json.loads((out/'order.json').read_bytes())
            self.assertEqual(len(meta['tiff_sha256']),17)
            for i,arr in enumerate(b):
                f=out/f'{i:02}.tif'
                data=f.read_bytes()
                self.assertEqual(meta['tiff_sha256'][f.name],hashlib.sha256(data).hexdigest())
                with Image.open(io.BytesIO(data)) as im:np.testing.assert_array_equal(np.asarray(im),arr)

    def test_meta(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'meta.json'
            with self.assertRaises(ValueError):spacing(f.parent,None)
            f.write_text(json.dumps({'scale':[.05,.05]}))
            self.assertEqual(spacing(f.parent,None),20)
            f.write_text(json.dumps({'scale':[.05,.1]}))
            with self.assertRaises(ValueError):spacing(f.parent,None)
            self.assertEqual(spacing(f.parent,16),16)
            with self.assertRaises(ValueError):spacing(f.parent,0)

    def test_roi(self):
        a,b=render(self.ct,self.g,method,9.,0.,8,(2,1,4,4))
        self.assertEqual(a['rectangle_yxhw'],[2,1,4,4])
        self.assertEqual(b.shape,(17,32,32))
        self.assertEqual(a['keep']+a['reverse'],9)
        np.testing.assert_array_equal(b,self.render()[1][:,16:48,8:40])
if __name__=='__main__':main()
