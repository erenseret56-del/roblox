"""Survive the MergedLands | unsaddled mounts. Blender 5.2, local forward -Y, 1 stud per unit."""
import bpy,bmesh,math,sys,json
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from math import sin,cos,pi,tau,atan2,sqrt
from pathlib import Path
out=Path.cwd()/'MergedLands_Mounts'
out.mkdir(exist_ok=True)
work=Path.cwd()/'.render'
work.mkdir(exist_ok=True)
I=M.Identity(4)
def R(a,axis='X'):return M.Rotation(a,4,axis)
def T(p):return M.Translation(V(p))
def about(p,A):return T(p)@A@T(-V(p))
def blend(a,b,t=.5):return {a:1-t,b:t}
def bone(name,a,b,parent=None):
    bones[name]=(V(a),V(b),parent)
    return name
def vertex(p,w):
    points.append(V(p)); skin.append({w:1} if type(w)==str else w)
    return len(points)-1
def face(idx,c):
    faces.append(idx);colors.append(c)
def link(a,b,c):
    n=len(a)
    for i in range(n):
        j=(i+1)%n
        col=c if type(c)==str else c[i%len(c)]
        if isinstance(col,tuple):
            face([a[i],a[j],b[j]],col[0]);face([a[i],b[j],b[i]],col[1])
        else:face([a[i],a[j],b[j],b[i]],col)
def surface(rows,c):
    for i in range(len(rows)-1):link(rows[i],rows[i+1],c(i) if callable(c) else c)
    for j in [0,-1]:
        col=c(0 if j==0 else len(rows)-2) if callable(c) else c
        face(rows[j],col if type(col)==str else col[0])
def rod(pts,rad,col,w,n=6,spin=0):
    pts=list(map(V,pts));rows=[]
    for i,p in enumerate(pts):
        axis=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if not i:
            u=V((1,0,0)) if abs(axis.x)<.87 else V((0,1,0))
            u=(u-axis*axis.dot(u)).normalized()
        else:u=old.rotation_difference(axis)@u
        old=axis
        v=axis.cross(u)
        r=rad[i] if type(rad)==list else rad
        x,y=r if type(r)==tuple else (r,r)
        wt=w[i] if type(w)==list else w
        rows.append([vertex(p+x*cos(tau*j/n+spin)*u+y*sin(tau*j/n+spin)*v,wt) for j in range(n)])
    surface(rows,col)
def lump(p,r,col,w,n=6):
    x,y,z=p;a,b,h=r
    ring=[vertex((x,y+b*cos(tau*j/n),z+h*sin(tau*j/n)),w) for j in range(n)]
    for sign in [-1,1]:
        k=vertex((x+sign*a,y,z),w)
        for i in range(n):face([k,ring[i],ring[(i+1)%n]],col)
def loft(rows,palette,mask=()):
    # transverse sections, bottom center, right flank, flattened dorsal plane, left flank
    loops=[]
    for y,lo,hi,width,b,flat in rows:
        sections=[(0,0),(.631,.085),(.941,.318),(1,.644),(.874,.87),(flat,1),(-flat,1),(-.874,.87),(-1,.644),(-.941,.318),(-.631,.085)]
        if flat>.82:
            sections[4]=(1.031,.868);sections[7]=(-1.031,.868)
            sections[3]=(1.018,.613);sections[8]=(-1.018,.613)
        loops.append([vertex((width*x,y,lo+(hi-lo)*z),b) for x,z in sections])
    def cols(i):
        c=palette.copy()
        if i in mask:
            c[5]=stripe
            c[4]=c[6]=stripe
            c[3]=(skin1,stripe);c[7]=(stripe,skin1)
        return c
    surface(loops,cols)
def setup(dragon):
    global wy,name,bones,points,faces,colors,skin,sc,skin1,skin2,light,belly,shadow,stripe,claw,eye,saddle,hips
    wy=dragon
    name='MiniWyvern' if wy else 'Velociraptor'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene
    sc.render.fps=30
    bones={};points=[];faces=[];colors=[];skin=[]
    if wy:skin1,skin2,light,belly,shadow,stripe,claw,eye='514745 605451 756762 95e7e7 403638 362f33 28272c 85ffff'.split()
    else:skin1,skin2,light,belly,shadow,stripe,claw,eye='818754 969960 a2a56e dacca3 62673e 56563a 38332b ffa72a'.split()
    saddle=3.72 if wy else 3.47
    hips=(0,.48,2.635 if wy else 2.56)
    root=bone('Root',(0,0,0),(0,0,.58))
    b=bone('Torso',hips,(0,-.91,2.936),root)
    back=b if wy else bone('Spine',(0,.14,2.78),(0,-1.067,2.979),b)
    neck=bone('Neck',(0,-1.082,3.026),(0,-2.346,3.91) if wy else (0,-2.159,3.898),back)
    head=bone('Head',bones[neck][1],(0,-3.512 if wy else -3.262,3.854),neck)
    jaw=bone('Jaw',(0,-2.551 if wy else -2.385,3.778),(0,-3.46 if wy else -3.231,3.628),head)
    ta=bone('Tail_01',(0,1.057,2.679),(0,3.23 if wy else 2.351,2.687),b)
    tb=bone('Tail_02',bones[ta][1],(0,5.824 if wy else 3.527,2.782),ta)
    tc=tb if wy else bone('Tail_03',bones[tb][1],(0,4.887,2.791),tb)
    front=blend(neck,back,.53)
    rump=blend(b,ta,.35)
    dorsal=blend(b,back,.68) if not wy else b
    rows=[(-2.507 if wy else -2.32,3.634,4.216,.391,blend(head,neck,.34),.343),
          (-2.102,3.363,4.289,.434,blend(head,neck,.68),.332),
          (-1.843,3.026,4.093,.452,neck,.384),
          (-1.617,2.625,3.898,.531,neck,.412),
          (-1.357,2.232,3.647,.636,front,.44),
          (-1.057,1.978,saddle-.08,.85,back,.684),
          (-.716,1.943,saddle-.038,1.002,dorsal,.841),
          (-.464,1.875,saddle,1.048,dorsal,.936),
          (.156,1.866,saddle,1.059,dorsal,.937),
          (.537,1.932,saddle,1.048,dorsal,.932),
          (.841,1.996,saddle-.149,.946,b,.608),
          (1.143,2.094,3.205,.687,rump,.384),
          (1.46,2.212,3.093,.505,ta,.283),
          (1.89,2.332,3.016,.417,ta,.246),
          (2.119,2.412,2.983,.354,ta if wy else blend(ta,tb,.237),.246),
          (2.544,2.507,2.991,.308,ta if wy else blend(ta,tb,.78),.24),
          (2.747,2.596,3.004,.264,ta if wy else tb,.246),
          (3.266,2.754,3.075,.217,blend(ta,tb) if wy else blend(tb,tc,.194),.265),
          (3.441,2.793,3.11,.18,blend(ta,tb,.746) if wy else blend(tb,tc,.399),.246),
          (3.962,2.841,3.074,.126,tc,.241),
          (4.892,2.776,2.796,.009,tc,.294)]
    if wy:
        rows[1]=(-2.143,3.209,4.248,.456,neck,.362)
        rows=rows[:12]+[(1.64,2.071,3.026,.552,ta,.37),(2.469,2.002,2.693,.386,ta,.328),(3.207,1.998,2.501,.296,blend(ta,tb),.3),(4.133,2.066,2.396,.215,tb,.269),(5.011,2.276,2.469,.105,tb,.25),(5.874,2.728,2.753,.012,tb,.26)]
    if not wy:del rows[19]
    loft(rows,[belly,belly,skin1,skin2,skin2,light,skin2,skin2,skin1,belly,belly],[] if wy else [1,3,6,8,11,13,15,17])
    # Cranial volumes and separate mandible.
    shift=-.211 if wy else 0
    skull=[(-3.377,3.706,3.87,.232),(-3.238,3.717,4.017,.316),(-2.863,3.746,4.183,.372),(-2.624,3.824,4.407,.443),(-2.284,3.801,4.478,.471),(-2.028,3.799,4.284,.369)]
    loft([(y+shift,l,h,w,head,.402) for y,l,h,w in skull],[shadow,shadow,skin1,skin2,skin2,light,skin2,skin2,skin1,shadow,shadow])
    chin=[(-3.348,3.635,3.694,.205),(-3.244,3.544,3.706,.282),(-2.884,3.52,3.738,.339),(-2.559,3.574,3.811,.409),(-2.266,3.566,3.872,.391)]
    loft([(y+shift,l,h,w,jaw,.49) for y,l,h,w in chin],[belly]*4+[claw]*3+[belly]*4)
    for s,prefix in [(1,'Left'),(-1,'Right')]:
        def p(x,y,z):return (s*x,y+shift,z)
        # Angled brow ridges, recessed eyes, nostrils.
        rod([p(.341,-2.856,4.112),p(.421,-2.613,4.276),p(.368,-2.299,4.353)],[.038,.09,.047],skin2,head,5)
        lump(p(.411,-2.653,4.116),(.065,.159,.119),stripe,head,6)
        lump(p(.462,-2.68,4.119),(.035,.093,.071),eye,head,6)
        if not wy:lump(p(.491,-2.697,4.117),(.014,.023,.062),'161510',head,5)
        lump(p(.301,-3.213,3.932),(.023,.054,.029),claw,head,4)
        if wy:
            rod([p(.277,-2.387,4.271),p(.506,-2.099,4.589),p(.599,-1.709,4.883),p(.728,-1.546,5.189)],[.17,.123,.074,.007],[shadow,stripe,skin2,shadow,skin1],head,5)
            rod([p(.365,-2.367,3.998),p(.603,-2.11,4.051),p(.816,-1.9,4.271)],[.123,.096,.008],shadow,head,5)
            rod([p(.293,-2.542,3.774),p(.594,-2.221,3.774),p(.626,-2.025,3.901)],[.097,.07,.007],belly,head,5)
            for j in range(5):
                a=-3.226+j*.136
                z=3.735+.021*j
                rod([p(.27+j*.027,a,z),p(.267+j*.026,a-.009,z-.095)],[.038,.004],'f4eada',head,4)
        leg(s,prefix,b)
        if wy:wing(s,prefix,b)
        else:arm(s,prefix,back)

def leg(s,prefix,b):
    x=.783*s
    a=(x,.484,hips[2]);k=(x,-.449,1.498);h=(x,.828,.866);toe=(x,.432,.171)
    up=bone(prefix+'Leg_Upper',a,k,b)
    low=bone(prefix+'Leg_Lower',k,h,up)
    foot=bone(prefix+'Foot',h,toe,low)
    # One continuous haunch, calf and hock. Influence blends only across joint rings.
    rod([(x,.635,hips[2]+.456),a,(x,-.026,2.075),k,(x,.133,1.24),h,toe],
        [(.26,.265),(.478,.522),(.397,.533),(.277,.287),(.224,.307),(.152,.172),(.196,.132)],
        [skin2,skin1,skin2,shadow,skin1,skin1,skin2],
        [blend(b,up,.55),blend(b,up,.88),up,blend(up,low),low,blend(low,foot,.644),foot],7)
    for j in [-1,0,1]:
        big=j==-1 and not wy
        length=.749 if j==0 else .541
        x1=x+s*j*.231
        mid=(x+s*j*.164,.446-length*.486,.13)
        end=(x1,.446-length*.774,.19 if big else .095)
        rod([toe,mid,end],[.119,.116,.092],skin1,foot,4)
        if big:
            rod([end,(x1,-.063,.399),(x1,-.257,.46),(x1,-.406,.28)],[.094,.079,.052,.005],claw,foot,5)
        else:
            rod([end,(x1,.436-length,.081),(x1+s*j*.046,.42-length-.127,.007)],[.091,.069,.005],claw,foot,3)
def arm(s,pre,b):
    a=(s*.676,-1.085,2.788);e=(s*.983,-.71,2.064);w=(s*.988,-1.492,1.742)
    upper=bone(pre+'Arm',a,w,b)
    hand=bone(pre+'Hand',w,(s*.988,-1.577,1.355),upper)
    rod([a,(s*.921,-.853,2.457),e,w,(s*.988,-1.583,1.524)],[.196,.188,.114,.102,.126],skin1,[upper,upper,upper,blend(upper,hand),hand],6)
    for j in [-1,0,1]:
        x=s*(.986+.117*j)
        rod([(s*.988,-1.583,1.543),(x,-1.648,1.415),(x,-1.551,1.249+abs(j)*.066),(x,-1.397,1.28+abs(j)*.065)],[.062,.063,.045,.004],lambda i:claw if i==2 else skin2,hand,3)
def wing(s,pre,b):
    def p(x,y,z):return V((s*x,y,z))
    a=p(.813,-.824,3.266);e=p(1.672,-.747,3.127);w=p(2.728,-1.733,3.414)
    end=p(6.287,-.608,3.064)
    up=bone(pre+'Wing_Shoulder',a,e,b)
    low=bone(pre+'Wing_Elbow',e,w,up)
    tip=bone(pre+'Wing_Tip',w,end,low)
    rod([a,e,w],[.218,.172,.157],[skin1,skin2,light,skin1,shadow,skin1],[up,blend(up,low,.51),blend(low,tip,.57)],7)
    rod([w,p(2.657,-1.91,3.487),p(2.41,-2.079,3.585)],[.142,.103,.006],claw,tip,5)
    fingers=[(p(4.531,-1.667,3.431),end),(p(4.111,-.301,3.216),p(4.729,1.137,2.861)),(p(2.537,-.082,3.086),p(2.661,1.476,2.73))]
    for i,(m,d) in enumerate(fingers):
        rod([w,m,d],[.128 if i==0 else .099,.089 if i==0 else .069,.044],[skin1,skin2,shadow,skin2,skin1],tip,5)
        rod([d,d+p(.11 if i==0 else .041,.155,-.079),d+p(.266 if i==0 else .066,.284,-.266)],[.071,.052,.004],claw,tip,5)
    # A two-sided, triangulated membrane shares points at the rays.
    teal=['427e82','458b8d','4f9090','4b8587','538f91']
    def v(x,w=tip):return vertex(x,w)
    wrist=v(w)
    root=v(p(.568,.674,2.947),b);elbow=v(e,low)
    mid=v(p(1.591,.799,2.893),blend(b,low,.64))
    f1,f2,f3=[(v(m),v(d)) for m,d in fingers]
    arc1=v(p(5.255,.084,3.014));arc2=v(p(3.655,.958,2.9))
    panels=[(v(a,up),elbow,root),(root,elbow,mid),(elbow,wrist,f3[0]),(elbow,f3[0],mid),(mid,*f3),
        (wrist,f1[0],f2[0]),(*f1,f2[0]),(f1[1],arc1,f2[0]),(arc1,f2[1],f2[0]),(wrist,f2[0],f3[0]),
        (f2[0],f2[1],arc2),(f2[0],arc2,f3[0]),(arc2,f3[1],f3[0])]
    for i,tri in enumerate(panels):face(tri,teal[i%len(teal)])
def build():
    global rig,mesh
    sk=bpy.data.armatures.new(name+'_Skeleton')
    rig=bpy.data.objects.new(name,sk)
    sc.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n,(a,d,parent) in bones.items():
        edit=sk.edit_bones.new(n)
        edit.head=a;edit.tail=d
        if parent:edit.parent=sk.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    sk.display_type='STICK';rig.show_in_front=False
    data=bpy.data.meshes.new(name+'_Skin')
    data.from_pydata(points,[],faces);data.update()
    mesh=bpy.data.objects.new(name+'_Body',data)
    sc.collection.objects.link(mesh)
    mesh.parent=rig
    for n in bones:mesh.vertex_groups.new(name=n)
    for i,wt in enumerate(skin):
        assert abs(sum(wt.values())-1)<1e-5
        for n,w in wt.items():mesh.vertex_groups[n].add([i],w,'REPLACE')
    attr=data.color_attributes.new(name='Color',type='BYTE_COLOR',domain='CORNER')
    for poly,c in zip(data.polygons,colors):
        rgba=tuple(int(c[i:i+2],16)/255 for i in (0,2,4))+(1,)
        for j in poly.loop_indices:attr.data[j].color_srgb=rgba
    bm=bmesh.new();bm.from_mesh(data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert min(f.calc_area() for f in bm.faces)>1e-9
    bm.to_mesh(data);bm.free();data.update()
    data.color_attributes.active_color_index=0
    mod=mesh.modifiers.new('Skeleton','ARMATURE');mod.object=rig
    mat=bpy.data.materials.new('Faceted colors')
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.94
    bs.inputs['Specular IOR Level'].default_value=.13
    vc=mat.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='Color';vc.location=(-333,245)
    mat.node_tree.links.new(vc.outputs['Color'],bs.inputs['Base Color'])
    data.materials.append(mat)
    print('MODEL',name,len(data.polygons),'tris',len(sk.bones),'bones',list(mesh.dimensions))
    return len(data.polygons)

def ease(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def curve(t,knots):
    for (u,v),(x,y) in zip(knots,knots[1:]):
        if t<=x:return v+(y-v)*ease((t-u)/(x-u))
    return knots[-1][1]
def setpose(action,t):
    # Pose matrices are deformations from rest. Convert into each bone's local frame at bake time.
    ph=t*tau
    trot=action=='Walk';run=action=='Sprint';leap=action=='Jump'
    fly=action=='Hover';glide=action=='Glide';launch=action=='Takeoff'
    move=trot or run
    if launch:ph=2*tau*(t-1)
    if launch:
        air=ease((t-.23)/.52)
        lift=curve(t,[(0,0),(.156,-.394),(.296,-.21),(.487,.372),(.77,1.164),(1,1.38)])
        tuck=ease((t-.362)/.452)
    else:
        air=float(fly or glide);lift=1.38*air;tuck=air
    jump=curve(t,[(0,0),(.158,-.394),(.273,.151),(.52,1.389),(.771,.145),(.859,-.334),(1,0)]) if leap else 0
    if leap:tuck=ease((t-.23)/.198)*(1-ease((t-.604)/.19))
    ground=action=='Idle'
    bob=(.046*sin(ph) if ground else 0)
    if move:bob=(-.117+.115*cos(2*ph-1.49)) if run else -.041-.069*cos(2*ph-2.76)
    if fly or launch:bob=-.129*air*sin(ph+.27)
    if glide:bob=.043*sin(ph)
    lean=.188 if run else .063 if trot else (.036*sin(ph) if leap else 0)
    if wy:lean=air*(.155 if glide else .099+.036*cos(ph))-.107*(1-air)*sin(pi*t)**2 if launch else air*(.155 if glide else .099+.036*cos(ph))
    bank=.124*sin(ph) if glide else (.035*sin(ph) if move else 0)
    breath=.014*sin(ph) if ground else 0
    center=T((.046*cos(ph) if move else 0,0,lift+bob+jump))@about(hips,R(lean+breath)@R(bank,'Y'))
    transform={'Root':I,'Torso':center}
    def rotate(n,r):
        a,d,parent=bones[n]
        transform[n]=transform[parent]@about(a,r)
    if not wy:rotate('Spine',R(.019*sin(ph+.1) if not move else -.035*cos(2*ph))@R(.042*sin(ph) if move else 0,'Z'))
    look=.116*sin(ph) if ground else (.035*cos(ph) if glide else 0)
    neckdrop=.273 if run else .067 if trot else .33*air
    rotate('Neck',R(neckdrop+.033*sin(ph))@R(look,'Z'))
    rotate('Head',R(-neckdrop-.83*lean-.04*sin(ph)+.024*sin(2*ph))@R(.74*look,'Z')@R(.52*look,'Y'))
    gape=.038+.024*sin(ph) if ground else .148+.04*sin(ph) if run else .047
    if launch:gape+=.349*sin(pi*t)**4-.009*(1-air)
    if leap:gape=.038+.249*tuck
    rotate('Jaw',R(gape))
    for i in range(2 if wy else 3):
        yaw=(.021 if run else .064 if move else .089)*sin(ph-.824*i)
        tailX=((-lean+.013) if i==0 else -.065 if run else .016)+(.021 if run else .053)*sin(ph-.808*i)
        if wy:tailX+=air*(.33 if i==0 else -.59)
        rotate('Tail_0'+str(i+1),R(tailX)@R(yaw,'Z'))
    for s,pre in [(1,'Left'),(-1,'Right')]:
        u=(t+(0 if s>0 else .5))%1
        if wy:
            rest=1-air
            if launch:rest=1-ease((t-.018)/.286)
            stroke=sin(ph) if not launch else curve(t,[(0,0),(.286,.989),(.514,-.799),(.768,.921),(1,0)])
            if glide:stroke=.036*sin(ph)
            rise=(.237+.646*stroke) if not glide else .121+.035*cos(ph)
            if launch:rise+=.32*sin(pi*t)**2
            sh=-.521*rest+rise*(1-rest)
            el=-.592*rest+(.053+.239*sin(ph-.84))*(1-rest) if not glide else -.044
            wrist=.637*rest+(.346*sin(ph-1.648))*(1-rest) if not glide else -.119+.024*cos(ph)
            rotate(pre+'Wing_Shoulder',R(-s*sh,'Y')@R(s*rest*.214,'Z'))
            rotate(pre+'Wing_Elbow',R(-s*el,'Y')@R(-s*rest*.176,'Z'))
            rotate(pre+'Wing_Tip',R(-s*wrist,'Y')@R(s*rest*.428,'Z')@R(.912*rest))
        else:
            rotate(pre+'Arm',R((.25 if run else .15)+(.254*s*sin(ph) if move else .064*sin(ph+.412*s))-.361*tuck))
            rotate(pre+'Hand',R(.281*sin(ph+s) if move else .112*sin(ph+.3)))
        # Analytic hind-leg IK. The foot's rest orientation is held throughout the support phase.
        A=pre+'Leg_Upper';B=pre+'Leg_Lower';F=pre+'Foot'
        a,k,_=bones[A];h=bones[F][0]
        P=center@a
        d=0;up=0;rot=0
        if move:
            contact=.216 if run else .528
            travel=37*10/30 if run else 5.4*24/30
            length=travel*contact
            if u<=contact:
                d=(u/contact-.5)*length
            else:
                f=(u-contact)/(1-contact)
                d=.5*length*cos(pi*f)+(.251 if run else .099)*sin(tau*f)+(.471 if run else .131)*sin(pi*f)**2
                up=(.773 if run else .428)*sin(pi*f)**1.41*(1+.51*cos(pi*f))
                rot=(.938 if run else .32)*sin(pi*f)**1.61*(.38+.97*cos(pi*f))
        if leap or wy:
            d=tuck*(.912 if wy else .42)
            up=tuck*(lift+bob+.878 if wy else jump+.717)+(.273 if wy else .107)*sin(pi*tuck)
            rot=tuck*(1.193 if wy else .712)
        goal=h+V((0,d,up))
        # Match all three coordinates of the planted foot, including lateral body shift.
        q=goal-P
        L1=(k-a).length;L2=(h-k).length
        dist=min(q.length,L1+L2-.00001)
        if q.length>dist:goal=P+q.normalized()*dist
        direction=q.normalized();normal=V((0,q.z,-q.y)).normalized()
        alpha=math.acos(max(-1,min(1,(L1*L1+dist*dist-L2*L2)/(2*L1*dist))))
        knee=P+L1*(direction*cos(alpha)+normal*sin(alpha))
        def align(p,q,x,y):
            return T(x)@(q-p).rotation_difference(y-x).to_matrix().to_4x4()@T(-p)
        transform[A]=align(a,k,P,knee)
        transform[B]=align(k,h,knee,goal)
        transform[F]=T(goal)@R(rot)@T(-h)
    return transform

def animate():
    global actions
    actions={}
    ad=rig.animation_data_create()
    durations={'Idle':90,'Takeoff':33,'Hover':22,'Glide':72} if wy else {'Idle':84,'Walk':24,'Sprint':10,'Jump':30}
    rests={n:rig.data.bones[n].matrix_local.copy() for n in bones}
    for key,num in durations.items():
        act=bpy.data.actions.new(key)
        ad.action=act;act.use_fake_user=True
        actions[key]=act
        last={}
        for f in range(num+1):
            D=setpose(key,f/num)
            for n,(a,d,parent) in bones.items():
                pb=rig.pose.bones[n]
                local=rests[n].inverted()@(D[parent].inverted() if parent else I)@D[n]@rests[n]
                q=local.to_quaternion()
                if n in last and last[n].dot(q)<0:q.negate()
                last[n]=q
                pb.rotation_quaternion=q
                pb.location=local.translation if n=='Torso' else (0,0,0)
                pb.keyframe_insert(data_path='rotation_quaternion',frame=1+f,group=n)
                if n=='Torso':pb.keyframe_insert(data_path='location',frame=1+f,group=n)
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for k in curve.keyframe_points:k.interpolation='LINEAR'
        print('CLIP',key,act.frame_range[:])
    ad.action=actions['Idle']
    sc.frame_start=1;sc.frame_end=durations['Idle']+1
    sc.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.color_type='VERTEX'
            space.region_3d.view_distance=12 if wy else 9
            space.region_3d.view_location=(0,.41,2.47)
            space.region_3d.view_rotation=V((-8,6,-2)).to_track_quat('-Z','Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',export_yup=True,export_cameras=False,export_lights=False,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=False,export_skins=True,export_def_bones=False,export_vertex_color='ACTIVE',export_optimize_animation_size=False)
    print('EXPORTED',name)

for dragon in (False,True):
    setup(dragon)
    build()
    animate()
