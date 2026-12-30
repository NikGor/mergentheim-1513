"""Лист 05. Увеличение проб в audit.py по реальным сечениям сцены."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from shapely import Polygon, box
from audit import H, U, V, Survey
from cuts import PAINT
from draw import Page, INK, MARK, FAINT, PAPER, MUTED, CHOIR


class Detail:
    def __init__(self, number, title, caption, axis, value, center, width, keys):
        self.x, self.y = 54+868*(number%2), 170+539*(number//2)
        self.cx, self.cy = center
        self.scale = 786/width
        self.clip = box(self.cx-width/2, self.cy-174/self.scale,
                        self.cx+width/2, self.cy+174/self.scale)
        tip = ('U','V','H')[axis]+f' = {value:g} м'
        p.text(self.x,self.y+17,title,23,INK,bold=True)
        p.text(self.x+820,self.y+17,tip.replace('.',','),17,CHOIR,'end')
        p.text(self.x,self.y+52,caption,17,MUTED)
        p.rect(self.x,self.y+71,820,374,'#f1f0eb')
        self.regions = {}
        for key in keys:
            for loop in data.loop(key,value,axis):
                geo = Polygon(loop).buffer(0).intersection(self.clip)
                self.paint(geo,PAINT[data.items[key]['role']])
                self.regions[key] = geo
        size = .2 if width<4 else .5 if width<7 else 1.
        p.line(self.x,self.y+465,self.x+size*self.scale,self.y+465,INK,3)
        p.text(self.x+size*self.scale+12,self.y+470,f'{size:g} м'.replace('.',','),16,INK)
        p.text(self.x+815,self.y+470,('V →   H ↑','U →   H ↑','U →   V ↑')[axis],15,MUTED,'end')

    def at(self,x,y):
        return self.x+410+(x-self.cx)*self.scale,self.y+258-(y-self.cy)*self.scale

    def paint(self,geo,color):
        if geo.is_empty:
            return
        if geo.geom_type=='Polygon':
            p.poly([self.at(*xy) for xy in geo.exterior.coords],INK,1.3,fill=color)
        for part in getattr(geo,'geoms',()):
            self.paint(part,color)

    def collision(self,a,b):
        self.paint(self.regions[a].intersection(self.regions[b]),MARK)

    def gap(self,a,b):
        x,y = self.at(*a)
        u,v = self.at(*b)
        p.line(x,y,u,v,MARK,3)
        for m,n in ((x,y),(u,v)):
            p.rect(m-4,n-4,8,8,MARK)

    def note(self,x,y,label,col=MARK):
        a,b = self.at(x,y)
        length = len(label)*10.7+22
        p.rect(a-length/2,b-16,length,29,PAPER)
        p.text(a,b+5,label,17,col,'middle',True)


def problems():
    d=Detail(0,'07  /  Торец затяжки спрятан',
             'У V −4,969 между затяжкой и низом покрытия 70,8 мм.',
             U,16.4,(-4.99,16.24),2.7,
             ['S_Arc3_Upper1_Head','S_Plate','T14_S_Rafter','T14_Tie',
              'S_HighCover']+[f'S_Batten{i:02}' for i in range(24,33)])
    d.gap((-4.969,16.30),(-4.969,16.37084))
    d.note(-5.4,16.40,'70,8 мм')
    d.note(-4.64,15.78,'Опора',INK)
    d=Detail(1,'09  /  Две постели стропила',
             'У верхнего конца срезана полка шириной 270 мм под брус.',
             U,16.4,(5.38,12.58),2.18,['N_Arc3_High','N_Shed14','N_ShedTop','N_LowCover'])
    d.gap((5.2,12.632),(5.47,12.632))
    d.note(5.77,12.23,'270 мм')
    d.note(4.78,12.43,'Стена',INK)
    d=Detail(2,'04  /  Трёхлистник',
             'Лопасти сведены между собой и с аркой. Снизу просвет открыт.',
             V,-4.65,(15.92,14.835),2.76,
             [k for k in data.items if k.startswith('S_Arc3_Upper')])
    d.note(15.924,14.38,'Открыт снизу',INK)
    d=Detail(3,'11  /  Боковой выпуск',
             'Лоток уводит воду на запад, к свободному скату. На выходе вниз 67 мм.',
             U,31.6,(-4.46,17.245),5.08,['Tower3_W_Core','Course3_2','Tower4_W_Core','East_GableReturn','S_RidgeReturn',
             'S_WestDrain1','S_WestDrain2','S_WestDrainUpstand'])
    d.note(-5.43,17.64,'Башня',INK)
    d.note(-4.35,18.19,'Лоток',CHOIR)
    d.note(-2.87,17.3,'Щипец',INK)
    d=Detail(4,'12  /  Опора со стороны хора',
             'Отдельные консоли под концом затяжки и пристенным брусом.',
             U,32.55,(-3.85,14.56),6.45,['Tower3_N_Core','Course3_1','Tower4_N_Core',
              'ChoirCover0','ChoirRafter0_-1','ChoirTie0','ChoirLedger','ChoirShoe0','ChoirBracket0',
              'ChoirEastDrain1','ChoirEastDrain2','ChoirEastDrainUpstand'])
    d.note(-3.06,14.83,'Консоль',CHOIR)
    d.note(-4.62,15.54,'Стена',INK)
    d.note(-2.65,13.69,'Затяжка',INK)
    d=Detail(5,'22  /  Проход мимо устоев',
             'Уже всего у южного угла апсиды. Капсула диаметром 0,62 м проходит.',
             H,1.,(50.42,-.22),17.20,
             [k for k in data.items if k.startswith(('Choir','Buttress','Boundary2_'))])
    d.note(48.65,0,'Хор',INK)
    d.note(54.6,2.77,'Ограда',INK)
    d.note(52.7,-2.81,'1,035 м',CHOIR)


if __name__=='__main__':
    data=Survey(Path(sys.argv[1]))
    p=Page(1800,1850,'05','Повторные сечения',
           'Номера в списке ошибок   /   сечения кадра 1')
    problems()
    p.end(sys.argv[2],'Красным отмечены измеренные отрезки. Линии получены сечением треугольников в сцене остова. Ограда показана после переноса.')
