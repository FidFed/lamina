#!/usr/bin/env python3
"""Read only public PHerc0139 assets. No network unless --download is passed."""
import argparse
from hashlib import sha256
import http.client
from io import BytesIO
import itertools
import json
from pathlib import Path
import re
import ssl
import sys
import numpy as np
from PIL import Image

HOST = "vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com"
SEG = "PHerc0139/segments/20260317000000-w035_2026031718/"
SCAN = "PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/"
STACK = SEG + "surface-volumes/9.362um-1.2m-113keV-volume-20250728140407.zarr/"
MESH = SEG + "mesh/20260317000000-on-20250728140407-9.362um.tifxyz/"
LIMIT = 164_000_000
WINDOWS = {"A": (16,50,208,242), "B": (8,42,208,242), "C": (32,42,148,158),
           "D": (32,48,148,187), "E": (70,80,136,146)}
MANIFEST_HASH = "20b5d6dbcda600a388390aee050ab680941f8c56d96460fdcbaa4d20ac3a30d4"

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(b):
    return sha256(b).hexdigest()

def encode(data):
    return (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)

def read_mesh(read):
    layers = []
    for axis in "zyx":
        with Image.open(BytesIO(read(MESH + axis + ".tif"))) as im:
            layer = np.asarray(im, dtype=np.float32)
            check(layer.shape == (291, 262) and im.mode == "F", "Unexpected TIFF shape or type")
            layers.append(layer)
    return np.stack(layers, axis=-1)

def write_mesh(folder, mesh, meta):
    for axis, layer in zip("zyx", mesh.transpose(2, 0, 1)):
        buf = BytesIO()
        Image.fromarray(np.ascontiguousarray(layer)).save(buf, format="TIFF", compression="raw")
        save(folder / (axis + ".tif"), buf.getvalue())
    good = mesh[np.all(mesh >= 0, axis=-1)][:, ::-1]
    clipped = dict(format="tifxyz", scale=meta["scale"], type="seg", uuid=folder.stem,
                   bbox=[good.min(axis=0).tolist(), good.max(axis=0).tolist()])
    save(folder / "meta.json", encode(clipped))

def points(mesh):
    out = {}
    for name, (y, y1, x, x1) in WINDOWS.items():
        row, col, h, w = (18, 14, 12, 12) if name == "B" else (0, 0, y1-y-1, x1-x-1)
        for i, (fy, fx) in enumerate(itertools.product([.25, .50, .75], repeat=2), 1):
            v, u = int(h*fy)+row, int(w*fx)+col
            a, b = v+y, u+x
            pts = mesh[a:a+2, b:b+2]
            check(pts.shape == (2,2,3) and np.all(pts > 0), "Invalid cell")
            p = pts.mean(axis=(0,1), dtype=np.float64)
            origin = np.floor(p).astype(int)-63
            check(np.all(origin >= 0) and np.all(origin+128 <= [20974,6621,6621]), "Invalid crop")
            out[f"{name}{i:02}"] = dict(window=name, fraction_yx=[fy,fx], cell_local_yx=[v,u],
                cell_global_yx=[a,b], point_zyx=p.tolist(), origin_zyx=origin.tolist())
    return out

def chunks(origin):
    return ["0/" + "/".join(map(str, idx)) for idx in itertools.product(
        *(range(v//128, (v+127)//128+1) for v in origin))]

def write_input(folder, read, mesh, ps):
    meta = json.loads(read(MESH + "meta.json"))
    for name in ("meta.json","x.tif","y.tif","z.tif"):
        save(folder / "originale.tifxyz" / name, read(MESH + name))
    for name, (a,b,c,d) in WINDOWS.items():
        small = mesh[a:b, c:d]
        write_mesh(folder / (name + ".tifxyz"), small, meta)
        if name == "E":
            pad = np.full((450,450,3), -1, dtype=np.float32)
            pad[:10,:10] = small
            write_mesh(folder / "E_pad.tifxyz", pad, meta)
    save(folder / "punti.json", encode(ps))
    vol = folder / "volume.zarr"
    attrs = json.loads(read(SCAN + ".zattrs"))
    attrs["multiscales"][0]["datasets"] = [x for x in attrs["multiscales"][0]["datasets"] if x["path"] == "0"]
    attrs["sparse_example"] = {"chunks":76, "voxel_size_um":9.362, "valid_crops":"../punti.json"}
    save(vol / ".zattrs", encode(attrs))
    for name in (".zgroup", "0/.zarray"):
        save(vol / name, read(SCAN + name))
    need = sorted(set(k for q in ps.values() for k in chunks(q["origin_zyx"])))
    check(len(need) == 76, "Unexpected number of CT chunks")
    for name in need:
        save(vol / name, read(SCAN + name))

def crop(folder, rec):
    origin = np.array(rec["origin_zyx"])
    vol = np.empty((128,)*3, np.uint8)
    count = 0
    for key in chunks(origin):
        p = folder / "volume.zarr" / key
        check(p.stat().st_size == 128**3, "Missing CT block")
        block = np.frombuffer(p.read_bytes(), np.uint8).reshape((128,)*3)
        idx = np.array(list(map(int, key.split("/")[1:])))*128
        low, high = np.maximum(origin, idx), np.minimum(origin, idx)+128
        def region(start):
            return tuple(slice(a,b) for a,b in zip(low-start, high-start))
        vol[region(origin)] = block[region(idx)]
        count += int(np.prod(high-low))
    check(count == 128**3, "Missing CT voxels")
    return vol

def xyz_field(cell, xy):
    # Convention: X is the column index, Y is the row index.
    v00, v01, v10, v11 = cell.reshape(4,3)[:,::-1].astype(float)
    x, y = xy.T[:, :, None]
    pts = (1-y)*((1-x)*v00 + x*v01) + y*((1-x)*v10 + x*v11)
    dx = (1-y)*(v01-v00) + y*(v11-v10)
    dy = (1-x)*(v10-v00) + x*(v11-v01)
    normal = np.cross(dx, dy)
    length = np.linalg.norm(normal, axis=-1, keepdims=True)
    check(length.min() > 0, "Degenerate cell")
    return pts, normal / length

def trilinear(volume, pts):
    ijk = np.floor(pts).astype(int)
    check(ijk.min() >= 0 and ijk.max() <= 126, "Reference outside cube")
    d = pts - ijk
    out = np.zeros(len(pts))
    for corner in itertools.product((0,1), repeat=3):
        q = tuple((ijk+corner).T)
        out += volume[q] * np.prod(np.where(corner, d, 1-d), axis=-1)
    return out

def corr(a,b):
    return float(np.corrcoef(a.ravel(),b.ravel())[0,1])

def reference(read, mesh, rec, volume):
    a,b = rec["cell_global_yx"]
    cell = mesh[a:a+2, b:b+2]
    p0,n0 = xyz_field(cell, np.array([[.5,.5]]))
    check(np.array_equal(p0[0,::-1], rec["point_zyx"]), "Wrong centre")
    y,x = np.indices((20,20)).reshape(2,-1)
    gy,gx = y+20*a, x+20*b
    z = np.zeros((6,400), dtype=float)
    for iy,ix in itertools.product(np.unique(gy//128), np.unique(gx//128)):
        key = STACK + f"0/0/{iy}/{ix}|180224-278527"
        sub = np.frombuffer(read(key), np.uint8).reshape((6,128,128))
        keep = (gy//128 == iy) & (gx//128 == ix)
        z[:,keep] = sub[:, gy[keep]%128, gx[keep]%128]
    scale = np.array(json.loads(read(MESH + "meta.json"))["scale"])
    xy = (np.column_stack([gx,gy]) + .5)*scale - [b,a]
    check(xy.min() > 0 and xy.max() < 1, "Sample outside cell")
    p,n = xyz_field(cell,xy)
    q = p[:,::-1] - rec["origin_zyx"]
    expected = np.stack([trilinear(volume, q + offset*n[:,::-1]) for offset in np.arange(6)-2.5])
    pos = float(np.sqrt(np.mean((z-expected)**2)))
    neg = float(np.sqrt(np.mean((z-expected[::-1])**2)))
    sign = 1 if pos < neg else -1
    central = corr(z[2]+z[3], expected[2]+expected[3])
    direction = corr(z[5]-z[0],expected[5]-expected[0])
    whole = corr(z,expected[::sign])
    def number(x):
        return round(float(x),8)
    return dict(pixels=400, layers=[11,12,13,14,15,16],
        normal_xyz_dx_cross_dy=n0[0].tolist(), stack_sign_xyz=sign,
        stack_direction_zyx=(sign*n0[0,::-1]).tolist(),
        registration_r=number(central), signed_difference_r=number(direction),
        alignment_r=number(whole), rmse_plus=number(pos), rmse_minus=number(neg))

def study(folder, read, mesh, ps):
    ref = {}
    hashes = {}
    for key, rec in ps.items():
        volume = crop(folder, rec)
        hashes[key] = digest(volume.tobytes(order="C"))
        ref[key] = reference(read, mesh, rec, volume)
    return ref, hashes

def manifest():
    b = Path(__file__).with_name("manifest.json").read_bytes()
    check(digest(b) == MANIFEST_HASH, "Manifest integrity check failed")
    m = json.loads(b)
    check(m["schema"] == 1 and m["host"] == HOST and len(m["files"]) == 110,
          "Unexpected source list")
    check(sum(v[0] for v in m["files"].values()) == m["transfer_bytes"] <= LIMIT,
          "Invalid transfer size")
    return m

class Source:
    def __init__(self, m, cache, download):
        self.files = m["files"]
        self.cache = cache
        self.download = download
        self.small = {}
        self.used = 0
        self.seen = set()
        if not download:
            check(cache is not None and cache.is_dir(), "Provide an existing cache directory")

    def read(self, key):
        check(key in self.files, "Unexpected source")
        if key in self.small:
            return self.small[key]
        path, sep, span = key.partition("|")
        check((path.startswith((MESH, SCAN, STACK)) or path == "LICENSE.txt")
              and re.fullmatch(r"[a-zA-Z0-9._/-]+", path)
              and all(v not in ("", ".", "..") for v in path.split("/")), "Unexpected path")
        n, expected = self.files[key]
        check(0 < n <= 128**3, "Unexpected object size")
        headers = {"Accept-Encoding": "identity"}
        if sep:
            check(path.startswith(STACK) and span == "180224-278527" and n == 98304,
                  "Unexpected stack interval")
            headers["Range"] = "bytes=" + span
        if self.download:
            check(self.used+n <= LIMIT, "Download budget exhausted")
            conn = http.client.HTTPSConnection(HOST, timeout=45, context=ssl.create_default_context())
            try:
                conn.request("GET", "/" + path, headers=headers)
                with conn.getresponse() as r:
                    check(r.status == (206 if sep else 200) and int(r.getheader("Content-Length",0)) == n,
                          "Unexpected status code or length")
                    if sep:
                        check(r.getheader("Content-Range", "").startswith("bytes " + span + "/"),
                              "Incorrect byte range")
                    raw = r.read(n+1)
            finally:
                conn.close()
            self.used += n
        else:
            local = self.cache / "cache" / digest(key.encode())
            if not local.is_file():
                local = self.cache / path
                if sep:
                    with local.open("rb") as f:
                        f.seek(180224)
                        raw = f.read(n)
                else:
                    check(local.stat().st_size == n, "Incorrect mirror object size")
                    raw = local.read_bytes()
            else:
                check(local.stat().st_size == n, "Incorrect cached object size")
                raw = local.read_bytes()
        check(len(raw) == n and digest(raw) == expected, "Source mismatch for " + key)
        self.seen.add(key)
        if n < 128**3:
            self.small[key] = raw
        return raw

def assemble(folder, m, source):
    read = source.read
    read("LICENSE.txt")
    read(STACK + ".zgroup")
    attrs = json.loads(read(STACK + ".zattrs"))
    check(attrs["num_slices"] == 28 and attrs["slice_step"] == 1.0, "Incompatible stack")
    for path, shape in ((STACK,[28,5820,5240]), (SCAN,[20974,6621,6621])):
        cfg = json.loads(read(path + "0/.zarray"))
        check(cfg["shape"] == shape and cfg["dtype"] == "|u1" and cfg["compressor"] is None
              and cfg["dimension_separator"] == "/", "Unexpected storage format")
    mesh = read_mesh(read)
    ps = points(mesh)
    write_input(folder, read, mesh, ps)
    ref, hashes = study(folder, read, mesh, ps)
    check(source.seen == set(m["files"]), "Incomplete source verification")
    check(hashes == m["cube_sha256"], "Changed reconstructed CT arrays")
    save(folder / "riferimento.json", encode(ref))
    save(folder / "cubi_sha256.json", encode(hashes))

def verify(folder, m):
    for name, (size, sha) in m["generated"].items():
        p = folder / name
        check(p.stat().st_size == size and digest(p.read_bytes()) == sha, "Incorrect file " + name)
    ps = json.loads((folder / "punti.json").read_bytes())
    original = folder / "originale.tifxyz"
    mesh = read_mesh(lambda key: (original / key[len(MESH):]).read_bytes())
    check(ps == points(mesh), "Wrong point coordinates")
    for name, (a,b,c,d) in WINDOWS.items():
        small = mesh[a:b, c:d]
        for axis, layer in zip("zyx", small.transpose(2,0,1)):
            with Image.open(folder / (name + ".tifxyz") / (axis + ".tif")) as im:
                check(np.array_equal(layer, np.asarray(im)), "Wrong window")
            if name == "E":
                with Image.open(folder / "E_pad.tifxyz" / (axis + ".tif")) as im:
                    arr = np.asarray(im)
                    check(arr.shape == (450,450) and np.array_equal(arr[:10,:10], layer)
                          and np.all(arr[10:] == -1) and np.all(arr[:,10:] == -1),
                          "Wrong padding")
    for key, rec in ps.items():
        cube = crop(folder, rec)
        check(digest(cube.tobytes(order="C")) == m["cube_sha256"][key], "Changed CT " + key)
    print("Verified 110 files, 45 complete CT cubes, 5 windows and the padded E variant.")

def main():
    parser = argparse.ArgumentParser(description="Reproduce 45 registered CT cubes from PHerc0139 w035")
    parser.add_argument("folder", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cache", type=Path, help="Local snapshot directory or mirror")
    group.add_argument("--download", action="store_true", help="Allow verified public S3 downloads")
    group.add_argument("--verify", action="store_true", help="Offline check of an existing reconstruction")
    args = parser.parse_args()
    m = manifest()
    if not args.verify:
        source = Source(m, args.cache, args.download)
        args.folder.mkdir(exist_ok=False)
        assemble(args.folder, m, source)
        print(f"Downloaded {source.used:,} bytes")
    verify(args.folder, m)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, http.client.HTTPException) as exc:
        sys.exit("Stopped: " + str(exc))

