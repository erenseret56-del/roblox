world_id='MysticWorld'
glow='ff3605'
power=1.95
cyber=False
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

purple=['3b254e','513465','30203e','553969','422455','352143']
maroon=['651e32','8b2a39','481927','772536','581d2e','942f42']
iron=['38343c','514d53','413b41','59555a','312f36','47444b']
stone=['646068','78747a','55535c','716b71','514d54','858087']
edge=['878087','65606a','514e56','766e70']
pit='1b1721'
gold=['cb7851','8c3f2b','a84b2d','e59e60']
wood=['623929','814832','4a2a28','77412a','593124']
horn=['654938','a18267','775545','95725e','543c38']
# The brim stays above the head block even at the two low points.
def brim(w,d,z,a):
    return [(w*cos(t),d*sin(t),z+a*(.55*sin(3*t)+.45*cos(2*t))) for t in [i*tau/16 for i in range(16)]]
bridge([brim(1.443,.88,1.055,.043),brim(1.514,.911,1.113,.074),brim(1.144,.763,1.239,.022),brim(.918,.64,1.287,0)],purple)
bridge([[(x+w*cos(tau*j/12),y+d*sin(tau*j/12),z+lean*cos(tau*j/12)) for j in range(12)] for x,y,z,w,d,lean in [(0,0,1.16,1.022,.706,0),(.012,0,1.536,.826,.562,0),(.118,.015,1.863,.55,.403,-.033),(.328,.019,2.14,.31,.271,-.14),(.68,.034,2.102,.105,.161,-.196),(.971,.039,1.832,.004,.007,-.007)]],purple)
for z,w,d,h,c in [(1.291,.998,.688,.072,gold),(1.417,.961,.667,.183,'glow'),(1.527,.89,.617,.049,gold)]:
    bridge([[(.012+(w-t*h*.46)*cos(j*tau/12),(d-t*h*.328)*sin(j*tau/12),z+(t-.5)*h) for j in range(12)] for t in (0,1)],c)
gem(0,-.69,1.401,.158,.17,.099,gold)
gem(0,-.744,1.401,.082,.102,.062,'glow')
finish('Hat_Imp_Wizard',seat)

# Open cloth hood. The hollow top drapes into a folded collar in front.
def cloth(z,w,d,b):
    return [(x,y,z) for x,y in [(-w,-.606),(-w,d-b),(-w+b,d),(w-b,d),(w,d-b),(w,-.606),(1.021,-.606),(1.021,.526),(-1.021,.526),(-1.021,-.606)]]
bridge([cloth(.04,1.185,.686,.121),cloth(.241,1.273,.786,.176),cloth(1.031,1.153,.727,.122),cloth(1.12,1.111,.665,.095)],maroon)
slab([(1.007,1.168,.731,.126),(1.13,1.115,.693,.122),(1.411,.725,.53,.144),(1.58,.261,.32,.101)],maroon)
tube([(0,.06,1.32),(.232,.349,1.448),(.509,.717,1.302),(.597,1.046,1.107)],[.29,.26,.193,.011],maroon)
inner=[(0,1.124),(.587,.906),(.811,.373),(.667,.18),(0,.017),(-.667,.18),(-.811,.373),(-.587,.906)]
outer=[(0,1.585),(.929,1.237),(1.244,.281),(.873,.03),(0,-.195),(-.873,.03),(-1.244,.281),(-.929,1.237)]
def hem(y,t):
    return [(x*(1-t)+u*t,y,z*(1-t)+v*t) for (x,z),(u,v) in zip(inner,outer)]
bridge([hem(-.533,0),hem(-.879,0),hem(-.917,.19),hem(-.69,1),hem(-.538,1)],maroon,True)
bridge([hem(-.892,0),hem(-.901,.012),hem(-.937,.162),hem(-.903,.195)],['ab424b','902e3e','b24950'],True)
for s in sides:
    panel(s,[(0,-.105),(.557,.038),(1.145,.196),(.819,-.136),(.586,-.294),(.47,-.201),(0,-.481)],-.737,.212,maroon)
    line(s,[(.005,-.27),(.5,-.08),(.887,.043)],-.764,'842637',.046)
gem(0,-.807,-.201,.103,.141,.105,'b16c4e')
finish('Hood_Cultist_Crimson',seat)

shell(iron)
plate([(-1.051,.967),(1.051,.967),(.909,.36),(.29,.108),(-.29,.108),(-.909,.36)],-.716,.149,pit)
for s in sides:
    panel(s,[(.196,.688),(.732,.814),(1.042,.948),(.933,.137),(.439,.008),(.206,.084)],-.79,.192,iron,.054)
    panel(s,[(.259,.636),(.902,.851),(.859,.216),(.403,.071),(.255,.109)],-.862,.135,stone)
    panel(s,[(.327,.57),(.819,.741),(.774,.247),(.4,.148),(.319,.167)],-.886,.087,iron)
    line(s,[(.452,.218),(.455,.49),(.703,.613)],-.899,r=.032)
    panel(s,[(.021,.773),(.259,.914),(.988,1.014),(.87,1.248),(.244,1.32),(.034,1.218)],-.844,.252,edge,.035)
    panel(s,[(.224,.94),(.939,1.055),(.845,1.204),(.241,1.292)],-.887,.161,iron)
    line(s,[(.438,1.011),(.647,1.093),(.548,1.169)],-.902,r=.025)
    line(s,[(.935,1.037),(.806,1.278),(.496,1.41)],-.587,edge,.057)
tube([(0,.679,1.119),(0,.277,1.416),(0,-.218,1.464),(0,-.616,1.325),(0,-.741,1.106)],[(.159,.097),(.181,.089),(.18,.084),(.16,.094),(.163,.09)],edge,8)
plate([(0,1.539),(.298,1.285),(.276,.987),(0,.723),(-.276,.987),(-.298,1.285)],-.939,.362,stone,.044)
for s in sides:
    line(s,[(0,1.396),(.116,1.234),(0,1.112),(.104,1.007)],-.995)
line(1,[(0,1.114),(0,.916)],-.995)
finish('Helmet_RuneSentry_Knight',seat)

shell(stone)
plate([(-1.018,.987),(1.018,.987),(.892,.286),(.5,.042),(-.5,.042),(-.892,.286)],-.718,.117,pit)
for s in sides:
    panel(s,[(.053,.765),(.865,.979),(.961,1.137),(.489,1.312),(.181,1.329)],-.829,.244,stone,.093)
    panel(s,[(.195,.621),(.288,.752),(.664,.864),(.594,.669),(.412,.592)],-.772,.109,'glow',.04)
    panel(s,[(.293,.483),(.751,.628),(.938,.982),(1.056,.436),(.793,.296),(.68,.083),(.361,.013)],-.84,.216,stone,.078)
    panel(s,[(1.021,.742),(1.514,1.035),(1.288,.594),(1.042,.462)],-.209,.265,stone,.136)
    panel(s,[(1.104,.736),(1.379,.931),(1.219,.659)],-.321,.129,iron)
    duct([(.749*s,.018,1.247),(1.083*s,.025,1.319),(1.284*s,.009,1.598),(1.318*s,.03,1.843),(1.198*s,.022,2.108)],[.215,.187,.136,.082,.006],horn,8)
    duct([(.869*s,.024,1.231),(.959*s,.026,1.268)],.225,iron,8)
    duct([(1.179*s,.017,1.464),(1.206*s,.017,1.502)],.173,'50383a',8)
    line(s,[(.766,1.195),(.557,1.119),(.609,1.037),(.411,.931)],-.922,'34323b',.018)
    line(s,[(.742,.597),(.793,.478),(.655,.406),(.628,.263)],-.919,'35343b',.014)
plate([(-.179,1.39),(0,1.455),(.176,1.39),(.139,.771),(0,.561),(-.134,.771)],-.889,.319,stone,.076)
plate([(-.439,.493),(-.146,.681),(.146,.681),(.439,.493),(.281,.352),(0,.427),(-.281,.352)],-.921,.244,stone,.129)
plate([(-.437,.264),(-.221,.344),(0,.253),(.221,.344),(.437,.264),(.36,.06),(0,.018),(-.36,.06)],-.905,.277,stone,.066)
for s in sides:
    panel(s,[(.031,.531),(.259,.581),(.113,.471)],-1.036,.124,pit)
    duct([(s*.333,-.914,.213),(s*.333,-.957,.403)],[.063,.005],edge,5)
finish('Head_Gargoyle_Horned',seat,1.2)

def wings(big):
    web=iron if big else ['633964','825388','59345f','462952']
    spar=stone if big else ['30203f','3e254d','281935']
    depth=.226 if big else .083
    # Raised knuckles, three scalloped membrane panels per side.
    bezel(0,.639,.359,.608,.811,.246,spar,.081)
    for s in sides:
        root=(.193,.226)
        peak=(1.646,1.948) if big else (1.414,1.549)
        top=[root,(.815,.962),peak,(2.319,1.518),(2.736,.798),(2.898,-.309)] if big else [root,(.802,.885),peak,(2.073,1.326),(2.547,.958),(2.839,.596)]
        bottom=[root,(.633,.283),(1.037,.132),(1.314,-.265),(1.676,.181),(2.049,.089),(2.233,-.409),(2.479,.036),(2.695,.028),top[-1]] if big else [root,(.632,.458),(1.028,.384),(1.229,.018),(1.538,.419),(1.841,.45),(2.061,.179),(2.257,.573),(2.597,.696),top[-1]]
        def pos(p,dy=0):
            x,z=p
            return (s*x,.741+.186*x+dy,z)
        def wingpanel(poly,j):
            n=len(poly)
            v=[pos(a,dy) for dy in [-depth/2,depth/2] for a in poly]
            f=[tuple(range(n)),tuple(range(n,2*n))]
            for q in range(n):f.append((q,(q+1)%n,(q+1)%n+n,q+n))
            mesh(v,f,[web[j%len(web)],web[(j+1)%len(web)],pick(spar)])
        for j in range(9):
            wingpanel([peak,bottom[j],bottom[j+1]],j//3+j%3)
        wingpanel(top[2:],1)
        wingpanel(top[:3],0)
        duct([pos(p) for p in top],[.158,.131,.159,.124,.092,.011] if big else [.096,.078,.106,.078,.058,.008],spar,6)
        for j in [3,6]:
            end=bottom[j]
            duct([pos(peak),pos((.58*peak[0]+.42*end[0],.51*peak[1]+.49*end[1])),pos(end)],[.136,.119,.019] if big else [.078,.065,.009],spar,6)
        duct([pos(peak),pos((peak[0]+.035,peak[1]+.144)),pos((peak[0]+.139,peak[1]+.329))],[.128,.091,.009],horn if big else spar,6)
        if big:
            for sig in sides:
                for p in [[(1.827,1.13),(1.663,.956),(1.761,.77),(1.631,.476)],[(2.624,.549),(2.474,.681),(2.398,.537),(2.307,.639)]]:
                    duct([pos(a,sig*.116) for a in p],[.009,.032,.019,.005],pit,5)
            for j in [3,6]:
                duct([pos(peak,.098),pos(bottom[j],.061)],[.081,.012],edge,5)
wings(False)
finish('Wings_Imp_Bat')
pauldrons(iron,edge,True)
finish('Shoulders_RuneSentry')
wings(True)
finish('Wings_Gargoyle_Stone',scale=1.2)

# Wooden focuses and weapons use the same centered Y-axis grip.
duct([(0,0,-.71),(0,0,-.39),(0,0,.38),(-.084,.028,.691),(.057,0,.997),(-.041,0,1.247)],[.089,.078,.078,.107,.078,.126],wood,7)
grip(wood,gold,.092)
for s in sides:
    duct([(-.017,-.037,.984),(.134*s,-.072,1.193),(.231*s,-.067,1.391),(.243*s,-.023,1.572+.14*s)],[.061,.071,.053,.005],wood,5)
band(1.083,.11,.128,gold)
duct([(0,0,1.204),(0,0,1.47),(-.039,0,1.633),(-.151,0,1.928)],[.071,.223,.174,.006],['glow','ff6525','glow','d4280a','glow','glow'],6)
finish('Weapon_Wand_Crystal')

duct([(0,0,-2.586),(-.058,0,-1.52),(0,0,-.534),(0,0,.574),(-.076,0,1.369),(.031,0,1.776),(.391,0,2.232),(.353,0,2.722),(-.066,0,2.995),(-.441,0,2.769),(-.598,0,2.453),(-.47,0,2.284)],[.123,.096,.104,.109,.093,.164,.117,.124,.131,.112,.085,.018],wood,8)
grip(maroon,gold)
duct([(.013,0,1.782),(-.279,0,1.973),(-.406,0,2.155)],[.141,.099,.017],wood,7)
for i in range(5):
    z=1.301+i*.092
    p=V((-.076+.191*(z-1.369),0,z))
    d=V((.008,0,.045))
    duct([p-d,p+d],.142+i*.007,horn,9)
for a,b in [((.148,0,2.866),(.249,0,2.798)),((.373,0,2.335),(.369,0,2.456))]:
    duct([a,b],.151,gold,9)
nug((-.093,0,2.365),.257,'glow',10)
nug((-.158,-.232,2.448),.056,'ffce83',7)
finish('Weapon_Staff_Arcane')

band(.492,2.709,.111,wood)
grip(maroon,edge,.139)
for z in [-.837,.822,1.805]:band(z,.138,.181,edge)
for z,h in [(-.915,-.192),(1.865,.325)]:
    duct([(0,0,z),(0,0,z+h)],[.149,.009],stone,6)
for s in sides:
    panel(s,[(.061,1.008),(.058,1.682),(.402,1.779),(.694,2.078),(.896,1.636),(.849,1.116),(.602,.601),(.389,.904)],-.156,.312,iron,.066)
    panel(s,[(.602,.601),(.849,1.116),(.896,1.636),(.694,2.078),(.857,1.964),(1.045,1.623),(.994,1.074),(.734,.551)],-.134,.268,edge)
    for face in [-1,1]:
        line(s,[(.318,1.577),(.617,1.487),(.561,1.218),(.358,1.278),(.297,1.058)],face*.223,r=.036)
        line(s,[(.467,1.685),(.671,1.617)],face*.211,r=.023)
bezel(0,0,1.339,.381,.965,.554,stone,.078)
gem(0,-.299,1.372,.163,.309,.098,iron)
gem(0,-.338,1.372,.083,.192,.083,'glow')
finish('Weapon_Axe_Rune')

band(.362,2.382,.125,wood)
grip(iron,edge,.15)
band(-.807,.123,.195,edge)
band(.758,.139,.183,edge)
bezel(0,0,1.287,1.51,.687,.679,iron,.11)
for s in sides:
    bezel(s*.708,0,1.287,.387,.911,.879,stone,.118)
    bezel(s*.544,0,1.287,.084,.906,.841,edge,.032)
    duct([(s*.862,0,1.287),(s*.935,0,1.287)],.302,iron,8)
    duct([(s*.927,0,1.287),(s*.964,0,1.287)],.159,'glow',8)
    duct([(0,s*.305,1.287),(0,s*.416,1.287)],.321,edge,8)
    duct([(0,s*.407,1.287),(0,s*.439,1.287)],.254,iron,8)
    duct([(0,s*.428,1.287),(0,s*.482,1.287)],.178,'glow',8)
    for j in sides:
        line(s,[(.59,1.741),(.694,1.564),(.769,1.597),(.828,1.487)],j*.441,iron,.016)
band(1.658,.131,.29,stone)
band(1.742,.052,.171,'glow')
finish('Weapon_Hammer_Gargoyle',scale=1.2)

skinColors=['382447','39252b','4c4851','676570']
chestColors=['47305c','452930','39353b','58555d']
legColors=['302439','302027','302e35','494850']
centers=[-10.25,-3.77,2.283,9.95]
span=28.88
aimHeight=3.68
poses=[-1.324,-.92,-1.092,-.945]
hand=[-.22,-.205,-.217,-.205]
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
    base=V((centers[i],0,0))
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
        Q=tilt([-.517,-.145,-.47,-.726][i])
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
for j,angle in enumerate([-.137,pi+.148]):
    for o in list(sc.objects):
        if o.type=='MESH' and o not in items and o.name.startswith('Cube'):bpy.data.objects.remove(o,do_unlink=True)
    for i in range(4):group(i,angle)
    sc.render.filepath=str(work/f'{world_id}{j}.png')
    bpy.ops.render.render(write_still=True)
