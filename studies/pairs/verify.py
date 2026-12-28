"""Independent, standard-library review of the stored decisions. Never requests data."""
from pathlib import Path
import math,json,statistics,collections,sys,hashlib,runpy
R=Path(__file__).resolve().parent
OLD=R.parent/'ordered'/'prova-native'
def check(b,d):
    if not b:raise ValueError(d)
def item(k):return (R/k).read_bytes()
def sha(k):return hashlib.sha256(item(k)).hexdigest()
def load(k):return json.loads(item(k))
def by(rows):
    out={x['id']:x for x in rows}
    check(len(out)==len(rows)==12 and sorted(out)==[f'{i:03d}'for i in range(1,13)],'sites')
    return out
def vote(samples,cut):
    check(len(samples)==9,'sample count')
    votes=[]
    for s in samples:
        a,b=s['surface_normal_xyz'],s['local_normal_xyz']
        c=sum(x*y for x,y in zip(a,b))/(math.hypot(*a)*math.hypot(*b))
        check(abs(c-s['cosine'])<1e-6,'cosine')
        v=None if abs(s['score'])<cut or abs(c)<.5 else ('reverse' if c<0 else 'keep')
        check(v==s['vote'],'vote')
        if v:votes.append(v)
    if len(votes)<5:return 'abstain'
    side,n=collections.Counter(votes).most_common(1)[0]
    return side if 5*n>=4*len(votes) else 'abstain'
def main():
    hashes=load('COMMIT.json')
    check(sha('COMMIT.json')=='f408daaeb3b11f65517d467385ce7e3f6fbd54a12586949372ba12b267cdb82b' and sha('reference.json')=='569a884aebe00008b11075d80fb7940c4922d8943c469b4aad2cd0af22a8344d','reference hashes')
    for f,h in hashes.items():check(sha(f.split('/')[-1])==h,f)
    f=load('frozen.json')
    for k,h in f['preparation'].items():check(sha(k)==h,k)
    for k,h in f['frozen'].items():
        if k.startswith('method/') or k in ('choose.py','judge.py','test_native.py'):path=OLD/k
        elif k.endswith('.py'):path=R/'record'/k
        else:path=R/k
        check(sha(path)==h,k)
    blind=load('blind.json')
    check(load('inputs.json')['precommit']==blind['precommit']==load('reference.json')['precommit'],'precommit')
    check(sha('inputs.json')==blind['inputs'],'input hashes')
    check(load('decisions.json')['method']==sha('frozen.json'),'prediction lock')
    check(sha('decisions.json')==load('axes.json')['decisions']==blind['prediction_sha256'],'predictions')
    refs=by(load('reference.json')['cases'])
    plans=by(load('selection.json'))
    inputs=by(load('inputs.json')['cases'])
    axes=load('axes.json')['values']
    results=by(load('decisions.json')['areas'])
    profiles=by(load('profiles.json'))
    geo=by(load('exact.json'))
    check(not load('reference.json')['excluded'] and not load('inputs.json')['excluded'],'exclusions')
    check(sum(v['products'] for v in geo.values())==27504 and sum(v['pairs'] for v in geo.values())==1719,'counts')
    stats=collections.Counter()
    groups=collections.defaultdict(list)
    for uid,q in refs.items():
        p=plans[uid];x=results[uid];y=profiles[uid]
        for k in ('ct_sha256','mesh_sha256'):
            check(q[k]==x[k]==inputs[uid][k],k)
        check(q['sample']=='PHerc0172' and '/tifxyz_flattened/' in q['mesh_source'] and q['segment']==p['sid'],'sample')
        check(q['pair']==p['pair']==y['pair'],'pair')
        groups[p['pair']].append(uid)
        for key,cut in [('base',.003),('edge',.001),('reversed_columns',.001)]:
            check(vote(x[key]['samples'],cut)==x[key]['decision'],uid+key)
        label=q['expected']
        check(label==('keep' if q['parity']*q['control_sign']>0 else 'reverse'),'registration')
        check(q['center_r']>=.90 and not q['reasons'] and min(c*q['control_sign']for c in q['direction_r'])>.5,'quality')
        check(q['transfer_'+label]>.50 and abs(q['transfer_keep']-q['transfer_reverse'])>.10,'unambiguous')
        check(label==('keep' if q['transfer_keep']>q['transfer_reverse'] else 'reverse'),'transfer')
        check(label==('keep' if q['w']<88 else 'reverse'),'winding')
        check(label==x['edge']['decision']==y['action']!=x['reversed_columns']['decision']!='abstain','decision')
        check(len(x['edge']['tiff_sha256'])==17,'TIFF count')
        check(abs(y['r_result']-q['transfer_'+label])<.005,'quantization')
        stats[label]+=1
        stats['base_'+('ok' if x['base']['decision']==label else x['base']['decision'])]+=1
        stats['votes']+=sum(s['vote'] is not None for s in x['edge']['samples'])
    check(stats==dict(keep=6,reverse=6,base_ok=10,base_abstain=2,votes=105),'score')
    check(len(groups)==6,'pairs')
    for a,b in groups.values():
        check(refs[a]['expected']!=refs[b]['expected'] and abs(plans[a]['angle']-plans[b]['angle'])<1.94,'matching')
    names=set(axes['001'])
    check(len(names)==9 and all(set(v)==names for v in axes.values()),'local tests')
    local=[sum((axes[k][name]>=0)==(refs[k]['expected']==action) for k in refs)for name in names for action in ('keep','reverse')]
    check(len(local)==18 and max(local)==9,'local controls')
    renderer=runpy.run_path(str(R/'profiles.py'))['draw']
    check(renderer(load('profiles.json'))==item('profiles.svg'),'chart')
    files=load('files.json')
    check(len(files)==188 and sum(v['size']for v in files.values())==229956781,'source list')
    print('6 pairs, 12/12 match. Original 10/12 plus 2 abstentions. Best local sign test 9/12. Winding 12/12.')
    print('Mean centred depth-profile correlation',round(statistics.mean(v['r_result']for v in profiles.values()),6))
    print('Stored records and figure verified. No CT data or network access.')
if __name__=='__main__':main()
