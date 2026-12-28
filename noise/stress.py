"""Out-of-family stress cases for the fixed, advisory-only warning."""
from synthetic import HERE,SHAPE,digest,random_field,reference
from collections import defaultdict
import json
import numpy as np
import subprocess
import sys

def stress():
    # Keep the fixed gap rule. Only synthetic controls are used.
    assert digest((HERE/'structure.js').read_bytes())=='38df25ec34627aeebdc8a2e92ec3865613f85628685ba8d3c4f632979c253581'
    for seed in range(12):
        rng=np.random.default_rng(4300+seed)
        for width in (6,9,12):
            yield f'isotropic_{width}',random_field(rng,width,width,width)
        yield 'one_axis_blur',random_field(rng,.25,1.4,.25)
        yield 'two_axes_blur',random_field(rng,1.4,1.4,.25)
        yield 'unequal_blur',random_field(rng,2.,1.4,.6)
        for count in (1,10):
            x=np.zeros(SHAPE,dtype='u1')
            idx=rng.integers(10,118,size=(3,count))
            x[tuple(idx)]=255
            yield 'hot_voxels_'+str(count),x

def main():
    engine=subprocess.Popen(['node',str(HERE/'probe.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    groups=defaultdict(list)
    try:
        for cls,x in stress():
            engine.stdin.write(x.tobytes())
            engine.stdin.flush()
            q=json.loads(engine.stdout.readline())
            assert abs(q['gap']-reference(x))<1e-12
            groups[cls].append(q)
    finally:
        engine.stdin.close()
        if engine.wait(timeout=15):
            raise RuntimeError('Node probe failed')
    result={}
    for name,cases in groups.items():
        gaps=[t['gap'] for t in cases]
        strong=[t for t in cases if t['ambiguous'] is False]
        result[name]=dict(count=len(cases),warnings=sum(t['low_structure'] for t in cases),
                          min_gap=min(gaps),max_gap=max(gaps),passed_score=len(strong),
                          passed_score_without_structure_warning=sum(not t['low_structure'] for t in strong),
                          passed_score_without_any_warning=sum(not(t['low_structure'] or t['near_vertical_axis']) for t in strong))
    print(json.dumps(result,indent=2))
    if len(sys.argv)>1:
        with open(sys.argv[1],'x',encoding='utf-8') as fp:
            json.dump(result,fp,allow_nan=False,indent=2)

if __name__=='__main__':main()
