"""Seal the pre-scoring plan and implementations using local digests."""
from choose import D,LAB,save,digest,require,check,read
PLAN={
 'selection.json':'42c2607c49bf6057d6c66cb1ae763fbbdf1b39810d59810066696d4f44505b38',
 'PIANO.md':'e6ce13fc07708bb851fd71bd004b39cbd5e481be19b7e35e5fda479783ea3b30'}
def seal():
    src=LAB/'orientamenti-nuovi'/'privato'
    for k,h in PLAN.items():require(digest(src/k)==h,k)
    n=len(read(src/'selection.json'))
    require(n==24,'planned')
    fixed={'planned':n,'preparation':PLAN,'frozen':{}}
    paths=[D/f for f in ('PROTOCOLLO.md','NOTA.md','choose.py','judge.py','test_native.py','fissa.py')]
    paths.extend(sorted((D/'method').glob('*.py')))
    for p in paths:fixed['frozen'][p.relative_to(D).as_posix()]=digest(p)
    require(fixed['frozen']['method/edge_order.py']=='67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb','edge')
    require(fixed['frozen']['method/local_order.py']=='f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987','density')
    p=D/'frozen.json'
    if p.exists():require(check(p)==fixed,'different plan')
    else:save(p,fixed)
    print(n,digest(p))
if __name__=='__main__':seal()
