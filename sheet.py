"""Typeset the two unaltered Blender views at the same scale."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
a,b=[Image.open(Path('.render')/f'angle{i}.png').convert('RGB') for i in (1,2)]
w,h=a.size
assert w==2800 and b.size==a.size
sheet=Image.new('RGB',(w,2*h+290),'#f5f1e7')
d=ImageDraw.Draw(sheet)
dark='#292821'
def label(x,y,t,size,color=dark,anchor='lm',face='segoeuib'):
    font=ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)
    d.text((x,y),t,font=font,fill=color,anchor=anchor)
d.rectangle((0,0,w,146),dark)
label(62,68,'Stone Age Mini Mobs',76,'#fff5df',face='seguibl')
label(w-62,73,'MERGEDLANDS    /    R6 CHARACTER REVIEW',33,'#ebd6ad','rm')
sheet.paste(a,(0,146))
sheet.paste(b,(0,146+h+116))
for s,name in zip([-8.37,-3.12,2.28,8.38],['Caveman Hunter','Tribal Shaman','Bone Warrior','Stone Brute']):
    x=round(w*(.5+s/23.22))
    label(x,h+201,name,48,anchor='mm')
for y,name,width in [(146,'FRONT',178),(146+h+116,'3/4 VIEW',222)]:
    d.rounded_rectangle((24,y+24,24+width,y+82),radius=8,fill=dark)
    label(24+width//2,y+52,name,32,'#fff4da','mm')
sheet.save('MergedLands-Exports/Stone-Age-Review.png')
sheet.thumbnail((1500,1400),Image.Resampling.LANCZOS)
sheet.save('.render/check.png')
