"""Blender batch build for the modular Stone Age set. Design coordinates: Z up, -Y forward."""
from pathlib import Path
import bpy, bmesh, math, sys
from math import sin,cos,pi,tau
from mathutils import Vector as V, Matrix as M

out=Path.cwd()/'MergedLands_StoneAge_Accessories'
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
bone='f4dfb4'; milk='fff2d4'; shade='d9b883'; taupe='ae7950'
hide='754026'; dark='402320'; rope='dfa15d'; flax='f3c17c'
wood=['8e4926','ad6431','86401e','69341e','8e4626','a8592b','703619','a96535']
iv=[bone,milk,bone,shade,bone,'ebd2a4']
stone=['757e84','949b9c','636a72','858c8e','afb2ac','71797d','818990']
flint=['515865','a4b0b7','6e7581','7a848b','444959','9ba1a6','626e7d']
moss=['516827','85a32c','657e20','a1b62e','728c22']
crack='2b2f38'
hair=['422219','66351b','542618','7c4122','512817','38201b']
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
    if c==hair or (isinstance(c,list) and len(c)==len(hair) and set(c)==set(hair)):
        if pts[-1].z<1:
            # An intermediate ring follows the edge so the diagonal facets clear the corner.
            axis=0 if abs(pts[1].x)>1 else 1
            side=1 if pts[1][axis]>0 else -1
            edge=1.012 if axis==0 else .512
            rim=[]
            for a,b in zip(rings[0],rings[1]):
                a.z=max(a.z,1.013)
                b[axis]=side*max(edge,side*b[axis])
                mid=a.lerp(b,.52)
                mid.z=max(mid.z,1.015)
                mid[axis]=side*max(edge+.004,side*mid[axis])
                rim.append(mid)
            rings.insert(1,rim)
        else:
            for ring in rings:
                for p in ring:p.z=max(1.012,p.z)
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
def ties(p,axis,r,count=3,step=.062):
    u=V(axis).normalized()
    for i in range(count):
        m=V(p)+u*step*(i-(count-1)*.5)
        t=u*step*.495
        tube([m-t,m+t],r+(.009 if i%2 else 0),[rope,'c18144',flax,rope],9)
def dogbone(a,b,r):
    a,b=V(a),V(b)
    off=(b-a).normalized().cross(V((0,1,0)))*r*.69
    tube([a,b],r*.78,iv,7)
    for p in (a,b):
        for s in [-1,1]:nug(p+s*off,r,iv,6)
def tooth(p,l,dx,r=.085):
    x,y,z=p
    tube([p,(x,y-.032,z-l*.4),(x+dx,y-.052,z-l)],[r,r*.83,.006],iv,6)
def finish(name,offset=(0,0,0),scale=1):
    me=bpy.data.meshes.new(name)
    me.from_pydata([(p-V(offset))*scale for p in vs],[],fs)
    me.update()
    colors=list(dict.fromkeys(cs))
    size=64
    assert len(colors)<=64
    im=bpy.data.images.new(name+'_swatches',width=size,height=size,alpha=False)
    im.pixels[:]=[v for j in range(size) for i in range(size) for v in (*rgb(colors[((j//8)*8+i//8)%len(colors)] if colors[((j//8)*8+i//8)%len(colors)]!='glow' else 'ff900e'),1)]
    im.pack()
    m=mat(name+'_Diffuse','ffffff')
    tx=m.node_tree.nodes.new('ShaderNodeTexImage');tx.image=im;tx.interpolation='Closest'
    m.node_tree.links.new(tx.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    me.materials.append(m)
    if 'glow' in cs:me.materials.append(mat('Amber','ff870b',3.2))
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
# Swept bangs, uneven side locks and a solid cap above the seating plane.
slab([(1.006,1.094,.605,.117),(1.141,1.10,.62,.124),(1.32,.77,.454,.186),(1.375,.38,.235,.115)],hair)
slab([(.32,1.083,.058,.032),(1.061,1.083,.058,.032)],hair,y=.574)
for side in (-1,1):
    slab([(.312,.058,.567,.036),(1.066,.058,.567,.036)],hair,x=1.074*side)
for s in [-1,1]:
    for j in range(4):
        y=-.46+.308*j
        tube([(.81*s,y*.84,1.18),(1.16*s,y,.94),(s*(1.15+.045*cos(j)),y+.102,.10+.163*(j%2))],[.165,(.15,.24),.009],hair,5,j)
        tube([(.83*s,y*.86,1.21),(1.14*s,y,1.053),(1.368*s,y+.13,.63+.14*sin(j*4))],[.178,.168,.009],hair[1:]+hair[:1],5,j*.8)
    tube([(.34*s,.02,1.23),(.78*s,.026,1.28),(1.35*s,.116,1.135)],[.19,.18,.008],hair,5)
for i in range(7):
    x=(i-3)*.315
    tube([(x*.87,.454,1.227),(x,.719,.889),(x+.085,.703,.083+.18*(i%2))],[.185,.188,.009],hair,5,i)
for i,(x,z,dx) in enumerate([(-.89,.387,-.18),(-.68,.626,-.16),(-.396,.694,-.17),(-.134,.791,.141),(.192,.627,.205),(.485,.737,.202),(.765,.447,.19),(.94,.35,.16)]):
    tube([(x*.843,-.32,1.224),(x,-.63,1.035+.047*cos(i*4)),(x+dx,-.744,z)],[.218,(.233,.147),.009],hair[i%4:]+hair[:i%4],5,i)
for j,(x,z,dx) in enumerate([(-.81,1.475,-.31),(-.515,1.603,-.32),(-.13,1.526,-.34),(.205,1.69,.312),(.547,1.543,.4),(.826,1.39,.35)]):
    tube([(x*.69,-.18,1.228),(x,-.222,1.327),(x+dx,-.062,z)],[.18,.185,.008],hair,5,j)
finish('Hair_Caveman_Spiky',seat)

# Skull: two open, bevelled orbits, projecting muzzle, no mandible.
slab([(1.008,1.093,.612,.12),(1.156,1.063,.599,.131),(1.308,.7,.443,.197),(1.358,.346,.264,.117)],iv)
slab([(.631,1.082,.597,.092),(.876,1.086,.614,.1),(.876,1.021,.522,.032),(.631,1.021,.522,.032)],hide,loop=True)
for s in [-1,1]:
    outer=[(0,.617),(.01,1.258),(.462,1.29),(.898,1.161),(1.069,.897),(1.053,.451),(.779,.274),(.373,.275),(.236,.388)]
    eye=[(.206,.575),(.325,.776),(.565,.926),(.755,.858),(.833,.698),(.793,.53),(.619,.462),(.386,.454),(.263,.485)]
    def ring(points,y,fac=1):
        return [(s*(.52+(x-.52)*fac),y,.65+(z-.65)*fac-(.066 if points is eye else 0)) for x,z in points]
    bridge([ring(outer,-.529),ring(outer,-.684),ring(eye,-.855,1.156),ring(eye,-.868),ring(eye,-.529)],iv,True)
    tube([(.807*s,-.076,1.177),(1.147*s,-.068,1.295),(1.398*s,-.06,1.49),(1.464*s,-.082,1.732),(1.378*s,-.114,2.055)],[.17,.199,.138,.081,.006],[shade,'e6c491',bone,milk,bone,'cfa473'],7)
    tube([(.946*s,-.076,1.23),(1.058*s,-.076,1.269)],.224,[hide,'955125','ad6e36'],8)
    tube([(1.042*s,-.076,1.265),(1.078*s,-.076,1.28)],.227,rope,8)
    tooth((s*.318,-.86,.367),.325,-s*.064,.09)
    for i in range(2):
        tooth((s*(.062+.121*i),-.914,.281),.14+.017*i,0,.069)
plate([(-.364,1.261),(0,1.367),(.364,1.261),(.152,.736),(0,.55),(-.152,.736)],-.795,.292,iv,.132,(0,.813))
plate([(-.399,.39),(-.18,.57),(0,.731),(.18,.57),(.399,.39),(.292,.214),(-.292,.214)],-.862,.318,iv,.135,(0,.417))
for s in [-1,1]:
    plate([(s*.024,.385),(s*.083,.565),(s*.166,.346),(s*.064,.297)],-.996,.133,'392621',.015)
plate([(-.249,1.238),(-.183,1.117),(-.249,1.021),(-.126,1.113),(-.205,1.258)],-.88,.125,taupe)
finish('Mask_TribalShaman_Skull',seat)

slab([(.696,1.083,.591,.078),(.725,1.094,.604,.079),(.85,1.094,.604,.079),(.878,1.083,.591,.078),(.878,1.019,.519,.023),(.696,1.019,.519,.023)],[hide,'9b582d','864221'],loop=True)
for s in [-1,1]:
    x=s*.794
    plate([(x-.042,.683),(x-.042,.89),(x+.042,.89),(x+.042,.683)],-.625,.121,rope,.014)
dogbone((-.301,-.687,.788),(.301,-.687,.788),.092)
ties((0,-.677,.788),(1,0,0),.106,2,.056)
finish('Headband_Bone_Simple',seat)

rock=['747d81','91999a','646e76','838b8c','8d9393','71797d']
slab([(.054,1.113,.617,.107),(.202,1.177,.687,.183),(.956,1.176,.69,.185),(1.103,1.104,.62,.143),(1.103,1.025,.525,.035),(.054,1.025,.525,.035)],rock,loop=True)
slab([(1.007,1.132,.647,.143),(1.094,1.119,.643,.146),(1.293,.905,.517,.158),(1.366,.535,.357,.136)],stone)
plate([(-1.066,.851),(-.813,1.121),(.813,1.121),(1.066,.851),(.977,.266),(.504,.052),(-.504,.052),(-.977,.266)],-.752,.114,'24252c')
for s in [-1,1]:
    def half(points,y,c,d=.17,r=.054):
        plate([(s*x,z) for x,z in points],y,d,c,r)
    half([(.04,.712),(.942,.984),(.811,1.194),(.482,1.308),(.09,1.277)],-.838,stone)
    half([(.17,.434),(.716,.54),(1.033,.988),(1.081,.383),(.771,.209),(.584,.053),(.279,.029)],-.825,rock,.18,.045)
    half([(.259,.516),(.719,.627),(.771,.752),(.257,.636)],-.783,'glow',.055,.012)
    half([(.162,.913),(.374,1.061),(.325,1.178),(.553,1.323),(.407,1.161),(.454,1.04)],-.903,crack,.081,0)
    half([(.473,.048),(.633,.065),(.704,.465),(.56,.484)],-.856,stone)
plate([(-.19,1.326),(.157,1.356),(.211,.454),(0,.291),(-.186,.412)],-.899,.219,rock,.074)
plate([(-.49,.331),(-.219,.503),(.219,.503),(.49,.331),(.392,.054),(0,.012),(-.392,.054)],-.903,.269,stone,.077)
for x in [-.238,0,.238]:
    plate([(x-.04,.119),(x-.04,.343),(x+.04,.343),(x+.04,.119)],-.983,.105,crack)
finish('Helmet_StoneBrute_Mask',seat)

# Torso coordinate system, local origin at part center.
tube([(-.72,-.539,.988),(-.505,-.594,.753),(-.261,-.62,.631),(0,-.625,.573),(.261,-.62,.631),(.505,-.594,.753),(.72,-.539,.988)],.038,dark,7)
for s in (-1,1):
    tooth((s*.512,-.616,.782),.265,-s*.093,.082)
    tooth((s*.276,-.653,.677),.332,-s*.058,.089)
    for x,z in [(.396,.693),(.149,.608)]:nug((s*x,-.652,z),.047,rope,5)
tooth((0,-.668,.633),.456,.021,.098)
finish('Necklace_BoneTooth')

for s in (-1,1):
    tube([(.88*s,-.541,.913),(.457*s,-.539,.519),(.37*s,-.543,-.493),(.764*s,-.538,-.83)],(.082,.031),[hide,'8d4d26',dark],6)
    dogbone((.085*s,-.67,.548),(.574*s,-.623,.769),.092)
    for i in range(3):
        z=.417-i*.37
        tube([(.06*s,-.637,z),(.589*s,-.68,z-.125),(.896*s,-.616,z-.026),(.981*s,-.548,z+.078)],[.086,.092,.081,.038],iv,6)
tube([(0,-.674,-.676),(0,-.687,-.491),(0,-.682,.266),(0,-.705,.556),(0,-.689,.671)],[.037,.105,.119,.182,.12],iv,7)
for z in [-.415,-.169,.085]:nug((0,-.738,z),(.121,.069,.117),iv)
finish('Overlay_Bone_Ribcage')

for s in (-1,1):
    x=1.592*s
    # Open the inner wall towards the torso and leave room for the helmet.
    def cuff(z,w,d):
        return [(s*a,b,z) for a,b in [(1.207,-d),(w-.161,-d),(w,-d+.161),(w,d-.161),(w-.161,d),(1.207,d),(1.207,.557),(2.07,.557),(2.07,-.557),(1.207,-.557)]]
    bridge([cuff(.639,2.219,.649),cuff(.747,2.306,.72),cuff(.865,2.302,.713)],['484f55','61666c','50575c'])
    bridge([cuff(.742,2.30,.719),cuff(.814,2.366,.794),cuff(1.155,2.366,.794)],stone)
    slab([(1.013,.569,.762,.1),(1.164,.58,.797,.115),(1.339,.477,.583,.139)],rock,1.786*s)
    def pad(poly,y,col):
        plate([(x+s*u,z) for u,z in poly],y,.04,col)
    pad([(-.328,1.171),(-.162,1.048),(-.217,.978),(-.078,.802),(-.272,.97),(-.226,1.039),(-.391,1.161)],-.802,crack)
    pad([(-.244,.992),(-.376,1.03),(-.229,.962)],-.803,crack)
    pad([(.383,.815),(.3,.912),(.448,1.069),(.256,.918),(.327,.815)],-.802,crack)
    slab([(1.305,.44,.471,.153),(1.39,.457,.464,.156),(1.465,.323,.31,.121)],moss,x+.139*s,-.095)
    for j,(u,v,t) in enumerate([(.264,-.636,.909),(.534,-.521,1.085),(.634,-.162,.97),(-.066,-.585,1.172),(.608,.218,1.119)]):
        tube([(x+s*u*.585,v*.535,1.394),(x+s*u,v,1.307),(x+s*u*1.34,v*1.344,t)],[.17,.179,.01],moss,5,j)
    for j in range(4):
        a=j*pi/2
        tube([(x+.21*s,-.134,1.374),(x+.21*s+.237*cos(a),-.134+.196*sin(a),1.548+.098*(j%2))],[.104,.007],moss,4)
finish('Shoulders_StoneBrute_Moss',scale=1.2)

def shaft(stations,n=8):
    tube([(0,0,z) for z,r in stations],[r for z,r in stations],wood,n)
def wrap(r=.126):
    tube([(0,0,-.287),(0,0,.287)],r,[hide,'64311d',dark],9)
    for z in [-.279,.279]:ties((0,0,z),(0,0,1),r+.015,2,.045)
shaft([(-2.55,.104),(-2.448,.094),(.419,.09),(2.206,.082),(2.393,.094)])
wrap(.106)
tube([(0,0,2.245),(0,0,2.494),(0,0,2.819),(0,0,3.502)],[(.115,.08),(.292,.14),(.201,.106),(.006,.004)],flint,6)
ties((0,0,2.225),(0,0,1),.149,5)
for s in (-1,1):
    tube([(s*.035,-.11,2.19),(s*.181,-.125,1.844+s*.078)],[.036,.02],rope,5)
finish('Weapon_Spear_Flint')

tube([(0,0,-2.545),(-.062,0,-1.495),(0,0,-.457),(0,0,.624),(-.14,0,1.717),(.148,0,2.507),(-.029,0,2.939),(-.426,0,3.084),(-.806,0,2.807),(-.882,0,2.487),(-.709,0,2.318)],[.124,.107,.106,.107,.167,.14,.155,.142,.119,.085,.04],wood,8)
wrap(.122)
ties((-.084,0,1.89),(.363,0,1),.179,5)
ties((-.228,0,3.012),(-1,0,.36),.176,3)
tube([(-.054,-.102,1.841),(.272,-.104,1.697)],.027,dark,6)
dogbone((.272,-.104,1.697),(.437,-.114,1.246),.079)
for x,z in [(-.265,1.621),(-.362,2.778)]:
    tube([(x+.148,-.043,z+.271),(x-.066,-.059,z-.151)],.02,dark,5)
    plate([(x,z),(x+.021,z-.33),(x-.299,z-.72),(x-.347,z-.358),(x-.192,z-.133)],-.093,.051,[milk,shade,bone],.047)
    plate([(x-.299,z-.72),(x-.347,z-.358),(x-.123,z-.511)],-.151,.077,'b14a28')
    tube([(x,-.157,z),(x-.281,-.157,z-.653)],.014,hide,5)
finish('Weapon_Staff_Shaman')

shaft([(-.868,.155),(-.761,.124),(-.4,.114),(.579,.126),(1.617,.162),(1.863,.147)])
wrap(.135)
# Knapped basalt, a continuous thin cutting edge at the left.
section=[(-.97,1.713),(-.609,1.708),(.26,1.763),(.446,1.62),(.426,1.306),(-.321,1.168),(-.719,.612),(-1.013,1.074)]
inner=[(-.8,1.61),(-.606,1.606),(.222,1.681),(.343,1.574),(.333,1.399),(-.372,1.275),(-.697,.895),(-.842,1.113)]
bridge([[(x,y,z) for x,z in p] for p,y in [(inner,-.175),(section,-.029),(section,.029),(inner,.175)]],['b4b9bc','838d98','6b7480','414b56','717d86','98a2a7','c1c6c5','d9dcd8'],caps=False)
start=len(vs)-32
for s in [-1,1]:
    offset=start+(0 if s==-1 else 24)
    vs.append(V((-.366,s*.291,1.399)))
    for i in range(8):
        fs.append((offset+i,offset+(i+1)%8,len(vs)-1))
        cs.append(pick(flint,i))
ties((0,0,1.078),(0,0,1),.182,4)
for s in [-1,1]:
    tube([(.153*s,.014,1.775),(.162*s,-.218,1.705),(0,-.277,1.463),(-.166*s,-.211,1.207),(-.12*s,-.045,1.127)],.046,[hide,'aa622c',taupe],6)
    tube([(.135*s,.017,1.769),(.143*s,.215,1.692),(0,.278,1.45),(-.148*s,.207,1.236),(-.12*s,.018,1.13)],.041,hide,6)
finish('Weapon_Axe_Stone')

shaft([(-.712,.183),(-.614,.187),(-.506,.123),(.356,.135),(.597,.187),(.876,.313),(1.731,.446),(1.98,.356)],9)
wrap(.149)
ties((0,0,.558),(0,0,1),.211,4)
tube([(0,0,1.978),(0,0,1.994)],.306,'bf7741',9)
tube([(0,0,1.99),(0,0,1.998)],.204,'a35d33',9)
for i in range(3):
    for j in range(5):
        a=tau*j/5+.52*i
        u=V((cos(a),sin(a),0));p=V((0,0,1.721-i*.37))
        r=.397-i*.054
        tube([p+u*(r-.072),p+u*(r+.041),p+u*(r+.363)+V((0,0,.161))],[.139,.124,.007],['a8805b','dfbf92','f0d3a5','b69370','ebc697'],5)
finish('Weapon_Club_Spiked')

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
    base=V(([-8.79,-3.39,1.96,8.66][i],0,0))
    R=turn(angle)
    def at(p):return base+R@(V(p)*k)
    def dummy(p,dim,m,Q=M.Identity(4),edge=.036):
        return block(at(p),V(dim)*k,m,R@Q,edge)
    skin=mat('Block', ['e2ae74','c68a59','e6bd81','7a8080'][i])
    shirt=mat('Chest',['a65d32','7c843e','53332a','565f64'][i])
    legs=mat('Legs',['6d4630','784829','7a5136','41494d'][i])
    ink=mat('Print','271915')
    dummy((0,0,3),(2,1,2),shirt)
    dummy((0,0,4.5),(2,1,1),skin,edge=.048)
    for s in [-1,1]:
        dummy((.5*s,0,1),(1,1,2),legs)
        if i!=3:
            dummy((s*(.502 if i==1 else .355),-.506,4.534),(.089,.015,.149),ink,edge=.006)
            if i!=1:dummy((s*.348,-.507,4.623),(.266,.019,.052),ink,tilt(-s*.25),.003)
    if i in [0,2]:
        dummy((0,-.506,4.242),(.256,.014,.041),ink,edge=.003)
    dummy((1.5,0,3),(1,1,2),skin)
    pivot=V((-1.5,0,3.5))
    A=pitch([-.909,-.909,-1.055,-.83][i])
    dummy(pivot+A@V((0,0,-.5)),(1,1,2),skin,A)
    move(items[i],at((0,0,5)),R@turn(pi),k)
    if i!=1:
        move(items[{0:4,2:5,3:6}[i]],at((0,0,3)),R@turn(pi))
    grip=pivot+A@V(([-.09,-.21,-.09,-.23][i],0,-1.435))
    Q=tilt([-.085,-.03,-.307,-.78][i])
    move(items[7+i],at(grip),R@Q@turn(pi),k)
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
lamp((-7,-10,15),3400,9,(1,.88,.739))
lamp((9,-10,11),1480,10,(.87,.926,1))
lamp((3,5,12),3600,8,(1,.88,.69))
bpy.ops.mesh.primitive_plane_add(size=230,location=(0,0,-.005))
bpy.context.object.data.materials.append(mat('Backdrop','e0d7c6'))
cam=bpy.data.cameras.new('Preview')
co=obj('Camera',cam);cam.type='ORTHO';cam.ortho_scale=24.1
co.location=(0,-38,7.45);aim(co,(0,0,3.13));sc.camera=co
sc.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
except Exception:pass
draft='draft' in sys.argv
sc.cycles.samples=4 if draft else 24
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=3000;sc.render.resolution_y=926
sc.render.resolution_percentage=50 if draft else 100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - High Contrast'
sc.render.image_settings.file_format='PNG'
for j,angle in enumerate([0,-.622]):
    for o in list(sc.objects):
        if o.type=='MESH' and o not in items and o.name.startswith('Cube'):bpy.data.objects.remove(o,do_unlink=True)
    for i in range(4):group(i,angle)
    sc.render.filepath=str(work/f'pack{j}.png')
    bpy.ops.render.render(write_still=True)
