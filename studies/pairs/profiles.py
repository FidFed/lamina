"""Build a quantitative plate from 17 layer sums. Only the optional extraction reads pixels."""
from pathlib import Path
import math,base64,json,re,argparse,hashlib
from html import escape
from xml.etree import ElementTree
R=Path(__file__).resolve().parent
def check(b,d):
    if not b:raise ValueError(d)
def read(p):return json.loads(Path(p).read_bytes())
def extract(arrays,measures,target):
    import numpy as np
    raw=read(arrays);ids=[];records=[]
    def corr(x,y):
        a,b=[t.astype('d').reshape((17,-1)) for t in (x,y)]
        a-=a.mean(0);b-=b.mean(0)
        return float((a*b).sum()/math.sqrt((a*a).sum()*(b*b).sum()))
    for r in read(measures)['rows']:
        a=raw[r['id']]
        x=np.frombuffer(base64.b64decode(a['native']),'u1').reshape(17,10000)
        y=np.frombuffer(base64.b64decode(a['control']),'<u2').reshape(17,10000)
        check(np.max(y)<=510,'intensity')
        direct,reverse=corr(x,y),corr(x[::-1],y)
        check(np.max(abs(np.array([direct,reverse])-r['correlations']))<=5.2e-9,'profile reproduction')
        decision=r['edge']['answer']
        check((None if decision=='abstain' else round(direct if decision=='keep' else reverse,8))==r['output'],'rendered side')
        records.append(dict(id=r['id'],pair=r['pair'],scroll=r['sample'],action=decision,
            native_layer_sums=x.sum(axis=1).tolist(),reference_layer_sums_x2=y.sum(axis=1).tolist(),
            r_native=round(direct,8),r_result=r['output']))
        ids.append(r['id'])
    check(len(ids)==12 and set(ids)==set(raw),'ids')
    save(target,(json.dumps(records,indent=2)+'\n').encode())
def save(p,b):
    if p.exists():check(p.read_bytes()==b,'existing data disagree')
    else:p.write_bytes(b)
def draw(rows):
    dark='#163431';green='#076964';light='#e8f1eb';rust='#aa4823';gray='#455d59'
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="1026" viewBox="0 0 1040 1026" role="img" aria-labelledby="name detail">',
       '<title id="name">Layer order on six pairs of papyrus patches</title>',
       '<desc id="detail">Mean CT intensity along depth before and after ordering, compared with the public stack. Each pair requires opposite decisions. All 12 answers match the reference.</desc>']
    add=parts.append
    def line(x,y,x2,y2,c,w=1):
        add(f'<path d="M{x} {y}L{x2} {y2}" stroke="{c}" stroke-width="{w}"/>')
    def rect(x,y,w,h,c):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
    def txt(x,y,s,c=dark,f=16,weight=400,anchor='start',font='Arial,sans-serif'):
        add(f'<text x="{x}" y="{y}" fill="{c}" font-family="{font}" font-size="{f}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    rect(0,0,1040,1026,'#fffefa');rect(0,0,1040,116,dark)
    txt(30,31,'LAMINA    /    MEASURED DEPTH PROFILES       ·       PHerc 0172','#b1d6ca',15,700)
    txt(30,76,'One scroll, two directions','#fffefa',38,400,font='Georgia,serif')
    txt(1011,54,'12 agreements','#fffefa',22,700,'end')
    txt(1011,83,'6 pairs · 0 abstentions','#e7c89e',19,400,'end')
    for x,c,t in [(32,'#536062','Published stack'),(326,rust,'Grid order'),(642,green,'Lamina output')]:
        line(x,144,x+35,144,c,3);txt(x+45,150,t,c,17,600)
    txt(30,183,'Each curve traces mean intensity from layer 00 to 16. The three plots in a row share a scale.',gray,17)
    txt(30,206,'The two correlations use all 170,000 samples in that patch, with each pixel centred across depth.',gray,17)
    rect(0,224,1040,36,light)
    for x,t in [(30,'Patch'),(176,'Reference'),(382,'Grid order'),(584,'r'),(648,'Lamina'),(851,'r'),(922,'Action')]:txt(x,248,t,dark,16,700)
    check(len(rows)==12,'12 cases')
    accepted=[v for v in rows if v['action']!='abstain']
    check(len(accepted)==12 and sum(r['action']=='keep' for r in accepted)==6,'answer counts')
    rows=sorted(rows,key=lambda r:(r['pair'],r['action']))
    check([(r['pair'],r['action']) for r in rows]==[(i,d) for i in range(1,7) for d in ['keep','reverse']],'pairs')
    for i,r in enumerate(rows):
        check(re.fullmatch(r'\d{3}',r['id']) and re.fullmatch(r'PHerc\d{4}',r['scroll']),'source')
        x=[v/10000 for v in r['native_layer_sums']];z=[v/20000 for v in r['reference_layer_sums_x2']]
        check(len(x)==len(z)==17,'layers')
        lo=min(x+z);hi=max(x+z);check(0<=lo<hi<=255,'pixel means')
        start=260+i*54
        if (i//2)%2:rect(0,start,1040,54,'#f5f6f1')
        line(30,start+54,1010,start+54,'#d7e0d9')
        def plot(left,data,c):
            pts=' '.join(f'{left+11*j},{start+43-32*(v-lo)/(hi-lo):.2f}' for j,v in enumerate(data))
            line(left+88,start+5,left+88,start+49,'#c7d4cb')
            add(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2.7" stroke-linejoin="round"/>')
            add(f'<circle cx="{left}" cy="{start+43-32*(data[0]-lo)/(hi-lo):.2f}" r="3" fill="{c}"/>')
        txt(30,start+33,r['id'],dark,16,700)
        txt(71,start+33,'Pair '+str(r['pair']),gray,15)
        plot(176,z,'#536062');plot(382,x,rust)
        txt(629,start+33,f"{r['r_native']:.3f}",rust,16,500,'end')
        action=r['action'];s=r['r_result']
        if action=='abstain':
            check(s is None,'no image')
            txt(736,start+33,'No output',gray,16,400,'middle')
            txt(893,start+33,'—',gray,16,400,'end')
        else:
            check(action in ['keep','reverse'] and .959<s<=1,'correlation')
            plot(648,x if action=='keep' else x[::-1],green)
            txt(893,start+33,f'{s:.3f}',green,16,700,'end')
        txt(921,start+33,action.capitalize(),gray if s is None else green,16,700)
    rect(0,910,1040,116,light)
    txt(30,941,'Pairs were chosen to have similar in-plane column directions. No patch failed registration.',dark,16,600)
    txt(30,968,'Winding numbers would also resolve all 12. Agreement with the archive cannot verify the physical side.',gray,16)
    txt(30,997,'Vesuvius Challenge · CT Scans of Herculaneum Papyri · Derived measurements · CC BY-NC 4.0 · See source notes.',gray,15)
    add('</svg>')
    raw=('\n'.join(parts)+'\n').encode()
    xml=ElementTree.fromstring(raw);check(len(xml.findall('{*}polyline'))==36,'plot count')
    return raw
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--arrays',type=Path);p.add_argument('--measurements',type=Path)
    p.add_argument('--table',type=Path,default=R/'profiles.json')
    p.add_argument('--svg',type=Path,default=R/'profiles.svg')
    a=p.parse_args()
    if a.arrays:extract(a.arrays,a.measurements,a.table)
    graphic=draw(read(a.table));save(a.svg,graphic)
    print('36 curves. SHA-256',hashlib.sha256(graphic).hexdigest())
