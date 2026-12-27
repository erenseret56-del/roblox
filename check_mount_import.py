import bpy
from pathlib import Path
base=Path.cwd()/'MergedLands_Mounts'
for key in ('Velociraptor','MiniWyvern'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps=30
    bpy.ops.import_scene.gltf(filepath=str(base/(key+'.glb')),bone_heuristic='BLENDER',disable_bone_shape=True)
    objs=list(bpy.context.scene.objects)
    print('VERIFY',key,[(o.name,o.type) for o in objs])
    assert not any(o.type in ['LIGHT','CAMERA'] for o in objs)
    rig,=[o for o in objs if o.type=='ARMATURE']
    body,=[o for o in objs if o.type=='MESH']
    print('VERIFY',len(rig.data.bones),len(body.data.polygons),[(a.name,a.frame_range[:]) for a in bpy.data.actions])
    assert len(rig.data.bones)==19 and len(bpy.data.actions)==4 and len(body.data.color_attributes)>0
    for b in rig.data.bones:
        if b.name=='Root':assert b.parent==None
        else:assert b.parent is not None
    print('VERIFY skeleton',[(b.name,b.parent.name if b.parent else '') for b in rig.data.bones])
