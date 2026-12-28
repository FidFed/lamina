"""Use the pinned Python implementation on the synthetic Node fixtures only."""
from pathlib import Path
import hashlib
import io
import json
import os
import sys
import tempfile

for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np

here = Path(__file__).resolve().parent
source = here.parent
expected = {
    "chunk_guard.py": "8b852f3d6a4fffd82996180ca2e0312c18063b6ffb844a5d423a172242088e73",
    "edge_order.py": "67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb",
    "local_order.py": "f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987",
    "order_io.py": "02efc95b8d3477b1aab9fa64e03c7851e06a7b3c8b69f70fc2ac12be9dee43ff",
    "orient_mesh.py": "e8a46faabfe57094ab8b35e1ad16c55f7adb6090d607a9a1e90ba21dcbfed2c9",
    "render_patch.py": "3b9c34a942c25473515459b107f3d2f4bd19770fe3d4a67a987342b5a6393e0f",
}
for file, sha in expected.items():
    if hashlib.sha256((source / file).read_bytes()).hexdigest() != sha:
        raise ValueError(f"Unexpected reference version for {file}")
sys.path.insert(0,str(source))
from orient_mesh import read_xyz, edge_predict
from render_patch import spacing, render, export


def main():
    # Local, length-delimited test vectors from check-synthetic.cjs.
    raw = sys.stdin.buffer
    fields = json.loads(raw.readline(500))
    lengths = fields["lengths"]
    if len(lengths) != 5 or any(not 0 < k <= 23000000 for k in lengths):
        raise ValueError("Unexpected synthetic fixture sizes")
    scan = np.load(io.BytesIO(raw.read(lengths[0])), allow_pickle=False)
    if scan.shape not in ((192,)*3, (224,)*3) or scan.dtype.kind != "u" or scan.dtype.itemsize not in (1,2):
        raise ValueError("Unexpected synthetic scan")
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        folder = Path(tmp)
        for n, file in zip(lengths[1:], ("x.tif","y.tif","z.tif","meta.json")):
            data = raw.read(n)
            if len(data) != n:
                raise ValueError("Truncated synthetic fixture")
            (folder/file).write_bytes(data)
        if raw.read(1):
            raise ValueError("Extra data after synthetic fixture")
        grid = read_xyz(folder)
        pitch = spacing(folder, None)
        rep, stack = render(scan,grid,edge_predict,np.full(3,fields["um"]),np.zeros(3),pitch)
        rep.update(method="edge",level=0)
        if stack is not None:
            dest = folder / "result"
            export(dest,rep,stack)
            rep = json.loads((dest / "order.json").read_bytes())
            rep["pixel_sha256"] = hashlib.sha256(stack.tobytes()).hexdigest()
        print(json.dumps(rep,allow_nan=False))


if __name__ == "__main__":
    main()
