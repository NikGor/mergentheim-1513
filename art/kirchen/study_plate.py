"""Аксонометрия по треугольникам, без рендера движка. Z-буфер в координатах камеры."""
import numpy as np
from pathlib import Path
import sys,json
from PIL import Image,ImageFont,ImageDraw
sys.dont_write_bytecode=True
folder,src,out=map(Path,sys.argv[1:4])
sys.path.insert(0,str(folder.resolve()))
import setting as c

palette={'foot':'687980','masonry':'d4d0c0','cut':'b19a79','vault':'73a9aa','rib':'236e74',
         'fir':'ce8041','oak':'804a2b','cover':'526879','temporary':'bd5241','garden':'89a878'}
labels=(['Ленты и подошвы','Стены зала','Грани хора','Своды на консолях','Пары и затяжки','Покрытие и звонница',
         'Жилые корпуса','Галерея','Балки и стропила','Скаты конвента','Ограда и сад','Кружала и леса']
        if c.ID=='Dominikaner' else ['Ленты','Южный зал','Западная ограда','Северное крыло','Балки и настил',
            'Капелла II','Звонница','Крыша капеллы','Стропильные пары','Покрытие','Двор и скамья','Кружала и леса'])
data=json.loads(src.read_text())
out.mkdir(exist_ok=True,parents=True)


def norm(v):return v/np.linalg.norm(v)


def plate(exploded):
    w,h=2100,1560
    zbuf=np.full((h,w),-1000.,dtype=np.float32)
    color=np.zeros((h,w,3),np.uint8)
    color[:]=[247,246,240]
    d=norm(np.array(c.EYE))
    right=norm(np.cross([0,0,1.],d))
    basis=np.stack([right,-np.cross(d,right),d])
    groups={}
    for key,o in data.items():
        g=int(o['group'][:2])
        if not exploded and g==12:continue
        pos=np.asarray(o['pts'])@basis.T
        groups.setdefault(g,[]).append((pos,np.asarray(o['tri']),o['role']))
    if not exploded:groups={0:[i for a in groups.values() for i in a]}
    spans={}
    centers={}
    for k,items in groups.items():
        v=np.vstack([pts for pts,_,_ in items])[:,:2]
        spans[k]=v.max(0)-v.min(0)
        centers[k]=.5*(v.max(0)+v.min(0))
    if exploded:
        cols=[max(spans[i][0] for i in range(1+j,13,3))+6 for j in range(3)]
        rows=[max(spans[i][1] for i in range(1+3*j,4+3*j))+4 for j in range(4)]
    else:cols=[spans[0][0]+2];rows=[spans[0][1]+3]
    scale=min((w-102)/sum(cols),(h-148-40*len(rows))/sum(rows))
    light=norm(np.array([-.45,.79,.92]))
    titles=[]
    for k,items in groups.items():
        j,r=divmod(max(0,k-1),3)
        x=(w-sum(cols)*scale)/2+(sum(cols[:r])+cols[r]/2)*scale
        y=105+(sum(rows[:j])+rows[j]/2)*scale+40*(j+1)
        if exploded:titles.append((x,y-rows[j]*scale/2-36,f'{k:02}   /   '+labels[k-1]))
        for pos,faces,role in items:
            pts=pos.copy()
            pts[:,:2]=(pts[:,:2]-centers[k])*scale+[x,y]
            triangles=pts[faces]
            world=pos[faces]@basis
            normals=np.cross(world[:,1]-world[:,0],world[:,2]-world[:,0])
            normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-10)
            brightness=.71+.3*np.maximum(0,normals@light)+.14*normals[:,2]
            base=np.array(list(bytes.fromhex(palette[role])))
            for index in np.where(normals@d>1e-6)[0]:
                tri=triangles[index]
                x0,y0=np.floor(tri[:,:2].min(0)).astype(int)
                x1,y1=np.ceil(tri[:,:2].max(0)).astype(int)+1
                ax,ay,az=tri[0]
                ux,uy,uz=tri[1]-tri[0]
                vx,vy,vz=tri[2]-tri[0]
                det=ux*vy-uy*vx
                if abs(det)<.001:continue
                dx=np.arange(x0,x1)-ax
                dy=np.arange(y0,y1)[:,None]-ay
                a=(dx*vy-dy*vx)/det
                b=(ux*dy-uy*dx)/det
                h0=az+uz*a+vz*b
                clip=zbuf[y0:y1,x0:x1]
                mask=(a>=0)&(b>=0)&(a+b<=1)&(h0>clip)
                clip[mask]=h0[mask]
                color[y0:y1,x0:x1][mask]=np.clip(brightness[index]*base,0,255)
    for axis in (0,1):
        behind=zbuf-np.roll(zbuf,1,axis)
        mask=(behind>.21)&(zbuf>-999.)
        color[mask]=(color[mask]*.71).astype('uint8')
    im=Image.fromarray(color)
    draw=ImageDraw.Draw(im)
    def title(x,y,t,k,anchor='lt'):
        draw.text((x,y),t,font=ImageFont.truetype('DejaVuSans-Bold.ttf',k),fill='#234552',anchor=anchor)
    title(50,27,c.LABEL+'     /     '+('ПОРЯДОК СБОРКИ' if exploded else 'ОСТОВ'),37)
    title(2046,40,'МЕРГЕНТХАЙМ     •     ИЮЛЬ 1513',20,'rt')
    draw.line((50,85,w-50,85),fill='#577481',width=2)
    for x,y,t in titles:title(x,y,t,22,'mt')
    title(50,h-39,'Масштаб один для всех групп   •   Цвет обозначает назначение части   •   Красным показаны временные опоры',18)
    im.save(out/('exploded.jpg' if exploded else 'whole.jpg'),quality=92,optimize=True)


plate(True)
plate(False)
