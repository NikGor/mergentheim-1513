"""Гипотеза размещения. Не записывает ни одного узла в план. Оси SVG X вправо, Z вниз."""
from itertools import combinations
from pathlib import Path
import sys
import json
import numpy as np

sys.dont_write_bytecode=True
CITY=Path(__file__).resolve().parents[2]/'stadtmodell'
sys.path.insert(0,str(CITY))
from plan import read_plan
from land import abstand

# Фасад вдоль стены и глубина от наружной кромки до города. Новые места условны.
SIZES=[(4.5,3.8),(4.5,2.8),(5.0,4.0),(4.8,4.0),(5,5),(4.5,3),(4,3.3),(4,4),
       (5,4),(4.5,3.6),(4.5,2.8),(4.5,4),(5,5),(4.5,3.3),(4.5,3.7),
       (4.5,3.2),(4.5,3.2),(4.5,3.5),(6,6)]
ADDED=[(148,-122),(-22,-242.5),(-201,-121),(-188,172.5)]
# 11 и добавленный угол окажутся в 14 м друг от друга. Отодвинуть 11 вдоль южной куртины.
SLIDE={4:3,7:3,11:26,15:12}
GATES=['hadertor','oberes-tor','muehlwehrtor','burggassentor']


# Первые центры из L60 до переноса внутрь. При следующем чтении нового SVG сдвиг не удваивать.
SEEDS=[(149.5,-191.3),(83.7,-219.9),(11.9,-237.2),(-61.,-237.2),(-130.5,-212.2),
       (-183.,-161.4),(-211.9,-93.3),(-232.4,-22.3),(-212.1,46.3),(-190.9,115.4),
       (-171.4,175.3),(-98.5,187.6),(48.1,181.5),(116.7,154.2),(175.,109.3)]
HEIGHTS=[15,11,14,13,15,10,10,14,13.8,12,9,13,15,11,13,10,9,13,17]
ROOFS='hip shed hip gable cone shed platform cone hip gable platform hip pyramid shed gable platform platform hip pyramid'.split()
NAMES={9:'Sanzenbachsthurm',18:'Holzapfelgassenthurm'}
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import setting as s


def footprint(n,center,rect):
    if n not in (5,8):
        return rect
    angles=np.arange(24)*np.pi/12
    return center+SIZES[n-1][0]/2*np.stack([np.cos(angles),np.sin(angles)],axis=1)


def export(rows,objects):
    def xy(p):
        return np.round(p,6).tolist()
    towers=[]
    for n,station,c,r,_ in sorted(rows):
        shape=('round' if n in (5,8) else 'open' if n in (7,11,14,16,17) else
               'half_open' if n in (2,6) else 'closed')
        towers.append(dict(number=n,id=f'turm-{n}',name=NAMES.get(n),name_level='B' if n in NAMES else None,
                           evidence='C',center=xy(c),outline=xy(footprint(n,c,r)),shape=shape,
                           roof=ROOFS[n-1],height=HEIGHTS[n-1]))
    gates=[]
    for i,(key,name,height) in enumerate(zip(GATES,['Hadertor','Oberes Tor','Mühlwehrtor','Burggassentor'],[s.HEIGHT,19,17,18])):
        r=s.outline(-s.W/2,s.W/2,0,s.DEPTH) if i==0 else objects[key]
        gates.append(dict(number=20+i,id=key,name=name,name_level='B',evidence='C',center=xy(np.mean(r,axis=0)),
                          outline=np.asarray(r).tolist() if i in (1,3) else xy(r),roof='gable' if i==1 else 'hip',height=height))
    gates[0].update(city=xy(s.plan_point(0,0)),field=xy(s.plan_point(0,s.DEPTH)),width=3.10,
                    keeper=dict(id='hadertor-keeper',outline=xy(s.outline(*s.ROOM)),roof='shed',height=3.76,evidence='C'))
    return dict(units='m',axes=['X_east','Z_south'],source='L60 / H04 p.183 / H06 pp.321–322 / H55 1526 f.60 left',
                towers=towers,gates=gates)


def references():
    data=read_plan()
    objects={e['id']:e['subs'][0][0] for e in data['L60']}
    houses=[np.array(e['subs'][0][0]) for e in data['L50']]
    line=np.array(objects['stadtmauer'])
    d=np.diff(line,axis=0)
    lengths=np.linalg.norm(d,axis=1)
    along=d/lengths[:,None]
    inside=along[:,::-1]*[1,-1]
    result=[]
    for i,(w,depth) in enumerate(SIZES):
        source=SEEDS[i] if i<15 else ADDED[i-15]
        _,pos=abstand(np.array([source]),line)
        j=int(pos[0])
        base=line[j]+(pos[0]-j)*d[j]
        distance=SLIDE.get(i+1,0)
        if distance:
            station=lengths[:j].sum()+lengths[j]*(pos[0]-j)+distance
            j=int(np.searchsorted(np.cumsum(lengths),station))
            base=line[j]+(station-lengths[:j].sum())*along[j]
            pos[0]=j+(station-lengths[:j].sum())/lengths[j]
        tangent=along[j]
        if i==18:
            # Прижать внутренний угол сразу к двум звеньям. Первая ось идёт по южной стороне.
            v=34
            tangent=along[v]
            center=line[v]+inside[v]*(.8+depth/2)
            center+=tangent*((.8+w/2-np.dot(center-line[v],inside[v-1]))/np.dot(tangent,inside[v-1]))
        else:
            center=base+inside[j]*(.8+depth/2)
        normal=tangent[::-1]*[1,-1]
        rect=np.array([center+tangent*w*s/2+normal*depth*t/2 for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))])
        # Ближайшая кромка жилого контура по нормали в створе башни. Это запас до дома,
        # а не гарантия свободного проезда между участками.
        nearest=1000
        for house in houses:
            side=(house-center)@tangent
            depth_to=(house-center)@normal-depth/2
            if min(side)>w/2 or max(side)<-w/2 or max(depth_to)<-depth:
                continue
            for k,km in enumerate(side):
                if abs(km)<=w/2:
                    nearest=min(nearest,depth_to[k])
                for limit in [-w/2,w/2]:
                    if min(km,side[k-1])<limit<max(km,side[k-1]):
                        t=(limit-km)/(side[k-1]-km)
                        nearest=min(nearest,depth_to[k]+t*(depth_to[k-1]-depth_to[k]))
        result.append((i+1,pos[0],center,rect,nearest))
    hero=next(e for e in data['L70'] if e['id']=='ochsengasse-13')
    origin=np.mean(hero['subs'][0][0],axis=0)
    print('Ochsengasse 13',np.round(origin,1),'до 9 по прямой',round(np.linalg.norm(origin-result[8][2]),1))
    return sorted(result,key=lambda it:it[1]),objects,houses


def cycle(order):
    # Индекс H06 с нуля. Локализация Prediger и Igersheimer — проверяемые допущения.
    anchors=[(3,{13}),(6,{9}),(8,{18,7}),(9,{14,15}),(10,{1,15,16})]
    counts=[0]*len(anchors)
    for subset in combinations(order,16):
        for ring in [subset,subset[::-1]]:
            for i in range(16):
                for j,(n,slots) in enumerate(anchors):
                    if ring[(i+n)%16] not in slots:
                        break
                    counts[j]+=1
    print('После привязок Prediger, Sanzenbach, Holzapfel, Türkengasse, Igersheim',counts)


def draw(result,objects,houses,out):
    def xy(p):
        return f'{p[0]:.1f},{p[1]:.1f}'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-320 -304 760 590" style="background:#faf7ec;font:11px sans-serif;fill:#213935">',
         '<path d="M-278 -211v-36l-4 9 4-6 4 6-4-9" stroke="#203835" fill="none"/><text x="-282" y="-256">С</text>']
    for h in houses:
        svg.append('<polygon fill="#dedbcd" points="'+' '.join(map(xy,h))+'"/>')
    for key in ['stadtmauer','schlossmauer','schlossmauer-ost-sued','schlossmauer-stadt','schlosswehrgang']:
        if key not in objects:
            continue
        color='#244e4b' if key=='stadtmauer' else '#9c9084'
        svg.append(f'<polyline stroke="{color}" stroke-width="2.1" fill="none" points="'+' '.join(map(xy,objects[key]))+'"/>')
    table=export(result,objects)
    for key,text,dx,dy in [('hadertor','Hadertor',-8,-22),('muehlwehrtor','Mühlwehrtor',-77,4),
                           ('oberes-tor','Oberes Tor',-28,28),('burggassentor','Burggassentor',12,10)]:
        gate=next(v for v in table["gates"] if v["id"]==key)
        x,y=gate["center"]
        svg.append(f'<polygon points="{" ".join(map(xy,gate["outline"]))}" fill="#67382a"/><text x="{x+dx}" y="{y+dy}">{text}</text>')
    for n,t,c,rect,gap in result:
        dx,dy=(c/np.linalg.norm(c))*24
        if n==16:dx,dy=-21,4
        if n==1:dx,dy=9,-21
        fill='#914020' if n>15 else '#21504b'
        svg.append(f'<polygon fill="{fill}" points="'+' '.join(map(xy,footprint(n,c,rect)))+'"/>')
        x,y=c
        svg.append(f'<path d="M{x:.1f} {y:.1f}l{dx:.1f} {dy:.1f}" stroke="{fill}" stroke-width=".8"/>')
        svg.append(f'<circle cx="{x+dx:.1f}" cy="{y+dy:.1f}" r="9" fill="{fill}"/><text text-anchor="middle" x="{x+dx:.1f}" y="{y+dy+3.7:.1f}" fill="white">{n}</text>')
        if n in NAMES:
            svg.append(f'<text x="225" y="{225 if n==9 else 240}">{n} · {NAMES[n]} · B</text>')
    svg += ['<text x="-285" y="-279" font-size="15">Мергентхайм  ·  1513  /  Вариант C</text>',
            '<text x="220" y="-84" fill="#806c50">Замковый двор</text>',
            '<path d="M-282 213h100m-100 -4v8m50 -8v8m50 -8v8" stroke="#213935" stroke-width="1"/>',
            '<text x="-282" y="229">0</text><text x="-198" y="229">100 м</text>',
            '<text x="224" y="165">1–15  ·  перенос внутрь стены</text>',
            '<text x="224" y="183" fill="#914020">16–19  ·  четыре гипотезы</text>',
            '<text x="224" y="201" fill="#67382a">■  четыре городских ворот</text>',
            '<text x="-285" y="261" font-size="9">Схема L60 и L50 · LGL-BW (2026), www.lgl-bw.de, dl-de/by-2-0 · Поворот и сдвиг пятен расчётные</text></svg>']
    out.write_text('\n'.join(svg))


if __name__=='__main__':
    rows,objects,houses=references()
    cycle([r[0] for r in rows])
    for n,t,c,r,space in rows:
        print(n,round(t,1),c.round(1),round(space,1))
    if len(sys.argv)>1:
        target=Path(sys.argv[1])
        if target.exists():
            raise FileExistsError(target)
        draw(rows,objects,houses,target)
    if len(sys.argv)>2:
        with Path(sys.argv[2]).open('x') as out:
            json.dump(export(rows,objects),out,ensure_ascii=False,indent=2)
            out.write('\n')
