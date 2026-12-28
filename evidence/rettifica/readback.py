"""Check internal consistency of development reports without any scans."""
import argparse
from pathlib import Path
import math
import numpy as np
from audit_guard import norm, read, vote, compared, TOTALS
from guard import decide


def verify(p):
    rows = read(p/'individual.json')
    grids = read(p/'grids.json')
    metrics = read(p/'metrics.json')
    votes = [s for q in grids for s in q['samples']]
    assert len(rows)==236 and len(grids)==13 and len(votes)==117
    assert len(set(q['hash'] for q in rows+votes)) == 353
    for q in rows+votes:
        m, r = decide(q['score'], q['broad'], q['near_vertical_axis'])
        assert m == q['margin'] and r == q['reason']
        assert q['ambiguous'] == (r != 'ok')
        assert q['base_ambiguous'] == (abs(q['score'])<.003)
        assert not q['base_ambiguous'] or q['ambiguous']
        assert np.allclose(q['normal_zyx'], norm(q['normal_zyx']), atol=1e-6)
        assert q['near_vertical_axis'] == (abs(q['normal_zyx'][0]) > .9)
        assert abs(q['cos']) <= 1.+1.e-10
    for i, count in enumerate(TOTALS,1):
        block=[r for r in rows if r['group']==i]
        assert len(block)==count and compared(block)==metrics['cases'][str(i)]
    for tag,group in [('all_order',set(range(1,10))-{6}), ('radial',{6}), ('rolls',{2,3,4,5,7,8}), ('fragments',{1,9})]:
        assert compared([r for r in rows if r['group'] in group]) == metrics['cases'][tag]
    for g in grids:
        for t in ('base','trial'):
            assert vote([q[t] for q in g['samples']])==g[t]
            assert sum(q[t] is not None for q in g['samples'])==g['n'+t]
            for q in g['samples']:
                skip=q['base_ambiguous' if t=='base' else 'ambiguous'] or abs(q['cos'])<.5
                assert q[t] == (None if skip else 'keep' if q['cos']>0 else 'reverse')
    for s in ['w035','mixed']:
        m=[x for x in grids if x['series']==s]
        for k in ['base','trial']:
            assert metrics['meshes'][s][k]==dict(n=len(m),correct=sum(x[k]==x['expected'] for x in m),
                wrong=sum(x[k] not in ('abstain',x['expected']) for x in m),
                abstain=sum(x[k]=='abstain' for x in m),
                votes=sum(x['n'+k] for x in m))
    for block in metrics['reading'].values():
        parts = [w for k,w in block.items() if k != 'all']
        assert sum(t['n'] for t in parts)==block['all']['n']
        for method in ['mean','initial','trial','reference']:
            for metric in ['ap','auc']:
                value=sum(z[method][metric]*z['n'] for z in parts)/block['all']['n']
                assert math.isclose(value, block['all'][method][metric], rel_tol=1.e-12)
    print('Consistent records for 236 individual cubes and 117 grid positions.')
    print('The reading comparison checks aggregate arithmetic only. Recompute from the original reports with audit_guard.py.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=Path(__file__).with_name('development'))
    verify(parser.parse_args().folder)
