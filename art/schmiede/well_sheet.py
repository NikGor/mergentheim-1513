"""Ворот. Два типа оголовка и точки L73."""
import numpy as np
from wells import stations,Curb,GROUPS,LIFTS
from sheets import Board,INK,TEAL,MUTED,RED,HAIR,ortho,cut,COL,NAMES,SHIFTS
NAMES['Windlass']='Девять точек воды'


def sheet():
    h=Curb('Windlass')
    b=Curb('LogCurb')
    desc=GROUPS
    old=SHIFTS[:]
    SHIFTS[:7]=LIFTS
    s=Board(h,'L73','Ось ворота и водоотвод')
    s.rule(60,237,824,'I    Подъём со дна')
    ortho(s,h,(306,1280),256,'iso',True)
    for i,name in enumerate(desc):
        s.text(676,401+116*i,'0'+str(i+1),22,RED,bold=True)
        s.text(676,437+116*i,name,20,INK)
    SHIFTS[:]=old
    s.rule(927,237,729,'II    Сечения через ось и сток')
    for j,(ob,axis,label) in enumerate(((h,1,'А–А  ·  камень'),(b,0,'Б–Б  ·  дерево'))):
        x,y,k=1281,761+j*581,235
        for p in ob.members.values():
            poly=cut(p,axis,.0002)
            if len(poly)>2:
                s.line([(x+t*k,y-z*k) for t,z in poly],INK,1.45,COL[p.role])
        for z in (0.,.86,1.53):
            s.line([(x-277,y-z*k),(x+245,y-z*k)],HAIR,1,dash=(5,4))
            s.text(x+253,y-z*k+7,f'{z:.2f}'.replace('.',','),19,MUTED)
        s.text(x-290,y+61,label,24,TEAL,bold=True)
    s.rule(1712,237,662,'III    Точки по плану')
    for i,p in enumerate(stations()):
        x,z=p['at']
        s.text(1713,333+i*86,p['id'],23,TEAL,bold=True)
        s.text(1892,333+i*86,f'{x} / {z}',23,INK)
        s.text(2151,333+i*86,'камень' if p['asset']=='Windlass' else 'сруб',23,INK)
    for i,t in enumerate(('Все места — F. Число известно около 1540 г.',
                          'Лоток стоит с тыла, по направлению стока.',
                          'Ручка описывает окружность радиуса 0,28.',
                          'Канат и ведро — на разборе общей утвари.')):
        s.text(1712,1180+53*i,t,21,MUTED)
    s.save_view('wells','Ворот над приёмником.  Глубина шахты неизвестна.')


if __name__=='__main__':sheet()
