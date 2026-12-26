"""Run in Blender with -b "MergedLands-Exports/Stone Age.blend" -P render.py."""
import bpy,sys
from pathlib import Path
sc=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use=device.type=='OPTIX'
    if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
except Exception as e:
    print('CPU fallback',e)
preview='draft' in sys.argv
sc.cycles.samples=4 if preview else 24
sc.render.resolution_percentage=55 if preview else 100
for i in [1,2]:
    sc.frame_set(i)
    sc.render.filepath=str(Path.cwd()/'.render'/f'angle{i}.png')
    bpy.ops.render.render(write_still=True)
