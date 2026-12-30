"""Ортографическая запечка четырёх лиц LOD0 из игрового GLB. Метры по периметру."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import Model

source=Model(Path(sys.argv[2]) if len(sys.argv)>2 else root/'art/stadtbefestigung/Burggassentor.glb')
folder=Path(sys.argv[1]).resolve()
assert not folder.is_relative_to(root)
period,height=31.6,16.17
n=2048
# Оси по GLB. U идёт по касательной, V вверх. Ближний фрагмент решает видимость.
faces=[(0,6.8,(0,0,-1),9),(6.8,9,(-1,0,0),3.4),
       (15.8,6.8,(0,0,1),0),(22.6,9,(1,0,0),3.4)]
depth=np.full((n,n),-2.,dtype='f')
image=np.zeros((n,n,4),dtype='f')
normal=np.zeros((n,n,3),dtype='f')
normal[:,:,2]=1.
for part in source.batches('SM_Burggassentor_LOD0'):
    name=source.data['materials'][part['material']]['name']
    if name not in ('MAT_Boss','MAT_Ashlar','MAT_Dark'): continue
    key=name[4:].lower()
    tex=np.asarray(Image.open(root/f'art/materials/maps/{key}_color.png').resize((96,96),Image.Resampling.BOX),dtype='f')
    uvperiod={'boss':.75,'ashlar':1.5,'dark':1.}[key]
    tint=np.array([.90,.91,.92]) if key=='boss' else np.ones(3)
    v,nrm,uv,piece=[source.array(part['attributes'][k]).astype(float) for k in ('POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1')]
    triangles=source.array(part['indices']).reshape(-1,3)
    for start,length,axis,d in faces:
        u=np.cross((0,1,0),axis)
        plane=v@axis-d
        coord=v@u
        if axis[0]<0: coord+=9
        if not axis[0]: coord+=3.4
        screen=np.column_stack(((coord+start)*n/period-.5,(15.6-v[:,1])*n/height-.5))
        basis=nrm@np.stack([u,(0,1,0),axis]).T
        a,b,c=screen[triangles].transpose(1,0,2)
        det=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
        valid=(det< -1.e-7)&(plane[triangles].max(1)>(-1.01 if key=='dark' else -.040))
        if key=='dark':valid&=v[triangles,1].min(1)>7.8
        else:valid&=plane[triangles].min(1)>-.040
        for t in triangles[valid]:
            tri=screen[t]
            x,y=np.maximum(0,np.ceil(tri.min(0)).astype(int))
            r,h=np.minimum(n,np.floor(tri.max(0)).astype(int)+1)
            if r<=x or h<=y:continue
            yy,xx=np.mgrid[y:h,x:r]
            wt=(np.column_stack((xx.ravel(),yy.ravel()))-tri[0])@np.linalg.inv(tri[1:]-tri[0])
            wt=np.column_stack((1-wt.sum(1),wt))
            z=wt@plane[t]
            keep=(wt.min(1)>=-1e-6)&(z>=depth[yy,xx].ravel())
            if not keep.any():continue
            px=(yy.ravel()[keep],xx.ravel()[keep])
            w=wt[keep]
            depth[px]=z[keep]
            normal[px]=w@basis[t]
            st=w@uv[t]
            i,j=np.floor((st-[0,1])*96/uvperiod).astype(int).T%96
            color=tex[j,i].copy()
            tone=w@piece[t,0]
            color[:,:3]*=(tint*np.where(tone>.5,tone,1.)[:,None])**(1/2.2)
            # Тонкие растворные ленты утапливаем по нижней границе множителя тона на исходной сетке.
            if key=='ashlar':
                color[:,:3]*=np.where(tone[:,None]<.70,.69,1.)
            image[px]=color
# Торцы, пустые поля за выносом и за аркой берём с того же ряда боковой стены.
for row in range(n):
    empty=depth[row]<-1.5
    cols=np.flatnonzero(empty)
    donor=np.floor((8.2+(cols*period/n)%5.8)*n/period).astype(int)
    for buf in (image,normal,depth):
        buf[row,cols]=buf[row,donor]
assert depth.min()>-1.5
print('Глубины',depth.min(),depth.max(),'щели',np.sum(depth<-.8))
# Затенение от выступа над постелью. Используем только высоту запечённого рельефа.
above=np.maximum.reduce([np.roll(depth,k,axis=0) for k in (1,3,5)])
occ=np.clip((above-depth)/.045,0,1)
# В мелких mip-уровнях один ряд занимает всего пиксель. Сохраняем более
# крупный разброс оттенков исходных блоков, усредняя отдельно вдоль постели.
rgb=image[:,:,:3]
def box(a,axis,half):
    # Скользящее среднее по зацикленной развёртке.
    b=np.moveaxis(a,axis,0)
    c=np.cumsum(np.pad(b,((half+1,half),(0,0)),mode='wrap'),axis=0,dtype=np.float64)
    k=2*half+1
    return np.moveaxis((c[k:]-c[:-k])/k,0,axis)
tone=rgb.mean(2)
tone=np.where(depth<-.1,np.median(tone),tone)
block=box(box(tone,0,12),1,38)
district=box(box(block,0,103),1,90)
rgb*=np.clip(1.+.92*(block-district)/district,.76,1.22)[:,:,None]
rgb*=(1.026-.29*occ[:,:,None])
def down(a):
    return a.reshape(n//2,2,n//2,2,-1).mean((1,3))
normal=down(normal)
image=down(image)
# На внешних границах развёртки меняется касательная, а у цоколя
# встречаются разные ряды. Сводим цвет с парной кромкой и гасим
# рельеф ровно на сгибе. Внутренние швы камня не сглаживаем.
for axis in (0,1):
    rgba=np.moveaxis(image,axis,0)
    relief=np.moveaxis(normal,axis,0)
    for k,amount in enumerate((1.,.51,.13)):
        other=-k-1
        mean=(rgba[k]+rgba[other])*.5
        for edge in (k,other):
            rgba[edge]+=(mean-rgba[edge])*amount
            relief[edge]*=1.-amount
            relief[edge,:,2]+=amount
normal/=np.linalg.norm(normal,axis=-1,keepdims=True).clip(min=.001)
for label,values in [('color',image),('normal',127.5*(1+normal))]:
    pixels=values.clip(1 if label=='color' else 0,255).round().astype('uint8')
    for axis in (0,1):
        a=pixels.astype('f')
        ratio=abs(a.take(0,axis)-a.take(-1,axis)).mean()/abs(np.diff(a,axis=axis)).mean()
        print(label,axis,round(float(ratio),3))
    Image.fromarray(pixels).save(folder/f'rustica_{label}.png')
