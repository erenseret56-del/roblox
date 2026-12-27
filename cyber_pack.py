world_id='CyberCity'
glow='00f0ff'
power=.92
cyber=True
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

carbon=['232b36','353f4f','1c242e','333c48','202732']
slate=['465767','34404e','506071','394452','526072']
silver=['8e9aa7','748191','647586','a2abb0','778897']
black='111722'
def lens(x,y,z,r,c):
    duct([(x,y+.053,z),(x,y,z)],r,c,10)
def disc(x,y,z,r,c):
    duct([(x-.052,y,z),(x+.052,y,z)],r,c,10)
def optical(x,y,z,r):
    for j,(f,c) in enumerate([(1,carbon),(.86,silver),(.707,slate),(.577,'glow')]):
        lens(x,y-.047*j,z,r*f,c)
def gearband(z,h,c):
    slab([(z-h,1.112,.625,.105),(z+h,1.112,.625,.105),(z+h,1.019,.52,.025),(z-h,1.019,.52,.025)],c,loop=True)
def ear(s,z):
    for x,r,c in [(1.103,.299,black),(1.197,.258,slate),(1.264,.21,silver),(1.327,.153,carbon),(1.39,.085,'glow')]:
        disc(s*x,0,z,r,c)
def bar(x,y,z,w,h,c):
    bezel(x,y,z,w,h,.059,c,min(.024,w*.21))
def pin(x,y,z):lens(x,y,z,.039,black)
gearband(.577,.164,carbon)
bezel(0,-.638,.577,1.87,.437,.205,slate,.073)
bar(.194,-.753,.568,1.34,.228,black)
bar(.322,-.795,.569,.892,.092,'glow')
optical(-.464,-.791,.579,.342)
for s in sides:
    disc(1.122*s,0,.577,.193,slate)
    disc(1.195*s,0,.577,.132,silver)
    pin(s*.858,-.776,.69)
finish('Visor_DroneSkitter',seat)

# Open lower face with ear guards.
slab([(.586,1.133,.683,.167),(.986,1.15,.701,.165),(1.125,1.102,.635,.113),(1.125,1.019,.519,.024),(.586,1.019,.519,.024)],carbon,loop=True)
slab([(1.01,1.142,.697,.161),(1.177,1.081,.64,.123),(1.372,.808,.514,.147),(1.473,.433,.26,.121)],slate)
for s in sides:
    bezel(s*1.078,0,.508,.119, .638,1.089,carbon,.046)
    ear(s,.616)
    duct([(s*1.101,-.195,.543),(s*1.081,-.542,.283),(s*.395,-.63,.079),(0,-.631,.08)],.043,carbon,6)
bezel(0,-.621,.11,.435,.178,.177,slate,.043)
bezel(0,-.638,.748,2.184,.475,.269,slate,.123)
bar(0,-.792,.749,2.004,.347,black)
bar(0,-.826,.749,1.85,.21,'glow')
for x in [-.849,-.77,.77,.849]:bar(x,-.862,.749,.026,.211,'2495a8')
finish('Helmet_RiotTrooper',seat)

def rim(z,w,d):
    return [(x,y,z) for x,y in [(-w,-.598),(-w,d-.117),(-w+.117,d),(w-.117,d),(w,d-.117),(w,-.598),(1.024,-.598),(1.024,.528),(-1.024,.528),(-1.024,-.598)]]
bridge([rim(.038,1.173,.692),rim(.302,1.195,.723),rim(1.095,1.142,.666)],slate)
slab([(1.008,1.156,.654,.12),(1.137,1.117,.66,.124),(1.328,.818,.561,.139),(1.385,.479,.381,.119)],slate)
for s in sides:
    panel(s,[(.732,.098),(.908,.538),(.739,.907),(0,1.088),(.036,1.351),(.844,1.169),(1.162,.938),(1.182,.178),(1.047,.012)],-.673,.153,slate)
    line(s,[(.826,.119),(.984,.568),(.803,1.001),(0,1.194)],-.695,carbon,.082)
    ear(s,.505)
bezel(-.721,-.673,.549,.626,.176,.142,carbon,.056)
optical(-.389,-.736,.551,.266)
duct([(-1.261,.052,.713),(-1.261,.052,1.579)],.041,carbon,7)
duct([(-1.261,.052,1.451),(-1.261,.052,1.642)],.059,silver,7)
duct([(-1.261,.052,1.58),(-1.261,.052,1.631)],.06,'glow',7)
finish('Headset_TechRanger',seat)

shell(silver)
for s in sides:
    panel(s,[(.028,1.228),(.843,1.133),(1.03,.987),(.986,.211),(.661,.069),(.028,.028)],-.737,.175,silver,.05)
    panel(s,[(.128,.594),(.78,.671),(.781,.934),(.128,.861)],-.813,.078,carbon)
    panel(s,[(.225,.675),(.671,.731),(.671,.85),(.225,.788)],-.829,.038,'glow')
    for x,z in [(.877,.974),(.874,.316),(.212,1.093)]:pin(x*s,-.798,z)
    for j in range(3):bar(s*(.214+j*.139),-.801,.243,.044,.192-.024*j,carbon)
    disc(s*1.156,.02,.591,.228,carbon)
    disc(s*1.205,.02,.591,.153,silver)
plate([(-.037,1.233),(.037,1.233),(.031,.021),(-.031,.021)],-.812,.144,slate,.034)
finish('Helmet_ScrapBrute',seat,1.2)

bezel(0,.83,.169,1.804,1.65,.601,slate,.16)
bezel(0,1.157,.183,.598,1.476,.172,carbon,.047)
for j in range(5):bar(0,1.268,.472-.143*j,.419,.055,silver)
for s in sides:
    x=s*.669
    duct([(x,1.125,-.894),(x,1.125,-.582),(x,1.125,.947),(x,1.125,1.165)],[.216,.338,.338,.224],silver,8)
    for z,h,r,c in [(-.798,.267,.272,carbon),(-.955,.059,.219,'glow'),(-.512,.104,.358,slate),(.838,.087,.36,carbon),(1.156,.07,.23,carbon),(1.198,.052,.174,'glow')]:
        duct([(x,1.125,z-h/2),(x,1.125,z+h/2)],r,c,8)
    bar(x,1.453,.198,.197,.895,carbon)
    bar(x,1.488,.219,.092,.691,'glow')
    panel(s,[(.767,.866),(1.718,.844),(2.399,.521),(2.399,.238),(.967,.422)],.732,.407,slate,.098)
    bezel(2.353*s,.911,.505,.148,.787,.47,silver,.066)
    bar(1.65*s,1.16,.57,1.134,.054,'glow')
finish('Backpack_DroneSkitter')

bezel(0,-.616,.003,1.955,1.736,.201,carbon,.087)
bezel(0,.596,.018,1.951,1.781,.168,slate,.069)
for s in sides:
    panel(s,[(.017,.672),(.289,.685),(.484,.904),(.867,.876),(.97,.158),(.836,.04),(.022,.089)],-.778,.199,slate,.038)
    bezel(.736*s,-.623,.794,.359,.446,.218,carbon,.065)
    bezel(.736*s,.587,.802,.359,.372,.129,carbon,.047)
    bar(.621*s,-.821,.571,.46,.066,'glow')
    for j in range(3):
        bar(s*.781,-.762,-.192-j*.216,.368,.147,slate)
bezel(0,-.757,-.36,1.156,.733,.209,slate,.081)
bar(0,-.876,-.371,1.013,.568,carbon)
bar(0,-.913,-.391,.891,.402,slate)
for j in range(4):bar(0,.692,.508-.219*j,1.608,.082,carbon)
finish('Vest_RiotTrooper')

for side in sides:
    plate([(-.995,.684),(-.875,.941),(.997,-.564),(.918,-.821)],.523 if side>0 else -.658,.122,carbon)
    for j in range(4):
        x=-.625+.396*j;z=.565-.318*j
        def buckle(size,y,c):
            p=[(x+size*(a*.774+b*.633),z+size*(-a*.633+b*.774)) for a,b in [(-.74,-1),(.74,-1),(.74,1),(-.74,1)]]
            plate(p,y,.113,c)
        buckle(.194,-.738 if side<0 else .605,silver if j==0 else slate)
        buckle(.125,-.762 if side<0 else .642,carbon)
finish('Bandolier_TechRanger')
pauldrons(silver,slate)
for s in sides:
    for x in [1.38,1.958]:pin(s*x,-.779,.976)
    bezel(1.788*s,0,1.335,.791,.097,1.223,silver,.083)
    for y in [-.477,.477]:
        duct([(1.992*s,y,1.368),(1.992*s,y,1.41)],.056,carbon,6)
finish('Shoulders_ScrapBrute',scale=1.2)

# All tools use local +Y up and a centered grip. Muzzles face -Z.
def blaster(long):
    grip(carbon,slate,.139)
    band(.433,.312,.121,carbon)
    bezel(0,-.263,.706,.453,.396,1.381,slate,.072)
    bezel(0,-.342,.931,.341,.077,1.409,carbon,.036)
    bezel(0,-.23,1.039,.118,.151,.239,silver,.035)
    bezel(0,-.821,.715,.494,.477,.439,carbon,.064)
    for s in sides:
        bezel(s*.236,-.239,.749,.058,.122,.522,'glow',.021)
        disc(s*.254,.196,.733,.063,black)
    if long:
        bezel(0,-1.392,.718,.367,.329,.841,slate,.079)
        bezel(0,-1.671,.716,.412,.451,.298,silver,.056)
        bezel(0,-.597,.271,.319,.616,.325,carbon,.034)
        for s in sides:
            bezel(s*.161,-.599,.265,.034,.437,.099,'glow',.014)
            bezel(s*.19,-1.287,.738,.037,.096,.498,'glow',.014)
        bezel(0,.674,.676,.356,.286,.78,carbon,.06)
        bezel(0,.999,.617,.362,.531,.224,slate,.038)
        duct([(0,-1.761,.711),(0,-2.087,.711)],.138,carbon,8)
        lens(0,-2.125,.711,.154,silver)
        lens(0,-2.152,.711,.094,'glow')
        lens(0,-2.159,.711,.062,black)
    else:
        optical(0,-1.084,.71,.197)
blaster(False)
finish('Weapon_Blaster_Drone')
band(.435,2.008,.091,slate)
grip(carbon,silver,.126)
band(-.535,.153,.162,slate)
band(.492,.203,.169,carbon)
band(.971,.834,.111,silver)
band(1.718,.774,.146,'glow',10)
for z in [1.335,2.129]:
    band(z,.097,.166,silver)
band(1.267,.054,.168,carbon)
finish('Weapon_Baton_Riot')
blaster(True)
finish('Weapon_Rifle_Tech')

band(.337,2.094,.117,slate)
grip(carbon,silver,.134)
band(-.739,.148,.176,carbon)
band(.798,.187,.175,silver)
bezel(0,0,1.302,1.444,.646,.646,slate,.081)
for s in sides:
    bezel(s*.647,0,1.302,.409,.87,.868,silver,.067)
    bezel(s*.481,0,1.302,.087,.882,.879,carbon,.032)
    bezel(s*.866,0,1.302,.062,.738,.733,slate,.026)
    bezel(s*.919,0,1.302,.056,.411,.409,'glow',.023)
    for a in [-1,1]:
        lens(s*.69,.461*a,1.555,.04,carbon)
    duct([(0,s*.308,1.302),(0,s*.382,1.302)],.288,carbon,8)
    duct([(0,s*.364,1.302),(0,s*.408,1.302)],.213,'glow',8)
band(1.652,.144,.259,silver)
band(1.738,.059,.16,'glow')
finish('Weapon_Hammer_Scrap',scale=1.2)

# Shield at left arm center. Angled outer panels wrap the forearm.
def shield_layer(w,h,y,d,c):
    plate([(-w,-h+.219),(-w,h-.219),(-w+.224,h),(w-.224,h),(w,h-.219),(w,-h+.219),(w-.224,-h),(-w+.224,-h)],y,d,c)
shield_layer(.774,1.224,-.745,.213,carbon)
shield_layer(.707,1.144,-.799,.084,silver)
shield_layer(.639,1.045,-.849,.084,slate)
shield_layer(.555,.844,-.881,.063,carbon)
for s in sides:
    bar(0,-.897,s*.891,1.324,.085,'glow')
    for j in sides:pin(s*.467,-.838,j*1.048)
    panel(s,[(.069,.527),(.426,.341),(.426,-.174),(.069,-.543)],-.919,.087,slate,.032)
gem(0,-.942,.047,.19,.29,.087,black)
gem(0,-.982,.047,.097,.163,.063,'glow')
for p in vs:p.y-=.302
bezel(0,-.691,0,.518,.853,.344,slate,.099)
finish('Shield_ScrapBrute',scale=1.2)

skinColors=['828d96','45515c','394854','656f7d']
chestColors=['707d89','354350','293340','576573']
legColors=['596572','283443','202c39','444f5d']
centers=[-9.185,-3.55,2.406,9.265]
span=26.1
aimHeight=3.22
poses=[-1.315,-1.036,-1.39,-.91]
hand=[-.046,-.197,-.096,-.211]
def cyber_pose(i,R,at,grip):
    move(items[4+i],at((0,0,3)),R@turn(pi))
    Q=[turn(-.771)@pitch(.078),tilt(-.341),turn(-.556)@pitch(.146),tilt(-.694)][i]
    move(items[8+i],at(grip),R@Q@turn(pi))
    if i==3:move(items[12],at((1.5,0,3)),R@turn(pi))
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
    base=V((centers[i]-(.87 if angle>2 and i==3 else 0),0,0))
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
    dummy((0,0,4.5),(2,1,1),skin if i!=1 or cyber else ink,edge=.048)
    for s in sides:
        dummy((.5*s,0,1),(1,1,2),legs)
        if not cyber and i in [0,1]:
            dummy((s*.337,-.514,4.532),(.119 if i==0 else .262,.026,.201 if i==0 else .093),eyes,tilt(-s*.372 if i else 0),.012)
        if cyber and i==2:
            dummy((s*.293,-.506,4.528),(.08,.018,.149),ink,edge=.006)
    dummy((1.5,0,3),(1,1,2),skin)
    pivot=V((-1.5,0,3.5))
    A=pitch(poses[i])
    dummy(pivot+A@V((0,0,-.5)),(1,1,2),skin,A)
    move(items[i],at((0,0,5)),R@turn(pi))
    grip=pivot+A@V((hand[i],0,-1.435))
    if not cyber:
        if i!=1:move(items[{0:4,2:5,3:6}[i]],at((0,0,3)),R@turn(pi))
        Q=tilt([-.241,-.145,-.499,-.764][i])
        move(items[7+i],at(grip),R@Q@turn(pi))
    else:
        cyber_pose(i,R,at,grip)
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
bpy.context.object.data.materials.append(mat('Backdrop','c1cbd0'))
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
for j,angle in enumerate([-.208,pi+.157]):
    if j==0 and 'rear' in sys.argv:continue
    for o in list(sc.objects):
        if o.type=='MESH' and o not in items and o.name.startswith('Cube'):bpy.data.objects.remove(o,do_unlink=True)
    for i in range(4):group(i,angle)
    sc.render.filepath=str(work/f'{world_id}{j}.png')
    bpy.ops.render.render(write_still=True)
