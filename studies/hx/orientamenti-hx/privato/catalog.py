"""Public metadata only. No account or authorization token."""
import json,ssl,http.client,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
W=ROOT.parents[1]
REV='d9e4df7959bed7b4882ec2e5f2c2c79e214e9738'
HOST='huggingface.co'
S3='vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com'
REPO='broekzak/herculex_sheets'
HF='https://'+HOST+'/datasets/'+REPO+'/resolve/'+REV+'/'
AWS='https://'+S3+'/'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,a):
    with p.open('xb') as f:f.write((json.dumps(a,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
def load(p):return json.loads(Path(p).read_bytes())
def check(a,b):
    if not a:raise ValueError(b)
def metadata(host,key):
    check(host in (HOST,S3) and key.startswith('/') and '..' not in key,'metadata host or path')
    p=ROOT/'meta'/sha((host+key).encode())
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        client=http.client.HTTPSConnection(host,timeout=35,context=ssl.create_default_context())
        try:
            client.request('GET',key,headers={'Accept-Encoding':'identity'})
            with client.getresponse() as r:
                check(r.status==200,('response',r.status,key))
                b=r.read(3_000_001)
                check(len(b)<=3_000_000,'catalog limit')
        finally:client.close()
        with p.open('xb') as f:f.write(b)
        with (ROOT/'catalog.jsonl').open('ab') as log:
            log.write((json.dumps(dict(key='https://'+host+key,bytes=len(b),sha256=sha(b)))+'\n').encode())
    return p.read_bytes()
def hf():return json.loads(metadata(HOST,'/api/datasets/'+REPO+'/revision/'+REV))
def readme():return metadata(HOST,'/datasets/'+REPO+'/raw/'+REV+'/README.md').decode('utf8')
