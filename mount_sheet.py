"""Lay out the four orthographic action samples rendered by mount_review.py."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import zipfile,sys
folder=Path('MergedLands_Mounts')
for wy in [False,True]:
    key='MiniWyvern' if wy else 'Velociraptor'
    name='Mini Wyvern' if wy else key
    src=Image.open('.render/'+key+'.png').convert('RGBA')
    assert src.size==(2400,1440)
    accent='#91e1dc' if wy else '#d7dc97'
    fg='#f4f3ec';muted='#b9becb'
    page=Image.new('RGB',(2400,1904),'#1b1b25')
    d=ImageDraw.Draw(page)
    def label(x,y,s,size,color=fg,face='seguisb',a='lm'):
        d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size),fill=color,anchor=a)
    label(51,45,'SURVIVE THE MERGEDLANDS    /    R6 MOUNTS',28,accent,'segoeuib')
    label(46,119,name,77,fg,'seguibl')
    label(2343,64,'1,896 triangles    /    19 bones' if wy else '1,474 triangles    /    19 bones',37,fg,'segoeuib','rm')
    label(2343,125,'9.46 studs long    /    13.11 studs across' if wy else '8.27 studs long    /    4.48 studs high',31,muted,'seguisb','rm')
    labels=['Grounded idle','Hover','Glide','Takeoff'] if wy else ['Idle','Sprint','Walk','Jump']
    lens=[90,22,72,33] if wy else [84,10,24,30]
    for i in range(4):
        x=i%2*1200;y=188+i//2*858
        d.rectangle((x+7,y,x+1192,y+735),fill='#2e2e3d')
        for j in range(1,6):d.line((x+200*j,y,x+200*j,y+735),fill='#3b3b4a',width=1)
        for j in range(1,4):d.line((x+7,y+184*j,x+1192,y+184*j),fill='#3b3b4a',width=1)
        v=i//2*720
        tile=src.crop((x,v,x+1200,v+720))
        page.paste(tile,(x,y+8),tile)
        label(x+45,y+791,'0'+str(i+1),31,accent,'segoeuib')
        label(x+122,y+789,labels[i],44,fg,'segoeuib')
        label(x+1150,y+790,('ONCE' if i==3 else 'LOOP')+f'    /    {lens[i]/30:.2f} s',29,muted,'seguisb','rm')
    page.save(folder/(key+'_Actions.png'))
    page.resize((1080,857),Image.Resampling.LANCZOS).save('.render/'+key+'_review.png')
if 'zip' in sys.argv:
    archive=folder.with_suffix('.zip')
    files=['README.txt']+[key+ext for key in ('Velociraptor','MiniWyvern') for ext in ('.blend','.glb','_Actions.png')]
    assert set(files)=={p.name for p in folder.iterdir()}
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(folder/f)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for f in files:assert z.read(folder.name+'/'+f)==(folder/f).read_bytes()
    print(archive,archive.stat().st_size,'verified')
