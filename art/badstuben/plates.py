"""Лист монтажа из четырёх видов сохранённых сцен и двух разрезов."""
import base64
from pathlib import Path
import sys
from draw import BATHS,INK,JADE,SOFT,RUST,LINE,PANEL,Plate,section,parts,HERE

def assemble(src,out):
    s=Plate('03','От печного основания до затяжки','РАЗБОРКА    /    ПРОЕКЦИЯ БЕЗ ПЕРСПЕКТИВЫ',2260)
    def inset(name,x,y,width,height):
        raw=base64.b64encode((src/(name+'.png')).read_bytes()).decode()
        s.s.append(f'<image x="{x}" y="{y}" width="{width}" height="{height}" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,{raw}"/>')
    for b,x,w in zip(BATHS,[42,978],[933,612]):
        s.text(x+w/2,237,('Верхняя' if b.upper else 'Нижняя')+' баня',27,JADE,'middle',True)
        inset(b.key+'02_Unfold',x,269,w,1360)
        inset(b.key+'01_Frame',x,1655,w,468)
    s.line(55,1643,1568,1643,LINE,2)
    s.line(1592,218,1592,2142,LINE,2)
    for i,(tag,title,notes) in enumerate([
        ('09','Стропила',['Пары на затяжках.','Встречный скат','замыкает конёк.']),
        ('08','Опоры крыши',['Стойки на балках.','Подкосы удерживают','продольный брус.']),
        ('07','Затяжки',['Связать стены,','посадить пятки.']),
        ('06','Рама жилья',['Только наверху.','Первой встаёт рама','с временной связью.']),
        ('05','Балки и марш',['Оставить лестницу','и место дымохода.']),
        ('04','Средний ряд',['Седло над стойкой','принимает прогон.']),
        ('02–03','Стены и печь',['Клинья по кружалу.','Отдельные рёбра','над топливником.']),
        ('01','Под землёй',['Лента, подпятники,','печное основание.']),
        ('10','Подмости',['Временный помост','на виде в разборе.'])]):
        y=310+i*148
        s.text(1625,y,tag,20,RUST,b=True)
        s.text(1625,y+31,title,23,INK,b=True)
        s.block(1625,y+60,notes,18,24)
    s.text(1625,1700,'Срез печи',24,INK,b=True)
    b=BATHS[0]; x,y=b.stove
    section(s,[p for p in parts(b) if p.group==3 and not p.key.startswith('Flue')],0,x-.10,lambda u,h:(1789+145*(u-y),2091-133*h))
    s.text(1789,2140,'По второму ребру',18,SOFT,'middle')
    s.save_to(out/'assembly.svg')


if __name__=='__main__':
    source=Path(sys.argv[1])
    assemble(source,source)
