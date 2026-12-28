"""Replay the two-scale direction veto on the 353 historical Lamina arrays.

Use original extracted Lamina root as --entry. See FIELD.md for the source
folders and read README.md here for the development-only interpretation.
"""
from pathlib import Path
import argparse
import json
import hashlib
import re
import sys
import time
import numpy as np
from guard import estimate

TOTALS = (16,20,16,24,48,40,24,32,16)
def norm(a):
    a = np.asarray(a,'d')
    return a / np.linalg.norm(a)

def read(path):
    return json.loads(path.read_bytes())

def vote(samples):
    keep = sum(t == 'keep' for t in samples)
    flip = sum(t == 'reverse' for t in samples)
    if keep + flip < 5 or 5 * max(keep, flip) < 4 * (keep + flip):
        return 'abstain'
    return 'keep' if keep > flip else 'reverse'

def checked(key, x, records):
    result = estimate(x)
    h = hashlib.sha256(x.tobytes()).hexdigest()
    prior = records[key]
    if h != prior['sha256_ct'] or abs(result['score']-prior['estimate']) > 1.e-6:
        raise ValueError('Mismatched CT or historical score ' + key)
    if not result['ambiguous'] and result['base_ambiguous']:
        raise ValueError('The veto cannot reinstate a proposal')
    return dict(id=key, hash=h, **result)

def single(datasets, records):
    items = []
    for group, (folder, n) in enumerate(zip(datasets[:9], TOTALS), 1):
        inputs = sorted(p for p in folder.glob('*.npz') if re.search(r'_(raw|new|pair)\d*\.npz$', p.name))
        if len(inputs)!=n:
            raise ValueError((folder,n,len(inputs)))
        for p in inputs:
            with np.load(p,allow_pickle=False) as g:
                x = g['volume']
            r = checked(str(group)+'-'+p.stem,x,records)
            with np.load(p,allow_pickle=False) as g:
                if group == 6:
                    target = norm(g['radial_zyx'])
                else:
                    ref = g['normals_zyx'].astype('d')
                    if group == 8:
                        target = norm(sum(norm(layer.mean(axis=0)) for layer in ref))
                    else:
                        target = norm(ref.reshape(-1,3).mean(axis=0))
            cos = float(norm(r['normal_zyx']) @ target)
            items.append(dict(group=group, cos=cos, **r))
        print(group, len(items), flush=True)
    return items

def grid(datasets, records, root):
    import zarr
    from numcodecs import blosc
    blosc.set_nthreads(1)
    zarr.config.set({'async.concurrency':1,'threading.max_workers':1})
    targets = {a['id']:a['expected'] for a in read(root/'mixed-score.json')['rows']}
    panels = []
    for series,path,data in [('w035', datasets[9], read(root/'window-nativ.json')),
                             ('mixed', datasets[10], read(root/'mixed-native.json')['windows'])]:
        for key,w in data.items():
            if key=='E_pad':
                continue
            expected = 'reverse' if series == 'w035' else targets[key]
            folder=path/w['scroll'] if 'scroll' in w else path
            scan=zarr.open_array(str(folder/'volume.zarr/0'),mode='r')
            samples=[]
            for i, t in enumerate(w['samples'],1):
                sl=tuple(slice(k,k+128) for k in t['origin_zyx'])
                x=np.asarray(scan[sl])
                r=checked(series+'-'+key+str(i),x,records)
                dot=float(norm(r['normal_zyx'])[::-1] @ norm(t['surface_normal_xyz']))
                vote0='keep' if dot>0 else 'reverse'
                if r['base_ambiguous'] or abs(dot)<.5:
                    vote0=None
                if t['vote']!=vote0 or t['ct_sha256']!=r['hash']:
                    raise ValueError('Historical vote mismatch')
                samples.append(dict(base=vote0, trial=vote0 if not r['ambiguous'] else None, cos=dot, **r))
            base = vote([s['base'] for s in samples])
            trial = vote([s['trial'] for s in samples])
            if w['decision']!=base:
                raise ValueError('Historical decision mismatch')
            panels.append(dict(series=series, window=key, expected=expected, base=base, trial=trial,
                               nbase=sum(s['base'] is not None for s in samples),
                               ntrial=sum(s['trial'] is not None for s in samples), samples=samples))
            print(series,key,base,trial,flush=True)
    return panels

def compared(a):
    old = [x for x in a if not x['base_ambiguous']]
    new = [x for x in a if not x['ambiguous']]
    def stats(r):
        n = len(r)
        if not n:
            return dict(n=0, correct=0, wrong=0, abstain=len(a), coverage=0., agreement=None)
        ok = sum(x['cos']>0 for x in r)
        return dict(n=n, correct=ok, wrong=n-ok, abstain=len(a)-n, coverage=n/len(a), agreement=ok/n)
    out = dict(n=len(a),initial=stats(old),test=stats(new),dropped=[x['id'] for x in old if x['ambiguous']])
    out['bad_axis_count'] = sum(abs(x['cos'])<.5 for x in a)
    if new:
        threshold = sorted([abs(x['score']) for x in a],reverse=True)[len(new)-1]
        higher = [x for x in a if abs(x['score']) > threshold]
        edge = [x for x in a if abs(x['score']) == threshold]
        count_edge = len(new) - len(higher)
        ok = sum(x['cos']>0 for x in higher)
        good_edge = sum(x['cos']>0 for x in edge)
        out['same_coverage_by_abs_score'] = dict(
            n=len(new), threshold=threshold, n_tied=len(edge),
            correct_min=ok+max(0, count_edge+good_edge-len(edge)),
            correct_max=ok+min(good_edge, count_edge))
    return out

def reading(rows,root):
    lookup = {x['hash']:x for x in rows}
    out={}
    for part in ('result','known','extra'):
        data=read(root/('render-'+part+'.json'))['records']
        groups={'all':data}
        for x in data:
            groups.setdefault(x['group'],[]).append(x)
        result={}
        for name,cases in groups.items():
            scores=[]
            for r in cases:
                x=lookup[r['ct_sha256']]
                if abs(x['score']-r['signal'])>1.e-5 or (x['base_ambiguous'] != (r['vote']==0)):
                    raise ValueError('Conflicting surface result '+r['name'])
                if r['vote'] and (r['matches'] != (x['cos']>0)):
                    raise ValueError('Conflicting surface direction '+r['name'])
                scores.append(dict(mean=r['mean'],initial=r['local'],
                                   trial=r['mean'] if x['ambiguous'] else r['local'],
                                   reference=r['reference']))
            result[name] = dict(n=len(cases), **{k:{m:float(np.mean([x[k][m] for x in scores]))
                                            for m in ['auc','ap']} for k in scores[0]})
        out[part]=result
    return out

def summary(rows,panels,root):
    if len(set(r['hash'] for r in rows+[q for panel in panels for q in panel['samples']]))!=353:
        raise ValueError('Mismatched number of distinct CT arrays')
    subsets={'all_order':set(range(1,10))-{6},'rolls':{2,3,4,5,7,8},'fragments':{1,9},'radial':{6}}
    subsets.update({str(i):{i} for i in range(1,10)})
    cases={key:compared([s for s in rows if s['group'] in classes]) for key,classes in subsets.items()}
    for obj in ('PHerc0009B','PHerc0800'):
        cases[obj] = compared([s for s in rows if obj in s['id'] or (obj=='PHerc0009B' and s['id'].startswith('1-train'))])
    meshes={}
    for s in ['w035','mixed']:
        m=[x for x in panels if x['series']==s]
        meshes[s]={}
        for k in ['base','trial']:
            meshes[s][k]=dict(n=len(m),correct=sum(x[k]==x['expected'] for x in m),
                wrong=sum(x[k] not in ('abstain',x['expected']) for x in m),
                abstain=sum(x[k]=='abstain' for x in m),
                votes=sum(x['n'+k] for x in m))
    return dict(cases=cases,meshes=meshes,reading=reading(rows,root))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('datasets',nargs=11,type=Path)
    parser.add_argument('--entry',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    a = parser.parse_args()
    if a.out.exists():
        raise FileExistsError('Specify a new output directory')
    a.out.mkdir(parents=True)
    start=time.perf_counter()
    records = {x['key']:x for x in read(a.entry/'portable-result.json')['records']}
    rows=single(a.datasets,records)
    panels=grid(a.datasets,records,a.entry)
    stats=summary(rows,panels,a.entry)
    for name,obj in [('metrics',stats),('individual',rows),('grids',panels)]:
        with (a.out/(name+'.json')).open('x',encoding='utf-8') as fp:
            json.dump(obj,fp,allow_nan=False,indent=2)
    print(stats['cases']['all_order'])
    print(stats['meshes'])
    print(round(time.perf_counter()-start,1),'seconds')
if __name__=='__main__':
    main()
