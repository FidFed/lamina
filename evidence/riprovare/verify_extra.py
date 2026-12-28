"""Offline arithmetic cross-check, using the original logs and standard Python."""
from pathlib import Path
import collections,math,json,subprocess,sys,hashlib
HERE=Path(__file__).resolve().parent
def read(p,expected=None):
    raw=p.read_bytes()
    if expected and hashlib.sha256(raw).hexdigest()!=expected:raise ValueError(p)
    return json.loads(raw)
def check():
    table=read(HERE/'extra_metrics.json')
    ref=read(HERE.parent/'esterni'/'riferimenti.json','d833adc293e88f6f800bacbbbf18555398666b594edbca2be6ef9250f9fa5a52')
    pred=read(HERE/'extra_predictions.json','f1f692df108306dc3fa16236d2210e14447eaf496561b3b9e4aaac9427672a5b')['items']
    if len(ref['excluded'])!=8 or any(r['reasons']!=['central correlation below .90'] for r in ref['excluded']):raise ValueError('exclusions')
    counts={};nref=0
    for r in ref['cases']:
        h=r['id']; nref+=r['ref_count']
        x=pred[h]
        dot=lambda a,b:sum(c*d for c,d in zip(a,b))
        if x['sha256']!=r['ct_sha256'] or dot(r['normal_zyx'],r['native_xyz_normal_zyx'])>=-.9999:raise ValueError(h)
        right=dot(x['normal_zyx'],r['normal_zyx'])>0.
        accepted=abs(x['score'])>=3/1000
        if accepted==x['base_ambiguous'] or (not accepted and not x['ambiguous']):raise ValueError(h)
        key='skip' if not accepted else 'right' if right else 'wrong'
        counts.setdefault(r['sample'],collections.Counter())[key]+=1
    if nref!=176128:raise ValueError('reference count')
    for k,w in counts.items():
        g=table['groups'][k]['original']
        if (w['right'],w['wrong'],w['skip'])!=(g['correct'],g['wrong'],g['abstain']):raise ValueError(k)
    total=sum(counts.values(),collections.Counter())
    if (total['right'],total['wrong'],total['skip'])!=(28,4,11):raise ValueError(total)
    print('Independent recount for all 43 accepted references:',total,'reference points',nref)
if __name__=='__main__':check()
