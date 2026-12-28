"""Prepare five local files for Lamina's offline stack viewer.

Select one rectangle of mesh CELLS at level 0. The source must be a local
ZYX unsigned 8/16-bit scan. Mesh XYZ values must already be voxel indices
at that level. No remote sources, guessed registration or padding.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys
import tempfile

import numpy as np
from PIL import Image
import zarr

from chunk_guard import MissingChunk, local_directory, require_chunks
from orient_mesh import geometry, indices, open_source
from render_patch import spacing, surface


MAX_VOXELS = 67_108_864
MAX_SIDE = 512
SIDE = 128


def _regular(path):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Expected a local regular file for {path.name}")
    return st.st_size


def _pitch(mesh, requested):
    if requested is None:
        meta = mesh / "meta.json"
        if not meta.is_file():
            raise ValueError("Supply --pixels-per-cell or a mesh meta.json with scale")
        if _regular(meta) > 1024 * 1024:
            raise ValueError("Large mesh metadata. Supply --pixels-per-cell explicitly")
    elif type(requested) is not int:
        raise ValueError("The sampling pitch must be an integer")
    try:
        if requested is None:
            scale = json.loads(meta.read_bytes())["scale"]
            if not isinstance(scale, list) or not all(type(v) in (float,int) for v in scale):
                raise ValueError("Mesh scale must be a pair of numbers")
        return spacing(mesh, requested)
    except (KeyError, TypeError, OverflowError, RecursionError) as error:
        raise ValueError("Invalid scale in mesh meta.json") from error


def _plane(path, cells):
    """Read only the requested rows of a simple strip TIFF, even in a large grid."""
    top, left, h, w = cells
    size = _regular(path)
    with Image.open(path, formats=("TIFF",)) as image:
        width, height = image.size
        tags = image.tag_v2
        if (image.n_frames != 1 or image.mode != "F" or tags.get(258) != (32,)
                or tags.get(339) != (3,) or tags.get(277, 1) != 1
                or tags.get(274, 1) != 1 or tags.get(262) != 1):
            raise ValueError(f"Expected one top-left grayscale float32 TIFF for {path.name}")
        if left+w >= width or top+h >= height:
            raise ValueError("Selected cells extend beyond the mesh. Include the last vertex")
        if (tags.get(259, 1) == 1 and 273 in tags and 279 in tags and 324 not in tags
                and tags.get(317, 1) == 1 and tags.get(266, 1) == 1):
            rows = tags.get(278, height)
            starts, lengths = tags[273], tags[279]
            if (not isinstance(rows, int) or rows <= 0 or len(starts) != len(lengths)
                    or len(starts) != (height+rows-1)//rows):
                raise ValueError("Invalid TIFF strip layout")
            dtype = "<f4" if tags.prefix == b"II" else ">f4"
            out = np.empty((h+1, w+1), dtype=np.float64)
            with path.open("rb") as f:
                for i in range(h+1):
                    s, row = divmod(top+i, rows)
                    required = 4*width*min(rows, height-s*rows)
                    if starts[s] < 8 or lengths[s] < required or starts[s]+required > size:
                        raise ValueError("Truncated or missing TIFF strip")
                    f.seek(starts[s]+4*(width*row+left))
                    out[i] = np.frombuffer(f.read(4*(w+1)), dtype=dtype, count=w+1)
        else:
            # Pillow can decode other lossless layouts but may load the full image.
            if tags.get(259, 1) not in (1, 5, 8, 32946, 32773) or width*height > 16_777_216:
                raise ValueError("Export the coordinate plane as an uncompressed strip TIFF")
            out = np.asarray(image.crop((left,top,left+w+1,top+h+1)), dtype=np.float64)
    return (height, width), out


def _grid(mesh, cells):
    shape = None
    planes = []
    for axis in "xyz":
        paths = [mesh/(axis+ext) for ext in (".tif", ".tiff") if (mesh/(axis+ext)).is_file()]
        if len(paths) != 1:
            raise ValueError(f"Expected exactly one {axis}.tif or {axis}.tiff")
        dims, plane = _plane(paths[0], cells)
        if shape is not None and shape != dims:
            raise ValueError("Coordinate TIFF dimensions do not match")
        shape = dims
        planes.append(plane)
    return np.stack(planes, axis=-1)


def _origins(grid):
    h, w = grid.shape[:2]
    points = []
    for i, j in indices((0, 0, h-1, w-1)):
        cell = geometry(grid, i, j)
        if cell is None:
            raise ValueError("A vote cell is missing or degenerate")
        points.append(cell[0])
    origins = np.floor(points).astype(np.int64)-63
    if len(np.unique(origins, axis=0)) != 9:
        raise ValueError("The patch must provide nine distinct vote crops. Choose a wider mesh area")
    return origins


def _coverage(grid, pitch, origins):
    """Use the exact browser sampling geometry. Both directions use these offsets."""
    h, w = grid.shape[:2]
    points, normals = surface(grid, (0, 0, h-1, w-1), pitch)
    for depth in range(-8, 9):
        ijk = np.floor(points+depth*normals).astype(np.int32)
        z, y, x = np.moveaxis(ijk, -1, 0)
        covered = np.zeros(x.shape, dtype=bool)
        for oz, oy, ox in origins:
            covered |= ((z >= oz) & (z < oz+127) & (y >= oy) & (y < oy+127)
                        & (x >= ox) & (x < ox+127))
            if covered.all():
                break
        if not covered.all():
            raise ValueError("The nine crops do not cover all 17 layers. Choose a smaller rectangle")


def _plan(grid, shape, pitch):
    if any(n < SIDE or n > 2**52 for n in shape):
        raise ValueError("The scan must be at least 128 voxels on every axis")
    if (not np.isfinite(grid).all() or grid.min() < 0
            or np.any(grid > np.asarray(shape[::-1])-1)):
        raise ValueError("Holes or out-of-scan vertices in the selected mesh rectangle")
    origins = _origins(grid)
    if origins.min() < 0 or np.any(origins+SIDE > shape):
        raise ValueError("A full 128-cubed vote would lie outside the scan. Move the rectangle inward")
    # Include the nine complete cubes and any additional end vertices.
    points = grid[..., ::-1].reshape(-1,3)
    lo = np.minimum(origins.min(0), np.floor(points.min(0)).astype(np.int64))
    hi = np.maximum(origins.max(0)+SIDE, np.ceil(points.max(0)).astype(np.int64)+1)
    if math.prod(map(int, hi-lo)) > MAX_VOXELS:
        raise ValueError("The cropped scan would exceed the browser limit. Choose a smaller rectangle")
    local = (grid-lo[::-1]).astype(np.float32).astype(np.float64)
    if not np.array_equal(local+lo[::-1], grid) or not np.array_equal(local, grid-lo[::-1]):
        raise ValueError("A vertex cannot be translated exactly as float32")
    if not np.array_equal(_origins(local)+lo, origins):
        raise ValueError("The translated mesh would change a vote crop")
    _coverage(local, pitch, origins-lo)
    return local, lo, hi, origins


def _write_scan(src, path, lo, hi):
    """Stream C-order bands, preserving every unsigned CT sample."""
    dtype = np.dtype("<u2" if src.dtype.itemsize == 2 else "u1")
    shape = tuple(map(int, hi-lo))
    spans = tuple(slice(int(a),int(b)) for a,b in zip(lo,hi))
    if hasattr(src, "check"):
        src.check(spans)
    # Plan slab boundaries on chunk edges where possible. The Zarr decoder
    # still needs enough memory to decode a single input chunk.
    zstep = int(src.chunks[0])
    band = max(1, (16*1024*1024)//(shape[1]*shape[2]*dtype.itemsize))
    with path.open("xb") as f:
        np.lib.format.write_array_header_1_0(
            f, dict(descr=dtype.str, fortran_order=False, shape=shape))
        z = spans[0].start
        while z < spans[0].stop:
            end = min(spans[0].stop, z+band)
            if end < spans[0].stop and (end//zstep)*zstep > z:
                end = (end//zstep)*zstep
            slab = np.asarray(src[(slice(z,end), *spans[1:])])
            if slab.shape != (end-z,*shape[1:]) or slab.dtype.kind != "u" or slab.dtype.itemsize != dtype.itemsize:
                raise ValueError("Unexpected CT data or a truncated read")
            f.write(memoryview(np.ascontiguousarray(slab, dtype=dtype)).cast("B"))
            del slab
            z = end
    if path.stat().st_size > 134_283_276:
        raise ValueError("Scan exceeds the file size supported by the browser")
    return dtype.name


def _digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for buf in iter(lambda: f.read(1024*1024), b""):
            h.update(buf)
    return h.hexdigest()


def prepare(source, mesh, output, *, cells, um=None, pixels_per_cell=None, strict=True):
    """Write a new five-file bundle and return its metadata dictionary."""
    if type(strict) is not bool:
        raise ValueError("The chunk policy must be explicit")
    source, mesh = (local_directory(p).resolve(strict=True) for p in (source,mesh))
    out = Path(output)
    if out.name in ("", ".", ".."):
        raise ValueError("Choose a new output directory")
    dest = local_directory(out.parent).resolve(strict=True)/out.name
    if os.path.lexists(dest) or source in dest.parents or mesh in dest.parents:
        raise ValueError("Choose a new output directory outside both inputs")
    if len(cells) != 4 or any(type(n) is not int for n in cells):
        raise ValueError("Specify integer TOP LEFT HEIGHT WIDTH in mesh cells")
    top, left, height, width = cells
    if min(top,left) < 0 or min(height,width) < 3:
        raise ValueError("Use zero-based indices and at least three cells on each axis")
    pitch = _pitch(mesh, pixels_per_cell)
    if max(height,width)*pitch > MAX_SIDE:
        raise ValueError("Each rendered dimension must be at most 512 pixels")
    if um is not None and (not math.isfinite(um) or not 7.5 <= um <= 10.5):
        raise ValueError("Use isotropic spacing between 7.5 and 10.5 micrometres")
    grid = _grid(mesh, cells)
    with zarr.config.set({"async.concurrency":1,"threading.max_workers":1}):
        scan, sp, org = open_source(source, 0, um)
        if not np.all(sp == sp[0]):
            raise ValueError("The browser requires isotropic scan spacing")
        src = require_chunks(scan) if strict else scan
        local, lo, hi, origins = _plan(grid, src.shape, pitch)
        with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".lamina-") as tmp:
            bundle = Path(tmp)/"bundle"
            bundle.mkdir()
            dtype = _write_scan(src, bundle/"ct.npy", lo, hi)
            for i, axis in enumerate("xyz"):
                name = bundle/(axis+".tif")
                Image.fromarray(local[...,i].astype(np.float32)).save(name,format="TIFF",compression="raw")
                with Image.open(name) as image:
                    if not np.array_equal(np.asarray(image,dtype=np.float64), local[...,i]):
                        raise IOError("A mesh plane failed the float32 round trip")
            record = dict(version=1, level=0, cells_yxhw=list(cells), pixels_per_cell=pitch,
                          source_shape_zyx=list(map(int,src.shape)), shape_zyx=(hi-lo).tolist(),
                          origin_zyx=lo.tolist(), stop_zyx_exclusive=hi.tolist(),
                          spacing_um=float(sp[0]), source_origin_zyx_um=org.tolist(),
                          crop_origin_zyx_um=(org+sp*lo).tolist(),
                          vote_origins_zyx=(origins-lo).tolist(), dtype=dtype,
                          chunk_policy="require_files" if strict else "allow_implicit_fill",
                          sha256={k:_digest(bundle/k) for k in ("ct.npy","x.tif","y.tif","z.tif")})
            meta = dict(scale=[1/pitch,1/pitch], lamina=record)
            (bundle/"meta.json").write_text(json.dumps(meta,allow_nan=False,indent=2)+"\n", encoding="utf-8")
            if os.path.lexists(dest):
                raise FileExistsError("Output directory appeared during preparation")
            bundle.rename(dest)
    return meta


def run(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path,help="Local OME-Zarr group or direct level-zero array")
    cli.add_argument("mesh",type=Path,help="Local tifxyz folder at the same level")
    cli.add_argument("output",type=Path,help="New directory outside both inputs")
    cli.add_argument("--cells",type=int,nargs=4,required=True,metavar=("TOP","LEFT","HEIGHT","WIDTH"))
    cli.add_argument("--um",type=float,help="Isotropic voxel spacing in micrometres if not in metadata")
    cli.add_argument("--pixels-per-cell",type=int,help="Integer pitch, overriding mesh metadata")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--require-chunks",dest="strict",action="store_true",default=True,
                       help="Require every intersecting chunk file (default)")
    group.add_argument("--allow-implicit-fill",dest="strict",action="store_false",
                       help="Only for trusted scans where the producer intentionally omitted fill chunks")
    args = cli.parse_args(argv)
    if not args.strict:
        print("Warning, Zarr may silently fill missing chunks. File presence checks are disabled.",file=sys.stderr)
    try:
        meta = prepare(**vars(args))["lamina"]
    except MissingChunk as error:
        print("Stopped. No bundle written.",error,file=sys.stderr)
        return 3
    except (OSError,ValueError,TypeError,LookupError,AttributeError,OverflowError,Image.DecompressionBombError) as error:
        cli.error(str(error))
    print("Prepared",args.output,meta["dtype"],"ZYX",*meta["shape_zyx"])
    print("Origin in source voxels, ZYX",*meta["origin_zyx"])
    print("Select all five files in index.html. Enter",meta["spacing_um"],
          "micrometres. Leave pitch blank for",meta["pixels_per_cell"],"pixels per cell.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
