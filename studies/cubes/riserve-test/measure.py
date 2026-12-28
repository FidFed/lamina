"""Score a fixed comparison only after the anonymous predictions were committed."""
from predict import require,check,D,LAB,read,digest,save,sources
import argparse,math,statistics,itertools
from collections import Counter
from pathlib import Path
CANDS=['base','candidate']
SIGNS=('correct','wrong','abstain')
def dot(u,v):
    require(len(u)==len(v)==3,'vectors')
    nx=math.sqrt(sum(i*i for i in u))
    ny=math.sqrt(sum(i*i for i in v))
    require(max(abs(nx-1),abs(ny-1))<2e-5,'not normalized')
    return sum(i*j for i,j in zip(u,v))/(nx*ny)
def row(r,p):
    require(p['sha256']==r['ct_sha256'] and not r['reasons'] and r['normal_increasing'] and r['registration_r']>=.90
            and r['normal_coherence']>=.80 and len(r['direction_r'])==4 and min(v*r['sign'] for v in r['direction_r'])>=.5,'reference mismatch')
    x={k:r[k] for k in ('id','sample','segment','origin_zyx','native_xyz_sign','volume')}
    require(x['native_xyz_sign'] in (-1,1) and dot(r['native_xyz_normal_zyx'],r['normal_zyx'])*x['native_xyz_sign']>.99999,'native sign')
    for k in CANDS:
        v=check(p[k])
        if k=='base':
            require(v['confidence']==abs(v['score']) and v['abstain']==(v['confidence']<.003),'old confidence')
        else:
            require(v['confidence']==abs(v['score']) and v['abstain']==(v['confidence']<.001),'candidate confidence')
            require(abs(v['score']-(v['density']+v['edge_1']+v['edge_2']+.25*v['curvature'])/3.25)<1e-12,'vote')
        c=dot(v['normal_zyx'],r['normal_zyx'])
        x[k]=dict(cosine=c,confidence=v['confidence'],near=v['near_vertical_axis'],
                  result='abstain' if v['abstain'] else ('correct' if c>0 else 'wrong'))
    return x
def rates(rows,k,mode='normal',top=None):
    if top is not None:picked=sorted(rows,key=lambda a:(-a[k]['confidence'],a['id']))[:top]
    elif mode=='forced':picked=rows
    else:picked=[r for r in rows if r[k]['result']!='abstain' and not (r[k]['near'] and mode=='no_vertical')]
    yes=sum(r[k]['cosine']>0 for r in picked)
    n=len(picked);keep=sum(r['native_xyz_sign']==1 for r in picked)
    return dict(n=len(rows),selected=n,correct=yes,wrong=n-yes,abstain=len(rows)-n,
                coverage=n/len(rows),agreement=yes/n if n else None,keep=keep,reverse=n-keep,
                min_abs_cos=min((abs(r[k]['cosine']) for r in picked),default=None))
def summary(rows):
    x={k:rates(rows,k) for k in CANDS}
    n=min(q['selected'] for q in x.values())
    for k in CANDS:
        x[k].update(forced=rates(rows,k,'forced'),no_vertical=rates(rows,k,'no_vertical'),matched=rates(rows,k,top=n))
    pair=Counter((r['base']['result'],r['candidate']['result']) for r in rows)
    x['paired']={a:{b:pair[a,b] for b in SIGNS} for a in SIGNS}
    return x
def analyze(rows,excluded):
    require(rows and len({r['id'] for r in rows})==len(rows),'count')
    for a,b in itertools.combinations(rows,2):
        require((a['sample'],a['volume'])!=(b['sample'],b['volume']) or max(abs(i-j) for i,j in zip(a['origin_zyx'],b['origin_zyx']))>=128,'overlap')
    agg=summary(rows)
    groups={key:summary([r for r in rows if r['sample']==key]) for key in sorted({r['sample'] for r in rows})}
    macro={}
    for k in CANDS:
        agree=[s[k]['agreement'] for s in groups.values() if s[k]['agreement'] is not None]
        macro[k]=dict(coverage=statistics.fmean(s[k]['coverage'] for s in groups.values()),
                      agreement=statistics.fmean(agree) if agree else None,defined=len(agree))
    old,new=(agg[k] for k in CANDS)
    n=old['n']
    checks=dict(group_size=n>=40 and sum(v['base']['n']>=4 for v in groups.values())>=4,
                coverage=5*new['selected']>=4*n,agreement=new['selected']>0 and 20*new['correct']>=19*new['selected'],
                gain=20*(new['correct']-old['correct'])>=n,total_errors=new['wrong']<=old['wrong'],
                per_scroll=all(s['candidate']['wrong']-s['base']['wrong']<=1 for s in groups.values()))
    return dict(all=agg,groups=groups,macro=macro,criteria=checks,passed=all(checks.values()),
                rows=sorted(rows,key=lambda v:v['id']),excluded=[{k:v[k] for k in ('id','sample','reasons')} for v in excluded])
def measure(frozen,predictions,expected,references):
    fixed=sources(read(frozen))
    require(digest(predictions)==expected,'wrong predictions')
    p=read(predictions)
    require(p['protocol']==digest(frozen),'wrong protocol')
    refs=read(references)
    require(refs['plan']['selection.json']==fixed['sources']['riserve/privato/selection.json'],'selection')
    inputs=p['items']
    keep=refs['cases'];skip=refs['excluded']
    require(len(inputs)==len(keep) and {r['id'] for r in keep}==set(inputs),'missing cases')
    require(len({r['id'] for r in keep+skip})==len(keep)+len(skip)==fixed['planned'],'missing exclusions')
    return analyze([row(r,inputs[r['id']]) for r in keep],skip)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('expected_sha256')
    cli.add_argument('--protocol',type=Path,default=D/'frozen.json')
    cli.add_argument('--predictions',type=Path,default=D/'predictions.json')
    cli.add_argument('--key',type=Path,default=LAB/'riserve'/'privato'/'riferimenti.json')
    cli.add_argument('--save',type=Path)
    opt=cli.parse_args()
    result=measure(opt.protocol,opt.predictions,opt.expected_sha256,opt.key)
    if opt.save:save(opt.save,result)
    for k,x in list(result['groups'].items())+[('Overall',result['all'])]:
        print(k,*(label+' '+str([x[label][s] for s in SIGNS]) for label in CANDS),
              'fixed reverse',x['base']['forced']['reverse'],'/',x['base']['n'])
    print('Checks',result['criteria'],'PASS' if result['passed'] else 'NOT MET')
