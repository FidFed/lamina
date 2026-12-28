from pathlib import Path
import numpy as np
SIDE=128
UNITS={'micrometer':1.,'micrometre':1.,'um':1.,'µm':1.,'μm':1.,
       'millimeter':1.e3,'millimetre':1.e3,'mm':1.e3,'meter':1.e6,
       'nanometer':.001,'nanometre':.001,'nm':.001}

def validate_geometry(shape,sp,origin):
    sp=np.broadcast_to(np.array(sp,dtype=float),(3,))
    org=np.broadcast_to(np.array(origin,dtype=float),(3,))
    if len(shape)!=3 or min(shape)<1:raise ValueError('Input requires Z, Y, X')
    if not np.isfinite(sp).all() or not np.isfinite(org).all():raise ValueError('Invalid geometry')
    if sp.min()<7.5 or sp.max()>10.5 or sp.max()/sp.min()>1.05:
        raise ValueError('Expected approximately isotropic 8-10 micrometre CT')
    if np.max(sp*SIDE)>2500.:raise ValueError('Crop larger than 2.5 mm')
    return sp,org

def ngff_info(attrs,level):
    ms=attrs.get('multiscales') or attrs.get('ome',{}).get('multiscales')
    if not ms:return None
    if len(ms)!=1:raise ValueError('Supply one image per input')
    m=ms[0]
    axes=m.get('axes',[])
    if not axes or len(axes)!=3:raise ValueError('Missing three spatial axes in metadata')
    axis=[{'name':a} if isinstance(a,str) else a for a in axes]
    if [a.get('name','').lower() for a in axis]!=['z','y','x']:
        raise ValueError('Expected axes z,y,x in this order')
    entries=[q for q in m.get('datasets',[]) if str(q['path'])==level]
    if len(entries)!=1:raise ValueError('Specify a numeric level present in the input')
    transforms=entries[0].get('coordinateTransformations',[])+m.get('coordinateTransformations',[])
    units=[a.get('unit','').lower() for a in axis]
    if all(not u for u in units) and not transforms:return None
    if any(u not in UNITS for u in units):
        raise ValueError('Unsupported units, select the raw level directory and specify --um if known')
    sp=np.ones(3);origin=np.zeros(3)
    for transform in transforms:
        if transform['type']=='scale':
            vector=np.asarray(transform['scale'],dtype='d')
            sp*=vector
            origin*=vector
        elif transform['type']=='translation':
            origin+=np.asarray(transform['translation'],dtype='d')
        elif transform['type']!='identity':raise ValueError('Unsupported spatial transformation')
    if not any(t['type']=='scale' for t in transforms):return None
    factor=np.array([UNITS[u] for u in units])
    return sp*factor,origin*factor

def open_source(directory,level,explicit):
    import zarr
    directory=Path(directory)
    if not directory.is_dir():raise ValueError('A local Zarr directory is required')
    if not str(level).isdigit():raise ValueError('Expected a numeric pyramid level')
    root=zarr.open(str(directory),mode='r')
    if isinstance(root,zarr.Array):
        if str(level)!='0':raise ValueError('Select --level 0 for direct arrays')
        arr=root
        info=None
    else:
        info=ngff_info(dict(root.attrs),str(level))
        arr=root[str(level)]
    if not isinstance(arr,zarr.Array) or arr.dtype.kind!='u' or arr.dtype.itemsize not in (1,2):
        raise ValueError('CT must be uint8 or uint16')
    if info is not None:
        sp,org=info
        if explicit is not None and not np.allclose(sp,float(explicit),atol=.001,rtol=0.):
            raise ValueError('Explicit spacing contradicts metadata')
    else:
        if explicit is None:raise ValueError('Provide --um for an array with no spatial metadata')
        sp,org=float(explicit),0.
    return (arr,*validate_geometry(arr.shape,sp,org))
