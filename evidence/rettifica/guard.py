"""Conservative two-scale veto for Lamina. Requires NumPy and local_order.py.
Call estimate(zyx_cube) or pass --stdin and exactly 128**3 unsigned bytes.
The broad statistic is used only to withhold uncertain choices.
"""
from pathlib import Path
import argparse
import json
import sys
import numpy as np

_HERE = Path(__file__).resolve().parent
for _d in (_HERE, _HERE.parent / 'entry', _HERE.parent):
    if (_d / 'local_order.py').is_file():
        sys.path.insert(0, str(_d))
        break
from local_order import _basis, _view, _surface, _statistic


def broad_evidence(view):
    """Empirical broad correlation in scanner-aligned local coordinates."""
    mu = np.mean(view, dtype='d')
    sigma = max(float(np.std(view, dtype='d')), 1.e-5)
    v = ((view - mu) / sigma).clip(-3, 3).astype('f')

    def diff(axis, radius):
        box = [slice(16, 113), slice(10, 86), slice(10, 86)]
        off = box[axis]

        def take(n):
            box[axis] = slice(off.start + n, off.stop + n)
            return v[tuple(box)]

        return take(radius) - take(-radius)

    gw, gu, gv = (diff(i, 8) ** 2 for i in range(3))
    return float(np.mean((gu - gv) / (.25 + gw + gu + gv) * diff(0, 1),
                         dtype='d'))


def decide(score, broad, near):
    """Adverse evidence may suppress, but never reverse, the fine decision."""
    penalty = .5 * min(.012, max(0., -np.sign(score) * broad))
    margin = abs(score) - penalty
    if near:
        reason = "near_vertical_axis"
    elif abs(score) < .003:
        reason = "weak_signal"
    elif margin < .003:
        reason = "scale_conflict"
    else:
        reason = "ok"
    return float(margin), reason


def estimate(x):
    """Input is one uint8 (128,128,128) CT cube. No metadata or labels.

    Only use the proposed normal when ambiguous is false. The underlying
    normal and score are unchanged to allow direct baseline comparison.
    The returned margin is a signed surplus over zero, not a probability.
    """
    x = np.asarray(x)
    if x.shape != (128,) * 3 or x.dtype != np.uint8:
        raise ValueError('Expected exactly one uint8 128x128x128 crop in ZYX order')
    if x.min() == x.max():
        raise ValueError('A constant crop has no identifiable direction')
    frame, ten, _ = _basis(x)
    view = _view(x, frame, _surface(frame, ten))
    score = _statistic(view)
    broad = broad_evidence(view)
    near = bool(abs(frame[0, 0]) > .9)
    margin, reason = decide(score, broad, near)
    sign = 1 if score >= 0 else -1
    return dict(normal_zyx=(sign * frame[0]).tolist(), score=score,
                ambiguous=reason != 'ok', near_vertical_axis=near,
                base_ambiguous=abs(score) < .003, broad=broad,
                margin=margin, reason=reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stdin', action='store_true', required=True,
                        help='One z-y-x uint8 crop, X varying fastest')
    parser.parse_args()
    buf = sys.stdin.buffer.read(128**3 + 1)
    if len(buf) != 128**3:
        parser.error('Input length must be exactly 2097152 bytes')
    try:
        result = estimate(np.frombuffer(buf, dtype=np.uint8).reshape((128,) * 3))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, allow_nan=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
