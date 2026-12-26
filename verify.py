"""Check that every mount has one self-contained GLB with matching triangle counts."""
from pathlib import Path
import json,struct
base=Path("MergedLands-Exports")
manifest=json.loads((base/"mounts.json").read_text())
assert len(manifest)==4
seen=set()
for mob,info in manifest.items():
    total=0
    for name,meta in info['parts'].items():
        path=base/mob/(name+'.glb')
        data=path.read_bytes()
        magic,version,size,length,chunk=struct.unpack_from('<4sIII4s',data)
        assert magic==b'glTF' and version==2 and size==len(data) and chunk==b'JSON'
        g=json.loads(data[20:20+length])
        assert all('bufferView' in im for im in g['images'])
        assert len(g['meshes'])==1
        assert len(g['nodes'])==1
        n=g['nodes'][0]
        assert n.get('translation',[0,0,0])==[0,0,0] and n['extras']['R6Part']==meta['mount']
        count=sum(g['accessors'][p['indices']]['count'] for p in g['meshes'][0]['primitives'])
        assert count==meta['triangles']*3
        total+=count//3
        seen.add(path)
    print(mob,total,'accessory triangles')
assert len(seen)==12 and seen==set(base.rglob('*.glb'))
print('All 12 exports verified')
