"""Descriptive geometry audit only. Run after the reference and sample are sealed."""
from fetch import *
from collections import Counter
import itertools

REFERENCE = '417c9596d311c2d4caa672092751091173ccdf8159209fc6a9a6aaba86fae47f'

def lengths(a):
    return np.sqrt(np.sum(a*a,axis=-1))

def continuity(bands,row,col):
    """Diagnostic, not an inclusion criterion. No search outside the original nine rows."""
    l = max(0,col-160)
    g = np.stack([bands[k][row:row+8,l:col+8+160] for k in 'xyz'],-1).astype(float)
    def good(d):
        return ((d>=8)&(d<=24)).all(0)
    vertical = good(lengths(np.diff(g,axis=0)))
    horizontal = good(lengths(np.diff(g,axis=1)))
    ok = horizontal & vertical[:-1] & vertical[1:]
    j = col-l
    check(ok[j:j+7].all(),'innermost edges')
    first,last = j,j+7
    while first>0 and ok[first-1]:
        first-=1
    while last<len(ok) and ok[last]:
        last+=1
    return j-first,last-j-7

def descriptive(q,band):
    """Overlapping potential positions are not independent samples or an estimate of prevalence."""
    axis,bands=read_bands(q,with_normals=True)
    stats=[]
    for d in suggested(q,axis,bands):
        i,j=d['row']-band['row'],d['col']
        g=extract(bands,i,j)
        if not complete(g,axis):
            continue
        a,b,c,e=cells(g.astype(float))
        n=np.cross(b-a+e-c,c-a+e-b)
        n/=lengths(n)[...,None]
        normals=np.stack([bands['n'+k][i:i+8,j:j+8] for k in 'xyz'],-1).astype(float)
        z=-np.diff(g[...,2],axis=0)
        proxy=int(d['sign'])
        row=1 if (z>0).all() else -1 if (z<0).all() else 0
        archive=0
        if np.isfinite(normals).all() and lengths(normals).min()>=1.e-7:
            m=sum(cells(normals))*.25
            if lengths(m).min()>=1.e-7:
                dots=(m*n).sum(-1)/lengths(m)
                archive=1 if (dots>=.8).all() else -1 if (dots<=-.8).all() else 0
        stats.append([proxy,row,archive])
    a,b,c=np.array(stats).T
    return dict(candidates=len(stats),radial_keep=int((a==1).sum()),archive_keep=int((c==1).sum()),
                archive_reverse=int((c==-1).sum()),archive_radial_same=int((a==c).sum()),
                row_rule_archive=int(((b==c)&(b!=0)).sum()),row_rule_radial=int((b==a).sum()))

def named_rule(records,key):
    by={}
    for r in records:
        by.setdefault(str(r[key]),Counter())[r['radial']]+=1
    return sum(max(counts.values()) for counts in by.values())

def main():
    s,r=frozen()
    check(sha((ROOT/'riferimenti.json').read_bytes())==REFERENCE,'sealed reference')
    accepted={q['id']:q for q in load(ROOT/'riferimenti.json')['cases']}
    passed=[]
    for d in r:
        if d['id'] not in accepted:
            continue
        c=accepted[d['id']]
        folder=ROOT.parent/'anonimi'/c['id']/'mesh'
        g=[]
        for k in 'xyz':
            with Image.open(folder/(k+'.tif')) as im:
                g.append(np.array(im))
        xyz=np.stack(g,-1).astype(float)
        dz=np.diff(xyz[...,2],axis=0)
        row='keep' if dz.max()<0 else 'reverse' if dz.min()>0 else 'abstain'
        q=s[d['name']]
        a,b=read_bands(dict(q,row=d['band']),with_normals=True)
        i,j=d['row']-d['band'],d['col']
        g=extract(b,i,j)
        check(np.array_equal(g,xyz+np.array(d['lo'])[::-1]),'anonymous translation')
        p,n=field(g)
        direct,radius=radial(p,a)
        threshold=radius*np.abs((n[:,:2]*direct).sum(1))/lengths(n[:,:2])
        left,right=continuity(b,i,j)
        summary=dict(id=c['id'],sample=c['sample'],strip=c['strip'],radial=c['expected'],archive=c['archive_expected'],
                     row_rule=row,minimum_vertical_edge_z=float(np.abs(dz).min()),axis_shift_lower_bound_vox=float(threshold.min()),
                     extra_native_columns_left=left,extra_native_columns_right=right)
        passed.append(summary)
    candidates={}
    for base in s.values():
        for band in base['strips']:
            key=base['name']+'-'+str(band['row']).zfill(4)
            candidates[key]=descriptive(dict(base,row=band['row']),band)
            print('Checked strip geometry',key,flush=True)
    results=dict(reference=REFERENCE,warning='Post hoc geometry only. Overlapping positions. No model or CT intensity inspected.',
                 accepted=passed,overlapping_candidates=candidates,
                 majority_by_sample=named_rule(passed,'sample'),majority_by_strip=named_rule(passed,'strip'))
    file=ROOT/'audit_orientation.json'
    if file.exists():
        check(load(file)==results,'descriptive replay')
    else:
        save(file,results)
    print('Private geometry audit',sha(file.read_bytes()))

if __name__=='__main__':
    main()
