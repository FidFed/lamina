"""Seal the pre-scoring plan and implementations using local digests."""
from choose import D,LAB,save,digest,require,check,read
PLAN={
 'selection.json':'6505213e2871d4ba219f87e4c572501a9b20e8038930abe7a7c723b0149bb0ba',
 'PIANO.md':'708378afb725db58bcafc73500f42881e4b367f96648de35e7fd113a08a9a98b',
 'freeze.json':'6003469c9b84b504ce8f994849fa19777771b77e135ce63d4bfc8c9bf5fa850a'}
def seal():
    src=LAB/'orientamenti-hx'/'privato'
    for k,h in PLAN.items():require(digest(src/k)==h,k)
    n=len(read(src/'selection.json'))
    require(n==18,'planned')
    fixed={'planned':n,'preparation':PLAN,'frozen':{}}
    paths=[D/f for f in ('PROTOCOLLO.md','choose.py','judge.py','test_native.py','fissa.py')]
    paths.extend(sorted((D/'method').glob('*.py')))
    for p in paths:fixed['frozen'][p.relative_to(D).as_posix()]=digest(p)
    require(fixed['frozen']['method/edge_order.py']=='67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb','edge')
    require(fixed['frozen']['method/local_order.py']=='f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987','density')
    p=D/'frozen.json'
    if p.exists():require(check(p)==fixed,'different plan')
    else:save(p,fixed)
    print(n,digest(p))
if __name__=='__main__':seal()
