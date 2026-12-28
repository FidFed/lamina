"""Write a local-only, self-contained view for one reconstructed patch."""
import base64,io,json,re
from pathlib import Path
import numpy as np
from PIL import Image
TEMPLATE="""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lamina · PHerc 0172 · @@ID@@</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f6ef;color:#143933;font:1rem/1.53 system-ui,sans-serif}
main{width:min(92%,1060px);margin:2em auto}header,footer{font:600 .85rem/1.6 ui-monospace,monospace;letter-spacing:.04em}
header{border-bottom:1px solid;padding-bottom:1em}footer{margin-top:1.75em;font-weight:400}
h1{font:2.6rem/1.12 Georgia,serif;margin:.7em 0 .4em}
section{padding:clamp(10px,2.4vw,27px);background:#123934;color:white}
.strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:2%}
figure{margin:0}img{margin:.65em 0 .25em;display:block;width:100%;height:auto;aspect-ratio:1}
figcaption{font-size:clamp(.76rem,2.6vw,1.08rem);font-weight:600}
b,output{font-variant-numeric:tabular-nums;color:#f8cb88}
.tools{display:flex;align-items:center;gap:14px;margin-top:1em}input{min-width:60px;flex:1;accent-color:#f8cb88}
p{max-width:84ch}a{color:inherit}@media(max-width:500px){h1{font-size:1.82rem}main{margin:1em auto}}
</style></head>
<body><main><header>LAMINA &nbsp; / &nbsp; PHerc 0172 &nbsp; / &nbsp; LOCAL REPLAY</header>
<h1>Patch @@ID@@ · @@ACT@@</h1>
<p>Compare the output with the registered reference as you move through the sheet. The middle layer stays in place in both directions.</p>
<section><div class="strip">
<figure><figcaption>Grid order</figcaption><img alt="Layer from native grid"><b>r = @@R0@@</b></figure>
<figure><figcaption>Lamina</figcaption><img alt="Layer from Lamina output"><b>r = @@R1@@</b></figure>
<figure><figcaption>Reference</figcaption><img alt="Registered public layer"><b>r = 1.000</b></figure>
</div><div class="tools"><label for="layer">Layer</label><input id="layer" type="range" min="0" max="16" value="3"><output for="layer"></output></div></section>
<p>The same display range applies to all images. Each correlation covers 17 depths at 10,000 positions. Every depth profile is centred at its own mean. Minor differences can come from registration, interpolation and rounding. Agreement with the archive does not establish a physical side or identify ink.</p>
<footer>Local research copy · Do not upload scans. CT, registration and sampling derived from
<a href="https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/">Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri</a> (2026) ·
<a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>. See the study README for credits.</footer>
</main><script>
const data=@@DATA@@,flip=@@FLIP@@,slider=document.getElementById('layer');
function paint(){
 const d=+slider.value,indices=[d,flip?16-d:d,17+d];
 document.querySelectorAll('img').forEach((el,i)=>el.src='data:image/png;base64,'+data[indices[i]]);
 document.querySelector('output').textContent=String(d+1).padStart(2,'0')+' / 17';
}
slider.oninput=paint;paint();
</script></body></html>"""
def write_view(p,fig,x,y):
    lo,hi=np.percentile(x,[1,99]).astype(int)
    if lo>=hi or x.shape!=y.shape or x.shape!=(17,10000):raise ValueError('image data')
    def png(t):
        values=np.clip(np.rint((t.astype('d').reshape(100,100)-lo)*255/(hi-lo)),0,255).astype('u1')
        buf=io.BytesIO()
        Image.fromarray(values).save(buf,format='PNG')
        return base64.b64encode(buf.getvalue()).decode('ascii')
    keys=dict(ID=fig['id'],ACT={'keep':'Keep the layers','reverse':'Reverse the layers'}[fig['action']],
              FLIP=json.dumps(fig['action']=='reverse'),DATA=json.dumps([png(t)for t in np.vstack((x,y))]),
              R0=f"{fig['r_native']:.3f}",R1=f"{fig['r_result']:.3f}")
    if not re.fullmatch('[0-9]{3}',keys['ID']):raise ValueError('id')
    doc=TEMPLATE
    for k,v in keys.items():doc=doc.replace('@@'+k+'@@',v)
    if '@@' in doc:raise ValueError('unresolved key')
    with Path(p).open('xb') as f:f.write(doc.encode('utf8'))
