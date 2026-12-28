"""Opt-in local Zarr chunk checks for Lamina's two small-patch readers.

Use require_chunks(array) after opening a local scan. A MissingChunk invalidates
the whole patch. No directory listing, writes, filling, or network clients.
Tested with zarr-python 3.1.5, reading both v2 and v3 stores.
"""
from itertools import product
import os
from pathlib import Path
import re
import stat


class MissingChunk(OSError):
    """A required local chunk could not be verified or read."""

    def __init__(self, key, reason):
        self.key = key
        self.reason = reason
        super().__init__(f"Required CT chunk {key} is {reason}")


def _link(info):
    return (stat.S_ISLNK(info.st_mode) or
            bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def local_directory(directory):
    """Reject explicit remote paths and redirected input directories before opening."""
    raw = os.fspath(directory)
    if raw.startswith(("//", "\\\\")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]+:", raw):
        raise ValueError("Strict mode requires a local directory")
    root = Path(directory).absolute()
    for path in (*reversed(root.parents), root):
        info = path.lstat()
        if _link(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Strict mode requires real local directories without links")
    return root


def _check_path(root, key, checked):
    parts = key.split("/")
    path = root
    try:
        for part in parts[:-1]:
            path = path / part
            if path not in checked:
                status = path.lstat()
                if _link(status) or not stat.S_ISDIR(status.st_mode):
                    raise MissingChunk(key, "behind a link or invalid directory")
                checked.add(path)
        status = (path / parts[-1]).lstat()
    except MissingChunk:
        raise
    except (FileNotFoundError, NotADirectoryError) as error:
        raise MissingChunk(key, "absent") from error
    except OSError as error:
        raise MissingChunk(key, "inaccessible") from error
    if _link(status) or not stat.S_ISREG(status.st_mode):
        raise MissingChunk(key, "not a regular file")
    if status.st_size == 0:
        raise MissingChunk(key, "empty")


def _reader(src, root):
    """A disappeared file must not turn into a fill between stat and decode."""
    from zarr import Array
    from zarr.core.array import AsyncArray
    from zarr.storage import LocalStore, StorePath

    class CheckedStore(LocalStore):
        async def get(self, key, prototype=None, byte_range=None):
            try:
                value = await super().get(key, prototype, byte_range)
            except OSError as error:
                raise MissingChunk(key, "unreadable") from error
            if value is None or not len(value):
                raise MissingChunk(key, "missing or empty at read time")
            return value

    # Bind the original metadata, including any consolidated level metadata.
    # Only array chunk reads reach CheckedStore. Optional metadata probes do not.
    path = StorePath(CheckedStore(root, read_only=True), src.path)
    return Array(AsyncArray(src.metadata, path, config={"order": src.order}))


class _CheckedSlices:
    def __init__(self, src):
        import zarr
        from zarr.codecs import ShardingCodec
        from zarr.core.chunk_grids import RegularChunkGrid
        from zarr.storage import LocalStore

        if not isinstance(src, zarr.Array) or type(src.store) is not LocalStore:
            raise ValueError("Strict mode requires an array in a Zarr LocalStore")
        if src.ndim != 3 or src.dtype.kind != "u" or src.dtype.itemsize not in (1, 2):
            raise ValueError("Expected uint8 or uint16 CT in Z,Y,X order")
        md = src.metadata
        if (md.zarr_format not in (2, 3) or type(md.chunk_grid) is not RegularChunkGrid
                or getattr(md, "storage_transformers", ())
                or any(isinstance(c, ShardingCodec) for c in getattr(md, "codecs", ()))):
            raise ValueError("Strict mode supports unsharded regular Zarr v2/v3 chunks only")
        if src.path and not re.fullmatch(r"[0-9]+", src.path):
            raise ValueError("Open the array directly or choose a numeric level")
        self._root = local_directory(src.store.root)
        self._array = _reader(src, self._root)
        self._prefix = src.path + "/" if src.path else ""
        self.shape, self.dtype, self.chunks = src.shape, src.dtype, src.chunks

    def keys_for(self, selection):
        """Yield just the file keys touched by a contiguous three-axis slice."""
        if not isinstance(selection, tuple) or len(selection) != 3:
            raise TypeError("Expected three Z,Y,X slices")
        spans = []
        for s, length, chunk in zip(selection, self.shape, self.chunks):
            if not isinstance(s, slice) or s.step not in (1, None):
                raise TypeError("Only unit-step rectangular slices are supported")
            lo, hi, _ = s.indices(length)
            spans.append(range(lo // chunk, (hi - 1) // chunk + 1) if lo < hi else range(0))
        for index in product(*spans):
            key = self._array.metadata.encode_chunk_key(index)
            if not re.fullmatch(r"(?:c[./])?[0-9]+[./][0-9]+[./][0-9]+", key):
                raise ValueError("Unsupported Zarr chunk key")
            yield self._prefix + key

    def check(self, selection):
        """Verify intersecting chunk files, without reading payloads."""
        checked = set()
        for key in self.keys_for(selection):
            _check_path(self._root, key, checked)

    def __getitem__(self, selection):
        self.check(selection)
        return self._array[selection]


def require_chunks(src):
    """Return a read-only checked view. Leave the original array unchanged."""
    return _CheckedSlices(src)
