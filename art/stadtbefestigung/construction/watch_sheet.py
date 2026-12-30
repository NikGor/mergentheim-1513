"""Лист 12. Из папки с watch0…3.png. Оригиналы Commons в местном архиве."""
import subprocess
from pathlib import Path
import base64,math
archive=Path(__file__).resolve().parents[3]/'archiv/quellen/steinbau'
subprocess.run(['convert',str(archive/'De_Merian_Frankoniae_081.jpg'),'-crop','330x340+1055+1580','+repage','m2.jpg'],check=True)
photos={6:'02-jakob-feld',7:'03-jakob-stadt',903:'G903',3:'05-mauer-west'}
p=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2260" height="3370"><rect width="100%" height="100%" fill="#faf8f1"/>']
ink='#17343b'; red='#b64426'; teal='#007b7d';paper='#faf8f1'
def text(x,y,t,k=22,c=ink,w='normal',a='start'):
 p.append(f'<text x="{x}" y="{y}" text-anchor="{a}" font-family="DejaVu Sans" font-size="{k}" fill="{c}" font-weight="{w}">{t}</text>')
def image(x,y,w,h,f):
 if f.startswith('c') and f.endswith('.jpg'):
  f=str(archive/'foto'/(photos[int(f[1:-4])]+'.jpg'))
 data=base64.b64encode(Path(f).read_bytes()).decode()
 p.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="data:image/{f.split(".")[-1]};base64,{data}"/>')
def line(pts,c=ink,n=2,d='none'):
 p.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" stroke="{c}" fill="none" stroke-width="{n}" stroke-dasharray="{d}"/>')
def rect(x,y,w,h,fill='none',color=ink,n=2):
 p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{color}" stroke-width="{n}"/>')
def arrow(pts,c):
 line(pts,c,5)
 x,y=pts[-1];a,b=pts[-2];t=math.atan2(y-b,x-a)
 line([(x-12*math.cos(t-.52),y-12*math.sin(t-.52)),(x,y),(x-12*math.cos(t+.52),y-12*math.sin(t+.52))],c,5)
def plan(x,y,w,d,s,high):
 m=17
 def P(a,b):return (x+a*m,y+b*m)
 def R(a,b,c,e,color='none'):rect(*P(a,b),c*m,e*m,color)
 a=w/2
 R(-a,0,w,d,'#dfded6')
 R(-a+.76,.76,w-1.52,d-1.52,paper)
 for j in [-1,1]:
  R(a if j>0 else -a-4.9,d*.46,4.9,1.6,'#deddd3')
 if not high and i!=3:
  R(-1.55,-.05,3.10,d+.10,paper)
  for j in [-1,1]:line([P(1.78*j,.71),P(1.78*j,2.33)],ink,6)
  line([P(-1.78,.71),P(1.78,.71)],red,2,'4 4')
  arrow([P(0,-1.2),P(0,d+3.4)],red)
  R(3.78*s-1.62,d,3.24,2.56)
  R(3.32*s-.75,d+2.67,1.5,.4,ink)
  arrow([P(4.61*s,d+2.8),P((a+3.4)*s,d+2.8),P((a+3.4)*s,d*.46+1.6)],teal)
  for k in range(7):line([P((a+2.8)*s,d+1.8-.67*k),P((a+4.0)*s,d+1.8-.67*k)],teal,1.8)
 elif high:
  for j in [-1,1]:
   R((a-.76 if j>0 else -a),d*.46+.25,.76,1.10,paper)
  arrow([P((a+3.6)*s,d*.46+.8),P((a-1.15)*s,d*.46+.8),P(0,d-.99),P((-a+1.15)*s,d*.46+.8),P((-a-3.6)*s,d*.46+.8)],teal)
  for k in range(6):
   line([P(-.52+s*.88,1.1+k*.39),P(.52+s*.88,1.1+k*.39)],teal,1.6)
  arrow([P(0,d-.99),P(s*.88,1.04),P(s*.88,.12)],teal)
  if i==2:R(-4.6,-1.24,9.2,1.24)
 else:
  R(-1.6,d-.79,.98,.79,paper)
  arrow([P(-1.12,d+3),P(-1.12,d-.9),P(.76,d-.9)],teal)
def elevation(x,y,w,h,r,town,ops,levels):
 m=488/(h+r)
 a=w/2
 def P(u,z):return x+u*m,y-z*m
 def L(pts,c=ink,n=2,d='none'):line([P(u,z) for u,z in pts],c,n,d)
 def R(u,z,ww,hh,fill='none',color=ink,n=2):rect(*P(u,z+hh),ww*m,hh*m,fill,color,n)
 s=-1 if town else 1
 L([(-a-.26,h),(-w*.21,h+r),(w*.21,h+r),(a+.26,h),(-a-.26,h)],ink,3)
 R(-a-.1,h-.14,w+.2,.14)
 for j in [-1,1]:
  top=levels[0 if j*s<0 else 1]
  edge=176/m
  def branch(q,col,n,dash):
   if i==3:
    v,b=(8.17,1.6) if j*s<0 else (7.61,2.25)
    L([(q*a,h),(q*a,v),(q*(a+b),top),(q*edge,top)],col,n,dash)
   else:
    L([(q*a,top),(q*edge,top)],col,n,dash)
    if top>7:L([(q*a,6.85),(q*edge,6.85)],col,n,dash)
  branch(j,ink,2,'none')
  branch(-j,red,1.7,'6 4')
  if i!=3:L([(j*a,0),(j*a,h)],ink,2.4)
 L([(-176/m,0),(176/m,0)],ink,2.6)
 if i!=3:
  for radius in (1.55,1.79):
   L([(-radius,0)]+[(radius*math.cos(k*math.pi/28),2.85+radius*math.sin(k*math.pi/28)) for k in range(28,-1,-1)]+[(radius,0)])
  for j in [-1,1]:R(1.37*j-.11,0,.22,2.94,ink)
  text(x,y-17,'3,10',17,red,a='middle')
  if town:
   u=-3.78 if west else 3.78
   R(u-1.62,0,3.24,2.65,paper)
   R(u+(-.83 if west else .83)-.45,0,.9,2.14,ink)
   R(u+(.46 if west else -.46)-.75,.39,1.50,.12,ink)
   L([(u-1.76,2.73),(u+1.76,2.73)],ink,4)
 if west and town:
  R(-2.51,5.2,5.02,15)
  for k in range(5):
   for z in [5.2+3*k,6.35+3*k]:L([(-2.5,z),(2.5,z)],ink,3)
  for u in [-2.4,-1.2,0,1.2,2.4]:L([(u,5.2),(u,20.2)],ink,3)
 if i==2 and not town:
  R(-4.6,16.7,9.2,3.5)
  for u in [-4.5,-2.7,-.9,.9,2.7,4.5]:
   L([(u,h),(u,16.6)],ink,3)
   L([(u-.14,16.6),(u,14.95),(u+.14,16.6)],ink,2)
 for tag,u,z,v,b in ops:
  R(u-v/2,z,v,b,ink)
  R(-u-v/2,z,v,b,'none',red,1.9)
  sign=1 if u>=0 else -1
  pos=-28 if z<8.5 else 0
  if tag in ['4','5','6','7']:pos={'4':-39,'5':-20,'6':24,'7':43}[tag]
  xx,yy=P(u,z+b/2)
  line([(xx,yy),(x+sign*142,yy+pos)],teal,1.4)
  text(x+sign*160,yy+pos+7,tag,20,teal,'bold','middle')
 matches=sum(any(abs(-u-uu)<1e-4 and z==zz for _,uu,zz,*_ in ops) for _,u,z,*_ in ops)
 print(i,'town' if town else 'field','windows matching',matches,'/',len(ops))
 assert matches<len(ops) and levels[0]!=levels[1]
text(54,73,'Ворота в дневную смену',58,ink,'bold')
text(2200,63,'МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     /     ГИПОТЕЗА  C',26,red,'normal','end')
text(55,125,'План со стороны поля. Красная стрелка — воз, бирюзовая — сторож. На фасадах красным наложено отражение проёмов и стыков.',25)
for x,t in [(54,'ОБРАЗЕЦ'),(487,'ПЛАН  /  ПОЛЕ СВЕРХУ'),(945,'С ПОЛЯ'),(1378,'ИЗ ГОРОДА'),(1771,'С ВЫСОТЫ 1,65 М')]:text(x,185,t,23,teal,'bold')
rows=[
('Hadertor','6,40 × 7,00 м     /     17,40 + 4,20 м','02   Jakobstor   •   XIII–XIV',6,6.4,7,17.4,4.2,
 [('1',.78,8.42,.18,.72),('2',-.55,14.27,.44,.47)],[('А',1.01,7.46,.56,.76),('Б',-.48,13.2,.56,.76)],
 ['1   Ближний край моста у выпуска воды.     2   Дорога над дальним берегом.     А   Свет у входа со стены.     Б   Сигнал в улицу.',
 'Арка остаётся на оси моста. Подъём со стороны каморки. Слева с поля высокий крытый ход, справа открытый парапет.']),
('Mühlwehrtor  A    /    камень','11 × 9 м     /     20,20 + 5,40 м','03   Jakobstor   •   тыл',7,11,9,20.2,5.4,[],[],
 ['1   Кромка воды.     2   Вход на мост.     3   Дальний подход.     А   Лестница.     Б   Площадка смены.     В   Обзор улицы.',
 'Широкая щека над каморкой принимает лестницу. Низкая ветвь на юге, крытая на севере. Неравные отметки наблюдения у моста.']),
('Mühlwehrtor  Б    /    вынос','тот же низ     /     вынос 1,24 м','G903   Nördlinger Tor   •   до 1425',903,11,9,20.2,5.4,[],[],
 ['1–3 и А–В   Как в варианте А.     4   Левое прясло.     5   Вода.     6   Настил моста.     7   Правое прясло.     Глухая ячейка у подъёма.',
 'Четыре тёмных знака у Merian прочитаны как отверстия. Верх около 1600 и лестница 1897 с фотографии не перенесены.']),
('Tower03    /    прясло','5 × 4 м     /     10,80 + 3,20 м','05   Schweinehirtenturm   •   XIV',3,5,4,10.8,3.2,
 [('1',-.64,6.03,.18,.66),('2',.28,9.04,.4,.46)],[('А',1.11,4.72,.98,2),('Б',-.905,8.11,.49,.68)],
 ['1   Вдоль высокого участка.     2   Над рвом.     А   Дверь с настила на +4,72.     Б   Дневной свет на верхнем повороте лестницы.',
 'Наружного прохода нет. Плечи расходятся к разным отметкам стены. Из города лестница поднимается к боковой двери.'])]
for i,(title,dim,ref,num,w,d,h,r,front,back,lines) in enumerate(rows):
 y=209+760*i
 west=i in [1,2]
 if west:
  front=[('1',-1.42,7.78,.18,.67),('2',.86,7.96,.18,.67),('3',-.64,13.42,.42,.48)]
  if i==2:front.extend([(str(j+4),x,17.92,.34,.5) for j,x in enumerate([-3.6,-1.8,0,3.6])])
  back=[('А',-1.8,6.44,.60,.82),('Б',.60,12.44,.60,.82),('В',1.8,18.44,.60,.82)]
 line([(54,y),(2200,y)],ink,2)
 text(54,y+52,'0'+str(i+1)+'    '+title,36,ink,'bold')
 text(2199,y+49,dim,28,red,a='end')
 y+=75
 if i==2:
  image(54,y,182,302,'c903.jpg')
  image(245,y+20,181,245,'m2.jpg')
  text(247,y+300,'Merian  ·  1656',20,ink,'bold')
  text(54,y+360,'Внизу след над аркой, разные',21)
  text(54,y+390,'уровни проёмов у соседей.',21)
  text(54,y+440,'Наверху полоса на раскосах',21)
  text(54,y+470,'на местной гравюре.',21)
 else:image(54,y,367,501,f'c{num}.jpg')
 text(54,y+538,ref,20,ink,'bold')
 text(488,y+32,'I    Порог' if i!=3 else 'I    Подъём из города',22,teal)
 plan(677,y+76,w,d,1 if west else -1,False)
 text(488,y+310,'II   С хода к посту',22,teal)
 plan(677,y+353,w,d,1 if west else -1,True)
 levels=(6.12,5.1) if i==3 else (7.91,6.32)
 elevation(1097,y+510,w,h,r,False,front,levels)
 elevation(1520,y+510,w,h,r,True,back,levels)
 rect(1770,y,430,531,'#e1eaef','none')
 image(1770,y,430,531,f'watch{i}.png')
 text(54,y+595,lines[0],24,ink,'bold')
 text(54,y+642,lines[1],24)
line([(54,3252),(2200,3252)])
text(54,3300,'Фото © Tilman2007   /   Wikimedia Commons   /   CC BY-SA 4.0      •      Фасады показаны в разных масштабах. Высоты до карниза и выше.',23)
text(54,3342,'Планы схематичны. Дверь в пристройке ведёт в каморку, рядом скамья. Сравнение силуэтов, без материалов и выпуска в игру.',23)
Path('routes.svg').write_text(''.join(p)+'</svg>')
