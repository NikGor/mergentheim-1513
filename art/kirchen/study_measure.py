"""Два инструментальных среза и журнал контактов из повторно открытого .blend."""
import json
from pathlib import Path
import sys
from math import hypot
sys.dont_write_bytecode=True
from shapely import Polygon, MultiPoint, LineString
from shapely.ops import unary_union
from audit import Survey, U,V,H
from cuts import cut, PAINT
from draw import INK, MARK, FAINT, PAPER, WOOD, CHOIR, STONE, MUTED
from siting import Site,board


class Measurements(Survey):
    def __init__(self,config,path):
        super().__init__(path)
        self.c=config
        self.site=Site(config)
        self.entries=[]

    def span(self,name,d=H):
        return self.bounds[name][d]

    def footprint(self,name):
        return MultiPoint([(x,y) for x,y,z in self.items[name]['pts']]).convex_hull

    def gap(self,a,b,d=H):
        return self.span(b,d)[0]-self.span(a,d)[1]

    def slices(self,x,axis=U,roles=None):
        for key,o in self.items.items():
            if o['role']=='temporary' or roles and o['role'] not in roles:continue
            for line in cut(o,x+.0000123,axis):
                if len(line)>2:yield key,o['role'],line

    def check(self,tag,where,value,action,target=0.,rule='=',eps=.001):
        wrong={'=':abs(value-target)>eps,'≥':value<target-eps,'≤':value>target+eps}[rule]
        self.entries.append((wrong,tag,where,value,action,rule,target))
        print('!' if wrong else '+',tag,round(value*1000,1),rule,round(target*1000,1))
        if wrong:self.faults.append(tag)

    def report_book(self,path):
        body=['# Контакты · '+self.c.LABEL,'',
          'Измерения по треугольникам после повторного чтения Blender. Единица в таблице — миллиметр. '
          'Отрицательное расстояние в стыке означает взаимное проникновение. В пробах высоты и длины прохода указан размер в свету. '
          'Точность сравнения в модели 1 мм. Допуски — критерии этой пробы C. У исторического плана такой точности нет.',
          '',f'Проверено {len(self.entries)} мест. Открыто {len(self.faults)}.','',
          '| № | Пара тел и место | Получено | Условие | Что сделать |','|---|---|---:|---:|---|']
        for i,(wrong,tag,where,v,action,rule,target) in enumerate(self.entries,1):
            body.append(f'| {i:02} {"×" if wrong else "✓"} | **{tag}**. {where} | {v*1000:.1f} | {rule} {target*1000:.1f} | {action} |')
        body.extend(['','Измерены только указанные точки и сечения. Для углового конца проверяется зазор вдоль указанной оси. '
                     'Проверка пролётов и сброса воды относится к геометрии. Нагрузки, грунты и расход воды здесь не рассчитывались.'])
        path.write_text('\n'.join(body)+'\n')

    def sections(self,out):
        for index,(tag,u,label,a,b,z,eave,ridge) in enumerate(self.c.SECTIONS):
            p=board(self.c,f'0{index+2}',tag+' — '+tag+'    /    '+label,
                    f'Срез по сеткам   •   U {u:.3f} м   /   юг слева')
            ymin,ymax=(-39.,12.) if self.c.ID=='Dominikaner' else (-36.,3.5)
            if self.c.ID=='Dominikaner' and index==0:ymin=-12.
            k=min(1480/(ymax-ymin),1020/(ridge+4.0))
            def xy(v,h):return 820+k*(v-(ymin+ymax)*.5),1205-h*k
            for j in range(0,int(ridge+2),2):
                p.line(*xy(ymin,j),*xy(ymax,j),FAINT,.75,'4 7')
                x,y=xy(ymin,j)
                p.text(x-14,y+5,f'+{j}',15,MUTED,'end')
            ground=[(v,self.site.height(u,v)) for v in [ymin+i*(ymax-ymin)/176 for i in range(177)]]
            p.poly([xy(*v) for v in ground]+[xy(ymax,-2.70),xy(ymin,-2.70)],'#e4dfd1',.5,'','#ece8df')
            slices=list(self.slices(u))
            n=0
            for name,key,line in slices:
                if max(v for v,h in line)<ymin or min(v for v,h in line)>ymax:continue
                p.poly([xy(v,h) for v,h in line],INK,.84,'',PAINT.get(key,STONE))
                n+=1
            p.poly([xy(*v) for v in ground],WOOD,2)
            for value,color in [(ridge,INK),(eave,INK),(z,WOOD)]:
                x,y=xy(ymax,value)
                p.line(x,y,1624,y,color,1,'4 5')
                p.text(1643,y+6,f'{value:+.2f}',20,color)
            p.text(1655,205,'Проект',16,MUTED,'middle')
            for i,(caption,col) in enumerate([('Кладка',STONE),('Тёска','#a48d70'),('Дуб','#7a3a22'),
                         ('Хвоя','#cc7633'),('Свод','#7dc5c1'),('Рёбра','#1f8580'),('Кровля',INK)]):
                x=85+165*i
                p.rect(x,160,20,19,col)
                p.text(x+30,176,caption,16,INK)
            x,y=xy(ymin,0)
            for v in range(int(ymin)+2,int(ymax),4):
                x,y=xy(v,0)
                p.line(x,y,x,y+11,MUTED,1.3)
                p.text(x,1330,str(v),15,MUTED,'middle')
            p.text(1705,1330,'V, м',16,INK,'end')
            p.end(out/('section-'+str(index+1)+'.svg'),f'Остов • {n} замкнутых сечений   /   Временные леса скрыты   /   Рельеф DGM1, LGL-BW, dl-de/by-2-0   /   Высоты от порога')
            print('Section',tag,n)


def run(c,probe):
    source,out=Path(sys.argv[1]),Path(sys.argv[2])
    (out/'views').mkdir(parents=True,exist_ok=True)
    survey=Measurements(c,source)
    assert not [k for k,o in survey.items.items() if not o['pts'] or not o['tri']]
    probe(survey)
    survey.sections(out/'views')
    survey.report_book(out/'inspection.md')
    print('Checks',len(survey.entries),'open',len(survey.faults))
    if '--strict' in sys.argv and survey.faults:raise SystemExit(1)
