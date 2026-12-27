from pathlib import Path
import bpy,math,sys
from mathutils import Vector as V, Matrix as M
folder=Path.cwd()/'MergedLands_Mounts'
work=Path.cwd()/'.render'
draft='draft' in sys.argv
for wy in [False,True]:
    name='MiniWyvern' if wy else 'Velociraptor'
    bpy.ops.wm.open_mainfile(filepath=str(folder/(name+'.blend')))
    sc=bpy.context.scene
    rig=bpy.data.objects[name]
    body=next(o for o in sc.objects if o.type=='MESH')
    assert len(sc.objects)==2
    poses=[('Idle',2,(8,-6,2.6)),('Hover',5,(4,-10,4.4)),('Glide',1,(0,-.004,14)),('Takeoff',17,(10,-3,3.7))] if wy else [('Idle',2,(8,-6,2.4)),('Sprint',3,(10,-.3,1)),('Walk',8,(2,-10,1.3)),('Jump',14,(9,-3,2.7))]
    if wy:
        poses[1]=('Hover',4,(3,-12,4.1))
        poses[3]=('Takeoff',13,(10,-4,3.1))
    else:
        poses[1]=('Sprint',5,(10,-.75,1.2))
        poses[2]=('Walk',8,(4,-10,2))
    # Sample the actual skinned surface and compose four orthographic views.
    for i,(act,f,d) in enumerate(poses):
        rig.animation_data.action=bpy.data.actions[act]
        sc.frame_set(f);bpy.context.view_layer.update()
        ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data=bpy.data.meshes.new_from_object(ev)
        o=bpy.data.objects.new('Sample',data);sc.collection.objects.link(o)
        q=(-V(d)).to_track_quat('-Z','Y')
        data.transform(q.inverted().to_matrix().to_4x4())
        xs=[v.co.x for v in data.vertices];ys=[v.co.y for v in data.vertices]
        z=[v.co.z for v in ev.data.vertices]
        print('CHECK',name,act,'floor',min(z),'height',max(z))
        k=min(9.18/(max(xs)-min(xs)),5.47/(max(ys)-min(ys)))
        data.transform(M.Scale(k,4))
        o.location=(5*(i%2*2-1)-.5*(max(xs)+min(xs))*k,3*(1-i//2*2)-.5*(max(ys)+min(ys))*k,0)
    body.hide_render=True
    world=bpy.data.worlds.new('Studio');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.78,.851,1,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.72
    sc.world=world
    def lamp(pos,power,siz,color):
        l=bpy.data.lights.new('Lamp','AREA');l.energy=power;l.size=siz;l.color=color
        o=bpy.data.objects.new('Lamp',l);sc.collection.objects.link(o);o.location=pos
        o.rotation_euler=(-V(pos)).to_track_quat('-Z','Y').to_euler()
    lamp((-9,12,17),3600,9,(1,.956,.848))
    lamp((6,-3,17),940,10,(.82,.885,1))
    lamp((3,14,-7),3770,9,(.792,.861,1))
    cam=bpy.data.cameras.new('Camera');cam.type='ORTHO';cam.ortho_scale=20
    co=bpy.data.objects.new('Camera',cam);sc.collection.objects.link(co)
    co.location=(0,0,34);sc.camera=co
    sc.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        for dev in prefs.devices:dev.use=dev.type=='OPTIX'
        if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
    except Exception:pass
    sc.cycles.samples=3 if draft else 12
    sc.cycles.use_denoising=True;sc.cycles.max_bounces=2
    sc.render.resolution_x=2400;sc.render.resolution_y=1440
    sc.render.resolution_percentage=50 if draft else 100
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(work/(name+'.png'))
    bpy.ops.render.render(write_still=True)
