"""Independent accounting and ballot replay, using only the stored numerical records."""
from pathlib import Path
import math,hashlib,collections,json,statistics
root=Path(__file__).resolve().parent
P=root/'orientamenti-nuovi'/'privato'
D=root/'prova-native'
def check(b,why):
    if not b:raise ValueError(why)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())
def audit():
    for line in (root/'SHA256SUMS').read_text(encoding='ascii').splitlines():
        h,s=line.split('  ',1);p=root/s
        check(p.resolve().is_relative_to(root) and sha(p)==h,s)
    check(sha(P/'riferimenti.json')=='2e19c6611bae414867f57795ce4379887e542b5c36694b264f51c164ef28713f','key')
    check(sha(D/'frozen.json')=='e08239de33555542880808e5f055bf09f715b70b9bea13ed53d5106061f89e7a','method')
    check(sha(D/'calcolo/decisions.json')=='4f1163f4c861827189066847e7fb765cf563f755a9900fb7bb619879d23ab189','predictions')
    x=load(D/'frozen.json');o=load(D/'esiti.json');r=load(P/'riferimenti.json');c=load(D/'calcolo/decisions.json')
    for folder,sources in [(P,x['preparation']),(D,x['frozen'])]:
        for f,h in sources.items():check(sha(folder/f)==h,f)
    check(c['method']==sha(D/'frozen.json'),'frozen')
    m=load(D/'measured.json')
    y={t['id']:t for t in r['cases']}
    check(len(y)==len(m['rows'])==len(c['areas'])==len(o['rows'])==18,'cases')
    check(len(r['excluded'])==6 and all(t['center_r']<.90 for t in r['excluded']),'removed')
    check(set(y)|{t['id'] for t in r['excluded']}=={str(i).zfill(3) for i in range(1,25)},'ids')
    tally=collections.Counter();profile=[];fixed=[];ranks=collections.Counter()
    for entry,report,z in zip(c['areas'],o['rows'],m['rows']):
        uid=entry['id']
        t=y[uid]
        expected='keep' if t['transfer_keep']>t['transfer_reverse'] else 'reverse'
        check(report['id']==z['id']==uid and report['expected']==t['expected']==z['expected']==expected,uid)
        check(t['ct_sha256']==entry['ct_sha256'] and t['mesh_sha256']==entry['mesh_sha256'],uid)
        check(t['center_r']>=.90 and min(v*t['control_sign'] for v in t['direction_r'])>=.50,uid)
        check((t['control_sign']*t['parity']==1)==(expected=='keep'),uid)
        check(abs(t['transfer_keep']-t['transfer_reverse'])>=.1 and max(t['transfer_keep'],t['transfer_reverse'])>=.5,uid)
        check(('tifxyz_original' in t['mesh_source'])==(expected=='keep'),uid)
        ranks[z['kind']]+=1
        tally['reference',expected]+=1
        tally['depth']+=((entry['shape_zyx'][0]>170)==(expected=='keep'))
        for method in ['base','edge','reversed_columns']:
            records=entry[method];counts=collections.Counter()
            check(len(records['samples'])==9,uid)
            for s in records['samples']:
                cos=sum(u*v for u,v in zip(s['surface_normal_xyz'],s['local_normal_xyz']))/math.hypot(*s['local_normal_xyz'])
                check(abs(s['cosine']-cos)<1e-8,uid)
                vote=('keep' if cos>0 else 'reverse') if abs(cos)>=.5 and abs(s['score'])>=(.003 if method=='base' else .001) else None
                check(vote==s['vote'],uid)
                counts[vote]+=1
            keep,rev=counts['keep'],counts['reverse']
            answer='abstain'
            if keep+rev>=5:
                if keep>=4*rev:answer='keep'
                if rev>=4*keep:answer='reverse'
            check(records['decision']==answer,uid)
            if method=='reversed_columns':
                check(answer=={'keep':'reverse','reverse':'keep','abstain':'abstain'}[entry['edge']['decision']],uid)
                continue
            check(report[method]==answer==z[method]['answer'] and report[method+'_votes']==[keep,rev,9-keep-rev],uid)
            tally[method,'ok' if answer==expected else ('skip' if answer=='abstain' else 'error')]+=1
            if method=='edge':
                if answer=='abstain':
                    check('output' not in report and 'pixel_sha256' not in records and z['output'] is None,uid)
                else:
                    check(len(records['tiff_sha256'])==17 and records['render']['shape']==[17,100,100],uid)
                    check(report['output']['pixels']==report['output']['same']==170000,uid)
                    check(z['output']==z['correlations'][int(expected=='reverse')],uid)
                    profile.append(z['output']);fixed.append(z['correlations'])
    for k,target in [('base',[16,1,1]),('edge',[16,0,2])]:
        check([tally[k,f] for f in ('ok','error','skip')]==target,k)
    check(tally['depth']==17 and tally['reference','keep']==tally['reference','reverse']==9,'shortcuts')
    check(ranks=={'tifxyz_original':9,'tifxyz_flattened':7,'registered':2},'source')
    check(len(profile)==16 and abs(statistics.mean(profile)-.9808735)<1.e-7,'mean')
    check(o['all']['mirrored']==18 and o['all']['passed'] and o['first_five']['passed'],'aggregate')
    print('24 planned, 6 excluded, 18 assessed. 9 in each direction.')
    print('Base 16/1/1. Edge 16/0/2. All 18 mirror checks and 486 votes checked.')
    print('Mean paired depth correlations',statistics.mean(profile),[statistics.mean(a) for a in zip(*fixed)])
    print('The numerical audit does not regenerate the 272 TIFFs. See LEGGIMI.md for a full replay.')
if __name__=='__main__':audit()
