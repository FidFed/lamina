"""Compare frozen decisions with independently reconstructed public layer order."""
import json,sys,hashlib,math,argparse,statistics
from pathlib import Path
from collections import Counter
import blind
HOME=Path(__file__).resolve().parent
LAB=HOME.parent
HOLDOUT="c26056c05a6693768d08cac197b30d5ce109578226f4a0995c299a8ecc8b524f"
PRIMARY=('PHerc0009B','PHerc0800')
EXTRA=('PHerc0500P2','PHerc0211')
def check(ok,message):
    if not ok: raise ValueError(message)
def read(x):
    return json.loads(x.read_text(encoding="utf-8-sig"))
def agreement(n,d):
    return None if d==0 else n/d
def similarity(x,y):
    check(len(x)==len(y)==3,'bad dimensions')
    left,right=math.hypot(*x),math.hypot(*y)
    check(abs(1.-left)<1e-5 and abs(1.-right)<1e-5,'not unit length')
    return math.fsum(a*b for a,b in zip(x,y))/(left*right)
def diagnose(p,r):
    check(r['ct_sha256']==p['sha256'] and not r['reasons'],r['file'])
    check(r['normal_increasing'] and r['registration_r']>=.90 and
          r['normal_coherence']>=.80 and len(r['direction_r'])==4 and
          min(v*r['sign'] for v in r['direction_r'])>=.5 and
          (r['interlevel_r'] is None or r['interlevel_r']>=.98), r['file'])
    cosine=similarity(p['normal_zyx'],r['normal_zyx'])
    fine=abs(p['score'])
    veto=max(0.,-math.copysign(1.,p['score'])*p['broad'])
    new=fine-.5*min(veto,.012)
    near=abs(p['normal_zyx'][0])>.90
    check((fine<.003)==p['base_ambiguous'] and near==p['near_vertical_axis'] and
          (near or new<.003)==p['ambiguous'] and abs(p['margin']-new)<1.e-10,r['id'])
    return dict(id=r['id'],sample=r['sample'],origin_zyx=r['origin_zyx'],cosine=cosine,
                fine=fine,margin=new,correct=cosine>0,reason=p['reason'],
                original=not p['base_ambiguous'],axis_filter=not (p['base_ambiguous'] or near),
                guarded=not p['ambiguous'])
def matched(rows,n):
    if n==0:return dict(n=0,threshold=None,tie=0,min_correct=0,max_correct=0)
    cutoff=sorted((x['fine'] for x in rows),reverse=True)[n-1]
    fixed=[x['correct'] for x in rows if x['fine']>cutoff]
    tie=[x['correct'] for x in rows if x['fine']==cutoff]
    need=n-len(fixed)
    return dict(n=n,threshold=cutoff,tie=len(tie),taken=need,
                min_correct=sum(fixed)+max(0,need-tie.count(False)),
                max_correct=sum(fixed)+min(need,sum(tie)))
def report(rows):
    n=len(rows)
    def score(key):
        yes=[x['correct'] for x in rows if x[key]]
        return dict(total=n,answered=len(yes),correct=sum(yes),wrong=yes.count(False),
                    abstain=n-len(yes),coverage=agreement(len(yes),n),
                    agreement=agreement(sum(yes),len(yes)))
    v1,v1a,v2=[score(k) for k in ('original','axis_filter','guarded')]
    cos=sorted(abs(x['cosine']) for x in rows)
    d=dict(minimum=min(cos),median=statistics.median(cos),maximum=max(cos),
           distribution=[sum(lo<=v<hi for v in cos) for lo,hi in
                         [(0,.5),(.5,.8),(.8,.9),(.9,.95),(.95,1.00001)]],
           below_05=[r['id'] for r in rows if abs(r['cosine'])<.5])
    return dict(original=v1,axis_filter=v1a,guarded=v2,abs_cos=d,
                withheld_good=v1['correct']-v2['correct'],withheld_bad=v1['wrong']-v2['wrong'],
                lost_fraction=(v1['answered']-v2['answered'])/n,
                equal_count=matched(rows,v2['answered']),
                decisions=dict(Counter(r['reason'] for r in rows)),
                errors=[r['id'] for r in rows if r['guarded'] and not r['correct']])
def evaluate(predictions,references,selection):
    p=read(predictions); ref=read(references)
    check(blind.sha(selection.read_bytes())==p['selection']==blind.SEL,'selection')
    check(p['method']==blind.FILES and p['checked_every'],'method')
    data=p['items']
    check(set(data)=={r['id'] for r in ref['cases']} and len(data)==len(ref['cases'])==75
          and len(ref['excluded'])==5,'missing/unlisted case')
    rows=[diagnose(data[x['id']],x) for x in sorted(ref['cases'],key=lambda x:x['id'])]
    check(set(r['sample'] for r in rows)==set(PRIMARY+EXTRA),'samples')
    groups={k:report([r for r in rows if r['sample']==k]) for k in PRIMARY+EXTRA}
    groups['primary']=report([r for r in rows if r['sample'] in PRIMARY])
    groups['other']=report([r for r in rows if r['sample'] in EXTRA])
    groups['all']=report(rows)
    primary=groups['primary']
    enough=all(groups[k]['original']['total']>=4 for k in PRIMARY)
    new=primary['guarded']
    good=bool(enough and new['coverage']>=.80 and new['agreement']>=.95
              and primary['lost_fraction']<=.10)
    reduces=bool(good and primary['withheld_bad']>=1 and
                 primary['withheld_good']<=primary['withheld_bad'])
    return dict(groups=groups,practical_target=good,evidence_fewer_errors=reduces,
                rows=rows,missing=len(ref['excluded']))
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--predictions',type=Path,default=HOME/'predictions.json')
    parser.add_argument('--references',type=Path,default=LAB/'conferma'/'riferimenti.json')
    parser.add_argument('--selection',type=Path,default=LAB/'conferma'/'selection.json')
    parser.add_argument('--save',type=Path)
    p=parser.parse_args()
    check(blind.sha((HOME/'predictions.json').read_bytes())==HOLDOUT,'frozen predictions')
    result=evaluate(p.predictions,p.references,p.selection)
    for k,g in result['groups'].items():
        a,b=g['original'],g['guarded']; eq=g['equal_count']; c=g['abs_cos']
        print(k,'of',a['total'],'fine right/wrong/skip',a['correct'],a['wrong'],a['abstain'],
              'both',b['correct'],b['wrong'],b['abstain'],'matched',eq['min_correct'],eq['max_correct'],
              'min cos %.4f'%c['minimum'],c['distribution'],'errors',g['errors'])
    print('practical target',result['practical_target'],'evidence fewer errors',result['evidence_fewer_errors'])
    if p.save:
        with p.save.open('x',encoding='utf-8',newline='\n') as f:
            json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
