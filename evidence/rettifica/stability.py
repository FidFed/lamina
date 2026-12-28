"""Check the frozen veto on fixed development cases. These are perturbations,
not additional independent samples. Threads may be set via environment variables."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from guard import estimate


def inputs(folder, fragments):
    for i in [8, 11, 13, 19]:
        yield folder / ('PHerc0800_raw%02d.npz' % i)
    for i in range(1, 9):
        yield fragments / ('PHerc0009B_new%02d.npz' % i)


def variants(x):
    yield 'original', x, np.eye(3)
    r = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    for n in range(1, 4):
        yield 'quarter_' + str(n), np.rot90(x, n, axes=(1, 2)), np.linalg.matrix_power(r, n)
    yield 'flip_z', x[::-1], np.diag([-1., 1., 1.])
    yield 'flip_x', x[:, :, ::-1], np.diag([1., 1., -1.])
    for power in [.9, 1.1]:
        table = np.rint(255. * (np.arange(256) / 255.) ** power).astype('u1')
        yield 'gamma_' + str(power), table[x], np.eye(3)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(x.shape, dtype=np.float32)
    yield 'noise', np.rint(x + noise).clip(0, 255).astype('u1'), np.eye(3)


def run(a):
    rows = []
    for path in inputs(a.direct, a.extra):
        with np.load(path, allow_pickle=False) as dat:
            x = dat['volume']
            ref = np.asarray(dat['normals_zyx'], 'd').reshape(-1, 3).mean(0)
            ref /= np.linalg.norm(ref)
        obj = []
        for k, xx, matrix in variants(x):
            r = estimate(xx)
            n = np.asarray(r['normal_zyx']) @ matrix
            if k == 'original':
                original = n
            obj.append(dict(kind=k, same=float(n @ original), cos=float(n @ ref), **r))
        rows.append(dict(name=path.stem, hash=hashlib.sha256(x.tobytes()).hexdigest(), results=obj))
        print(path.stem, [r['reason'][0] for r in obj], flush=True)
    by_kind = {}
    for kind in (z['kind'] for z in rows[0]['results']):
        r = [z for row in rows for z in row['results'] if z['kind'] == kind]
        by_kind[kind] = dict(min_same=min(z['same'] for z in r),
                             base_wrong=sum(z['cos'] <= 0 and not z['base_ambiguous'] for z in r),
                             proposed_wrong=sum(z['cos'] <= 0 and not z['ambiguous'] for z in r),
                             abstain=sum(z['ambiguous'] for z in r))
    print(by_kind)
    with a.output.open('x', encoding='utf-8') as fp:
        json.dump(dict(summary=by_kind, rows=rows), fp, indent=2, allow_nan=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('direct', 'extra', 'output'):
        parser.add_argument(arg, type=Path)
    opt = parser.parse_args()
    if opt.output.exists():
        raise FileExistsError('Choose a new report name')
    run(opt)
