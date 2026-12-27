SURVIVE THE MERGEDLANDS   /   R6 MOUNTS

Each unsaddled mount has one skinned mesh, 19 bones and four baked actions.
The .blend files were saved in Blender 5.2. No camera, light or environment mesh
is included. The action sheets show sampled poses at different viewing scales.

SCALE AND AXES
One model unit represents one stud. The GLBs face +Z with +Y up. The Blender
sources face -Y with +Z up. Use the dimensions below to check import scale.
Keep the mesh and skeleton at the same scale. Each model uses vertex colors
(COLOR_0) and a single double-sided material. Preserve this for the wing membranes.

Velociraptor   1,474 triangles   8.27 studs long   4.48 studs high in bind pose
Mini Wyvern    1,896 triangles   9.46 studs long   13.11 studs across in bind pose
The grounded wyvern's back is 3.72 studs high. Its horn tips reach 5.19 studs.

SEAT FIT
Fit your separate saddle over the near-flat strip across the back, about 1.96
studs wide. The coordinates below are in GLB model space at bind pose. Convert
them to the indicated bone's local frame before attaching. These are suggested
contact points at the bottom of the seated rider's legs, not torso centers.

Mount           Follow bone   Rider contact XYZ     Top of back Y
Velociraptor    Spine         (0, 3.86, -0.60)      3.47
Mini Wyvern     Torso         (0, 3.94, -0.60)      3.72

Clearance tested on all baked frames with two rigid 1 x 1 x 2 legs extending
forward along +Z and a 2 x 3 x 1 torso/head region above the hips. Adjust
the saddle's thickness or seating point if the import changes model units.

ACTIONS
30 fps. All actions start at frame 1. Select them on the armature in the
Action Editor and use the indicated range for playback. Loop endpoints match.

Velociraptor
Idle        1-85    Loop     Breathing, head movement and tail sway
Walk        1-25    Loop     5.4 studs/s
Sprint      1-11    Loop     37 studs/s
Jump        1-31    Once     Crouch, leap, tuck and recovery

Mini Wyvern
Idle        1-91    Loop     Grounded with folded wings
Takeoff     1-34    Once     Crouch and lift into first Hover pose
Hover       1-23    Loop     Wing beats, tucked feet and body bob
Glide       1-73    Loop     Extended wings, banking and tail drift

Root stays fixed. Drive forward movement in gameplay. Jump and Takeoff include
visual lift on Torso. Hover and Glide retain 1.38 studs of lift relative to Root.
Account for this offset if the controller also applies vertical displacement.

QA includes Blender reimport and direct GLB skinning checks. Roblox Studio
and device performance have not been tested.
