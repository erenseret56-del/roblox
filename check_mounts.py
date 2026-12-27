"""Read back baked glTF skinning matrices. Measure the evaluated vertices, not just the bind pose."""
from pathlib import Path
import json,struct,sys
import numpy as np
base=Path('MergedLands_Mounts')
def overlaps(tris,center,extent):
    # Separating axis test against a block with small tolerance at surface.
    t=tris-center
    half=np.array(extent)-.0001
    t=t[((t.max(axis=1)>-half)&(t.min(axis=1)<half)).all(axis=1)]
    if not len(t):return t
    edges=t-np.roll(t,1,axis=1)
    axes=[np.cross(edges[:,0],edges[:,1])]
    for e in range(3):
        axes.extend(np.cross(edges[:,e],a) for a in np.eye(3))
    passed=np.ones(len(t),bool)
    for a in axes:
        p=(t*a[:,None,:]).sum(axis=2)
        r=abs(a)@half
        passed&=(p.max(axis=1)>=-r)&(p.min(axis=1)<=r)
    return t[passed]+center
def check(model):
    wy=model=='MiniWyvern'
    raw=(base/(model+'.glb')).read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    def fetch(ai):
        a=doc['accessors'][ai]
        v=doc['bufferViews'][a['bufferView']]
        typ={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        k=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)[a['type']]
        ar=np.frombuffer(raw,typ,count=a['count']*k,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
        if a.get('normalized'):ar=ar/np.iinfo(typ).max
        return ar
    assert 'cameras' not in doc and 'images' not in doc and 'KHR_lights_punctual' not in str(doc)
    assert len(doc['meshes'])==len(doc['skins'])==1
    sk=doc['skins'][0];nodes=doc['nodes']
    joints=sk['joints'];names=[nodes[i]['name'] for i in joints]
    assert len(names)==19 and len(set(names))==19
    par={c:i for i,d in enumerate(nodes) for c in d.get('children',[])}
    p=doc['meshes'][0]['primitives'][0];at=p['attributes']
    tris=fetch(p['indices']).size//3
    assert (1000<=tris<=2000 if wy else 800<=tris<=1500)
    bind=fetch(at['POSITION']); weights=fetch(at['WEIGHTS_0']);jidx=fetch(at['JOINTS_0'])
    assert np.allclose(weights.sum(1),1,atol=1e-4)
    assert 'COLOR_0' in at
    span=np.ptp(bind,axis=0)
    print(model, 'triangles',tris,'dimensions XYZ',span.round(3))
    assert (12<=span[0]<=14 and 8.5<=span[2]<=10) if wy else (4<=span[1]<=5 and 7.5<=span[2]<=8.5)
    inverse=fetch(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    pos=np.column_stack([bind,np.ones(len(bind))])
    def local(d):
        x,y,z,w=d.get('rotation',[0,0,0,1])
        r=np.eye(4)
        r[:3,:3]=np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])@np.diag(d.get('scale',[1,1,1]))
        r[:3,3]=d.get('translation',[0,0,0])
        return r
    result={}
    for clip in doc['animations']:
        nm=clip['name']
        keys={}
        for ch in clip['channels']:
            s=clip['samplers'][ch['sampler']]
            values=fetch(s['output'])
            i=ch['target']['node']
            keys.setdefault(i,{})[ch['target']['path']]=values
        count=max(len(v) for entry in keys.values() for v in entry.values())
        coords=[];mats=[]
        for f in range(count):
            cache={}
            def glob(i):
                if i not in cache:
                    d=nodes[i].copy()
                    for k,v in keys.get(i,{}).items():d[k]=v[min(f,len(v)-1)]
                    cache[i]=(glob(par[i]) if i in par else np.eye(4))@local(d)
                return cache[i]
            mats.append(np.array([glob(i) for i in joints]))
            deform=mats[-1]@inverse
            trans=np.einsum('vi,vijk->vjk',weights,deform[jidx])
            coords.append(np.einsum('vij,vj->vi',trans,pos)[:,:3])
        co=np.array(coords);mt=np.array(mats)
        anchor=names.index('Torso' if wy else 'Spine')
        frame=np.linalg.inv(mt[:,anchor]@inverse[anchor])
        saddle=np.einsum('fij,fvj->fvi',frame[:,:3,:3],co)+frame[:,None,:3,3]
        # Rigid sitting pose. Hips at Z=-.60, legs extend 2 studs toward positive Z.
        mask=(abs(saddle[:,:,0])<1.001)&(saddle[:,:,2]>=-1.1)&(saddle[:,:,2]<=1.401)
        print('top under seat + legs',np.max(saddle[:,:,1][mask]).round(3))
        level=3.94 if wy else 3.86
        triangles=fetch(p['indices']).reshape(-1,3)
        total=0
        for verts in saddle:
            # Two adjacent 1 x 1 x 2 seated legs, plus the vertical 2 x 3 x 1 torso/head region.
            for ctr,half in [((0,level+.5,.4),(1,.5,1)),((0,level+2.5,-.6),(1,1.5,.5))]:
                total+=len(overlaps(verts[triangles],ctr,half))
        print('seat intersections',total)
        assert total==0
        assert np.isfinite(co).all()
        result[nm]=co
        floor=co[:,:,1].min(1);peak=co[:,:,1].max(1)
        assert min(floor)>-.001
        print(nm,count,'frames, min/max Y',floor.min().round(3),peak.max().round(3),'floor frame',floor.argmin()+1,'max width',np.ptp(co[:,:,0],axis=1).max().round(3),'max delta',abs(np.diff(co,axis=0)).max().round(3))
        if nm not in ['Takeoff','Jump']:assert np.max(abs(co[0]-co[-1]))<.0001
        if nm in ['Sprint','Walk']:
            for pre in ['Left','Right']:
                foot=mt[:,names.index(pre+'Foot'),:3,3]
                knee=mt[:,names.index(pre+'Leg_Lower'),:3,3]
                print(pre,'knee Y range',knee[:,1].min().round(3),knee[:,1].max().round(3))
                speed=37 if nm=='Sprint' else 5.4
                sel=(np.arange(count)/(count-1)+(0 if pre=='Left' else .5))%1
                subset=sel<=(.216 if nm=='Sprint' else .528)
                stance=foot[subset,2]+sel[subset]*speed*(count-1)/30
                print('stance drift',np.ptp(stance).round(5))
                assert np.ptp(stance)<.002
        if 'detail' in sys.argv:print('min heights',floor.round(2))
    if wy:print('takeoff to hover gap',abs(result['Takeoff'][-1]-result['Hover'][0]).max())
    assert set(result)==({'Idle','Hover','Takeoff','Glide'} if wy else {'Idle','Sprint','Walk','Jump'})
for model in ['Velociraptor','MiniWyvern']:check(model)
