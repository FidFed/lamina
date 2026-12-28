"""Record the two implementations and data selection before the comparison."""
from predict import D,LAB,read,digest,save,sources,BASE,require
ALT='ricalibrare/edge_order.py'
HOLD='riserve/privato/'
ref={
    ALT:'67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb',
    'entry/local_order.py':BASE,
    HOLD+'selection.json':'a5c54ea248fa251a206c26e5cfb07e11253bb0fbf12aeeeabb83b45724777583',
    HOLD+'PIANO.md':'51ec8996fcab59766ef7d3d2f1cea46c48e0f51cc153e6a8dbc62551de0eec2e',
    HOLD+'sources.json':'1698c719d1a925835fd2aacb146b16ac2bf4a4d27e05a8d01692872aa4ae8278'
}
def freeze():
    require(len(read(LAB/(HOLD+'selection.json')))==89,'planned')
    ref.update({'riserve-test/'+f:digest(D/f) for f in ('predict.py','measure.py','OBIETTIVO.md','test_measure.py','freeze.py')})
    out=dict(planned=89,challenger=ALT,sources=ref)
    sources(out)
    target=D/'frozen.json'
    if target.exists():require(read(target)==out,'changed frozen protocol')
    else:save(target,out)
    print(digest(target),'frozen')
if __name__=='__main__':freeze()
