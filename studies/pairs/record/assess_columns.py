"""The fixed single-scroll score, independent of the four-scroll criteria in judge.py."""
from choose import D,LAB,read,digest,check,save,require
import numpy as np
from pathlib import Path
import sys,collections,re,json,types
from judge import outcheck,decision,loadgrid,summary,sha
from geometry import axes
def scale(a):return sum(int(q) for q in a)
def summarize(rows,omitted):
    base=summary(rows,'base')
    edge=summary(rows,'edge')
    n=len(rows)
    require(n>0,'no accepted references')
    data=[row['geometry'] for row in rows]
    require(all(len(s)==9 and set(s)==set(data[0]) for s in data),'geometry')
    op=lambda r: r['edge']==r['expected']
    N=collections.defaultdict(list)
    for r in rows:N[r['pair']].append(r)
    complete=[g for g,v in N.items() if len(v)==2]
    perfect=[g for g in complete if all(map(op,N[g]))]
    mirror=scale(s['mirror_ok'] for s in rows)
    geom={}
    for k in sorted(data[0]):
        pos=scale((r['expected']=='keep')==(r['geometry'][k]>=0) for r in rows)
        geom[k]=[pos,n-pos]
    maxlin=max(max(s) for s in geom.values())
    w=scale((r['expected']=='keep')==(int(r['w'])>=88) for r in rows)
    outputs=[r['output'] for r in rows if r.get('output') is not None]
    exact=all(p['exact_files']==17 and p['emitted_maximum']<=1 and p['pixels']==170000 for p in outputs)
    ok=dict(references=n>=8 and min(edge['keep'],edge['reverse'])>=3,pairs=len(complete)>=4 and len(perfect)>=3,
            coverage=5*len(outputs)>=4*n,no_errors=edge['wrong']==edge['error']==0,
            constant=edge['correct']-max(edge['keep'],edge['reverse'])>=2,
            mirror=mirror==n,independent=exact,local_axes=edge['correct']>maxlin)
    return dict(base=base,edge=edge,checks=ok,passed=all(ok.values()),pairs=sorted(complete),both_correct=sorted(perfect),
           local_rules=geom,best_local=maxlin,winding_number_only=[w,n-w],mirror=mirror,
           tiff_files=sum(r['exact_files'] for r in outputs),pixels=sum(r['pixels'] for r in outputs),matching_reference_pixels=sum(r['same'] for r in outputs),
           rows=rows,excluded=omitted)
def analyse(anon,folder,labels,ref_sha):
    info=check(D/'frozen.json')
    commit=read(D/'COMMIT.json')
    for f in ('frozen.json','calcolo/decisions.json','calcolo/axes.json'):
        require(digest(D/f)==commit[f],f)
    require(digest(labels)==ref_sha,'reference')
    planpath=labels.parent/'selection.json'
    require(digest(planpath)==info['preparation']['selection.json'],'plan')
    plan={r['id']:r for r in read(planpath)}
    src=read(folder/'decisions.json')
    require(src['method']==digest(D/'frozen.json'),'protocol')
    aux=read(folder/'axes.json')
    require(aux['decisions']==commit['calcolo/decisions.json'],'aux')
    refs=read(labels)
    keys={r['id']:r for r in refs['cases']}
    excluded=[{k:v[k] for k in ('id','sample','reasons')} for v in refs['excluded']]
    omit={r['id'] for r in excluded}
    pred={p['id']:p for p in src['areas']}
    require(len(pred)==len(src['areas']) and set(pred)==set(aux['values']),'distinct')
    require(len(keys)==len(refs['cases']) and len(omit)==len(excluded),'repeats')
    require(set(keys)<=set(pred)<=set(plan)==set(keys)|omit and not (set(keys)&omit) and len(plan)==12,'registration')
    rows=[]
    for uid,t in sorted(keys.items()):
        r=pred[uid]
        expected=t['expected'];require(expected in ('keep','reverse'),uid)
        ct=np.load(anon/uid/'ct.npy',allow_pickle=False)
        grid=loadgrid(anon/uid/'mesh')
        require(sha(ct.tobytes())==r['ct_sha256']==t['ct_sha256'],uid+' ct')
        require(sha(grid.astype('<f4').tobytes())==r['mesh_sha256']==t['mesh_sha256'],uid+' mesh')
        out={k:t[k] for k in ('id','sample','expected','segment','volume')}
        require(out['sample']=='PHerc0172',uid+' roll')
        out['pair']=plan[uid]['pair']
        out['w']=int(t['w'])
        require(out['segment']==plan[uid]['sid'] and re.search(r'[wW]0*'+str(out['w'])+r'(?!\d)',t['mesh_source']),'winding field')
        out['geometry']=axes(grid)
        require(out['geometry']==aux['values'][uid],'axes')
        for m,cut in [('base',.003),('edge',.001)]:
            v=r[m]
            if v['decision']!='error':
                require(decision(v['samples'],cut)==v['decision'],uid+' ballot')
                out[m+'_votes']=[v['keep'],v['reverse'],v['abstentions']]
            out[m]=v['decision']
        a=out['edge']
        mirror=r.get('reversed_columns',{}).get('decision','error')
        out['mirror_ok']=mirror==dict(keep='reverse',reverse='keep',abstain='abstain',error='-')[a]
        if a in ('keep','reverse'):out['output']=outcheck(folder/uid,r,ct,grid,expected)
        elif a=='abstain':require(not (folder/uid).exists(),'output on abstention')
        rows.append(out)
        print(uid,out['pair'],out['w'],expected,out['base'],a,out.get('output',{}).get('maximum','-'),flush=True)
    return summarize(rows,excluded)
if __name__=='__main__':
    anon,folder,ref=map(Path,sys.argv[1:4])
    result=analyse(anon,folder,ref,sys.argv[4])
    print({k:v for k,v in result.items() if k not in ('rows','local_rules')})
    if len(sys.argv)>5:save(Path(sys.argv[5]),result)
