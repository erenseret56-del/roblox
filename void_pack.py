world_id='Void'
glow='ffffff'
power=2.05
"""Blender batch build for the modular R6 set. Design coordinates: Z up, -Y forward."""
from pathlib import Path
import bpy, bmesh, math, sys
from math import sin,cos,pi,tau
from mathutils import Vector as V, Matrix as M

out=Path.cwd()/('MergedLands_'+world_id+'_Accessories')
out.mkdir(exist_ok=True)
work=Path.cwd()/'.render'
work.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

def rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def lin(h):
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb(h))+(1,)
def mat(name,col,emit=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=lin(col)
    bs.inputs["Roughness"].default_value=.92
    m.use_backface_culling=True
    if emit:
        bs.inputs["Emission Color"].default_value=lin(col)
        bs.inputs["Emission Strength"].default_value=emit
    return m
def obj(name,data):
    o=bpy.data.objects.new(name,data)
    sc.collection.objects.link(o)
    return o
vs=[]; fs=[]; cs=[]; paths=[]
def pick(c,i=0):
    return c if isinstance(c,str) else c[i%len(c)]
def mesh(v,f,c):
    k=len(vs)
    vs.extend(V(p) for p in v)
    fs.extend(tuple(k+i for i in face) for face in f)
    cs.extend(pick(c,i) for i in range(len(f)))
def bridge(rings,c,loop=False,caps=True):
    n=len(rings[0]); m=len(rings)
    f=[]; colors=[]
    for j in range(m if loop else m-1):
        for q in range(n):
            a=j*n;b=(j+1)%m*n;r=(q+1)%n
            f.append((a+q,a+r,b+r,b+q))
            colors.append(pick(c,q+2*j if loop else q))
    if caps and not loop:
        f.extend([tuple(reversed(range(n))),tuple(range((m-1)*n,m*n))])
        colors.extend([pick(c),pick(c,1)])
    mesh(sum(rings,[]),f,colors)
def rect(x,y,z,w,d,k):
    return [(x+a,y+b,z) for a,b in [(-w+k,-d),(w-k,-d),(w,-d+k),(w,d-k),(w-k,d),(-w+k,d),(-w,d-k),(-w,-d+k)]]
def slab(levels,c,x=0,y=0,loop=False):
    bridge([rect(x,y,*t) for t in levels],c,loop)
def tube(points,r,c,n=7,spin=0):
    pts=list(map(V,points)); rings=[]
    guide=V((0,1,0)) if abs((pts[-1]-pts[0]).normalized().y)<.94 else V((1,0,0))
    for j,p in enumerate(pts):
        t=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        if j==0: u=guide.cross(t).normalized()
        else: u=old.rotation_difference(t)@u
        old=t
        w=t.cross(u)
        rad=r[j] if isinstance(r,list) else r
        a,b=rad if isinstance(rad,tuple) else (rad,rad)
        rings.append([p+u*(a*cos(i*tau/n+spin))+w*(b*sin(i*tau/n+spin)) for i in range(n)])
    bridge(rings,c)
def nug(p,r,c,n=6):
    x,y,z=p
    a,b,h=r if type(r)==tuple else (r,r,r)
    tube([(x,y,z+t*h) for t in [-1,-.42,.45,1]],[(a*k,b*k) for k in [.47,1,1,.47]],c,n)
def plate(profile,y,d,c,ridge=0,center=None):
    n=len(profile)
    v=[(x,h,z) for h in (y,y+d) for x,z in profile]
    f=[];cl=[]
    if ridge:
        x,z=center or (sum(a for a,b in profile)/n,sum(b for a,b in profile)/n)
        v.append((x,y-ridge,z))
        for i in range(n):
            f.append((i,(i+1)%n,n*2));cl.append(pick(c,i))
    else:
        f.append(tuple(range(n)));cl.append(pick(c))
    f.append(tuple(reversed(range(n,2*n))));cl.append(pick(c))
    for i in range(n):
        j=(i+1)%n;f.append((i,i+n,j+n,j));cl.append(pick(c))
    mesh(v,f,cl)
def finish(name,offset=(0,0,0),scale=1):
    me=bpy.data.meshes.new(name)
    me.from_pydata([(p-V(offset))*scale for p in vs],[],fs)
    me.update()
    colors=list(dict.fromkeys(cs))
    size=64
    assert len(colors)<=64
    im=bpy.data.images.new(name+'_swatches',width=size,height=size,alpha=False)
    im.pixels[:]=[v for j in range(size) for i in range(size) for v in (*rgb(colors[((j//8)*8+i//8)%len(colors)] if colors[((j//8)*8+i//8)%len(colors)]!='glow' else glow),1)]
    im.pack()
    m=mat(name+'_Diffuse','ffffff')
    tx=m.node_tree.nodes.new('ShaderNodeTexImage');tx.image=im;tx.interpolation='Closest'
    m.node_tree.links.new(tx.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    me.materials.append(m)
    if 'glow' in cs:me.materials.append(mat('Accent',glow,power))
    uv=me.uv_layers.new()
    for f,c in zip(me.polygons,cs):
        k=colors.index(c)
        if c=='glow':f.material_index=1
        for l in f.loop_indices:uv.data[l].uv=((k%8+.5)/8,(k//8+.5)/8)
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges),name
    assert all(f.calc_area()>1e-9 for f in bm.faces),name
    bm.to_mesh(me);bm.free();me.update()
    o=obj(name,me)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    o.rotation_euler.z=pi
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    path=out/(name+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,use_selection=True,export_animations=False,export_cameras=False,export_lights=False,export_apply=True)
    print('BUILT',name,len(me.polygons),list(o.dimensions))
    paths.append(path)
    bpy.data.objects.remove(o,do_unlink=True)
    vs.clear();fs.clear();cs.clear()


seat=(0,0,1)
sides=(-1,1)
def panel(s,p,y,d,col,r=0):
    plate([(s*x,z) for x,z in p],y,d,col,r)
def duct(p,r,c,n=7):tube(p,r,c,n,pi/n)
def line(s,p,y,c='glow',r=.026):
    duct([(s*x,y,z) for x,z in p],r,c,5)
def band(z,h,r,c,n=8):tube([(0,0,z-h*.5),(0,0,z+h*.5)],r,c,n,pi/n)
def bezel(x,y,z,w,h,d,c,b=.05):
    slab([(z-h/2,w/2,d/2,b),(z+h/2,w/2,d/2,b)],c,x,y)
def gem(x,y,z,w,h,d,c):
    plate([(x-w,z),(x,z+h),(x+w,z),(x,z-h)],y,d,c,.04)
def shell(c):
    slab([(.037,1.102,.617,.109),(.142,1.153,.66,.148),(.976,1.153,.662,.148),(1.128,1.095,.628,.117),(1.128,1.022,.522,.027),(.037,1.022,.522,.027)],c,loop=True)
    slab([(1.009,1.128,.643,.123),(1.125,1.104,.634,.119),(1.337,.822,.493,.178),(1.423,.449,.313,.156)],c)
def pauldrons(c,edge,rune=False):
    for s in sides:
        def cuff(z,w,d):
            return [(s*a,b,z) for a,b in [(1.202,-d),(w-.161,-d),(w,-d+.161),(w,d-.161),(w-.161,d),(1.202,d),(1.202,.565),(2.07,.565),(2.07,-.565),(1.202,-.565)]]
        bridge([cuff(.671,2.28,.702),cuff(.74,2.374,.787),cuff(.813,2.363,.791)],edge)
        bridge([cuff(.8,2.31,.745),cuff(1.075,2.237,.745)],c)
        slab([(1.016,.528,.745,.132),(1.087,.52,.748,.121),(1.346,.347,.512,.124)],c,1.719*s)
        if rune:
            panel(s,[(1.262,.811),(1.322,1.167),(1.736,1.228),(2.091,1.042),(2.145,.811)],-.772,.222,edge,.035)
            panel(s,[(1.34,.861),(1.394,1.129),(1.707,1.161),(2.002,1.019),(2.047,.861)],-.818,.096,c)
            line(s,[(1.488,.958),(1.616,1.083),(1.714,.952),(1.863,1.083)],-.824,r=.027)
def grip(col,trim,r=.124):
    band(0,.613,r,col)
    for z in (-.326,.326):band(z,.077,r+.019,trim)
    for z in (-.22,-.09,.04,.17):band(z,.027,r+.005,pick(col,2))

dusk=['121318','1c1d24','101116','08090c','1a1b21','0b0c10']
jet=['22232b','101115','30313b','18191e','141519','292b35']
facet=['41424c','2d3039','191a22','393b45','191b20','20212b']
ink='020204'
bone=['f9f9f6','e9e8e4','fcfcfd','dedfdd','efefef']
# Open hood with an irregular pointed hem and a bent crown.
def cowl(z,w,d):
    return [(x,y,z) for x,y in [(-w,-.604),(-w,d-.132),(-w+.132,d),(w-.132,d),(w,d-.132),(w,-.604),(1.02,-.604),(1.02,.53),(-1.02,.53),(-1.02,-.604)]]
bridge([cowl(.058,1.151,.697),cowl(.294,1.264,.802),cowl(1.113,1.159,.676)],dusk)
slab([(1.008,1.164,.676,.139),(1.169,1.086,.65,.152),(1.448,.731,.552,.134),(1.603,.316,.299,.121)],dusk)
duct([(0,.039,1.32),(.263,.231,1.467),(.62,.46,1.396),(.92,.812,1.191)],[.277,.293,.207,.009],dusk)
inner=[(0,.955),(.416,1.073),(.754,.831),(.88,.313),(.543,.073),(0,-.069),(-.523,.094),(-.872,.328),(-.683,.811),(-.42,1.083)]
outer=[(0,1.578),(.631,1.425),(1.078,1.113),(1.246,.318),(.772,.012),(0,-.236),(-.694,.015),(-1.241,.282),(-1.118,1.112),(-.631,1.413)]
def hem(y,t):
    return [(x+t*(u-x),y,z+t*(v-z)) for (x,z),(u,v) in zip(inner,outer)]
bridge([hem(-.54,0),hem(-.868,0),hem(-.898,.15),hem(-.655,1),hem(-.528,1)],dusk,True)
for s in sides:
    panel(s,[(0,-.14),(.67,.067),(1.134,.21),(.839,-.16),(.599,-.097),(.52,-.281),(.243,-.204),(0,-.346)],-.718,.19,dusk)
    panel(s,[(.525,1.092),(.786,.969),(.868,.549)],-.892,.301,dusk,.027)
    duct([(1.154*s,.463,.364),(1.174*s,.539,.061),(1.21*s,.61,-.187)],[.093,.078,.005],dusk,5)
finish('Hood_VoidShade',seat)
# Suspended halo with four deliberate breaks and chisel-cut tips.
for a,b in [(4,71),(81,171),(178,255),(268,344)]:
    rings=[]
    for i in range(6):
        t=math.radians(a+(b-a)*i/5)
        rings.append([(r*cos(t),.235+r*.673*sin(t),1.695+.244*r*sin(t)-.106*r*cos(t)+h) for r,h in [(.958,-.034),(1.071,-.034),(1.071,.035),(.958,.035)]])
    bridge(rings,'glow')
for s in sides:
    duct([(.771*s,-.278,1.139),(.992*s,-.286,1.301),(.913*s,-.268,1.517),(.804*s,-.222,1.737)],[.144,.127,.072,.006],jet,5)
    duct([(.755*s,-.257,1.061),(.845*s,-.287,1.178)],[.157,.143],dusk,7)
for v in vs:v.z=max(v.z,1.008)
finish('Crown_NullStalker_Halo',seat)
slab([(.493,1.077,.606,.081),(.651,1.077,.606,.081),(.651,1.019,.524,.023),(.493,1.019,.524,.023)],dusk,loop=True)
# Two true apertures with a recessed dark inner rim.
for s in sides:
    face=[(0,.543),(0,1.134),(.444,1.118),(.868,.967),(.952,.593),(.856,.278),(.519,.051),(0,.013)]
    socket=[(.172,.53),(.242,.65),(.421,.701),(.615,.684),(.709,.58),(.63,.485),(.429,.427),(.244,.445)]
    def rim(poly,y,k=1):
        return [(s*(.437+(x-.437)*k),y,.567+(z-.567)*k) for x,z in poly]
    bridge([rim(face,-.521),rim(face,-.663),rim(socket,-.786,1.14),rim(socket,-.807),rim(socket,-.533)],bone,True)
    bridge([rim(socket,-.802,1.012),rim(socket,-.805,.827),rim(socket,-.529,.827),rim(socket,-.529,1.012)],ink,True)
plate([(-.119,.574),(0,.747),(.119,.574),(.08,.381),(0,.329),(-.08,.381)],-.759,.183,bone,.103)
for path in [[(-.53,1.083),(-.41,.96),(-.473,.856),(-.365,.68)],[(.591,1.053),(.518,.881),(.361,.822),(.33,.678)],[(.514,.445),(.543,.327),(.68,.255),(.617,.138)],[(-.667,.504),(-.729,.344),(-.843,.287)]]:
    for a,b in zip(path,path[1:]):
        panel(1,[a,(a[0]+.016,a[1]),(b[0]+.018,b[1]),b],-.801,.149,'343339')
finish('Mask_RiftCultist_Porcelain',seat)
shell(jet)
plate([(-1,.97),(1,.97),(.803,.238),(.222,.032),(-.222,.032),(-.803,.238)],-.749,.165,ink)
for s in sides:
    panel(s,[(.079,.683),(.962,.966),(.859,1.196),(.226,1.299)],-.859,.223,facet,.06)
    panel(s,[(.193,.549),(.662,.677),(.771,.813),(.278,.671)],-.797,.095,'glow')
    panel(s,[(.222,.472),(.705,.611),(1.046,.95),(.919,.224),(.36,.035),(.203,.074)],-.846,.206,jet,.074)
    line(s,[(.402,.153),(.406,.406),(.837,.651)],-.921,facet,.034)
    duct([(.809*s,.034,1.22),(1.213*s,.06,1.494),(1.389*s,.115,1.813),(1.294*s,.106,2.11),(.979*s,.093,2.517)],[.228,.192,.14,.101,.006],jet,7)
    duct([(.928*s,.026,1.312),(1.016*s,.045,1.371)],.233,facet,7)
plate([(-.17,1.345),(0,1.528),(.17,1.345),(.147,.823),(0,.604),(-.147,.823)],-.917,.402,facet,.078)
duct([(0,-.745,1.242),(0,-.364,1.455),(0,.194,1.49),(0,.638,1.124)],[(.137,.075),(.118,.078),(.116,.067),(.138,.056)],facet,7)
line(1,[(.693,.497),(.634,.351),(.704,.33),(.566,.14)],-.924,'e6e6ed',.013)
finish('Helmet_AbyssalBrute_Horned',seat,1.2)

bezel(0,.659,.533,1.595,.536,.249,dusk,.091)
for s in sides:
    for j in range(2):
        tube([(.413*s,.701,.519),((.956+j*.18)*s,.971,.812),((1.219+j*.341)*s,1.032,1.333-j*.324),((1.597+j*.381)*s,1.256,1.812-j*.617)],[.192,.217,.123,.005],jet,5,j)
finish('Spikes_VoidShade_Back')
pauldrons(jet,facet)
for s in sides:
    panel(s,[(1.21,.798),(1.276,1.127),(1.691,1.4),(2.062,1.292),(2.361,.809),(1.706,.691)],-.796,.254,jet,.094)
    line(s,[(1.247,.817),(1.704,.735),(2.331,.825)],-.833,'glow',.023)
    line(s,[(1.393,1.051),(1.629,.969),(1.799,1.124),(1.93,1.148)],-.89,'ffffff',.013)
    duct([(1.842*s,0,1.174),(2.053*s,0,1.442),(2.378*s,.036,1.955)],[.278,.21,.007],jet,5)
    duct([(2.001*s,.214,1.137),(2.498*s,.385,1.467)],[.191,.008],facet,5)
finish('Shoulders_AbyssalBrute',scale=1.2)
# Blades with a central arris and a sharpened perimeter.
def blade(stations,c):
    rings=[]
    for z,l,x,r,w in stations:
        rings.append([(l,0,z),(x,-w,z),(r,0,z),(x,w,z)])
    bridge(rings,c)
def hilt(r=.121):
    band(-.047,1.219,r,jet)
    grip(dusk,facet,r+.019)
    band(-.626,.149,r+.064,facet)
    duct([(-.458,0,.696),(-.279,0,.561),(0,0,.516),(.269,0,.561),(.458,0,.696)],[.045,.089,.122,.089,.045],facet,6)
    gem(0,-.12,.527,.096,.114,.056,'glow')
hilt()
blade([(.534,-.137,.018,.177,.117),(.944,-.203,-.081,.173,.13),(1.224,-.369,-.162,.159,.14),(1.748,-.503,-.225,.026,.116),(2.227,-.498,-.226,-.041,.088),(2.787,-.362,-.187,-.106,.071),(3.187,-.131,-.123,-.117,.006)],jet)
line(1,[(-.167,.961),(-.355,1.223),(-.495,1.75),(-.487,2.224),(-.349,2.781),(-.133,3.167)],0,r=.027)
for s in sides:
    for i in range(3):
        z=1.134+i*.376
        panel(1,[(.081-i*.063,z-.089),(.176-i*.062,z-.182),(.076-i*.064,z+.23)],-.041,.082,jet,.034)
finish('Weapon_Blade_VoidClaw')
hilt(.104)
blade([(.519,-.16,0,.16,.102),(.794,-.263,0,.263,.138),(1.441,-.19,0,.19,.101),(1.991,-.004,0,.004,.004)],['glow','14141c','glow','101014'])
for s in sides:
    panel(s,[(.016,.561),(.194,.811),(.118,1.359),(.016,1.83)],-.093,.186,jet,.061)
finish('Weapon_Dagger_Null')
duct([(0,0,-2.569),(.063,0,-1.466),(0,0,-.47),(0,0,.536),(-.066,0,1.324),(.012,0,1.971)],[.113,.089,.095,.096,.107,.142],jet,7)
grip(dusk,facet)
band(1.957,.223,.19,facet)
for s in sides:
    duct([(0,0,1.904),(.473*s,0,2.281),(.44*s,0,2.689),(.263*s,0,2.949)],[.161,.117,.087,.006],jet,6)
nug((0,0,2.511),.229,'glow',10)
finish('Weapon_Staff_RiftOrb')
hilt(.128)
blade([(.538,-.188,0,.206,.134),(.923,-.414,-.052,.339,.169),(1.299,-.49,-.034,.409,.201),(1.943,-.484,-.049,.392,.19),(2.06,-.331,-.025,.393,.187),(2.12,-.506,-.011,.406,.175),(2.704,-.499,.006,.358,.16),(3.19,-.456,.021,.249,.134),(3.807,-.264,-.251,-.245,.009)],jet)
for s in sides:
    p=[(0,s*.166,.802),(-.038,s*.211,1.341),(-.027,s*.198,1.816),(.113,s*.193,2.048),(-.07,s*.186,2.358),(.016,s*.168,2.717),(-.118,s*.129,3.246),(-.174,s*.068,3.593)]
    duct(p,[.044,.038,.034,.027,.024,.019,.014,.004],'glow',5)
    duct([p[4],(-.218,s*.119,2.401),(-.403,s*.045,2.612)],[.024,.014,.003],'glow',5)
    duct([p[2],(.186,s*.111,1.752),(.317,s*.043,1.847)],[.017,.012,.003],'glow',5)
for z in [1.316,2.227,2.683]:
    panel(1,[(.249,z),(.563,z-.14),(.289,z+.332)],-.071,.142,facet,.067)
finish('Weapon_Cleaver_Abyssal',scale=1.2)
skinColors=['28282e','42424a','25252c','292932']
chestColors=['1d1d23','34343c','24242a','212127']
legColors=['25252c','282832','1b1b21','31313a']
centers=[-9.81,-3.706,1.919,9.632]
span=27.3
aimHeight=3.65
poses=[-1.103,-1.038,-.901,-.948]
hand=[-.236,-.214,-.176,-.176]
# Preview only. Load the finished files back into an empty scene.
if 'preview' not in sys.argv:sys.exit(0)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
items=[]
for path in paths:
    bpy.ops.import_scene.gltf(filepath=str(path))
    selection=list(bpy.context.selected_objects)
    assert len(selection)==1 and selection[0].type=='MESH'
    item=selection[0]
    assert item.matrix_world==M.Identity(4)
    items.append(item)
    print('CHECKED',path.name)
def move(o,p,R,scale=1):
    o.matrix_world=M.Translation(V(p))@R@M.Scale(scale,4)
def turn(a):return M.Rotation(a,4,'Z')
def tilt(a):return M.Rotation(a,4,'Y')
def pitch(a):return M.Rotation(a,4,'X')
def block(p,size,m,R=M.Identity(4),edge=.032):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=bpy.context.object
    o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if edge:
        mod=o.modifiers.new('Edge','BEVEL')
        mod.width=edge;mod.segments=1
    o.data.materials.append(m)
    move(o,p,R)
    return o
def group(i,angle):
    k=1.2 if i==3 else 1
    base=V((centers[i]-(1.35 if i==3 and angle>2 else 0),0,0))
    R=turn(angle)
    def at(p):return base+R@(V(p)*k)
    def dummy(p,dim,m,Q=M.Identity(4),edge=.036):
        return block(at(p),V(dim)*k,m,R@Q,edge)
    skin=mat('Block',skinColors[i])
    shirt=mat('Chest',chestColors[i])
    legs=mat('Legs',legColors[i])
    ink=mat('Print','110e17')
    eyes=mat('Ember',glow,3.1)
    dummy((0,0,3),(2,1,2),shirt)
    dummy((0,0,4.5),(2,1,1),ink if i in [0,2] else skin,edge=.048)
    for s in sides:
        dummy((.5*s,0,1),(1,1,2),legs)
        if i==0:
            dummy((s*.337,-.514,4.532),(.119 if i==0 else .262,.026,.201 if i==0 else .093),eyes,tilt(-s*.372 if i else 0),.012)
        if i==1:
            dummy((s*.293,-.506,4.528),(.08,.018,.149),ink,edge=.006)
    dummy((1.5,0,3),(1,1,2),skin)
    pivot=V((-1.5,0,3.5))
    A=pitch(poses[i])
    dummy(pivot+A@V((0,0,-.5)),(1,1,2),skin,A)
    move(items[i],at((0,0,5)),R@turn(pi))
    grip=pivot+A@V((hand[i],0,-1.435))
    if i in (0,3):move(items[4 if i==0 else 5],at((0,0,3)),R@turn(pi))
    Q=tilt([-.255,-.881,-.106,-.611][i])
    move(items[6+i],at(grip),R@Q@turn(pi))
world=bpy.data.worlds.new('Skylight');world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.84,.903,1,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.58
sc.world=world
def aim(o,p):
    o.rotation_euler=(V(p)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(where,power,size,color):
    l=bpy.data.lights.new('Softbox','AREA')
    l.energy=power;l.shape='DISK';l.size=size;l.color=color
    o=obj('Softbox',l);o.location=where;aim(o,(0,0,2))
lamp((-7,-10,15),2520,9,(1,.868,.791))
lamp((9,-10,11),1130,10,(.87,.926,1))
lamp((3,5,12),3200,8,(.832,.886,1))
bpy.ops.mesh.primitive_plane_add(size=230,location=(0,0,-.005))
bpy.context.object.data.materials.append(mat('Backdrop','babac5'))
cam=bpy.data.cameras.new('Preview')
co=obj('Camera',cam);cam.type='ORTHO';cam.ortho_scale=span
co.location=(0,-38,7.1);aim(co,(0,0,aimHeight));sc.camera=co
sc.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
except Exception:pass
draft='draft' in sys.argv
sc.cycles.samples=4 if draft else 16
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=3200;sc.render.resolution_y=1016
sc.render.resolution_percentage=50 if draft else 100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - High Contrast'
sc.render.image_settings.file_format='PNG'
for j,angle in enumerate([-.132,pi+.169]):
    for o in list(sc.objects):
        if o.type=='MESH' and o not in items and o.name.startswith('Cube'):bpy.data.objects.remove(o,do_unlink=True)
    for i in range(4):group(i,angle)
    sc.render.filepath=str(work/f'{world_id}{j}.png')
    bpy.ops.render.render(write_still=True)
