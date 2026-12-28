"""Assemble the standalone mesh tool from reviewed local sources."""
from pathlib import Path
import base64,hashlib,sys,re
D=Path(__file__).resolve().parent
LAB=D.parent
SHA={'webrilievo/lamina.wasm':'d9a6e3ff10152eff074cd8341280b5292f7b6876d8025b612d338ec2245a7bd6',
     'webrilievo/lamina.js':'7acb6dcbaa74f7d47bbfd869d822a8b32b353e009e045302e66e042382b3d0f9',
     'webrender/render.js':'8463a9fcd695306461d6b22be2bc27936acbca93875979f50fedef5903019db6',
     'webrender/phantom.js':'597e6b9891342cc985808b47deae10c162e30b49c908e675a8f0dfa7ea9bf4a3'}
def text(p):return p.read_text(encoding='utf-8').strip()
def compile_markup(source,**kw):
    for name,value in kw.items():
        key='@@'+name+'@@'
        if source.count(key)!=1:raise ValueError(name)
        source=source.replace(key,value)
    return source
def build():
    for src,expected in SHA.items():
        if hashlib.sha256((LAB/src).read_bytes()).hexdigest()!=expected:raise ValueError(src)
    raw=base64.b64encode((LAB/'webrilievo/lamina.wasm').read_bytes()).decode('ascii')
    worker=compile_markup(text(D/'worker.js'),WASM=raw,WASMAPI=text(LAB/'webrilievo/lamina.js'),
             RENDER=text(LAB/'webrender/render.js'),PHANTOM=text(LAB/'webrender/phantom.js'),ZIP=text(D/'zip.js'))
    if '</script' in worker.lower():raise ValueError('worker script')
    page=compile_markup(text(D/'template.html'),CSS=text(D/'style.css'),APP=text(D/'app.js'),WORKER=worker,
             COPY=text(D/'copy.js'),NOTICE=text(LAB/'webrilievo/NOTICE.txt'))
    if '@@' in page or re.search(r'file://|[/\\]Users[/\\]|C:[/\\]|fetch\(|XMLHttpRequest|sendBeacon\(|outerHTML|innerHTML|navigator\.|localStorage|<iframe',page,re.I):
        raise ValueError('unreviewed constructs')
    return (page+'\n').encode()
if __name__=='__main__':
    data=build()
    out=Path(sys.argv[1]) if len(sys.argv)>1 else D/'local.html'
    out.write_bytes(data)
    print(out.name,len(data),hashlib.sha256(data).hexdigest())
