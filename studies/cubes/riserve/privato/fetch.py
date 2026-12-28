"""Read the locked sample list and return only documented numerical inputs."""
from source import *
from select_holdout import support,coords,history,clear,bounds
from collections import Counter
import sys
LOCK={'PIANO.md': '51ec8996fcab59766ef7d3d2f1cea46c48e0f51cc153e6a8dbc62551de0eec2e', 'selection.json': 'a5c54ea248fa251a206c26e5cfb07e11253bb0fbf12aeeeabb83b45724777583', 'sources.json': '1698c719d1a925835fd2aacb146b16ac2bf4a4d27e05a8d01692872aa4ae8278', 'source.py': '793032bbbb2bcecfa3e496b4b62480f085e6767865a6fa53b55f1795ea7d5a56', 'select_holdout.py': 'f2837b116a3d4420a9be5cd13a6fd8c6dff66605df57b340ef04ef745adb99f4', 'finestre.py': '2874df346432659d3257a04467d134a0fecc7f37d0dbedb79976b4d408cf3572'}
def frozen():
    check(len(LOCK)==6,'incomplete freeze')
    for key,v in LOCK.items():
        check(digest((ROOT/key).read_bytes().replace(b'\r\n',b'\n'))==v,key)
    rows=load(ROOT/'selection.json')
    settings=load(ROOT/'sources.json')
    check(Counter(r['name'] for r in rows)=={k:{'PHerc0800':2,'PHerc0211':7}.get(k,16) for k in SAMPLES},'size')
    check([r['id'] for r in rows]==[f'{i:03d}' for i in range(1,90)],'ids')
    return settings,rows
def metadata(src,settings):
    grids={}
    for name,q in settings.items():
        check(q['license']['name']=='CC BY-NC 4.0','license')
        check(q['safe_z0']==q['shape_0'][0]*2//3-128,'guard')
        for level in sorted(set([0,q['level']])):
            m=array_meta(src,q['volume']+str(level)+'/')
            check(m['chunks']==[128]*3 and m.get('dimension_separator','.')=='/','CT chunks')
            if not level:check(m['shape']==q['shape_0'],'dimensions')
        for sid,s in q['segs'].items():
            check(q['vid'] in s['geom'] and q['vid'] in s['stack'],'registration id')
            b=array_meta(src,s['stack']+'0/')
            check(b['shape']==s['render'] and b['chunks']==[b['shape'][0],128,128] and b.get('dimension_separator','.')==s['sep'],'stack')
            geo=src.obj(s['geom']+'meta.json')
            check(geo['bbox']==s['bounds_xyz'] and geo['scale']==s['scale'],'mesh')
            grids[sid]=src.mesh(s)
            for old in q['old_tiles']:
                if old['sid']!=sid:continue
                box=support(grids[sid],s,*old['yx'],128)
                check(box is not None and np.array_equal(old['box'],box),'old tile')
    return grids
def keys(q,r):
    s=q['segs'][r['sid']]
    out=[(keyCT(q,r['origin']),128**3),(keyStack(s,r['yx']),s['render'][0]*128**2)]
    if q['level']==2:
        out.append((keyCT(q,r['control_zyx'],0),128**3))
        p=np.asarray(r['control_zyx'])//4-np.asarray(r['origin'])
        check(np.all(p>=0)&np.all(p+32<=128),'native test exceeds parent')
    check(not any(k in s['old_stack_objects'] or k in q['old_ct_objects'] for k,n in out),'old object')
    return out
def verify_plan(settings,rows,grids):
    resources=[]
    past={k:history(q).tolist() for k,q in settings.items()}
    for i,r in enumerate(rows):
        q=settings[r['name']]; sid=r['sid'];s=q['segs'][sid]; y,x=r['yx']
        orig=np.array(r['origin'])
        check(all(np.max(np.abs(orig-z['origin']))>=128 for z in q['old']+[a for a in rows[:i] if a['name']==r['name']]),'repeated area')
        whole=support(grids[sid],s,y//128*128,x//128*128,128)
        check(whole is not None and whole[0][0]>0 and whole[1][0]==r['tile_guard_max_exclusive']<=q['safe_z0'],'stack Z')
        check(max(y%128,x%128)+r['side']<=128,'subwindow')
        check(q['level']==0 and r['side']==64 and r['points_l0']==4096 and r['control_zyx'] is None,'reference size')
        p,n=coords(grids[sid],s,y,x,64)
        a=p-orig
        check(int(min(a.min(),127-a.max())*1000)==r['margin_milli']>=12000,'internal margins')
        check(float(np.linalg.norm(n.mean(axis=(0,1))))>=.80,'coherence')
        check(np.array_equal(whole,r['tile_box']) and np.array_equal(bounds(q,orig),r['envelope_l0']),'geometric extent')
        check(whole[0].min()>0 and np.all(whole[1]<q['shape_0']),'tile boundary')
        occupied=np.asarray(past[r['name']])
        for box in (whole,bounds(q,orig)):
            check(clear(box,occupied)>=0,'historical or new intersection')
        past[r['name']].extend((r['tile_box'],r['envelope_l0']))
        resources.extend(keys(q,r))
    check(len(resources)==178 and len(set(k for k,n in resources))==len(resources),'object count')
    check(sum(n for k,n in resources)==231243776,'payload')
    return resources
def prepare(src,settings,rows,grids,progress=False):
    listing=verify_plan(settings,rows,grids)
    missing=load(ROOT/'missing.json') if src.known is not None else {}
    assigned={k:r['id'] for r in rows for k,n in keys(settings[r['name']],r)}
    for i,(key,n) in enumerate(listing,1):
        if assigned[key] in missing:continue
        try:
            content=read_chunk(src,key,n)
            check(len(content)==n,(key,n,'payload incomplete'))
        except Exception as e:
            print('Source error, details in private cache',flush=True)
            if isinstance(e,ValueError) and e.args==((404,key),):
                missing[assigned[key]]=dict(key=key,status=404)
                continue
            raise
        if progress and (i%10==0 or i==1): print(i,'of',len(listing),'bytes',src.total,flush=True)
    return missing
def main():
    settings,rows=frozen()
    out=ROOT/'objects.json'
    src=Source(ROOT/'cache','--download' in sys.argv,load(out) if out.is_file() else None)
    grids=metadata(src,settings)
    missing=prepare(src,settings,rows,grids,True)
    lost=ROOT/'missing.json'
    if not lost.exists():save(lost,missing)
    else:check(missing==load(lost),'missing cases')
    for r in rows:
        if r['id'] in missing:
            for k,n in keys(settings[r['name']],r):src.used.pop(k,None)
    if not out.is_file():save(out,src.used)
    else:check(load(out)==src.used,'manifest')
    print('All sources verified',len(src.used),'bytes',sum(t['bytes'] for t in src.used.values()))
if __name__=='__main__':main()
