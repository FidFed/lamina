from pathlib import Path
import json
from choose import read,digest,require,save,check,D,LAB
source=LAB/'orientamento-difficile'/'privato'
core=LAB/'gh'/'public-check'
official=core/'studies'/'ordered'/'prova-native'
def seal():
    src={k:digest(source/k) for k in ('selection.json','PIANO.md')}
    n=len(read(source/'selection.json'))
    require(n==12,'planned')
    fixed={'planned':12,'preparation':src,'github':'b93affd7264dce56b2dd262af6dd143c31bcc39a','frozen':{}}
    paths=[D/f for f in ('PROTOCOLLO.md','choose.py','judge.py','test_native.py','geometry.py','assess.py','lock.py')]
    for f in ('choose.py','judge.py','test_native.py'):require(digest(D/f)==digest(official/f),f)
    paths.extend(sorted((D/'method').glob('*.py')))
    for p in paths:
        if p.parent.name=='method':require(digest(p)==digest(core/p.name),p.name)
        fixed['frozen'][p.relative_to(D).as_posix()]=digest(p)
    require(fixed['frozen']['method/edge_order.py']=='67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb','edge')
    require(fixed['frozen']['PROTOCOLLO.md']=='0363ad7da2e2e3d04924b6ded4cbbff60a371d9a182f02030d357987302a9718','protocol')
    p=D/'frozen.json'
    if p.exists():require(check(p)==fixed,'different plan')
    else:save(p,fixed)
    print(n,src,digest(p))
if __name__=='__main__':seal()
