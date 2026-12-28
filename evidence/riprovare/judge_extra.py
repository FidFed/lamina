"""Score the fixed 51-location plan for three additional scrolls."""
from pathlib import Path
import math,json,statistics,itertools,collections,argparse
import blind,blind_extra,judge
H=Path(__file__).resolve().parent
LAB=H.parent
FROZEN='f1f692df108306dc3fa16236d2210e14447eaf496561b3b9e4aaac9427672a5b'
SAMPLES=('PHerc0306B','PHerc0343','PHerc0841')
def summarize(rows):
    x=judge.report(rows)
    def fixed(y):
        return dict(n=len(y),fine=sum(r['correct'] for r in y),
                    keep=sum(r['native_sign']==1 for r in y),
                    reverse=sum(r['native_sign']==-1 for r in y))
    x['fixed_all']=fixed(rows)
    x['fixed_accepted']=fixed([r for r in rows if r['original']])
    x['near_vertical']=[r['id'] for r in rows if r['near_vertical']]
    x['by_grid']={k:fixed([r for r in rows if r['segment']==k]) for k in sorted({r['segment'] for r in rows})}
    return x
def measure(predictions,references):
    check=judge.check
    blind_extra.confirm()
    check(blind.sha((H/'extra_predictions.json').read_bytes())==FROZEN,'predictions hash')
    p=judge.read(predictions)
    r=judge.read(references)
    check(p['selection']==blind_extra.EXTRA==r['plan']['selection.json'],'selection differs')
    check(p['method']==blind.FILES and p['checked_every'],'method')
    data=p['items']
    check(set(data)=={x['id'] for x in r['cases']} and len(data)==len(r['cases'])==43,'cases')
    check(set(data).isdisjoint(x['id'] for x in r['excluded']) and len(r['excluded'])==8,'missing')
    check(set.union(set(data),{x['id'] for x in r['excluded']})=={f'{i:03d}' for i in range(1,52)},'all cases')
    rows=[]
    for ref in r['cases']:
        key=ref['id']; raw=data[key]
        item=judge.diagnose(raw,ref)
        sign=ref['native_xyz_sign']
        check(sign in (-1,1) and sign==-ref['sign'],'sign')
        check(judge.similarity(ref['native_xyz_normal_zyx'],ref['normal_zyx'])*sign>.999999,'native')
        item.update(near_vertical=raw['near_vertical_axis'],native_sign=sign,segment=ref['segment'])
        rows.append(item)
    check(set(x['sample'] for x in rows)==set(SAMPLES),'coverage')
    for x,y in itertools.combinations(rows,2):
        check(x['sample']!=y['sample'] or max(abs(a-b) for a,b in zip(x['origin_zyx'],y['origin_zyx']))>=128,'overlap')
    agg=summarize(rows)
    groups={k:summarize([x for x in rows if x['sample']==k]) for k in SAMPLES}
    org=[g['original'] for g in groups.values()]
    macro={k:statistics.mean(i[k] for i in org) if all(i[k]!=None for i in org) else None for k in ('coverage','agreement')}
    result=agg['original']
    practical=result['coverage']>=.80 and result['agreement']>=.95
    per={k:(x['original']['total']>=4 and x['original']['coverage']>=.70 and
            x['original']['agreement']>=.90) for k,x in groups.items()}
    for k,g in {**groups,'all':agg}.items():
        a=g['original'];b=g['guarded']
        print(k,'correct/error/abstain',a['correct'],a['wrong'],a['abstain'],
              'coverage',round(a['coverage'],4),'agreement',round(a['agreement'],4) if a['agreement'] is not None else '-',
              'min cos %.4f'%g['abs_cos']['minimum'],'near',len(g['near_vertical']),
              'guard',b['correct'],b['wrong'],b['abstain'],'fixed',g['fixed_all'],'on accepted',g['fixed_accepted'])
    print('macro',macro,'goal',practical,'per object',per,'transfer to all',bool(practical and all(per.values())))
    return dict(groups=groups,all=agg,macro=macro,practical=practical,minimums=per,
                transfer_to_three=bool(practical and all(per.values())),rows=sorted(rows,key=lambda x:x['id']),
                excluded=[{k:i[k] for k in ('id','sample','reasons')} for i in r['excluded']])
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--predictions',type=Path,default=H/'extra_predictions.json')
    cli.add_argument('--references',type=Path,default=LAB/'esterni'/'riferimenti.json')
    cli.add_argument('--save',type=Path)
    opt=cli.parse_args()
    res=measure(opt.predictions,opt.references)
    if opt.save:
        with opt.save.open('x',encoding='utf-8',newline='\n') as f:
            json.dump(res,f,indent=2,allow_nan=False);f.write('\n')
