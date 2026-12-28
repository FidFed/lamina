#!/usr/bin/env python3
"""Read only public CT and surface samples. No network unless --download is passed."""
import os
for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request
from urllib.parse import urlparse
import itertools
import json
import re
import ssl
import struct
import sys
import numpy as np
from PIL import Image

REV = "d9e4df7959bed7b4882ec2e5f2c2c79e214e9738"
HF = "https://huggingface.co/datasets/broekzak/herculex_sheets/resolve/" + REV + "/"
S3 = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
TARGETS = {
    "PHerc0358": ("20250821151737","20260922235631",14744,7783),
    "PHerc0826": ("20250821151701","20260808113303",16920,8169),
}
SHAPES = {"PHerc0358":(1328, 81499), "PHerc0826":(1922, 75178)}
ROWS = {"PHerc0358":300, "PHerc0826":430}
AXIS_END = {"PHerc0358":1293, "PHerc0826":958}
MANIFEST_HASH = "63ad0b10cdd05fa94fb0481a5ba4d14f8949b84968820632d2ea4d598c86a428"

def mesh(name):
    t = TARGETS[name][0]
    return HF + "old/" + name + "/" + name + "-hx4-" + t + "/tifxyz/"

def ct(name):
    return S3 + name + "/volumes/" + TARGETS[name][0] + "-9.362um-1.2m-113keV-masked.zarr/"

def axis(name):
    a,b = TARGETS[name][:2]
    return S3 + name + "/representations/umbilicus/" + a + "-umbilicus-" + b + ".json"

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

def line_from_prefix(b, name):
    rows = [json.loads(obj) for obj in re.findall(rb"\{[^{}]*\}", b)]
    line = np.array([[s[k] for k in ("x", "y", "z")] for s in rows], dtype=np.float64)
    check(np.all(np.diff(line[:,2]) > 0) and line[-1,2] < TARGETS[name][2]*2//3 - 128, "Unexpected axis")
    return line

def surface_band(read, name):
    dims = SHAPES[name]
    rows = ROWS[name]
    w = dims[1]
    lo = 272 + rows*w*4
    hi = lo + 9*w*4 - 1
    layers = []
    for axis_name in "zyx":
        source = mesh(name) + axis_name + ".tif"
        head = read(source + "|0-271")
        check(head[:10] == b"II*\x00\x08\x00\x00\x00\x0f\x00", "Unexpected TIFF signature")
        tags = {tag:val for tag,kind,count,val in (struct.unpack_from("<HHII",head,10+12*i) for i in range(15))}
        check([tags[i] for i in (256,257,258,259,273,277,278,279,339)] ==
              [w,dims[0],32,1,272,1,dims[0],dims[0]*w*4,3], "Unexpected TIFF layout")
        b = read(source + f"|{lo}-{hi}")
        a = np.frombuffer(b,dtype="<f4").reshape((9,w))
        if axis_name == "z":
            check(np.all((a < TARGETS[name][2]*2//3-128) | ~np.isfinite(a)), "Z beyond limit")
        layers.append(a)
    return np.stack(layers[::-1],axis=2)

def write_mesh(folder, grid, meta):
    for axis_name,layer in zip("xyz", grid.transpose(2,0,1)):
        buf = BytesIO()
        Image.fromarray(np.ascontiguousarray(layer)).save(buf, format="TIFF", compression="raw")
        save(folder / (axis_name + ".tif"), buf.getvalue())
    good = grid.reshape(-1,3)
    small = dict(format="tifxyz", scale=meta["scale"], type="seg", uuid=folder.stem,
                 bbox=[good.min(axis=0).tolist(), good.max(axis=0).tolist()])
    save(folder / "meta.json", encode(small))

def read_mesh(folder):
    layers = []
    for axis_name in "xyz":
        with Image.open(folder / (axis_name + ".tif")) as im:
            check(im.mode == "F" and im.size == (5,5), "Unexpected TIFF")
            layers.append(np.asarray(im,dtype=np.float32))
    return np.stack(layers,axis=2)

def chunks(origin):
    return ["0/" + "/".join(map(str,idx)) for idx in itertools.product(
        *(range(v//128,(v+127)//128+1) for v in origin))]

def crop(folder, rec):
    origin = np.array(rec["origin_zyx"])
    vol = np.empty((128,)*3, np.uint8)
    count = 0
    for key in chunks(origin):
        p = folder / rec["sample"] / "volume.zarr" / key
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

def describe_cell(q, line):
    col = .5*((q[0,1]-q[0,0]) + (q[1,1]-q[1,0]))
    row = .5*((q[1,0]-q[0,0]) + (q[1,1]-q[0,1]))
    n = np.cross(col, row)
    length = np.linalg.norm(n)
    check(100 <= length <= 490, "Degenerate cell")
    n /= length
    p = q.mean(axis=(0,1), dtype=np.float64)
    x,y,z = p
    check(line[0,2] <= z <= line[-1,2], "Outside official axis")
    target = np.array([np.interp(z, line[:,2], line[:,j]) for j in (0,1)] + [z])
    u = target - p
    radius = np.linalg.norm(u)
    check(radius >= 850, "Too close to axis")
    u /= radius
    dot = float(n @ u)
    check(abs(dot) >= .94, "Insufficient radial agreement")
    return p,n,target,u,radius,dot

def register(grid, line, rec):
    name, window = rec["sample"], rec["window"]
    zdim, side = TARGETS[name][-2:]
    g = grid.astype(np.float64)
    bounds = [side-128, side-128, zdim//3-128]
    check(g.shape == (5,5,3) and np.isfinite(g).all() and np.all(g >= 128)
          and np.all(g < bounds), "Invalid surface vertices")
    check(g[...,2].min() >= line[0,2] and g[...,2].max() <= line[-1,2], "Axis range")
    for dim in (0,1):
        edges = np.linalg.norm(np.diff(g,axis=dim),axis=-1)
        check(edges.min() >= 8 and edges.max() <= 24, "Distorted cell")
    cells = {(i,j):describe_cell(g[i:i+2,j:j+2],line) for i,j in itertools.product(range(4),repeat=2)}
    normals = np.array([v[1] for v in cells.values()])
    mean = normals.mean(axis=0)
    cosine = normals @ (mean/np.linalg.norm(mean))
    dots = np.array([v[-1] for v in cells.values()])
    check(cosine.min() >= .985 and np.all(np.sign(dots) == np.sign(dots[0])),
          "Inconsistent local normals")
    positions, controls = {}, {}
    samples = itertools.product((1,2,3), repeat=2)
    for k,(i,j) in enumerate(samples,1):
        p,n,target,u,radius,dot = cells[(i,j)]
        origin = np.floor(p[::-1]).astype(int) - 63
        key = f"{window}{k:02}"
        positions[key] = dict(sample=name, window=window, fraction_yx=[i/4,j/4],
                cell_local_yx=[i,j], cell_global_yx=[rec["row"]+i, rec["col"]+j],
                point_zyx=p[::-1].tolist(), origin_zyx=origin.tolist())
        controls[key] = dict(normal_xyz_dx_cross_dy=n.tolist(), axis_xyz=target.tolist(),
                radial_direction_zyx=u[::-1].tolist(), radius_vox=float(radius),
                radial_dot_xyz=dot, radial_sign_xyz=int(np.sign(dot)))
    check(len(set(tuple(v["origin_zyx"]) for v in positions.values())) == 9, "Duplicate cubes")
    return positions, controls

def validate_set(m, positions, refs):
    check(len(positions) == len(refs) == 72, "Expected 72 cubes")
    for name in TARGETS:
        entries = [v for v in m["windows"] if v["sample"] == name]
        check(len(entries) == 4, "Expected four windows per volume")
        other = {tuple(np.array(v)//128) for v in m["prior_origins"][name]}
        centers, cols, signs = [], [], []
        for rec in entries:
            w = rec["window"]
            center = np.array(positions[w+"05"]["point_zyx"])
            signs.append(refs[w+"05"]["radial_sign_xyz"])
            check(all(np.linalg.norm(center-c) >= 1000 for c in centers), "Nearby windows")
            centers.append(center)
            check(all(abs(rec["col"]-c) >= 128 for c in cols), "Nearby mesh windows")
            cols.append(rec["col"])
            keys = {k for p in positions.values() if p["window"] == w for k in chunks(p["origin_zyx"])}
            indices = {tuple(map(int,k.split("/")[1:])) for k in keys}
            check(len(indices)==8 and not (indices & other), "Shared CT blocks")
            check(all((p[0]+1)*128 <= TARGETS[name][2]//3-128 for p in indices), "Invalid CT depth")
            other.update(indices)
        check(sorted(signs)==[-1,-1,1,1], "Unbalanced radial signs")


def check_selection(m, name, band, line):
    """Repeat the geometry-only search over the fixed nine-row band."""
    nz, side = TARGETS[name][-2:]
    g = band.astype(np.float64)
    valid = np.all(np.isfinite(g) & (g >= 128) & (g < [side-128,side-128,nz//3-128]),axis=-1)
    valid &= (g[...,2] >= line[0,2]) & (g[...,2] <= line[-1,2])
    a,b,c,d = g[:-1,:-1],g[:-1,1:],g[1:,:-1],g[1:,1:]
    ok = valid[:-1,:-1] & valid[:-1,1:] & valid[1:,:-1] & valid[1:,1:]
    for e in (b-a,d-c,c-a,d-b):
        length = np.linalg.norm(e,axis=-1)
        ok &= (length >= 8) & (length <= 24)
    p = .25*(a+b+c+d)
    normal = np.cross(.5*((b-a)+(d-c)), .5*((c-a)+(d-b)))
    area = np.linalg.norm(normal,axis=-1)
    ok &= (area >= 100) & (area <= 490)
    normal /= np.maximum(area[...,None],1.e-9)
    radial = np.stack([np.interp(p[...,2],line[:,2],line[:,j])-p[...,j] for j in (0,1)],axis=-1)
    radius = np.linalg.norm(radial,axis=-1)
    ok &= radius >= 850
    dot = (normal[:,:,:2]*radial).sum(axis=2) / np.maximum(radius,1.e-9)
    occupied = {tuple(np.array(v)//128) for v in m["prior_origins"][name]}
    selected = []
    for sign in (1,-1):
        possible = np.lib.stride_tricks.sliding_window_view(ok & (dot*sign >= .94),(4,4)).all(axis=(2,3))
        candidates = []
        for i,j in zip(*np.where(possible)):
            normals = normal[i:i+4,j:j+4]
            avg = normals.mean(axis=(0,1))
            cos = float((normals@(avg/np.linalg.norm(avg))).min())
            if cos < .985:
                continue
            centers = p[i+1:i+4,j+1:j+4]
            origins = np.floor(centers[...,::-1]).astype(int)-63
            lo,hi = origins.min(axis=(0,1))//128, (origins.max(axis=(0,1))+127)//128
            if (hi[0]+1)*128 > nz//3-128 or np.prod(hi-lo+1) != 8:
                continue
            blocks = set(itertools.product(*(range(v,w+1) for v,w in zip(lo,hi))))
            rank = (float(np.abs(dot[i:i+4,j:j+4]).min()),cos,-int(i),-int(j))
            candidates.append((rank,(int(i)+ROWS[name],int(j)),centers[1,1],blocks))
        for _ in range(2):
            possible = [t for t in candidates if not (t[3] & occupied)
                        and all(abs(t[1][1]-q[1][1]) >= 128 and np.linalg.norm(t[2]-q[2]) >= 1000
                                for q in selected)]
            check(possible, "Missing eligible windows")
            chosen = max(possible, key=lambda t:t[0])
            selected.append(chosen)
            occupied.update(chosen[3])
    def order(q):
        return digest(f"{name}/{q[1][0]}/{q[1][1]}".encode())
    observed = [q[1] for q in sorted(selected,key=order)]
    expected = [(q["row"],q["col"]) for q in m["windows"] if q["sample"]==name]
    check(observed == expected, "Different geometric selection")
    print("Geometric selection reproduced", name)

def create_inputs(folder, m, read):
    ps, refs = {}, {}
    check(b"Attribution-NonCommercial 4.0" in read(S3+"LICENSE.txt"), "Unexpected scan license")
    check(b"license: cc-by-nc-4.0" in read(HF+"README.md"), "Unexpected mesh license")
    for name in TARGETS:
        current = folder / name
        meta = json.loads(read(mesh(name)+"meta.json"))
        check(meta["scale"] == [.0625,.0625] and meta["volume_id"] == TARGETS[name][0], "Wrong mesh scale")
        band = surface_band(read, name)
        line = line_from_prefix(read(axis(name)+f"|0-{AXIS_END[name]}"), name)
        check_selection(m, name, band, line)
        for rec in m["windows"]:
            if rec["sample"] != name:
                continue
            row = rec["row"] - ROWS[name]
            col = rec["col"]
            grid = band[row:row+5,col:col+5]
            coords, control = register(grid, line, rec)
            write_mesh(current / (rec["window"]+".tifxyz"), grid, meta)
            ps.update(coords)
            refs.update(control)
    validate_set(m, ps, refs)
    save(folder / "punti.json", encode(ps))
    for name in TARGETS:
        vol = folder / name / "volume.zarr"
        attrs = json.loads(read(ct(name)+".zattrs"))
        attrs["multiscales"][0]["datasets"] = [s for s in attrs["multiscales"][0]["datasets"] if s["path"] == "0"]
        attrs["sparse_example"] = {"chunks":32, "voxel_size_um":9.362, "valid_crops":"../../punti.json"}
        save(vol / ".zattrs", encode(attrs))
        save(vol / ".zgroup", read(ct(name)+".zgroup"))
        original = read(ct(name)+"0/.zarray")
        cfg = json.loads(original)
        nz,side = TARGETS[name][-2:]
        check(cfg["shape"] == [nz,side,side] and cfg["dtype"] == "|u1" and cfg["compressor"] is None
              and cfg["dimension_separator"] == "/" and cfg["chunks"]==[128]*3, "Unexpected volume layout")
        save(vol / "0/.zarray", original)
        needed = sorted(set(k for q in ps.values() if q["sample"]==name for k in chunks(q["origin_zyx"])))
        check(len(needed) == 32, "Unexpected number of blocks")
        for key in needed:
            save(vol / key, read(ct(name)+key))
    cubes = {k:digest(crop(folder,rec).tobytes(order="C")) for k,rec in ps.items()}
    save(folder / "cubi_sha256.json", encode(cubes))
    save(folder / "riferimento.json", encode(refs))
    return ps, refs, cubes

MAX_TOTAL = 152_000_000
MAX_OBJECT = 3_000_000

def manifest():
    b = Path(__file__).with_name("manifest.json").read_bytes()
    check(digest(b) == MANIFEST_HASH, "Manifest integrity check failed")
    m = json.loads(b)
    check(m["schema"] == 1 and m["revision"] == REV and len(m["files"]) == 88,
          "Unexpected source list")
    check(sum(v[0] for v in m["files"].values()) == m["transfer_bytes"] <= MAX_TOTAL,
          "Incorrect transfer size")
    return m

class PublicRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old = urlparse(req.full_url)
        new = urlparse(newurl)
        allowed = {"huggingface.co", "us.aws.cdn.hf.co"}
        check(old.hostname in allowed and new.hostname in allowed and new.scheme == "https"
              and new.port in (None,443) and new.username is None and new.password is None,
              "Redirect outside allowed Hugging Face hosts")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

class Source:
    def __init__(self, m, cache, download):
        self.files = m["files"]
        self.cache = cache
        self.download = download
        self.small = {}
        self.used = 0
        self.seen = set()
        if download:
            self.opener = build_opener(ProxyHandler({}), PublicRedirects(),
                                       HTTPSHandler(context=ssl.create_default_context()))
        else:
            check(cache is not None and cache.is_dir(), "Provide an existing cache directory")

    def read(self, key):
        check(key in self.files, "Unexpected source")
        if key in self.small:
            return self.small[key]
        url, sep, span = key.partition("|")
        check(url.startswith((HF,S3)) and ".." not in url and not urlparse(url).query,
              "Unexpected data path")
        n, expected = self.files[key]
        check(0 < n <= MAX_OBJECT, "Invalid source object size")
        headers = {"Accept-Encoding":"identity"}
        if sep:
            check(re.fullmatch(r"[0-9]+-[0-9]+", span), "Incorrect range")
            lo,hi = map(int,span.split("-"))
            check(hi-lo+1 == n, "Unexpected interval length")
            headers["Range"] = "bytes=" + span
        if self.download:
            check(self.used+n <= MAX_TOTAL, "Download budget exhausted")
            with self.opener.open(Request(url,headers=headers),timeout=45) as r:
                check(r.status == (206 if sep else 200), "Invalid response status")
                if sep:
                    check(r.getheader("Content-Range","").startswith("bytes " + span + "/"),
                          "Invalid source range")
                raw = r.read(n+1)
            self.used += n
        else:
            local = self.cache / "cache" / digest(key.encode())
            if not local.is_file():
                prefix = "hf" if url.startswith(HF) else "s3"
                path = url[len(HF) if prefix=="hf" else len(S3):]
                check(re.fullmatch(r"[a-zA-Z0-9._/-]+", path)
                      and all(p not in ("",".","..") for p in path.split("/")), "Bad local path")
                local = self.cache / prefix / path
                if sep:
                    with local.open("rb") as f:
                        f.seek(lo)
                        raw = f.read(n)
                else:
                    check(local.stat().st_size == n, "Unexpected mirror object size")
                    raw = local.read_bytes()
            else:
                check(local.stat().st_size == n, "Unexpected cached object size")
                raw = local.read_bytes()
        check(len(raw)==n and digest(raw)==expected, "Source mismatch for " + url)
        self.seen.add(key)
        if n < 128**3:
            self.small[key] = raw
        return raw

def verify(folder, m):
    for name, (size, sha) in m["generated"].items():
        p = folder / name
        check(p.stat().st_size == size and digest(p.read_bytes()) == sha, "Incorrect file " + name)
    ps = json.loads((folder / "punti.json").read_bytes())
    refs = json.loads((folder / "riferimento.json").read_bytes())
    validate_set(m, ps, refs)
    for rec in m["windows"]:
        grid = read_mesh(folder / rec["sample"] / (rec["window"]+".tifxyz"))
        for k,(i,j) in enumerate(itertools.product((1,2,3),repeat=2),1):
            ident = rec["window"]+f"{k:02}"
            point = grid[i:i+2,j:j+2].mean(axis=(0,1), dtype=np.float64)[::-1]
            check(np.array_equal(point, ps[ident]["point_zyx"]), "Wrong sample centre")
            check(np.array_equal(np.floor(point).astype(int)-63, ps[ident]["origin_zyx"]),
                  "Wrong sample origin")
            cube = crop(folder,ps[ident])
            check(digest(cube.tobytes(order="C")) == m["cube_sha256"][ident], "Changed CT " + ident)
    print("Verified 105 files, 72 complete CT cubes, 8 disjoint windows and radial references.")

def main():
    parser = argparse.ArgumentParser(description="Reproduce 8 original local surface windows and 72 CT cubes")
    parser.add_argument("folder", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cache", type=Path, help="Local snapshot directory or mirror")
    group.add_argument("--download", action="store_true", help="Allow verified public HF and AWS downloads")
    group.add_argument("--verify", action="store_true", help="Offline check of an existing reconstruction")
    args = parser.parse_args()
    m = manifest()
    if not args.verify:
        source = Source(m, args.cache, args.download)
        args.folder.mkdir(exist_ok=False)
        _, _, hashes = create_inputs(args.folder, m, source.read)
        check(source.seen == set(m["files"]), "Incomplete source verification")
        check(hashes == m["cube_sha256"], "Changed reconstructed CT arrays")
        print(f"Downloaded {source.used:,} bytes")
    verify(args.folder, m)

if __name__ == "__main__":
    try:
        main()
    except (OSError,ValueError) as exc:
        sys.exit("Stopped: " + str(exc))

