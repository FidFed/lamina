"""Create the self-contained Lamina cube viewer. Standard library only."""
import base64,hashlib,sys,re
from pathlib import Path
src=Path(__file__).resolve().parent
cpu=src.parent/'webcpu'
def txt(p):return p.read_text(encoding="utf-8").strip()
def inline(page,**values):
    for k,v in values.items():
        key='@@'+k+'@@'
        if page.count(key)!=1:raise ValueError(key)
        page=page.replace(key,v)
    return page
def build():
    raw=(cpu/'lamina.wasm').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='27bf2315010adce271b6c89bdb4568b0dc7b80b1cc3fb195e39cda1d96281fd2':raise ValueError('wasm binary changed')
    structure=src.parent/'noise'/'structure.js'
    if hashlib.sha256(structure.read_bytes()).hexdigest()!='38df25ec34627aeebdc8a2e92ec3865613f85628685ba8d3c4f632979c253581':raise ValueError('structure warning changed')
    program=inline(txt(src/'worker.js'),INTERFACE=txt(cpu/'lamina.js'),STRUCTURE=txt(structure),MATERIALS=txt(src/'materials.js'),WASM=base64.b64encode(raw).decode('ascii'))
    page=inline(txt(src/'app.html'),CSS=txt(src/'style.css'),WORKER=program,MATERIALS='',COPY=txt(src/'copy.js'),APP=txt(src/'app.js'))
    notice=txt(cpu/'NOTICE.txt')
    if '</script' in notice.lower():raise ValueError('notices')
    page=page.replace('</body>','<script type="text/plain" id="third-party-notices">\n'+notice+'\n</script>\n</body>')
    if '@@' in page or re.search(r'file://|[/\\]Users[/\\]|C:[/\\]|fetch\(|XMLHttpRequest|sendBeacon\(|outerHTML|innerHTML|navigator\.|localStorage|<iframe',page,re.I):raise ValueError('content audit')
    return (page+'\n').encode()
if __name__=='__main__':
    data=build()
    out=Path(sys.argv[1]) if len(sys.argv)>1 else src/'Lamina-lab.html'
    out.write_bytes(data); print(out.name,len(data),hashlib.sha256(data).hexdigest())
