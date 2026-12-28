"""Offline tests. Set VILLA_PROBE to add unmodified upstream CPU checks."""
import itertools
import json
import os
import subprocess
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from recto_adapter import orient_sheet_normals as orient, sheet_normal_inputs


class AdapterTests(unittest.TestCase):
    def test_orders_negative_score_and_gap(self):
        x = np.array([.6, -.8, 0., .456], dtype=np.float32)
        side = np.array([0., .8, -.6])
        before = x.copy()
        r = orient(x, side, -.02)
        self.assertTrue(r.accepted)
        self.assertEqual((r.status, r.sign, r.normal_convention), ("ok", -1, "inward"))
        self.assertAlmostEqual(r.cosine, -1.)
        self.assertEqual(r.inward_xyz_gap.dtype, x.dtype)
        assert_array_equal(r.recto_xyz_gap[:3], -before[:3])
        assert_array_equal(r.outward_xyz_gap, before)
        self.assertEqual(r.inward_xyz_gap[3], before[3])
        assert_array_equal(x, before)
        r.unoriented_xyz_gap[:] = 0
        assert_array_equal(x, before)
        assert_array_equal(r.outward_xyz_gap, before)

    def test_axis_flip_invariance_and_nonreplacement(self):
        rng = np.random.default_rng(42)
        x = rng.standard_normal((67, 3))
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        y = x + .08 * rng.standard_normal(x.shape)
        y /= np.linalg.norm(y, axis=1, keepdims=True)
        native = np.column_stack((x, np.linspace(.1, .9, len(x))))
        negated = native.copy()
        negated[:, :3] *= -1
        side = y[:, ::-1]  # non-contiguous
        s = np.where(np.arange(len(x)) % 2, -.02, .02)
        native.flags.writeable = False
        a = orient(native, side, s)
        b = orient(negated, side, s)
        self.assertTrue(a.accepted.all() and b.accepted.all())
        assert_array_equal(a.inward_xyz_gap, native)
        assert_array_equal(a.outward_xyz_gap, negated)
        assert_array_equal(b.inward_xyz_gap, native)
        assert_array_equal(a.sign, -b.sign)
        assert_allclose(a.cosine, np.sum(x*y, axis=1), atol=1e-14)

    def test_abstentions(self):
        first = [1., 0., 0., .4]
        side = [0., 0., 1.]
        for axis, ref, score, flag, reason in [
            (first, side, -.00299, False, "weak_signal"),
            (first, side, .020, True, "weak_signal"),
            (first, [1., 0., 0.], .022, False, "axis_disagreement"),
            (first, [np.sqrt(.84), 0., .4], .022, False, "axis_disagreement"),
            ([0.]*4, side, .02, False, "invalid_axis"),
            ([1., 0., 0., np.nan], side, .02, False, "invalid_axis"),
            ([1., 0., 0., 1.e-6], side, .02, False, "invalid_axis"),
            ([1., 0., np.inf, .5], side, .02, False, "invalid_axis"),
            (first, [0.]*3, .02, False, "invalid_side"),
            (first, side, np.inf, False, "invalid_side"),
            (first, [0., np.nan, 1.], .02, False, "invalid_side")]:
            with self.subTest(reason=reason):
                r = orient(axis, ref, score, ambiguous=flag)
                self.assertEqual((r.status, r.sign, r.accepted), (reason, 0, False))
                assert_array_equal(r.inward_xyz_gap, np.zeros(4))
                assert_array_equal(r.outward_xyz_gap, np.zeros(4))
                assert_array_equal(r.unoriented_xyz_gap, axis)
        self.assertTrue(orient(first, side, .003).accepted)
        self.assertFalse(orient(first, side, 0., min_strength=0.).accepted)
        self.assertFalse(orient(first, [1., 0., 0.], .02, min_abs_dot=0.).accepted)

    def test_mixed_and_empty_batches(self):
        r = orient([[1., 0., 0., .4]]*4,
                   [[0., 0., 1.], [0., 0., -1.], [0., 1., 0.], [0., 0., 1.]],
                   [-.004, .005, .006, .007], ambiguous=[False, False, False, True])
        assert_array_equal(r.status, ["ok", "ok", "axis_disagreement", "weak_signal"])
        assert_array_equal(r.sign, [1, -1, 0, 0])
        assert_array_equal(r.inward_xyz_gap[:, 3], [.4, .4, 0, 0])
        out = orient(np.empty((0, 4)), np.empty((0, 3)), np.empty(0))
        self.assertEqual(out.inward_xyz_gap.shape, (0, 4))

    def test_input_guards(self):
        a = [1., 0., 0., .4]
        b = [0., 0., 1.]
        for args in [([a], b, .02), (a, [b], .02), (a, b, [.02]), (b, b, .02)]:
            with self.assertRaises(ValueError):
                orient(*args)
        for kw in [dict(ambiguous=1), dict(min_strength=-1.), dict(min_abs_dot=1.1),
                   dict(min_strength=np.nan), dict(min_abs_dot=np.inf)]:
            with self.assertRaises(ValueError):
                orient(a, b, .02, **kw)
        with self.assertRaises(TypeError):
            orient(a, b, "0.05")

    def test_native_sampling_lattice(self):
        crop = np.random.default_rng(444).integers(256, size=(128,)*3, dtype=np.uint8)
        for rem in itertools.product(range(3), repeat=3):
            origin = 300000000 + np.array(rem, dtype=np.int64)
            patches, offsets = sheet_normal_inputs(crop[None], origin[None])
            q = origin[::-1] + 63.5
            start = (np.floor(q/3)*3 - 54)[::-1].astype(int) - origin
            self.assertTrue(patches.flags.c_contiguous and offsets.flags.c_contiguous)
            assert_array_equal(offsets[0], q % 3)
            assert_array_equal(patches[0], crop[tuple(slice(i, i+109) for i in start)])
        with self.assertRaises(ValueError):
            sheet_normal_inputs(crop[None], np.zeros((1, 3)))
        with self.assertRaises(ValueError):
            sheet_normal_inputs(crop[None], [[-1, 0, 0]])
        with self.assertRaises(ValueError):
            sheet_normal_inputs(crop[None, :-1], [[0, 0, 0]])

    @unittest.skipUnless(os.environ.get("VILLA_PROBE"), "optional C++20 reference executable")
    def test_native_probe(self):
        def call(cube, origin):
            cmd = [os.environ["VILLA_PROBE"], *map(str, origin)]
            raw = subprocess.run(cmd, input=cube.tobytes(), check=True, timeout=30,
                                 capture_output=True)
            d = json.loads(raw.stdout)
            self.assertEqual(d["recipe"], "ct-anisotropic-1-24-4-grid3-r48-v4")
            assert_array_equal(d["local_start_zyx"], 9-np.asarray(origin)%3)
            assert_array_equal(d["offsets_xyz"], np.asarray(origin)[::-1]%3+.5)
            return np.asarray(d["normal_xyz_gap"])

        assert_array_equal(call(np.zeros((128,)*3, dtype=np.uint8), [0, 0, 0]), np.zeros(4))
        for axis in range(3):
            cube = np.zeros((128,)*3, dtype=np.uint8)
            np.moveaxis(cube, axis, 0)[64:] = 220
            actual = call(cube, [2, 1, 0])
            expected = np.eye(3)[2-axis]
            assert_allclose(actual[:3], expected, atol=1e-5)
            self.assertGreater(actual[3], .999)
            r = orient(actual, -expected[::-1], .01)
            self.assertTrue(r.accepted)
            assert_allclose(r.recto_xyz_gap[:3], -expected, atol=1e-5)


if __name__ == "__main__":
    unittest.main()
