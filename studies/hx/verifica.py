"""Independent accounting and ballot replay, using only the stored numerical records."""
from pathlib import Path
import math,hashlib,collections,json,statistics
root=Path(__file__).resolve().parent
P=root/'orientamenti-hx'/'privato'
D=root/'prova-hx'
def check(b,why):
    if not b:raise ValueError(why)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())
def audit():
    for line in (root/'SHA256SUMS').read_text(encoding='ascii').splitlines():
        h,s=line.split('  ',1);p=root/s
        check(p.resolve().is_relative_to(root) and sha(p)==h,s)
    check(sha(P/'riferimenti.json')=='417c9596d311c2d4caa672092751091173ccdf8159209fc6a9a6aaba86fae47f','key')
    check(sha(D/'frozen.json')=='ca19f87859ec90955768755b2eac5b97234f03180571b297f2264dc145cbf43a','method')
    check(sha(D/'calcolo/decisions.json')=='096f8284982fbcdef251d90e83a304ceac6e41196b63128f3da6c5927228b35c','predictions')
    x=load(D/'frozen.json');o=load(D/'esiti.json');r=load(P/'riferimenti.json');c=load(D/'calcolo/decisions.json')
    for folder,sources in [(P,x['preparation']),(D,x['frozen'])]:
        for f,h in sources.items():check(sha(folder/f)==h,f)
    check(c['method']==sha(D/'frozen.json'),'frozen')
    g=load(P/'audit_orientation.json')
    y={t['id']:t for t in r['cases']}
    check(len(y)==len(c['areas'])==len(o['rows'])==len(g['accepted'])==17,'cases')
    check(len(r['excluded'])==1 and r['excluded'][0]['id']=='005' and r['excluded'][0]['missing']['status']==404,'removed')
    check(set(y)|{'005'}=={str(i).zfill(3) for i in range(1,19)},'ids')
    tally=collections.Counter()
    groups=collections.defaultdict(collections.Counter)
    for entry,report,z in zip(c['areas'],o['rows'],g['accepted']):
        uid=entry['id']
        t=y[uid];expected=t['expected'];archive=t['archive_expected']
        check(report['id']==z['id']==uid and report['expected']==z['radial']==expected,uid)
        check(report['archive_expected']==z['archive']==z['row_rule']==archive,uid)
        check(t['ct_sha256']==entry['ct_sha256'] and t['mesh_sha256']==entry['mesh_sha256'],uid)
        check(t['min_pixel_dot']>0 and t['archive_min_cosine']>.995 and abs(t['archive_axis_mean'])>.968,uid)
        check((t['archive_axis_mean']>0)==(archive==expected),uid)
        check(z['axis_shift_lower_bound_vox']>=858 and z['minimum_vertical_edge_z']>8,uid)
        if expected!=archive:check(min(z['extra_native_columns_left'],z['extra_native_columns_right'])>=15,uid)
        groups[t['strip']][expected]+=1
        tally['reference',expected]+=1;tally['agreement']+=int(expected==archive)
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
            check(report[method]==answer and report[method+'_votes']==[keep,rev,9-keep-rev],uid)
            tally[method,'ok' if answer==expected else ('skip' if answer=='abstain' else 'error')]+=1
            if method=='edge':
                if answer=='abstain':
                    check('output' not in report and 'pixel_sha256' not in records,uid)
                else:
                    v=report['output']
                    check(v['pixels']==v['same']==17*112*112 and v['maximum']==v['emitted_maximum']==0,uid)
                    check(v['exact_files']==len(records['tiff_sha256'])==17,uid)
                    tally['files']+=17;tally['pixels']+=v['pixels']
                    tally['archive']+=int(archive==answer)
                    tally['output',answer]+=1
    check((tally['files'],tally['pixels'])==(255,3198720),'images')
    check(len(groups)==6 and sum(max(v.values()) for v in groups.values())==9 and all(len(v)==2 for v in groups.values()),'strips')
    check((tally['reference','keep'],tally['reference','reverse'])==(8,9),'radial')
    check((tally['output','keep'],tally['output','reverse'])==(7,8),'outputs')
    check(tally['agreement']==8 and tally['archive']==6,'references')
    for method,agree in [('base',14),('edge',15)]:
        check(tally[method,'ok']==agree and tally[method,'skip']==17-agree and tally[method,'error']==0,method)
    check(all(o['all']['checks'].values()) and o['all']['passed'],'checks')
    check([sum(r[k] for r in g['overlapping_candidates'].values()) for k in ('candidates','archive_radial_same','row_rule_archive')]==[2522,2368,2497],'overlap')
    print('HX4 verified. 17 areas, 15 radial agreements, 6 archive agreements, 2 abstentions, 255 TIFF records. No CT loaded.')
if __name__=='__main__':audit()
