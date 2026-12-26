"""Stone Age Mini Mobs | Blender 5.2, Z up, -Y forward, 1 BU = 1 stud."""
import bpy, bmesh, math, random, json, os
from math import sin,cos,pi,tau
from mathutils import Vector as V, Matrix as M
from pathlib import Path
W=Path.cwd()/'.render'
OUT=Path.cwd()/'MergedLands-Exports'
OUT.mkdir(exist_ok=True)
sc=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.preferences.filepaths.save_version=0
names=['Caveman Hunter','Tribal Shaman','Bone Warrior','Stone Brute']
parts=['Torso','Head','Right Arm','Left Arm','Right Leg','Left Leg']
pos=[(0,0,3),(0,0,4.5),(-1.5,0,3),(1.5,0,3),(-.5,0,1),(.5,0,1)]
sizes=[(2,1,2),(2,1,1)]+[(1,1,2)]*4
def mat(name,color='ffffff',image=None,glow=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.86
    bs.inputs['Specular IOR Level'].default_value=.18
    rgba=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    bs.inputs['Base Color'].default_value=rgba
    m.diffuse_color=rgba
    if image:
        tx=nodes.new('ShaderNodeTexImage')
        tx.image=image
        tx.location=(-410,260)
        m.node_tree.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
    if glow:
        bs.inputs['Emission Color'].default_value=rgba
        bs.inputs['Emission Strength'].default_value=glow
    return m
def link(o,collection):
    collection.objects.link(o)
    return o
def coll(name):
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
    return col
def geometry(name,verts,faces):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.update()
    return me
def bevel(o,w,segments=1):
    mod=o.modifiers.new('Block edges','BEVEL')
    mod.width=w
    mod.segments=segments
    mod.harden_normals=True
    o.modifiers.new('Flat normals','WEIGHTED_NORMAL')
def boxdata(dim):
    x,y,z=[v*.5 for v in dim]
    return [(a,b,c) for c in [-z,z] for a,b in [(-x,-y),(x,-y),(x,y),(-x,y)]],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def head():
    pts=[]; faces=[]; n=24
    for j,(z,r) in enumerate([(-.5,.486),(-.465,.566),(-.38,.622),(.38,.622),(.465,.566),(.5,.486)]):
        for i in range(n):
            a=tau*i/n
            pts.append((r*sin(a),-r*cos(a),z))
            b=n*j+i; c=n*j+(i+1)%n
            if j: faces.append((b-n,c-n,c,b))
    return pts,faces+[tuple(reversed(range(n))),tuple(range(5*n,6*n))]
def dress(me,j,k):
    uv=me.uv_layers.new()
    for f in me.polygons:
        nx,ny,nz=f.normal
        tile=0 if ny<0 else 1
        flat=0 if k!=3 else 5
        if j==0 and abs(ny)<.85:
            tile=-1
            flat=[3,1,4,5][k]
        if j==1:tile=6 if ny<-.48 else -1
        if j>=2:
            tile=j
            if abs(nz)>.5:tile=-1
            if j>=4 and nz>.5:flat=[3,2,1,5][k]
        for l in f.loop_indices:
            x,y,z=me.vertices[me.loops[l].vertex_index].co
            if tile<0:u,v=190+120*flat,380
            elif tile==6:u,v=64+102*x,320-126*z
            else:
                h=x if ny<-.5 else -x if ny>.5 else (y if nx>0 else -y)
                if j==4:h=-h
                u=(tile*256+128 if tile<2 else 576+(tile-2)*128)+h*125
                v=128-z*125
            uv.data[l].uv=(u/1024,1-v/512)
tpl=coll('00 | R6 source • 1 stud units')
arm=bpy.data.armatures.new('R6')
rig0=link(bpy.data.objects.new('R6 template',arm),tpl)
bpy.context.view_layer.objects.active=rig0
bpy.ops.object.mode_set(mode='EDIT')
for j,p in enumerate(parts):
    b=arm.edit_bones.new(p)
    b.head=V(pos[j])+V((0,0,[1,-.5,.78,.78,1,1][j]))
    b.tail=V(pos[j])+V((0,0,.5 if j==1 else -1))
    if j:b.parent=arm.edit_bones['Torso']
bpy.ops.object.mode_set(mode='OBJECT')
arm.display_type='STICK'
def bind(o,rig,j,center):
    o.parent=rig
    o.parent_type='BONE'
    o.parent_bone=parts[j]
    b=rig.data.bones[parts[j]]
    base=b.matrix_local.copy()
    base.translation=b.tail_local
    o.matrix_parent_inverse=base.inverted()
    o.location=center
    o['R6Part']=parts[j]
baseparts=[]
for j,p in enumerate(parts):
    me=geometry(p,*(head() if j==1 else boxdata(sizes[j])))
    o=link(bpy.data.objects.new(p,me),tpl)
    bind(o,rig0,j,pos[j])
    o['SizeInStuds']=sizes[j]
    if j!=1:bevel(o,.045)
    baseparts.append(o)
tpl.hide_viewport=tpl.hide_render=True
palette=[]
img=bpy.data.images.new('Mineral and hide • 128',128,128,alpha=False)
shared=mat('Accessories | swatches',image=img)
lit=mat('Amber | emissive','ff9309',glow=2.3)
roots=[]; assets=[]; manifest={}
def clone(k):
    global rig,col,folder
    col=coll(f'0{k+1} | {names[k]}')
    folder=OUT/names[k]
    folder.mkdir(exist_ok=True)
    rig=link(rig0.copy(),col)
    rig.name=names[k]
    rig.data=arm.copy()
    roots.append(rig)
    tex=bpy.data.images.load(str(W/f'print{k}.png'))
    tex.pack()
    fabric=mat(names[k]+' | flat print',image=tex)
    for j,source in enumerate(baseparts):
        o=link(source.copy(),col)
        o.data=source.data.copy()
        o.name=names[k]+' | '+parts[j]
        bind(o,rig,j,pos[j])
        dress(o.data,j,k)
        o.data.materials.append(fabric)
    rig.scale=(1.2 if k==3 else 1,)*3
    manifest[names[k]]={'scale':round(rig.scale.x,2),'parts':{}}
verts=[]; faces=[]; colors=[]
def mesh(v,f,c):
    start=len(verts)
    verts.extend([V(a) for a in v])
    faces.extend(tuple(start+i for i in face) for face in f)
    colors.extend([c] * len(f) if isinstance(c,str) else c)
def finish(name,j):
    if name=='Horned skull':
        for v in verts:v.z+=.123
    center=V(pos[j])
    me=geometry(name,[v-center for v in verts],faces)
    me.materials.append(shared)
    if 'glow' in colors:me.materials.append(lit)
    uv=me.uv_layers.new()
    for f,c in zip(me.polygons,colors):
        if c=='glow':f.material_index=1;c='ffa73b'
        if c not in palette:palette.append(c)
        i=palette.index(c)
        for l in f.loop_indices:uv.data[l].uv=((i%8+.5)/8,(i//8+.5)/8)
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free();me.update()
    o=link(bpy.data.objects.new(name,me),col)
    bind(o,rig,j,center)
    assets.append((o,folder))
    manifest[rig.name]['parts'][name]={'mount':parts[j],'triangles':len(me.polygons)}
    verts.clear();faces.clear();colors.clear()
def tube(points,radii,c,n=7,spin=0):
    pts=[V(p) for p in points]
    v=[];f=[];cl=[]
    axis=(pts[-1]-pts[0]).normalized()
    guide=V((0,1,0)) if abs(axis.y)<.91 else V((1,0,0))
    for i,p in enumerate(pts):
        t=(pts[min(len(pts)-1,i+1)]-pts[max(i-1,0)]).normalized()
        u=guide.cross(t).normalized()
        w=t.cross(u)
        rad=radii[i] if type(radii)==list else radii
        a,b=rad if type(rad)==tuple else (rad,rad)
        for q in range(n):
            angle=tau*q/n+spin
            v.append(p+u*a*cos(angle)+w*b*sin(angle))
            if i:
                x=i*n+q;y=i*n+(q+1)%n
                f.append((x-n,y-n,y,x))
                cl.append(c if type(c)==str else c[q%len(c)])
    f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    cl.extend([c if type(c)==str else c[0]]*2)
    mesh(v,f,cl)
def ball(p,r,c,n=7):
    x,y,z=p
    a,b,h=r if type(r)==tuple else (r,r,r)
    tube([(x,y,z+h*t) for t in [-.94,-.42,.4,.94]],[(a*s,b*s) for s in [.45,1,1,.45]],c,n)
def plate(outline,y,depth,c,ridge=0):
    # Faceted front fan and planar back. Ordered silhouette in X/Z.
    v=[(x,y,z) for x,z in outline]+[(x,y+depth,z) for x,z in outline]
    n=len(outline);f=[];cl=[]
    base=c if type(c)==str else c[0]
    if ridge:
        v.append((sum(x for x,z in outline)/n,y-ridge,sum(z for x,z in outline)/n))
        for q in range(n):
            f.append((q,(q+1)%n,2*n))
            cl.append(c if type(c)==str else c[q%len(c)])
    else:f.append(tuple(range(n)));cl.append(base)
    f.append(tuple(reversed(range(n,n*2))));cl.append(base)
    for q in range(n):
        b=(q+1)%n;f.append((q,q+n,b+n,b));cl.append(base)
    mesh(v,f,cl)
bone='f4dca4';ivory='ffebbb';tan='c5a06c';dark='311f1d'
wood=['774124','8e542c','63351e','a46b39','754025']
flint=['71747a','abb0aa','555960','888e91','575961','9ba0a1']
hair=['462719','59321d','703d21','522918','814a27']
def ties(p,axis,r,num=3):
    a=V(axis).normalized();p=V(p)
    for i in range(num):
        m=p+a*(i-(num-1)*.5)*.055
        tube([m-.027*a,m+.027*a],r+(.012 if i%2 else 0),[tan,'b48a53',tan],9)
def tooth(p,l=.33,dx=.04):
    x,y,z=p
    tube([p,(x,y-.04,z-.11),(x+dx,y-.04,z-l)], [.081,.07,.006], [bone,ivory,tan,bone],6)
def dogbone(a,b,r):
    a,b=V(a),V(b)
    delta=(b-a).normalized().cross(V((0,1,0))).normalized()*r*.75
    tube([a,b],r*.75,bone)
    for p in (a,b):
        for s in [-1,1]:ball(p+s*delta,r,ivory,6)

P=V((-1.5,0,3.78))
angle=-.86
rot=M.Rotation(angle,4,'X')
def weapon(name):
    # Design in the display grip then express the vertices in the neutral arm frame.
    for i,v in enumerate(verts):
        v.y-=.291
        v.x-=.17
        if name=='Basalt axe':v.z+=.19
        if name=='Thornwood club':
            v.x+=.29
            v.y+=.195
        verts[i]=P+rot.inverted()@(v-P)
    finish(name,2)
    pb=rig.pose.bones['Right Arm']
    B=pb.bone.matrix_local.to_3x3()
    pb.rotation_quaternion=(B.inverted()@rot.to_3x3()@B).to_quaternion()
    for j,tilt in [(3,-.095),(4,.052),(5,-.052)]:
        pb=rig.pose.bones[parts[j]]
        B=pb.bone.matrix_local.to_3x3()
        pb.rotation_quaternion=(B.inverted()@M.Rotation(tilt,3,'Y')@B).to_quaternion()
def necklace():
    tube([(-.55,0,4),(-.51,-.53,3.9),(-.33,-.576,3.69),(0,-.61,3.57),(.33,-.576,3.69),(.51,-.53,3.9),(.55,0,4)],.038,dark)
    for s in [-1,1]:
        tooth((s*.34,-.616,3.71),.27,-s*.09)
    tooth((0,-.624,3.6),.4)
def hunter():
    clone(0)
    tube([(0,.025,4.76),(0,.025,4.97),(0,.05,5.16),(0,.05,5.23)],[.696,.68,.46,.22],hair,12)
    # Irregular nested locks; keep the brow and eyes clear.
    for i in range(13):
        a=i*tau/13
        x,y=sin(a),-cos(a)
        z=4.78-.73*min(1,abs(a if a<=pi else a-tau)/1.62)
        tube([(.31*x,.31*y,5.11),(.58*x,.58*y,4.91),(.755*x-.11*y,.755*y+.11*x,z)],[.22,.236,.009],hair,5,i)
        if i not in [0,1,12]:
            tube([(.45*x,.45*y,5.04),(.658*x,.658*y,4.72),(.86*x+.07*y,.86*y,4.48+.09*sin(i*3))],[.21,.196,.009],hair,5)
    for s in [-1,1]:
        for h in range(2):
            tube([(0,.025,5.03),(.35*s,.04,5.18-h*.15),((.61+h*.29)*s,.02,5.38-h*.39)],[.18,.135,.008],hair,5)
    tube([(-.11,-.41,5.1),(-.24,-.61,4.93),(-.4,-.67,4.59)],[.17,.16,.007],hair,5)
    tube([(.03,-.14,5.06),(-.13,-.21,5.24),(-.48,-.24,5.41)],[.18,.153,.008],hair,5)
    tube([(.16,-.26,5.09),(.232,-.22,5.245),(.456,-.13,5.37)],[.16,.131,.007],hair,5)
    finish('Spiked hair',1)
    necklace();finish('Tooth necklace',0)
    tube([(-1.44,-1.06,.03),(-1.57,-1.09,2.54),(-1.79,-1.09,4.97)],[.1,.095,.082],wood,8)
    tube([(-1.79,-1.09,4.84),(-1.816,-1.09,5.16),(-1.84,-1.08,5.48),(-1.91,-1.09,6.08)],[(.11,.083),(.265,.14),(.195,.116),(.008,.008)],flint,6)
    ties((-1.79,-1.09,4.83),(-.1,0,1),.146,5)
    for s in [-1,1]:tube([(-1.79,-1.16,4.81),(-1.79+s*.18,-1.15,4.43+s*.09)],[.034,.025],tan,5)
    weapon('Flint spear')
def shaman():
    clone(1)
    tube([(0,.04,4.69),(0,.04,4.99),(0,.04,5.23),(0,.04,5.29)],[.704,.75,.54,.29],[bone,ivory,bone],10)
    plate([(-.72,4.76),(-.66,5.06),(-.32,5.28),(.26,5.28),(.64,5.08),(.74,4.76),(.6,4.54),(.36,4.54),(.245,4.32),(-.245,4.32),(-.36,4.54),(-.59,4.54)],-.71,.46,[bone,ivory,'ebcf95',bone],.104)
    for s in [-1,1]:
        tube([(.51*s,0,5.05),(.8*s,0,5.23),(.927*s,0,5.48),(.828*s,0,5.76)],[.205,.155,.096,.007],[tan,'d6b781',bone,tan],7)
        tube([(.57*s,0,5.09),(.67*s,0,5.15)],.213,'805737',8)
        def socket(r,y,c):
            plate([(s*(.39+r*x),4.866+r*z) for x,z in [(-1,-.24),(-.41,.52),(.45,.94),(.96,.38),(.87,-.56),(.23,-.91),(-.76,-.8)]],y,.05,c,.016)
        socket(.234,-.81,tan)
        socket(.188,-.844,['281c18','39271d','261915'])
        plate([(.02*s,4.58),(.075*s,4.7),(.135*s,4.54),(.056*s,4.46)],-.834,.09,dark)
        tooth((s*.275,-.747,4.45),.28,-s*.04)
        for i in range(2):tooth((s*(.062+i*.121),-.75,4.41),.14,0)
    plate([(-.16,5.272),(-.165,5.165),(-.302,5.059),(-.20,5.176),(-.224,5.255)],-.792,.115,'ac8352')
    finish('Horned skull',1)
    tube([(-1.57,-1.07,.02),(-1.66,-1.065,1.11),(-1.58,-1.08,2.58),(-1.73,-1.08,3.83),(-1.89,-1.08,4.34),(-1.58,-1.08,5.16),(-1.74,-1.08,5.61),(-2.09,-1.08,5.75),(-2.43,-1.08,5.49),(-2.52,-1.08,5.16),(-2.37,-1.08,5.02)],[.12,.108,.12,.112,.158,.14,.155,.14,.126,.09,.048],wood,7)
    ties((-1.82,-1.085,4.51),(.32,0,1),.175,5)
    ties((-1.821,-1.085,5.638),(-1,0,.36),.166,3)
    tube([(-1.81,-1.09,4.54),(-1.53,-1.1,4.33)],.032,dark)
    dogbone((-1.53,-1.11,4.35),(-1.38,-1.11,3.84),.072)
    for x,z in [(-1.95,4.25),(-2.035,5.46)]:
        tube([(x+.15,-1.12,z+.22),(x-.17,-1.15,z-.42)],.021,dark,5)
        plate([(x,z),(x+.02,z-.32),(x-.29,z-.68),(x-.32,z-.38),(x-.17,z-.13)],-1.165,.045,[ivory,tan,bone],.05)
        plate([(x-.29,z-.68),(x-.32,z-.38),(x-.14,z-.52)],-1.2,.045,'91422a')
        tube([(x,-1.226,z),(x-.265,-1.226,z-.6)],.014,hidecolor,5)
    weapon('Crooked staff')
hidecolor='795033'
def warrior():
    clone(2)
    tube([(0,0,4.794),(0,0,4.895)],.657,tan,16)
    for s in [-1,1]:
        dogbone((.128*s,-.636,4.845),(.472*s,-.475,4.845),.073)
    dogbone((0,-.68,4.725),(0,-.67,5.007),.079)
    finish('Bone circlet',1)
    for s in [-1,1]:
        for i in range(3):
            z=3.42-.364*i
            tube([(.08*s,-.586,z),(.601*s,-.636,z-.129),(.919*s,-.555,z-.021),(1.023*s,-.275,z+.092)],[.082,.092,.078,.056],[bone,ivory,bone,tan],6)
        dogbone((.043*s,-.61,3.54),(.56*s,-.55,3.767),.089)
    tube([(0,-.639,2.37),(0,-.66,2.58),(0,-.66,3.27),(0,-.66,3.57),(0,-.66,3.68)],[.04,.115,.12,.19,.131],[bone,ivory,bone,tan],7)
    for z in [2.62,2.86,3.12]:ball((0,-.704,z),(.122,.074,.122),bone)
    finish('Rib cuirass',0)
    tube([(-1.33,-1.11,1.49),(-1.577,-1.09,2.56),(-1.895,-1.095,4.13)],[.118,.1,.134],wood)
    plate([(-2.56,3.86),(-2.18,3.89),(-1.62,4.05),(-1.43,3.89),(-1.47,3.62),(-1.96,3.48),(-2.257,2.976),(-2.56,3.396)],-1.235,.286,flint,.18)
    plate([(-2.56,3.86),(-2.41,3.78),(-2.412,3.418),(-2.257,2.976),(-2.56,3.396)],-1.265,.318,['989c9d','c2c6bf'],.045)
    ties((-1.719,-1.1,3.37),(-.22,0,1),.155,4)
    for s in [-1,1]:
        tube([(-1.9+.14*s,-1.335,4),(-1.83,-1.422,3.723),(-1.73-.14*s,-1.32,3.43)],.039,hidecolor,6)
    weapon('Basalt axe')

def brute():
    clone(3)
    stone=['686e70','7e8280','939591','646865','80817b']
    fissure='303237'
    tube([(0,.04,4.018),(0,.04,4.16),(0,.04,4.92),(0,.04,5.149),(0,.04,5.245)],[.609,.726,.769,.624,.398],stone,10)
    plate([(-.63,4.8),(-.484,5.078),(.44,5.078),(.65,4.8),(.56,4.325),(.326,4.06),(-.326,4.06),(-.55,4.325)],-.733,.38,fissure)
    for s in [-1,1]:
        def half(points,y,c,depth=.2,ridge=.036):
            plate([(s*x,z) for x,z in points],y,depth,c,ridge)
        half([(.014,4.64),(.29,4.79),(.59,4.899),(.518,5.092),(.313,5.19),(.115,5.19)],-.809,stone)
        half([(.083,4.46),(.437,4.543),(.568,4.78),(.67,4.918),(.66,4.414),(.433,4.271),(.37,4.058),(.127,4.031)],-.798,stone)
        half([(.187,4.569),(.426,4.623),(.435,4.71),(.196,4.663)],-.769,'glow',.042,.014)
        half([(.041,4.86),(.196,5.014),(.183,5.11),(.32,5.211),(.217,5.078),(.239,4.986)],-.863,fissure,.038,0)
    plate([(-.15,5.213),(.108,5.254),(.132,4.477),(0,4.374),(-.118,4.427)],-.856,.188,['91948d','7a807d','969993'],.061)
    plate([(-.33,4.34),(-.13,4.473),(.145,4.473),(.33,4.34),(.263,4.033),(0,3.99),(-.254,4.033)],-.85,.251,stone,.048)
    for x in [-.165,0,.165]:
        plate([(x-.024,4.13),(x-.024,4.303),(x+.024,4.303),(x+.024,4.13)],-.91,.084,fissure)
    finish('Rift helm',1)
    for s in [-1,1]:
        x=s*1.5
        tube([(x,0,3.583),(x,0,3.69),(x,0,4.023),(x,0,4.17)],[(.66,.704),(.788,.797),(.68,.695),(.53,.546)],stone,8,pi/8)
        greens=['445224','68802e','8aa13c','62742d']
        tube([(x,0,4.034),(x,0,4.169),(x,0,4.225)],[.679,.578,.375],greens,8,pi/8)
        for i in range(6):
            a=tau*i/6
            u,v=cos(a),sin(a)
            tube([(x+u*.44,v*.44,4.174),(x+.614*u,.619*v,4.08),(x+.765*u,.761*v,3.837-.09*cos(i*4))],[.17,.187,.014],greens,5)
        for i in range(4):
            a=tau*i/4
            tube([(x+s*.15,0,4.13),(x+.31*cos(a)+s*.15,.29*sin(a),4.33+.11*(i%2))],[.117,.006],greens,4)
        finish(('Right' if s<0 else 'Left')+' moss pauldron',2 if s<0 else 3)
    a=V((-1.233,-1.071,1.944));b=V((-2.412,-1.095,3.733))
    axis=(b-a).normalized()
    tube([a,a+axis*.192,a+axis*.917,b-axis*.21,b],[.147,.097,.161,.365,.272],wood,9)
    ties(a+axis*.895,axis,.183,4)
    tube([b-axis*.019,b+axis*.012],.253,'bb8550',9)
    side=V((axis.z,0,-axis.x))
    for i in range(3):
        for j in range(4):
            t=pi*j/2+i*.36
            u=side*cos(t)+V((0,1,0))*sin(t)
            p=b-axis*(.175+.328*i)
            tube([p+u*(.29-.056*i),p+u*(.633-.06*i)+axis*.093],[.114,.006],['998573','deb785','b09071'],5)
    weapon('Thornwood club')
hunter();shaman();warrior();brute()
assert len(palette)<=64,len(palette)
px=[]
for y in range(128):
    for x in range(128):
        i=(y//16)*8+x//16
        c=palette[i] if i<len(palette) else 'eeeeee'
        px.extend([int(c[j:j+2],16)/255 for j in [0,2,4]]+[1.])
img.pixels[:]=px
img.pack()

for ob,folder in assets:
    bpy.ops.object.select_all(action='DESELECT')
    temp=link(ob.copy(),sc.collection)
    temp.parent=None
    temp.matrix_world=M.Identity(4)
    temp.select_set(True)
    bpy.context.view_layer.objects.active=temp
    bpy.ops.export_scene.gltf(filepath=str(folder/(ob.name+'.glb')),export_format='GLB',
        use_selection=True,export_yup=True,export_extras=True,export_animations=False,export_cameras=False,export_lights=False)
    bpy.data.objects.remove(temp,do_unlink=True)
(OUT/'mounts.json').write_text(json.dumps(manifest,indent=2))
studio=coll('Studio')
for i,rig in enumerate(roots):rig.location.x=[-8.37,-3.12,2.28,8.38][i]
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.009))
plane=bpy.context.object
plane.name='Paper sweep'
plane.data.materials.append(mat('Warm paper','e3ded1'))
world=bpy.data.worlds.new('Daylight')
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.82,.865,1,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.42
sc.world=world
def aim(obj,target):
    obj.rotation_euler=(V(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,where,power,size,color):
    l=bpy.data.lights.new(name,'AREA')
    l.energy=power;l.shape='DISK';l.size=size;l.color=color
    o=link(bpy.data.objects.new(name,l),studio);o.location=where
    aim(o,(0,0,2))
light('Key',(-9,-10,16),3600,8,(1,.88,.745))
light('Fill',(8,-11,10),1300,10,(.84,.912,1))
light('Rim',(4,6,13),3100,8,(1,.86,.657))
cam=bpy.data.cameras.new('Lineup')
co=link(bpy.data.objects.new('Lineup',cam),studio)
cam.type='ORTHO';cam.ortho_scale=23.22
co.location=(0,-36,6.49)
aim(co,(0,0,3.1))
sc.camera=co
sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.render.resolution_x=2800
sc.render.resolution_y=892
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - High Contrast'
sc.render.image_settings.file_format='PNG'
sc.render.filepath='//Front.png'
for rig in roots:
    for frame,a in [(1,0),(2,-.588)]:
        rig.rotation_euler.z=a
        rig.keyframe_insert(data_path='rotation_euler',frame=frame)
sc.frame_start=1;sc.frame_end=2
sc.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='TEXTURE'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Stone Age.blend'))
print(manifest)
