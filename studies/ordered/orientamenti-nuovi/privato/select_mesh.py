"""Frozen mesh-selection algorithm. Does not read layer stack or CT intensities."""
from registration import *
def jobs(name):
    if name=='PHerc0800':
        return [('20251028222030','native'),('20251028222030','direct'),('20251028225813','native'),('20251028225813','direct'),('20251028213516','native'),('20251028220955','native'),('20251028220042','native')]
    if name=='PHerc1447':
        return [('20250703025628','native'),('20250703034159','native'),('20260928183143','native'),('20250703025628','direct'),('20250703034159','native'),('20250703025628','native'),('20250703034159','native')]
    return [(None,'native')]*5
def pick(name,q):
    pools={};chosen=[];tilekeys=set()
    avoid=np.array(q['old_ct'])+64
    for goal,mode in jobs(name):
        def pool(sid):
            if (sid,mode) not in pools:
                s=q['segs'][sid];g,t=grids(s,mode)
                rows=[r for r in available(q,g) if r['cost']==8 and r['free_ct'] and r['free_tile']]
                pools[sid,mode]=rows
            return pools[sid,mode]
        ok=False;errors=Counter()
        for sid in sorted(q['segs'],key=lambda t:(t!=goal,t)):
            s=dict(q['segs'][sid],sid=sid)
            rows=pool(sid)
            if not rows:continue
            g,t=grids(s,mode);refs=seeds(t)
            oldblocks=np.array([[r['start'],r['stop']] for r in chosen])
            centers=np.array([np.add(r['lo'],r['hi'])/2 for r in rows])
            nearest=np.full(len(rows),np.inf)
            for x in avoid:nearest=np.minimum(nearest,((centers-x)**2).sum(1))
            rank=sorted(range(len(rows)),key=lambda j:(-int(rows[j]['free_both']),-int(nearest[j]//32768),-int(rows[j]['cosine']*1.e6),rows[j]['y'],rows[j]['x']))
            for j in rank:
                src=rows[j]
                if chosen and not separated(np.array([src['start'],src['stop']]),oldblocks):continue
                a,b=src['y'],src['x']
                patch=g[a:a+6,b:b+6]
                try:
                    seed=seed_for(patch,refs)
                    first=fit(patch,t,seed,s,q,False)
                    check(not any((sid,*b) in tilekeys for b in first['tiles']),'prior tile')
                    full=fit(patch,t,seed,s,q,True)
                    check(not any((sid,*b) in tilekeys for b in full['tiles']),'prior tile')
                except ValueError as ex:errors[str(ex)]+=1;continue
                row={k:v for k,v in src.items() if k!='cosine'}
                row.update(name=name,sid=sid,mode=mode,**full)
                row['center_cosine']=round(float(src['cosine']),8)
                chosen.append(row)
                for x in full['tiles']:tilekeys.add((sid,*x))
                avoid=np.vstack((avoid,centers[j]))
                ok=True
                break
            if ok:break
        if not ok:print('quota unavailable',name,len(chosen))
    print(name,len(chosen),'geometry checks skipped',dict(errors),flush=True)
    return chosen
def compute(settings):
    rows=[]
    for name in GROUPS:rows.extend(pick(name,settings[name]))
    rows.sort(key=lambda r:digest(json.dumps([r['name'],r['sid'],r['y'],r['x'],r['mode'],'meshes-28'],separators=(',',':')).encode()))
    for i,r in enumerate(rows,1):r['id']=f'{i:03d}'
    return rows
def keys(q,r):
    s=q['segs'][r['sid']]
    starts=np.array(r['start'])//128;ends=np.array(r['stop'])//128
    ct=[(q['volume']+'0/'+'/'.join(str(a) for a in index),128**3) for index in product(*(range(i,j) for i,j in zip(starts,ends)))]
    stacks=[(s['stack']+'0/'+s['sep'].join(('0',str(y//128),str(x//128))),s['depth']*128*128+int(s['compressed'])*64) for y,x in r['tiles']]
    return ct,stacks
def summarize(qs,rows):
    pairs={}
    for r in rows:
        a,b=keys(qs[r['name']],r)
        check(len(a)==8 and len(b)<=4,'cost')
        for k,size in a+b:
            check(k not in pairs,'repeat key');pairs[k]=size
    print(len(rows),len(pairs),sum(pairs.values()),'including survey <=',sum(pairs.values())+used()+budget(),flush=True)
    check(sum(pairs.values())<=452_000_000,'budget')
if __name__=='__main__':
    import sys
    settings=load(ROOT/'sources.json')
    rows=compute(settings)
    summarize(settings,rows)
    if '--lock' in sys.argv:
        check((ROOT/'PIANO.md').is_file(),'plan')
        save(ROOT/'selection.json',rows)
        print(digest((ROOT/'selection.json').read_bytes()))
    else:
        for name in GROUPS:
            a=[r for r in rows if r['name']==name];print(name,Counter((r['sid'],r['mode']) for r in a),'worst residual um',max(r['max_residual_um'] for r in a),'min pixels',min(r['registered_pixels'] for r in a))
