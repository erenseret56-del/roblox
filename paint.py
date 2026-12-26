"""Bake the flat, original face and garment prints. No external art dependencies."""
from PIL import Image, ImageDraw
from pathlib import Path
from math import sin,cos,pi
import random
out=Path('.render')
out.mkdir(exist_ok=True)
rng=random.Random(593)
r=rng.uniform
ink='#321e19'
hide='#75462a'
edge='#46291f'
flax='#deb474'
olive='#868239'
moss='#525729'
rock='#75797a'
slate='#41464a'
gold='#f1bb60'
skin=['#edab60','#eca454','#ffca0b',rock]
def poly(c,*p): d.polygon(p,fill=c)
def line(c,w,*p): d.line(p,fill=c,width=w,joint='curve')
def dot(c,x,y,w,h): d.ellipse((x-w,y-h,x+w,y+h),fill=c)
def rect(c,y,h): d.rectangle((0,y,256,y+h),fill=c)
def saw(y,w=256,n=7,depth=25):
    return [(i*w/(n*2),y+(r(.45,1)*depth if i%2 else r(-7,6))) for i in range(2*n+1)]
def fleck(c,n,w=256,h=256):
    for i in range(n):
        x,y=r(0,w),r(0,h)
        poly(c,(x,y),(x+r(4,16),y+r(-7,0)),(x+r(3,9),y+r(3,16)))
def spots():
    for j in range(8):
        for i in range(7):
            x,y=40*i+(j%2)*20+r(-7,7),35*j+r(-7,7)
            a=r(0,6)
            pts=[(x+cos(a+i*.63)*r(7,13),y+sin(a+i*.63)*r(8,15)) for i in range(10)]
            poly('#b56822',*pts)
            line('#572c1c',6,*pts[:8])
            dot('#572c1c',x+13,y+10,3,4)
def belt(y):
    rect(edge,y,29)
    rect(hide,y+3,22)
    line('#b37a44',6,(0,y+22),(256,y+6))
    line('#d39b54',3,(0,y+8),(256,y+18))
    for x in [64,71,82,201]:line(flax,4,(x,y+4),(x-4,y+24))
def plates(w,arm=False):
    rect(slate,0,256)
    for a,b in [(1,116),(119,232),(235,255)]:
        poly(rock,(0,a+6),(w*.46,a),(w,a+8),(w-5,b-12),(w*.8,b),(10,b-5))
        poly('#606465',(0,b-32),(w*.56,b-14),(w,b-40),(w,b-8),(w*.67,b),(1,b-5))
        line('#9a9c95',5,(0,a+8),(w*.46,a+3),(w,a+10))
        x=int(r(.18,.89)*w)
        line(slate,3,(x,a),(x-10,a+23),(x+2,a+42),(x-15,a+61))
    fleck('#65696b',22,w)
    if w==256:
        for s in [-1,1]:
            line(gold,10,*[(128+s*x,y) for x,y in [(25,102),(18,49),(86,24),(106,65),(59,85),(55,65),(77,55)]])
            line(gold,7,(128+s*43,173),(128,155),(128-s*43,173))
            line(gold,6,(128+s*29,190),(128,180),(128-s*29,190))
    elif arm:
        line(gold,9,(19,201),(24,161),(64,142),(106,164),(106,197))
        line(gold,8,(45,203),(47,179),(64,170),(81,181),(83,201))
    else:
        line(gold,9,(23,49),(68,30),(107,48))
        line(gold,8,(29,72),(68,55),(101,71))
        line(gold,8,(35,162),(63,194),(94,159))
        dot(gold,64,159,5,7)
def paint(k,part):
    global d
    w=256 if part<2 else 128
    im=Image.new('RGB',(w,256),skin[k])
    d=ImageDraw.Draw(im)
    if part==6:
        if k==3:return im
        if k==0:
            for i in range(155):
                x,y=r(7,121),r(85,127)
                if (x-64)**2/900+(y-98)**2/100>1:line('#8a502d',1,(x,y),(x+1,y-3))
        for s in [-1,1]:
            dot(ink,64+s*21,61,5,10)
            line(ink,6,(64+s*9,53),(64+s*36,44))
        d.arc((41,91,87,118),203,337,ink,width=5)
        return im
    if k==3:
        plates(w,part in (2,3))
    elif part<2:
        if k==0:
            rect('#da8831',0,256)
            spots()
            pts=[(0,165),(27,149),(52,150),(79,115),(93,123),(140,69),(154,74),(203,0)]
            if part==1:pts=[(256-x,y) for x,y in pts]
            for c,dy in [(edge,8),('#ffe3a4',3),(skin[k],-11)]:
                poly(c,*[(x,y+dy) for x,y in pts],(pts[0][0],-15))
            if part==0:line('#bd743e',3,(5,95),(33,102),(66,98))
        elif k==1:
            rect(hide,0,256)
            fleck('#5c3c26',55)
            pts=saw(93,depth=53)
            for c,dy in [(edge,7),(olive,0)]:
                poly(c,(0,0),(256,0),*[(x,y+dy) for x,y in pts[::-1]])
            for i in range(40):
                x,y=r(0,256),r(0,86)
                poly('#6d6c30',(x,y),(x+12,y+3),(x+4,y+14))
            poly(moss,(55,0),(201,0),(129,65))
            poly(skin[k],(70,0),(186,0),(129,49))
            rect(olive,227,30)
        else:
            rect('#452c22',0,256)
            fleck('#543829',75)
            for a,b in [(0,256),(256,0)]:
                line('#241919',23,(a,0),(b,211))
                line('#99633b',15,(a,0),(b,211))
                line('#c28a54',3,(a,3),(b,214))
            rect(hide,226,30)
        belt(208)
    elif part<4:
        if k==1:
            pts=saw(39,128,4,26)
            poly(moss,(0,0),(128,0),*pts[::-1])
            poly(olive,(0,0),(128,0),*[(x,y-6) for x,y in pts[::-1]])
        if k:
            rect(edge,159,62)
            rect(hide,163,53)
            for j in range(3):line(flax if k==1 else '#a16c40',7,(0,165+j*16),(128,178+j*16))
    else:
        col=['#da8831',olive,hide][k]
        rect(col,0,256)
        if k==0:spots()
        else:
            fleck(moss if k==1 else '#663921',55,128)
            if k==1:poly(hide,(0,0),(34,0),(9,124),(0,118))
        pts=saw(52,128,4,39)
        if k==2:pts=[(0,112),(18,97),(32,71),(48,84),(87,41),(111,65),(128,41)]
        if k==1:pts=[(0,101),(17,83),(27,62),(52,86),(64,48),(92,65),(101,46),(128,56)]
        if k==0:pts=[(0,75),(12,90),(34,57),(62,79),(81,50),(96,67),(128,38)]
        for c,dy in [(edge,0),(skin[k],5)]:
            poly(c,*[(x,y+dy) for x,y in pts],(128,256),(0,256))
        if k==1:
            rect(edge,179,58)
            rect(hide,183,49)
            for j in range(3):line('#b1824d',7,(0,183+j*15),(128,194+j*15))
    return im
for k in range(4):
    atlas=Image.new('RGB',(1024,512),skin[k])
    for part,(x,y) in enumerate([(0,0),(256,0),(512,0),(640,0),(768,0),(896,0),(0,256)]):
        tile=paint(k,part)
        atlas.paste(tile,(x,y))
    for x,c in enumerate([skin[k],hide,olive,'#da8831','#452c22',rock,slate]):
        ImageDraw.Draw(atlas).rectangle((150+x*120,300,260+x*120,480),c)
    atlas.save(out/f'print{k}.png')
