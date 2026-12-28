"""Audit numerical records from the 75-crop study, offline, using Python only."""
import sys,math,json,subprocess,tempfile
from pathlib import Path
import judge,blind
BASE=Path(__file__).resolve().parent
LAB=BASE.parent
def matches(a,b):
    if type(a)!=type(b):return False
    if isinstance(a,list):return len(a)==len(b) and all(matches(x,y) for x,y in zip(a,b))
    if isinstance(a,dict):return a.keys()==b.keys() and all(matches(v,b[k]) for k,v in a.items())
    if isinstance(a,float):return math.isclose(a,b,abs_tol=1.e-12,rel_tol=1.e-12)
    return a==b
def check(ok,reason):
    if not ok:raise ValueError(reason)
def main():
    def run(*cmd):
        subprocess.run([sys.executable,'-X','utf8','-B',*cmd],cwd=LAB,check=True)
    for path in ('rettifica/guard.py','rettifica/PIANO.md','entry/local_order.py'):
        check(blind.sha((LAB/path).read_bytes())==blind.FILES[Path(path).name],path)
    ref=LAB/'conferma'/'riferimenti.json';pre=BASE/'predictions.json'
    independent=LAB/'rettifica'/'confronto'
    run('rettifica/readback.py')
    with tempfile.TemporaryDirectory() as work:
        a=Path(work)/'main.json';b=Path(work)/'independent.json'
        run(BASE/'judge.py','--save',a)
        run(independent/'independent.py',pre,ref,'--out',b)
        x,y=judge.read(a),judge.read(b)
    check(matches(x,judge.read(BASE/'metrics.json')),'main rerun')
    check(matches(y,judge.read(independent/'independent.json')),'independent rerun')
    seen={}
    for i in y['items']:
        check(i['id'] not in seen,'duplicate')
        seen[i['id']]=i
    check(len(seen)==len(x['rows'])==75,'count')
    for r in x['rows']:
        q=seen[r['id']]
        for m,n in [('sample','sample'),('cosine','cos'),('correct','correct'),('original','initial'),('guarded','trial'),('fine','abs_score'),('reason','reason')]:
            check(matches(r[m],q[n]),(m,n,r['id']))
    check(not x['practical_target'] and not x['evidence_fewer_errors'] and not y['criteria']['all_criteria'],'report')
    print('75 rows confirmed by both implementations. The two-scale variant did not meet its primary goal.')
if __name__=='__main__': main()
