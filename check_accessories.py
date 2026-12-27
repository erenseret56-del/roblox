"""Check glTF payloads and nominal R6 block clearances before packaging."""
import json, struct, sys, zipfile
import numpy as np
from pathlib import Path
from PIL import Image
folder=Path('MergedLands_StoneAge_Accessories')
names="""Hair_Caveman_Spiky Mask_TribalShaman_Skull Headband_Bone_Simple Helmet_StoneBrute_Mask
Necklace_BoneTooth Overlay_Bone_Ribcage Shoulders_StoneBrute_Moss
Weapon_Spear_Flint Weapon_Staff_Shaman Weapon_Axe_Stone Weapon_Club_Spiked""".split()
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
num=0; hits=0
for i,name in enumerate(names):
    b=(folder/(name+'.glb')).read_bytes()
    magic,version,length,n,kind=struct.unpack_from('<4sIII4s',b)
    assert (magic,version,length,kind)==(b'glTF',2,len(b),b'JSON')
    j=json.loads(b[20:20+n])
    assert len(j['nodes'])==len(j['meshes'])==1
    assert j['nodes'][0]==dict(mesh=0,name=name)
    assert not any(key in j for key in ('animations','skins','cameras'))
    assert len(j['images'])==1 and 'bufferView' in j['images'][0] and 'uri' not in j['buffers'][0]
    assert (len(j['materials'])==2)==(i==3)
    if i==3:assert j['materials'][1]['emissiveFactor'][0]>.99
    def arr(id):
        a=j['accessors'][id]
        v=j['bufferViews'][a['bufferView']]
        count=a['count']
        cols=dict(SCALAR=1,VEC3=3,VEC2=2)[a['type']]
        return np.frombuffer(b,dtype={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],count=count*cols,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(count,cols)
    triangles=[]
    for p in j['meshes'][0]['primitives']:
        assert p.get('mode',4)==4
        pos=arr(p['attributes']['POSITION'])
        idx=arr(p['indices']).reshape(-1,3)
        assert idx.max()<len(pos) and np.isfinite(pos).all()
        triangles.append(pos[idx])
    t=np.vstack(triangles).astype(float)
    num+=len(t)
    assert len(t)<1500
    assert (np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-9).all()
    if i<4: blocks=[((0,-.5,0),(1,.5,.5))]
    elif i<6:blocks=[((0,0,0),(1,1,.5))]
    elif i==6:
        blocks=[((x,0,0),(w,1.2,.6)) for x,w in [(0,1.2),(-1.8,.6),(1.8,.6)]]
    else:
        blocks=[]
        for h in (-.2,0,.2):
            cross=t[(t[:,:,1].min(1)<=h)&(t[:,:,1].max(1)>=h)]
            assert len(cross) and np.abs((cross.min((0,1))+cross.max((0,1)))[[0,2]]/2).max()<.012
    for center,half in blocks:
        collisions=overlaps(t,center,half)
        if len(collisions):
            print(name,'overlap',center,len(collisions),np.round(collisions[:2],3))
            hits+=len(collisions)
    print(name,len(t))
print(num,'triangles.', hits,'intersecting triangles.')
assert not hits
if 'zip' in sys.argv:
    files=[name+'.glb' for name in names]+['README.txt','Preview_StoneAge_Lineup.png']
    assert {p.name for p in folder.iterdir()}==set(files)
    with Image.open(folder/files[-1]) as preview:preview.verify()
    archive=folder.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for file in files:z.write(folder/file)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip()==None and len(z.namelist())==13
        for file in files:assert z.read(folder.name+'/'+file)==(folder/file).read_bytes()
    print(archive,archive.stat().st_size,'bytes, verified')
