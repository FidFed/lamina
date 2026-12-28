"""Local test oracle for Node. Reads only unsigned CT bytes on stdin."""
import hashlib
import json
import os
from pathlib import Path
import sys

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np

HERE = Path(__file__).resolve().parent


def trusted(filename, candidates, sha256):
    p = next((folder / filename for folder in candidates if (folder / filename).is_file()), None)
    if p is None or hashlib.sha256(p.read_bytes()).hexdigest() != sha256:
        raise ValueError(f"Missing or modified test reference {filename}")
    return p


edge = trusted("edge_order.py", [HERE, HERE.parent, HERE.parent / "ricalibrare"],
               "67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb")
base = trusted("local_order.py", [HERE, HERE.parent, HERE.parent / "entry"],
               "f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987")
sys.path[:0] = [str(edge.parent), str(base.parent)]
import local_order
import edge_order

if Path(edge_order.__file__).resolve() != edge or Path(local_order.__file__).resolve() != base:
    raise RuntimeError("Python imported an unexpected estimator")

print(json.dumps(dict(python=sys.version.split()[0], numpy=np.__version__)), flush=True)
while True:
    payload = sys.stdin.buffer.read(128**3)
    if not payload:
        break
    data = np.frombuffer(payload, dtype=np.uint8).reshape((128,)*3)
    result = edge_order.estimate(data)
    print(json.dumps(result, allow_nan=False), flush=True)
