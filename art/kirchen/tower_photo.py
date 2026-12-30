"""Два обмера башни. Запуск из корня с папкой для joh-scene.npz и результата."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from fotolinien import camera_sheet
from layout import BELTS, TOWER_LIGHTS
from survey import town

# Außen 11, 1012 × 1800. Известны ширина по ALKIS и приближённые
# отметки апсиды. Верх и четыре пояса свободны. Вес вспомогательных
# меток уменьшен, поскольку кромки апсиды частично закрыты устоями.
def camera(p):
    x,y,z,yaw,angle,roll,f=p[:7]
    M=Rotation.from_euler('zyx',[yaw,angle,roll],degrees=True).as_matrix()
    def uv(X,Y,Z):
        d,u,v=M@[x-X,Y-y,Z-z]
        return np.array([506+f*u/d,900-f*v/d])
    return uv


def residual(p,eye=1.65):
    uv=camera(p)
    errors=[(p[2]-eye)*90]
    def pin(x,y,z,u,v,wt=1):errors.extend((uv(x,y,z)-[u,v])*wt)
    for x,y,z,u,v in [(49.65,-2.25,13.4,420,258),(49.65,2.25,13.4,659,292),(49.65,-2.25,0,399,1315),(49.65,2.25,0,768,1280),(49.65,-2.25,3.55,412,865),(49.65,2.25,3.55,714,877)]:
        pin(x,y,z,u,v,.28)
    for x,y,pts in [(38,-10.875,[(203,155),(184,248),(159,380),(134,522),(103,690)]),(38,-4.125,[(375,178),(373,196)]),(49.65,-2.1,[(421,263),(413,868),(397,1220)]),(49.65,2.1,[(657,298),(706,870),(765,1210)])]:
        a,b=uv(x,y,0),uv(x,y,35)
        for u,v in pts:errors.append((a[0]+(v-a[1])*(b[0]-a[0])/(b[1]-a[1])-u)*(.95 if x==38 else .35))
    for z,(u,v) in zip(p[7:],[(203,158),(184,252),(159,386),(134,527),(103,692)]):pin(38,-10.875,z,u,v)
    pin(38,-4.125,p[7],375,178)
    pin(38,-7.5,p[8],268,265)
    pin(38,-7.5,p[7],284,170)
    return errors


def east():
    for eye in [1.50,1.65,1.8]:
        p=least_squares(residual,[58,-3,eye,0,26,0,700,36,31,24,18,12],args=(eye,)).x
        print('Высота глаза, верх и пояса',eye,p[7:].round(2))


def south(folder):
    spec=json.loads(Path('archiv/werkstatt/bestand/02-johannes.json').read_text())
    scene=np.load(folder/'joh-scene.npz')
    mesh=Rotation.from_euler('z',5.5,degrees=True).as_matrix()
    origin=np.array([-25.392713,58.720417,-.2164])
    np.savez(folder/'joh.npz',tris=scene['tris']@mesh.T+origin,cols=scene['cols'])
    def south_point(x,z):
        u,v=town(x,-10.95)
        return [u,-v,z+origin[2]]
    marks=spec['marks']
    marks[3]['model']=[south_point(x,BELTS[-1]) for x in (31.1,38)]
    marks[4]['name']='Вершина купола / вершина шатра без креста'
    marks[4]['model']=[[*marks[4]['model'][0][:2],BELTS[-1]+8+origin[2]]]
    for i,y in enumerate([483,385,273],2):
        marks.append(dict(name=f'Пояс {i+1}',photo=[[897,y],[1015,y]],
                          model=[south_point(x,BELTS[i]) for x in (31.1,38)]))
    for j,u,v,w in [(4,960,367,291),(5,958,261,206)]:
        _,lo,start,rise=TOWER_LIGHTS[j]
        for label,y,z in [('низ',v,lo),('верх' if j==4 else 'верх относительно центра часов',w,start+rise)]:
            marks.append(dict(name=f'Ось окна {j+1}, {label}',photo=[[u,y]],model=[south_point(34.55,z)]))
    spec['credit']='Фото Nexuslifeform, Wikimedia Commons, Muenster badmgh.jpg, CC BY-SA 3.0. Добавлены линии и подписи. Модель 1513 года.'
    spec['text']=spec['text'][:2]+[
        'Ствол 36,35 от порога, 36,58 от земли 205,56 NHN. Шесть квадратных ярусов. Шатёр C. Галерея, восьмерик и купол исключены.',
        'Положение верха окна шестого яруса за циферблатом не измеряется напрямую. Разница высот кровель не является ошибкой ствола.']
    spec['marks']=marks[:6]
    for row in camera_sheet(spec,Path('.'),folder,folder/'tower-photo.jpg'):
        print(' | '.join(row))

    spec.update(marks=marks[6:],crop=[820,110,1100,540],title='St. Johannes · верхние ярусы',left='Фото с рынка',right='Модель · июль 1513')
    spec['text']=['Верх окна 6 закрыт часами. Сравнение с центром циферблата условно.']
    for row in camera_sheet(spec,Path('.'),folder,folder/'tower-lights.jpg'):
        print(' | '.join(row))


if __name__=='__main__':
    east()
    south(Path(sys.argv[1]))
