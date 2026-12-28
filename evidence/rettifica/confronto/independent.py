"""Independent replay of the locked two-scale veto comparison.

Python standard library only. Reads the two frozen JSON records, accepts no
model options, and never opens images, models, other scoring scripts or reports.
"""
import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import statistics

EXPECTED_PREDICTIONS = 'c26056c05a6693768d08cac197b30d5ce109578226f4a0995c299a8ecc8b524f'
EXPECTED_REFERENCES = 'bafbbd868de3e8629c3bcaf900bab5e3f7c914a95472a532474981e57af1963f'
METHOD = {
    'guard.py': '338609b53fc84beaef483df275ab9c74793702c609abf06f6a45ac4d3023b36b',
    'local_order.py': 'f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987',
    'PIANO.md': '4fe5276a7dfbda8f8a8d820176d32fcd16d1c990184c075714a7f325dbf14815',
}
PRIMARY = ('PHerc0009B','PHerc0800')


def require(ok, cause):
    if not ok:
        raise ValueError(cause)


def load(path, checksum):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest()==checksum, 'Changed input '+str(path))
    return json.loads(data)


def normalized(v):
    require(len(v)==3 and all(math.isfinite(x) for x in v), 'Invalid vector')
    d = math.hypot(*v)
    require(abs(d-1)<.00001,'Input must already be close to a unit vector')
    return tuple(x/d for x in v)


def pair(reference, p):
    code = reference['id']
    require(p['sha256']==reference['ct_sha256'],code+' mismatched cubes')
    require(reference['normal_increasing'] and not reference['reasons'],code+' invalid reference')
    require(reference['ref_count']>0,code+' empty reference')
    s = p['score']
    b = p['broad']
    require(math.isfinite(s) and math.isfinite(b),code+' non-finite score')
    signed1 = normalized(reference['normal_zyx'])
    signed2 = normalized(p['normal_zyx'])
    cos = math.fsum(u*v for u,v in zip(signed1,signed2))
    near = abs(p['normal_zyx'][0])>.90
    penalty = min(.006,abs(b)*.5) if s*b < 0 else 0.
    m = abs(s)-penalty
    require(math.isclose(m,p['margin'],abs_tol=1.e-15),code+' margin')
    initial = abs(s)>=.003
    trial = m>=.003 and not near
    why = ('near_vertical_axis' if near else 'weak_signal' if not initial else
           'scale_conflict' if not trial else 'ok')
    require(not trial or initial,code+' added a proposal')
    require(near==p['near_vertical_axis'] and why==p['reason'],code+' wrong flag')
    require(initial!=p['base_ambiguous'] and trial!=p['ambiguous'],code+' decision mismatch')
    return dict(id=code,sample=reference['sample'],cos=cos,correct=cos>0,
                initial=initial,trial=trial,abs_score=abs(s),reason=why)


def at_coverage(entries,n):
    if n==0:
        return dict(n=0,threshold=None,tie_count=0,correct_min=0,correct_max=0)
    cut = sorted(q['abs_score'] for q in entries)[-n]
    fixed = [q for q in entries if q['abs_score']>cut]
    tied = [q for q in entries if q['abs_score']==cut]
    remaining = n-len(fixed)
    good = sum(q['correct'] for q in fixed)
    tied_good = sum(q['correct'] for q in tied)
    min_ok = good+max(0,remaining-(len(tied)-tied_good))
    max_ok = good+min(tied_good,remaining)
    return dict(n=n,threshold=cut,tie_count=len(tied),keep_from_tie=remaining,
                correct_min=min_ok,correct_max=max_ok,
                tied=[q['id'] for q in tied],
                wrong_fixed=[q['id'] for q in fixed if not q['correct']])


def describe(items):
    def measure(k):
        proposal = [q for q in items if q[k]]
        n = len(proposal)
        ok = sum(q['correct'] for q in proposal)
        return dict(n=n,correct=ok,wrong=n-ok,abstain=len(items)-n,
                    coverage=n/len(items),agreement=ok/n if n else None,
                    wrong_ids=[q['id'] for q in proposal if not q['correct']])
    initial = measure('initial')
    trial = measure('trial')
    refused = [q for q in items if q['initial'] and not q['trial']]
    discarded_good = [q['id'] for q in refused if q['correct']]
    avoided = [q['id'] for q in refused if not q['correct']]
    require(len(avoided)==initial['wrong']-trial['wrong'],'bad error accounting')
    require(len(discarded_good)==initial['correct']-trial['correct'],'bad pass accounting')
    cosines = sorted(abs(q['cos']) for q in items)
    quartiles = statistics.quantiles(cosines,n=4,method='inclusive')
    angles = dict(min=cosines[0],quartiles=quartiles,max=cosines[-1],
                  below_half=[q['id'] for q in items if abs(q['cos'])<.5])
    return dict(n=len(items),initial=initial,trial=trial,
                coverage_loss=(initial['n']-trial['n'])/len(items),
                dropped_correct=discarded_good,dropped_incorrect=avoided,
                same_coverage=at_coverage(items,trial['n']),abs_cosines=angles)


def disjoint(cases):
    ct, stack = [], []
    for a,b in combinations(cases,2):
        if (a['sample'],a['volume'])!=(b['sample'],b['volume']):
            continue
        def intersects(u,size_u,v,size_v):
            return all(max(i,j)<min(i+size_u,j+size_v) for i,j in zip(u,v))
        def box(x):
            scale = 2**x['level']
            return tuple(s*scale for s in x['origin_zyx']),128*scale
        if intersects(*box(a),*box(b)):
            ct.append([a['id'],b['id']])
        if a['segment']==b['segment'] and intersects(a['ref_origin_yx'],a['ref_width'],b['ref_origin_yx'],b['ref_width']):
            stack.append([a['id'],b['id']])
    return dict(overlapping_ct_pairs=ct,overlapping_stack_pairs=stack)


def test_primary(d):
    n=d['n']
    a,b=d['initial'],d['trial']
    cover=5*b['n']>=4*n
    agree=b['n']>0 and 20*b['correct']>=19*b['n']
    loss=10*(a['n']-b['n'])<=n
    savings=len(d['dropped_incorrect'])
    cost=len(d['dropped_correct'])
    improved = savings>0 and cost<=savings
    return dict(coverage_at_least_80=cover,agreement_at_least_95=agree,
                lost_at_most_10_percentage_points=loss,
                practical_goal=cover and agree and loss,
                avoided_error_with_at_most_one_extra_correct_rejection_per_error=improved,
                all_criteria=cover and agree and loss and improved)


def evaluate(predictions,references):
    p=load(predictions,EXPECTED_PREDICTIONS)
    r=load(references,EXPECTED_REFERENCES)
    require(p['method']==METHOD and p['checked_every'],'Mismatch with fixed protocol')
    require(p['selection']==r['plan']['selection.json'],'Different sampling lists')
    require(r['order']=='unit normal in ZYX pointing toward increasing ordered stack index','Reference convention')
    cases = r['cases']
    ids = {x['id'] for x in cases}
    require(len(cases)==len(ids)==len(set(x['ct_sha256'] for x in cases)),'Duplicate case')
    require(ids==set(p['items']),'Reference set differs from prediction set')
    require(not (ids & {x['id'] for x in r['excluded']}),'Missing case incorrectly scored')
    rows=[pair(t,p['items'][t['id']]) for t in cases]
    samples=Counter(q['sample'] for q in rows)
    primary=describe([t for t in rows if t['sample'] in PRIMARY])
    required=all(samples[s]>=4 for s in PRIMARY)
    groups={s:describe([t for t in rows if t['sample']==s]) for s in sorted(samples)}
    exclusions=[{k:t[k] for k in ('id','sample','reasons')} for t in r['excluded']]
    combined=describe(rows)
    return dict(predictions_sha256=EXPECTED_PREDICTIONS,references_sha256=EXPECTED_REFERENCES,
                method=METHOD, selection=p['selection'], minimum_counts=required,
                primary=primary, criteria=test_primary(primary) if required else None,groups=groups,
                secondary=describe([t for t in rows if t['sample'] not in PRIMARY]),
                descriptive_all=combined,within_sample=disjoint(cases),
                excluded=exclusions,items=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('predictions',type=Path)
    parser.add_argument('references',type=Path)
    parser.add_argument('--out',type=Path)
    a=parser.parse_args()
    res=evaluate(a.predictions,a.references)
    if a.out:
        with a.out.open('x',encoding='utf-8') as fp:
            json.dump(res,fp,allow_nan=False,indent=2)
    for k,v in {**res['groups'],'primary':res['primary'],'secondary':res['secondary'],'all':res['descriptive_all']}.items():
        print(k,v['n'],[(v[t]['correct'],v[t]['wrong'],v[t]['abstain']) for t in ['initial','trial']],v['same_coverage'])
    print(res['criteria'])
    print(res['within_sample'])
