"""Assemble two orthographic Blender inspection views for each pack."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys
world=sys.argv[1]
cy=world=='CyberCity'
out=Path('MergedLands_'+world+'_Accessories')
src=Path('.render')
ink,paper,accent,muted=('#111f2e','#f0f6fb','#00f0ff','#495c70') if cy else ('#231929','#fbf4ee','#ff7948','#73596b')
void=world=='Void'
if void:ink,paper,accent,muted=('#111116','#f4f4f7','#ffffff','#51525c')
sheet=Image.new('RGB',(3200,2384),ink)
d=ImageDraw.Draw(sheet)
def label(x,y,text,size,col,face='segoeuib',a='lm'):
    f=ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size)
    d.text((x,y),text,font=f,fill=col,anchor=a)
for j,y in enumerate([168,1368]):
    render=Image.open(src/f'{world}{j}.png')
    assert render.size==(3200,1016)
    sheet.paste(render,(0,y))
    d.polygon([(0,y+30),(194,y+30),(169,y+91),(0,y+91)],fill=ink)
    label(31,y+58,['FRONT','BACK'][j],32,paper)
for j in [-1,1]:
    if cy:
        d.polygon([(105+j*7,29),(105+j*54,55),(105+j*54,111),(105+j*7,139),(105+j*7,115),(105+j*34,99),(105+j*34,69),(105+j*7,53)],fill=accent)
    else:
        d.polygon([(105+j*10,111),(105+j*49,53),(105+j*38,111),(105+j*11,135)],fill=accent)
d.polygon([(105,32 if not cy else 59),(125,74),(105,105),(85,74)],fill=paper)
label(197,78,('The Void' if void else 'Cyber City' if cy else 'Mystic World')+' Mini Mobs',81,paper,'seguibl')
label(3135,54,'SURVIVE THE MERGEDLANDS',38,accent,a='rm')
label(3135,108,('10' if void else '13' if cy else '11')+' modular pieces   /   R6 block fit',36,paper,'seguisb','rm')
d.rectangle((0,1184,3200,1367),fill=paper)
titles=['Drone Skitter','Riot Trooper','Tech Ranger','Scrap Brute  ×1.2'] if cy else ['Apprentice Imp','Arcane Cultist','Rune Sentry','Gargoyle Brute  ×1.2']
details=['Visor  /  Jet pack  /  Blaster','Helmet  /  Vest  /  Baton','Headset  /  Bandolier  /  Rifle','Helmet  /  Shoulders  /  Hammer  /  Shield'] if cy else ['Wizard hat  /  Bat wings  /  Crystal wand','Crimson hood  /  Arcane staff','Knight helmet  /  Shoulders  /  Rune axe','Horned mask  /  Stone wings  /  Warhammer']
if void:
    titles=['Void Shade','Null Stalker','Rift Cultist','Abyssal Brute  ×1.2']
    details=['Shadow hood  /  Back spikes  /  Void claw','Broken halo  /  Null dagger','Porcelain mask  /  Rift staff','Horned helm  /  Shoulders  /  Cleaver']
for x in [800,1558,2310]:d.rectangle((x,1225,x+2,1326),fill='#cbc4c8')
for x,title,desc in zip([407,1180,1934,2755],titles,details):
    label(x,1244,title,53,ink,'seguibl','mm')
    label(x,1309,desc,31,muted,'seguisb','mm')
sheet.save(out/f'Preview_{world}_Lineup.png')
sheet.resize((1440,1073),Image.Resampling.LANCZOS).save(src/(world+'_review.png'))
