"""Offline tests, using synthetic CTs, local stores and Lamina's two readers."""
import itertools
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import zarr
from zarr.storage import LocalStore

from chunk_guard import MissingChunk, local_directory, require_chunks

# Supports a sibling entry/ checkout and a flat installation.
HERE = Path(__file__).resolve().parent
if not (HERE / "orient_mesh.py").exists():
    sys.path.insert(0, str(HERE.parent / "entry"))
from demo_order import sample_grid
from local_order import estimate
from orient_mesh import open_source, recommend
from render_patch import render


def fixed(_):
    return dict(normal_zyx=[0., 0., -1.], score=.04, ambiguous=False)


class Fixture(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(area.cleanup)
        self.directory = Path(area.name)

    def make(self, version=3, encoding=None, level=None, **options):
        location = self.directory / f"case-{len(list(self.directory.iterdir()))}.zarr"
        args = dict(shape=(11, 16, 17), chunks=(4, 5, 6), dtype="u1", zarr_format=version)
        args.update(options)
        if encoding:
            name, sep = encoding
            args["chunk_key_encoding"] = dict(name=name, configuration=dict(separator=sep))
        if level is None:
            arr = zarr.create_array(store=str(location), **args)
        else:
            root = zarr.open_group(str(location), mode="w-", zarr_format=version)
            root.attrs["multiscales"] = [dict(
                axes=[dict(name=axis, unit="micrometer", type="space") for axis in "zyx"],
                datasets=[dict(path=str(level), coordinateTransformations=[
                    dict(type="scale", scale=[9., 9., 9.])])])]
            del args["zarr_format"]
            arr = root.create_array(str(level), **args)
        return location, arr


class FormatTests(Fixture):
    def test_v2_v3_all_key_layouts_and_tail_chunks(self):
        for version, encoding, stem in [(2, "v2", ""), (3, "v2", ""), (3, "default", "c")]:
            for sep in (".", "/"):
                with self.subTest(version=version, encoding=encoding, sep=sep):
                    folder, arr = self.make(version, (encoding, sep))
                    dense = np.arange(np.prod(arr.shape)).reshape(arr.shape).astype("u1")
                    arr[:] = dense
                    src, *_ = open_source(folder, 0, 9.0)
                    checked = require_chunks(src)
                    roi = np.s_[4:11, 4:10, 12:17]
                    expected = [sep.join(([stem] if stem else []) + [str(i) for i in pos])
                                for pos in itertools.product((1, 2), (0, 1), (2,))]
                    self.assertEqual(list(checked.keys_for(roi)), expected)
                    self.assertEqual(list(checked.keys_for(np.s_[2:2, :, :])), [])
                    np.testing.assert_array_equal(checked[roi], dense[roi])
                    np.testing.assert_array_equal(checked[-2:, -1:, -4:], dense[-2:, -1:, -4:])
                    (folder / expected[-1]).unlink()
                    with self.assertRaises(MissingChunk) as failure:
                        checked[roi]
                    self.assertEqual(failure.exception.key, expected[-1])

    def test_group_level_sparse_and_stored_fill(self):
        for version in (2, 3):
            folder, arr = self.make(version, level=2, fill_value=7)
            target = np.s_[4:8, 5:10, 6:12]
            arr[target] = 83
            src, sp, _ = open_source(folder, 2, None)
            np.testing.assert_array_equal(sp, np.full(3, 9.))
            checked = require_chunks(src)
            expected = "2/1.1.1" if version == 2 else "2/c/1/1/1"
            self.assertEqual(list(checked.keys_for(target)), [expected])
            with mock.patch.object(Path, "iterdir", side_effect=AssertionError("directory scan")):
                np.testing.assert_array_equal(checked[target], src[target])
            crossing = np.s_[4:9, 5:10, 6:12]
            self.assertTrue(np.all(src[crossing][-1] == 7))
            with self.assertRaises(MissingChunk):
                checked[crossing]
            self.assertTrue(np.all(src[crossing][-1] == 7))

        folder, explicit = self.make(fill_value=7, config={"write_empty_chunks": True})
        explicit[:4, :5, :6] = 7
        self.assertTrue(np.all(require_chunks(explicit)[:4, :5, :6] == 7))

    def test_reject_unsupported_sources_and_selections(self):
        with self.assertRaises(ValueError):
            require_chunks(zarr.zeros((10, 10, 10), dtype="u1"))
        with self.assertRaises(ValueError):
            require_chunks(self.make(dtype="f4")[1])
        with self.assertRaises(ValueError):
            require_chunks(self.make(shards=(8, 10, 12))[1])
        checked = require_chunks(self.make()[1])
        for key in (np.s_[:, :, ::2], (1, 2, 3), np.s_[:, :], Ellipsis):
            with self.assertRaises(TypeError):
                checked[key]
        for path in ("s3://not-a-source", "//not-a-source/volume", r"\\not-a-source\volume"):
            with self.assertRaises(ValueError):
                local_directory(path)

    def test_big_endian_and_fortran_order(self):
        for version in (2, 3):
            _, arr = self.make(version, dtype=">u2", config={"order": "F"})
            arr[:] = np.arange(np.prod(arr.shape)).reshape(arr.shape)
            roi = np.s_[:, 4:13, 1:11]
            original = arr[roi]
            guarded = require_chunks(arr)[roi]
            self.assertEqual(original.dtype, guarded.dtype)
            self.assertEqual(original.flags.f_contiguous, guarded.flags.f_contiguous)
            self.assertEqual(original.tobytes(), guarded.tobytes())

    def test_linked_path_rejected_without_following_it(self):
        # Simulate the lstat result, so the test needs no actual link privileges.
        folder, arr = self.make()
        arr[:4, :5, :6] = 50
        checked = require_chunks(arr)
        original = Path.lstat
        for target in (folder / "c/0", folder / "c/0/0/0"):
            for mode, attr in ((stat.S_IFLNK, 0), (stat.S_IFREG, 0x400)):
                def linked(p):
                    if p == target:
                        return mock.Mock(st_mode=mode, st_file_attributes=attr)
                    return original(p)
                with mock.patch.object(Path, "lstat", linked):
                    with self.assertRaises(MissingChunk):
                        checked[:4, :5, :6]

    def test_no_payload_read_when_file_missing(self):
        folder, arr = self.make(version=2)
        arr[:4, :5, :6] = 1
        checked = require_chunks(arr)
        with mock.patch.object(LocalStore, "get", side_effect=AssertionError("premature read")):
            with self.assertRaises(MissingChunk):
                checked[:4, :5, :7]
        key = folder / "0.0.0"
        key.write_bytes(b"")
        with self.assertRaisesRegex(MissingChunk, "empty"):
            checked[:4, :5, :6]
        key.unlink()
        key.mkdir()
        with self.assertRaisesRegex(MissingChunk, "regular file"):
            checked[:4, :5, :6]

    def test_disappearance_after_preflight_does_not_fill(self):
        folder, arr = self.make(version=2)
        arr[:4, :5, :6] = 1
        checked = require_chunks(arr)
        original = LocalStore.get
        async def vanishing(store, key, prototype=None, byte_range=None):
            (folder / key).unlink()
            return await original(store, key, prototype, byte_range)
        with mock.patch.object(LocalStore, "get", vanishing):
            with self.assertRaisesRegex(MissingChunk, "read time"):
                checked[:4, :5, :6]


class PatchTests(Fixture):
    def example(self, version=3, dtype="u1", blank=False):
        data, grid = sample_grid()
        if blank:
            data.fill(70)
        if dtype == "u2":
            data = 257 * data.astype("u2")
        folder, arr = self.make(version, shape=(256, 256, 256), chunks=(85, 85, 96), dtype=dtype)
        # A partial store, with unmaterialized chunks outside all nine crops.
        arr[:192, :192, :192] = data
        src, *_ = open_source(folder, 0, 9.362)
        return folder, src, grid

    def test_actual_estimator_and_layers_unchanged(self):
        _, src, grid = self.example()
        normal, a = render(src, grid, estimate, 9.362, 0, 8)
        guarded, b = render(require_chunks(src), grid, estimate, 9.362, 0, 8)
        self.assertEqual(normal["decision"], "reverse")
        self.assertEqual(guarded, normal)
        self.assertEqual(b.shape, (17, 64, 64))
        self.assertEqual(a.tobytes(), b.tobytes())

    def test_u16_and_mirrored_surface(self):
        _, src, grid = self.example(2, "u2")
        normal, a = render(src, grid[:, ::-1], fixed, 9., 0, 4)
        guarded, b = render(require_chunks(src), grid[:, ::-1], fixed, 9., 0, 4)
        self.assertEqual(normal["decision"], "keep")
        self.assertEqual(guarded, normal)
        self.assertEqual(a.dtype, np.uint16)
        np.testing.assert_array_equal(a, b)

    def test_low_signal_abstention_unchanged(self):
        _, src, grid = self.example(blank=True)
        normal, a = render(src, grid, fixed, 9., 0, 4)
        guarded, b = render(require_chunks(src), grid, fixed, 9., 0, 4)
        self.assertEqual(guarded, normal)
        self.assertEqual(guarded["decision"], "abstain")
        self.assertEqual(guarded["abstentions"], 9)
        self.assertIsNone(guarded["add_flip_normals"])
        self.assertIsNone(a)
        self.assertIsNone(b)

    def test_last_vote_missing_aborts_entire_patch(self):
        folder, src, grid = self.example()
        (folder / "c/2/2/0").unlink()
        # The real estimator still yields nine votes despite an unwritten tail.
        ordinary = recommend(src, grid, estimate, sp=9., org=0)
        self.assertEqual(ordinary["reverse"], 9)
        predictor = mock.Mock(side_effect=fixed)
        with self.assertRaises(MissingChunk) as failure:
            recommend(require_chunks(src), grid, predictor, sp=9., org=0)
        self.assertEqual(failure.exception.key, "c/2/2/0")
        self.assertEqual(predictor.call_count, 8)
        with self.assertRaises(MissingChunk):
            render(require_chunks(src), grid, fixed, 9., 0, 4)

    def test_missing_between_votes_and_render(self):
        folder, src, grid = self.example(2)
        count = 0
        def drop(block):
            nonlocal count
            count += 1
            if count == 9:
                (folder / "0.0.0").unlink()
            return fixed(block)
        with self.assertRaises(MissingChunk) as failure:
            render(require_chunks(src), grid, drop, 9., 0, 4)
        self.assertEqual(count, 9)
        self.assertEqual(failure.exception.key, "0.0.0")


if __name__ == "__main__":
    unittest.main()
