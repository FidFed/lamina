"""Transfer a local stack-side estimate to an unsigned vc_reader sheet axis.

The adapter needs NumPy only. Input vectors from the two tools use opposite
axis orders. Lamina has already applied the sign of its texture statistic.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Orientation:
    """Signed views have the native XYZ+gap layout, with all-zero abstentions."""

    unoriented_xyz_gap: np.ndarray
    inward_xyz_gap: np.ndarray
    outward_xyz_gap: np.ndarray
    status: np.ndarray | str
    accepted: np.ndarray | bool
    sign: np.ndarray | int
    cosine: np.ndarray | float
    normal_convention: str = "inward"

    @property
    def recto_xyz_gap(self):
        """Alias for the predicted stack-positive (inward) orientation."""
        return self.inward_xyz_gap


def _real(value, name):
    a = np.asarray(value)
    if a.dtype.kind not in "uif":
        raise TypeError(f"{name} must contain real numbers")
    return a


def orient_sheet_normals(normal_xyz_gap, normal_zyx, score, *, ambiguous=None,
                         min_strength=0.003, min_abs_dot=0.5):
    """Orient an existing axis without replacing it by a cube-wide estimate.

    Pass one (4,), (3,), scalar triplet, or (B,4), (B,3), (B,) arrays.
    No broadcasting is performed. Optional ambiguous flags have the same
    shape as score. An explicit True always vetoes the orientation.

    sign multiplies the native XYZ vector to obtain the inward view (+1 or
    -1, with 0 for abstention). cosine is the pre-flip signed dot product
    of unit directions, or NaN when the two directions cannot be compared.
    These diagnostics are geometric measurements, not probabilities.
    """
    a = _real(normal_xyz_gap, "normal_xyz_gap")
    b = _real(normal_zyx, "normal_zyx")
    s = _real(score, "score")
    if a.ndim not in (1, 2) or a.shape[-1] != 4:
        raise ValueError("normal_xyz_gap must have shape (4,) or (B,4)")
    batch = a.shape[:-1]
    if b.shape != batch+(3,) or s.shape != batch:
        raise ValueError("normal_zyx and score must match the native batch")
    if ambiguous is None:
        flag = np.zeros(batch, dtype=bool)
    else:
        flag = np.asarray(ambiguous)
        if flag.dtype.kind != "b" or flag.shape != batch:
            raise ValueError("ambiguous must be boolean and match score")
    if not np.isfinite(min_strength) or min_strength < 0:
        raise ValueError("min_strength must be finite and nonnegative")
    if not 0 <= min_abs_dot <= 1:
        raise ValueError("min_abs_dot must be in [0,1]")

    # Keep untouched copies of native float32/64 values, including the gap.
    raw = a.astype(np.result_type(a.dtype, np.float32), copy=True)
    native = raw.reshape(-1, 4)
    axis = native[:, :3].astype(np.float64)
    side = b.reshape(-1, 3)[:, ::-1].astype(np.float64)
    scores = s.reshape(-1).astype(np.float64)
    gap = native[:, 3]
    with np.errstate(over="ignore", invalid="ignore"):
        na = np.linalg.norm(axis, axis=1)
        nb = np.linalg.norm(side, axis=1)
    axis_ok = ((np.abs(na-1) <= 1.e-3) & (gap > 1.e-6) & (gap <= 1.00001))
    side_ok = (np.abs(nb-1) <= 1.e-3) & np.isfinite(scores)
    valid = axis_ok & side_ok
    dot = np.full(len(native), np.nan, dtype=np.float64)
    dot[valid] = np.clip(
        np.sum(axis[valid] * side[valid], axis=1) / (na[valid] * nb[valid]), -1., 1.)
    weak = flag.reshape(-1) | (np.abs(scores) < min_strength) | (scores == 0)
    disagree = (np.abs(dot) < min_abs_dot) | (dot == 0)
    status = np.select(
        [~axis_ok, ~side_ok, weak, disagree],
        ["invalid_axis", "invalid_side", "weak_signal", "axis_disagreement"],
        default="ok")
    accepted = status == "ok"
    sign = np.where(accepted, np.where(dot > 0, 1, -1), 0).astype(np.int8)
    inward = np.zeros_like(native)
    inward[accepted, :3] = native[accepted, :3] * sign[accepted, None]
    inward[accepted, 3] = gap[accepted]
    outward = inward.copy()
    outward[accepted, :3] *= -1

    def squeeze(x):
        return x if batch else x[0].item()

    return Orientation(raw, inward.reshape(a.shape), outward.reshape(a.shape),
                       squeeze(status), squeeze(accepted), squeeze(sign), squeeze(dot))


def sheet_normal_inputs(cubes, origins_zyx):
    """Build the exact native 109³ contexts at centres of real 128³ crops.

    Inputs are (B,128,128,128) uint8, global integer voxel origins (B,3).
    Outputs are C-contiguous (B,109,109,109) patches in BZYX order and
    (B,3) float32 offsets in XYZ order for vc_reader.sheet_normal.sheet_normals.
    The coordinates refer to the same pyramid level as the supplied data.
    """
    cubes = np.asarray(cubes)
    origins = np.asarray(origins_zyx)
    if cubes.ndim != 4 or cubes.shape[1:] != (128,)*3 or cubes.dtype != np.uint8:
        raise ValueError("expected (B,128,128,128) uint8 CT")
    if (origins.shape != (len(cubes), 3) or origins.dtype.kind not in "iu"
            or np.any(origins < 0) or np.any(origins >= 2**51)):
        raise ValueError("expected (B,3) nonnegative integer voxel origins")
    # floor((origin+63.5)/3)*3 - 54 - origin = 9 - (origin mod 3).
    rem = (origins % 3).astype(np.intp)
    offsets = np.ascontiguousarray(rem[:, ::-1] + .5, dtype=np.float32)
    patches = np.empty((len(cubes), 109, 109, 109), dtype=np.uint8)
    for i, (z, y, x) in enumerate(9-rem):
        patches[i] = cubes[i, z:z+109, y:y+109, x:x+109]
    return patches, offsets
