"""Synthetic, offline regression tests for prepare_web.py and the shipped reader."""
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import hashlib
import io
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import zarr

from orient_mesh import edge_predict, read_xyz
from render_patch import render, spacing
from prepare_web import prepare, run


HERE = Path(__file__).resolve().parent
FILES = {"x.tif","y.tif","z.tif","meta.json","ct.npy"}
BOX = (3,7,5,5)
OFF = np.array([13,29,53])
ORG = np.array([300.,-20.,17.])
UM = 9.362
SHAPE = (168,168,143)


def grid():
    z,y = np.indices((6,6), dtype=np.float64)*20+33.5
    x = 63.5+.125*(y-63.5)+.25*(z-63.5)
    return np.stack((x,y,z),axis=-1)


def mesh_at(folder, points, *, top=3, left=7, compression="raw"):
    """Reserve missing vertices outside the selected rectangle on purpose."""
    folder.mkdir(exist_ok=True)
    h,w = points.shape[:2]
    for k,axis in enumerate("xyz"):
        image = np.full((h+top+4,w+left+1),-1,dtype="f")
        image[top:top+h,left:left+w] = points[...,k]
        if not np.array_equal(image[top:top+h,left:left+w],points[...,k],equal_nan=True):
            raise AssertionError("Fixture coordinates must already be representable as float32")
        Image.fromarray(image).save(folder/(axis+".tif"),compression=compression)
    (folder/"meta.json").write_text('{"scale":[0.05,0.05]}',encoding="utf-8")


def store_at(folder, data, offset, *, version=3, group=False, dtype=None, scale=None):
    offset = np.asarray(offset)
    dims = tuple(int(v) for v in data.shape+offset+17)
    args = dict(shape=dims,chunks=(47,53,43),dtype=dtype or data.dtype)
    if group:
        root = zarr.open_group(str(folder),mode="w-",zarr_format=version)
        root.attrs["multiscales"] = [dict(
            axes=[dict(name=k,unit="micrometer",type="space") for k in "zyx"],
            datasets=[dict(path="0",coordinateTransformations=[
                dict(type="scale", scale=scale or [UM]*3),
                dict(type="translation",translation=ORG.tolist())])])]
        array = root.create_array("0",**args)
    else:
        array = zarr.create_array(store=str(folder),zarr_format=version,**args)
    array[tuple(slice(int(lo),int(lo+n)) for lo,n in zip(offset,data.shape))] = data
    return array


def fake(_):
    return dict(normal_zyx=[0.,0.,1.],score=.03,ambiguous=False)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(area.cleanup)
        self.enterContext(zarr.config.set({"async.concurrency":1,"threading.max_workers":1}))
        self.folder = Path(area.name)
        self.source = self.folder/"source.zarr"
        self.mesh = self.folder/"surface.tifxyz"
        self.dest = self.folder/"review"

    def prepare(self, **kw):
        args = dict(source=self.source,mesh=self.mesh,output=self.dest,cells=BOX,um=UM)
        args.update(kw)
        return prepare(**args)

    def fixture(self):
        mesh_at(self.mesh,grid())
        store_at(self.source,np.full(SHAPE,71,dtype="u1"),(0,0,0))

    def check_bundle(self, data, expected, offset):
        self.assertEqual({p.name for p in self.dest.iterdir()},FILES)
        meta = json.loads((self.dest/"meta.json").read_bytes())
        self.assertEqual(meta,expected)
        md = meta["lamina"]
        self.assertEqual(md["cells_yxhw"],list(BOX))
        self.assertEqual(md["origin_zyx"],list(offset))
        self.assertEqual(md["shape_zyx"],list(data.shape))
        self.assertEqual(md["dtype"],data.dtype.name)
        self.assertEqual(md["chunk_policy"],"require_files")
        self.assertEqual(len(set(map(tuple,md["vote_origins_zyx"]))),9)
        self.assertEqual(spacing(self.dest,None),20)
        for name,sha in md["sha256"].items():
            self.assertEqual(hashlib.sha256((self.dest/name).read_bytes()).hexdigest(),sha)
        local = np.load(self.dest/"ct.npy",allow_pickle=False)
        self.assertTrue(local.flags.c_contiguous)
        self.assertEqual(local.dtype.str,"<u2" if data.dtype.itemsize==2 else "|u1")
        np.testing.assert_array_equal(local,data)
        np.testing.assert_array_equal(read_xyz(self.dest),grid())
        return local

    def test_zero_offset_no_bits_lost(self):
        x = np.arange(np.prod(SHAPE),dtype="u1").reshape(SHAPE)
        mesh_at(self.mesh,grid())
        store_at(self.source,x,(0,0,0))
        self.check_bundle(x,self.prepare(),(0,0,0))

    def test_rectangular_patch_and_sixteen_pixel_pitch(self):
        z,y = np.indices((8,9),dtype="d")*16+55.25
        g = np.stack((np.full_like(z,90.75),y,z),axis=-1)
        mesh_at(self.mesh,g)
        (self.mesh/"meta.json").write_text('{"scale":[0.0625,0.0625]}')
        store_at(self.source,np.full((219,225,164),113,dtype="u1"),(0,0,0))
        meta = self.prepare(cells=(3,7,7,8))["lamina"]
        self.assertEqual(meta["pixels_per_cell"],16)
        self.assertEqual(meta["origin_zyx"],[16,32,27])
        self.assertEqual(meta["shape_zyx"],[192,192,128])
        np.testing.assert_array_equal(read_xyz(self.dest)+[27,32,16],g)
        self.assertEqual(meta["vote_origins_zyx"],[[z,y,0] for z in (0,32,64) for y in (0,32,64)])

    def test_offset_ome_uint16_big_endian_and_compressed_mesh(self):
        x = np.arange(np.prod(SHAPE),dtype="u2").reshape(SHAPE)
        g = grid()+OFF[::-1]
        mesh_at(self.mesh,g,compression="tiff_deflate")
        source = store_at(self.source,x,OFF,version=2,group=True,dtype=">u2")
        meta = self.prepare(um=None)
        loc = self.check_bundle(x,meta,OFF)
        md = meta["lamina"]
        self.assertEqual(md["spacing_um"],UM)
        np.testing.assert_array_equal(md["source_origin_zyx_um"],ORG)
        np.testing.assert_array_equal(md["crop_origin_zyx_um"],ORG+UM*OFF)
        np.testing.assert_array_equal(read_xyz(self.dest)+OFF[::-1],g)
        # Compare reference interpolation and crop identities before and after the shift.
        original,a = render(source,g,fake,np.full(3,UM),ORG,20)
        cropped,b = render(loc,grid(),fake,np.full(3,UM),ORG+UM*OFF,20)
        self.assertEqual(original["decision"],cropped["decision"])
        self.assertEqual(a.dtype,np.uint16)
        np.testing.assert_array_equal(a,b)
        for q,p in zip(original["samples"],cropped["samples"]):
            self.assertEqual(q["ct_sha256"],p["ct_sha256"])
            np.testing.assert_array_equal(q["origin_zyx"],p["origin_zyx"]+OFF)
            np.testing.assert_allclose(q["center_zyx_um"],p["center_zyx_um"],rtol=0,atol=1.e-12)

    def test_constant_and_missing_metadata_override(self):
        self.fixture()
        (self.mesh/"meta.json").unlink()
        with self.assertRaises(ValueError):
            self.prepare()
        self.prepare(pixels_per_cell=20)
        x = np.load(self.dest/"ct.npy",allow_pickle=False)
        report,stack = render(x,read_xyz(self.dest),edge_predict,UM,0,20)
        self.assertIsNone(stack)
        self.assertEqual(report["decision"],"abstain")
        self.assertTrue(all(s["status"]=="constant_ct" for s in report["samples"]))

    def test_weak_signal_is_not_fabricated_evidence(self):
        x = np.broadcast_to(np.arange(SHAPE[-1],dtype="u1"),SHAPE)
        mesh_at(self.mesh,grid())
        store_at(self.source,x,(0,0,0))
        self.prepare()
        ct = np.load(self.dest/"ct.npy",allow_pickle=False)
        report,stack = render(ct,read_xyz(self.dest),edge_predict,UM,0,20)
        self.assertIsNone(stack)
        self.assertEqual(report["decision"],"abstain")
        self.assertTrue(all(s["status"]=="weak_signal" for s in report["samples"]))

    def test_missing_chunk_blocks_default_cli_and_sparse_mode_is_explicit(self):
        self.fixture()
        (self.source/"c/1/1/1").unlink()
        argv = [str(self.source),str(self.mesh),str(self.dest),"--cells",*map(str,BOX),"--um",str(UM)]
        for extra in ([],["--require-chunks"]):
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(run(argv+extra),3)
            self.assertIn("c/1/1/1",err.getvalue())
            self.assertFalse(self.dest.exists())
            self.assertFalse(list(self.folder.glob(".lamina-*")))
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            self.assertEqual(run(argv+["--allow-implicit-fill"]),0)
        self.assertIn("Warning",err.getvalue())
        self.assertEqual(json.loads((self.dest/"meta.json").read_bytes())["lamina"]["chunk_policy"],
                         "allow_implicit_fill")
        self.assertEqual(np.load(self.dest/"ct.npy",allow_pickle=False)[50,55,50],0)

    def test_no_overwrite_no_partial_output(self):
        self.fixture()
        self.dest.mkdir()
        (self.dest/"original").write_text("intact")
        for dest in [self.dest,self.mesh/"out",self.source/"out"]:
            with self.assertRaises(ValueError):
                self.prepare(output=dest)
        self.assertEqual((self.dest/"original").read_text(),"intact")
        bad = self.folder/"failed"
        with patch("prepare_web.Image.fromarray",side_effect=OSError("write failed")):
            with self.assertRaises(OSError):
                self.prepare(output=bad)
        self.assertFalse(bad.exists())
        self.assertFalse(list(self.folder.glob(".lamina-*")))

    def test_geometry_and_missing_vertices(self):
        self.fixture()
        for value in [-1,np.nan,np.inf,300]:
            g = grid()
            g[0,0,0] = value
            mesh_at(self.mesh,g)
            with self.assertRaisesRegex(ValueError,"Holes"):
                self.prepare()
        g = grid()
        g[...,0] -= 40
        mesh_at(self.mesh,g)
        with self.assertRaisesRegex(ValueError,"outside"):
            self.prepare()
        g = grid()
        g[...,0] = 77.5
        g[...,1] += 15
        g[:,0,1] = 0.
        mesh_at(self.mesh,g)
        with self.assertRaisesRegex(ValueError,"cover"):
            self.prepare()
        mesh_at(self.mesh,np.round((grid()-80)/4096,6).astype("f")+np.float32(80.25))
        with self.assertRaisesRegex(ValueError,"distinct"):
            self.prepare()
        self.assertFalse(self.dest.exists())

    def test_wrong_inputs(self):
        self.fixture()
        for arg in [dict(cells=(-1,0,5,5)),dict(cells=(3,7,5,1)),dict(cells=(3,7,40,5)),
                    dict(cells=(3,20,5,5)),dict(cells=(3.,7,5,5)),dict(um=1.),dict(um=None),
                    dict(um=float("nan")),dict(pixels_per_cell=0),dict(pixels_per_cell=105)]:
            with self.assertRaises(ValueError):
                self.prepare(**arg)
        for scale in ([True,True],[0.05,0.0625],[0.05],None):
            (self.mesh/"meta.json").write_text(json.dumps({"scale":scale}))
            with self.assertRaises(ValueError):
                self.prepare()
        mesh_at(self.mesh,grid())
        Image.fromarray(np.zeros((12,12),dtype="u1")).save(self.mesh/"x.tiff")
        with self.assertRaisesRegex(ValueError,"exactly one"):
            self.prepare()
        (self.mesh/"x.tif").unlink()
        with self.assertRaisesRegex(ValueError,"float32"):
            self.prepare()
        (self.mesh/"x.tiff").unlink()
        with self.assertRaisesRegex(ValueError,"exactly one"):
            self.prepare()
        self.assertFalse(self.dest.exists())

    def test_anisotropic_rejected(self):
        mesh_at(self.mesh,grid())
        store_at(self.source,np.full(SHAPE,3,"u1"),(0,0,0),group=True,scale=[9.,9.1,9.])
        with self.assertRaisesRegex(ValueError,"isotropic"):
            self.prepare(um=None)


if __name__=="__main__":
    unittest.main()
