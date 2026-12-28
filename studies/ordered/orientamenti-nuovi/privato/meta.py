from pathlib import Path
import ssl,http.client,json,gzip,re,hashlib
import urllib.parse as up
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'meta'
HOST='vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com'
MAX_BYTES=4_000_000
LOG=ROOT/'richieste.jsonl'
def used():
    return sum(json.loads(x)['bytes'] for x in LOG.read_bytes().splitlines()) if LOG.exists() else 0
def digest(b):return hashlib.sha256(b).hexdigest()
def get(key,cap=40_000):
    if not (key=='metadata.min.json' or key.startswith('?list-type=2&delimiter=') or (key.startswith('PHerc') and key.endswith(('/meta.json','/.zarray','/.zattrs','/metadata.json')))):
        raise ValueError('only metadata')
    if '..' in key or '://' in key or any(c in key for c in ('\r','\n','\\')):raise ValueError()
    p=CACHE/digest(key.encode())
    if not p.is_file():
        CACHE.mkdir(exist_ok=True)
        if used()+cap>MAX_BYTES:raise ValueError('byte ceiling')
        c=http.client.HTTPSConnection(HOST,timeout=22,context=ssl.create_default_context())
        try:
            c.request('GET','/'+key,headers={'Accept-Encoding':'identity'})
            with c.getresponse() as r:
                if r.status!=200:raise ValueError((r.status,key))
                n=int(r.getheader("Content-Length",0))
                if n>cap:raise ValueError((n,key))
                raw=r.read(cap+1)
                if n and n!=len(raw) or len(raw)>cap:raise ValueError()
        finally:c.close()
        with p.open('xb') as f:f.write(raw)
        with LOG.open('ab') as log:log.write((json.dumps(dict(key=key,bytes=len(raw),sha256=digest(raw)))+'\n').encode())
    raw=p.read_bytes()
    if not any(json.loads(x)['sha256']==digest(raw) and json.loads(x)['key']==key for x in LOG.read_bytes().splitlines()):raise ValueError('hash')
    return gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
def metadata():
    p=ROOT.parents[1]/'esterni'
    raw=(p/'meta'/digest(b'metadata.min.json')).read_bytes()
    target=json.loads((p/'richieste.jsonl').read_bytes().splitlines()[0])
    assert digest(raw)==target['sha256']
    return json.loads(gzip.decompress(raw) if raw.startswith(bytes((31,139))) else raw)
def dirs(prefix,cap=300):
    query=up.urlencode({'list-type':2,'delimiter':'/','prefix':prefix,'max-keys':cap})
    root=ET.fromstring(get('?'+query,350000))
    if root.find('{*}IsTruncated').text.lower()!='false':raise ValueError('truncated')
    return [p.text[len(prefix):] for p in root.findall('.//{*}CommonPrefixes/{*}Prefix')]
if __name__=='__main__':
    m=metadata();print('samples',len(m['samples']),'bytes',used())
