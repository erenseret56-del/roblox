"""Typeset the two Blender views into a single lineup sheet."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
work=Path('.render')
out=Path('MergedLands_StoneAge_Accessories')
W=3000
ink='#29271f';paper='#faf4e6';amber='#ffc068'
page=Image.new('RGB',(W,2190),ink)
d=ImageDraw.Draw(page)
def label(x,y,s,size,color,face='segoeuib',anchor='lm'):
    font=ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)
    d.text((x,y),s,font=font,fill=color,anchor=anchor)
for y,j,tag in [(166,0,'FRONT'),(1264,1,'3/4 VIEW')]:
    render=Image.open(work/f'pack{j}.png')
    assert render.size==(3000,926)
    page.paste(render,(0,y))
    d.polygon([(0,y+24),(195,y+24),(174,y+81),(0,y+81)],fill=ink)
    label(27,y+50,tag,30,paper)
# Flint spearhead mark
d.polygon([(56,97),(70,67),(97,24),(140,96),(118,127),(78,127)],fill=amber)
d.polygon([(56,97),(97,24),(96,99)],fill='#ffe5aa')
d.polygon([(97,24),(96,99),(140,96)],fill='#e48d3b')
d.polygon([(56,97),(96,99),(78,127)],fill='#d37a30')
d.polygon([(96,99),(140,96),(118,127)],fill='#ab5426')
d.rectangle((80,133,116,141),fill=amber)
label(186,79,'Stone Age Mini Mobs',79,paper,'seguibl')
label(2935,55,'SURVIVE THE MERGEDLANDS',38,amber,anchor='rm')
label(2935,106,'11 modular pieces   /   R6 block fit',35,paper,'seguisb','rm')
d.rectangle((0,1092,W,1263),fill=paper)
for x in [730,1394,2104]:d.rectangle((x,1133,x+2,1222),fill='#d5cfbd')
for x,title,caption in [
    (370,'Caveman Hunter','Spiky hair  /  Tooth necklace  /  Flint spear'),
    (1065,'Tribal Shaman','Horned skull  /  Shaman staff'),
    (1748,'Bone Warrior','Bone headband  /  Ribcage  /  Stone axe'),
    (2550,'Stone Brute  ×1.2','Stone mask  /  Moss shoulders  /  Spiked club')]:
    label(x,1144,title,49,ink,'seguibl','mm')
    label(x,1208,caption,29,'#695743','seguisb','mm')
page.save(out/'Preview_StoneAge_Lineup.png',optimize=True)
page.resize((1500,1095),Image.Resampling.LANCZOS).save(work/'pack_review.png')
