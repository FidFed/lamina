"""Exercise the embedded worker with Node and read the actual ZIPs using Python."""
import hashlib,io,json,subprocess,tempfile,zipfile,sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
def check(b,d):
    if not b:raise ValueError(d)
def unpack(f,names):
    with zipfile.ZipFile(f) as z:
        check(not z.testzip() and sorted(z.namelist())==sorted(names),'entries')
        return {name:z.read(name) for name in names}
def pic(data):
    with Image.open(io.BytesIO(data)) as im:
        check(im.format=='TIFF' and im.n_frames==1,'TIFF')
        return np.array(im)
def run(page,work):
    subprocess.run(['node',HERE/'run_worker.cjs',page,work],check=True)
    records={};pictures={}
    for mode in ('demo','flip','weak'):
        inp=unpack(work/(mode+'-inputs.zip'),['ct.npy','x.tif','y.tif','z.tif','meta.json'])
        cube=np.load(io.BytesIO(inp['ct.npy']),allow_pickle=False)
        mesh=np.stack([pic(inp[k+'.tif']) for k in 'xyz'],-1)
        check(mesh.dtype==np.float32 and mesh.shape==(6,6,3),'grid')
        check(cube.shape==(192,192,192) and cube.dtype==np.uint8,'scan')
        check(json.loads(inp['meta.json'])['scale']==[.05,.05],'scale')
        records[mode]=(cube,mesh)
        msg=(work/(mode+'.json')).read_bytes();q=json.loads(msg)
        check(q['browser']['example']==mode and len(q['samples'])==9,'manifest')
        result=work/(mode+'-result.zip')
        if mode=='weak':
            check(not result.exists() and q['decision']=='abstain' and q['abstentions']==9,'abstention')
            continue
        names=[f'{i:02}.tif' for i in range(17)]
        data=unpack(result,names+['order.json'])
        check(data['order.json']==msg,'consistent exports')
        check(q['tiff_sha256']=={name:hashlib.sha256(data[name]).hexdigest() for name in names},'digests')
        pictures[mode]=np.stack([pic(data[k]) for k in names])
        check(pictures[mode].shape==(17,100,100),'stack')
    check(np.array_equal(records['demo'][0],records['flip'][0]),'same CT')
    check(np.array_equal(records['demo'][1][:,::-1],records['flip'][1]),'mesh reflection')
    check(np.array_equal(pictures['demo'][:,:,::-1],pictures['flip']),'mirror identity')
    print('Five ZIPs pass CRC, nine votes per run, 34 TIFFs and 340000 pixels checked.')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        run(Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/'index.html',Path(d)/'outputs')
