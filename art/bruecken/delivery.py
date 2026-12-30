"""Абсолютные привязки только в списке. Все уровни, шарниры и коллизии локальные."""
import json
from pathlib import Path
from layout import (BRIDGES, SITES, L, GATE, GATE_Z, EXIT_Z, GATE_FALL, CLEAR, HALF, AXES, PIVOT, HEAD,
                    site_to_map, deck)
from members import Assembly
from timber import approach

SCENES={'H':'02','M':'08','O':'09','B':'10','T':'01'}
ASSETS={k:s.asset for k,s in BRIDGES.items()} | {'T':'Tauberbruecke','G':'Thorhaeuslein'}


# Эти маски затрагивают только сборную сетку временных подсыпок Approaches.
# Отдельные прямоугольники на концах сохраняют соседние переходы через мельничные каналы.
RAMPS={'H':[(41,-241,56,-231),(49,-257,64,-246)],
       'M':[(-241,3,-235,12),(-255,11,-249,20)],
       'O':[(-16,192,-4,199),(-15,211,-4,215)],
       'B':[(228,61,239,70),(236,77,246,85)],
       'T':[(140,-597,150,-590),(170,-678,182,-666)]}


def rows():
    for k,name in ASSETS.items():
        key=k if k!='G' else 'T'
        x,y,h=(*site_to_map(key,0,0),SITES[key][3])
        row=dict(asset=name,scene='Game_'+name,source='art/bruecken/Bruecken.blend',
                 kind='bridge',status='trial',origin=[x,y,h])
        if k in BRIDGES:
            spec=BRIDGES[k]
            row.update(id=spec.gate.replace('-','_')+'_steg',end=[*site_to_map(key,0,spec.length),h+spec.rise],
                       replaces=[f'SM_Steg_{i:02}' for i in spec.replaces])
            # В новом плане северная, южная и восточная подсыпки — отдельные тела.
            # Настил уже включает оба въезда, старая рампа даёт ступень в колее.
            if k in ('H','O','B'):
                row['replaces'].extend(f'SM_Rampe_Steg_{i:02}_{side}' for i in spec.replaces for side in 'AB')
        elif k=='T':
            row.update(id='tauberbruecke',end=[*site_to_map(key,0,L),h],
                       replaces=['SM_tauberbruecke','SM_tauberbruecke_Auffahrt_S','SM_tauberbruecke_Auffahrt_N',
                                 *[f'SM_tauberbruecke_Pfeiler_{i}' for i in range(1,5)]])
        else:
            row.update(id='thorhaeuslein',kind='gate',origin=[*site_to_map('T',0,GATE),h+GATE_Z],
                       street=list(site_to_map('T',0,GATE-2)),replaces=['SM_thorhaeuslein'])
        if k in RAMPS:
            row['approaches']=[[[x,y],[u,y],[u,v],[x,v],[x,y]] for x,y,u,v in RAMPS[k]]
        for field in ('origin','street','end'):
            if field in row:
                row[field]=[round(v,6) for v in row[field]]
        yield row


def strip(m,name,x0,x1,y0,y1,lo,top,under_rise=0.):
    def row(y):
        h=lo+under_rise*(y-y0)/(y1-y0)
        return [(x0,y,h),(x1,y,h),(x1,y,top(x1,y)),(x0,y,top(x0,y))]
    m.loft(name,'road',row(y0),row(y1))


def collision(k):
    m=Assembly()
    if k in BRIDGES:
        spec=BRIDGES[k]
        d,w=spec.length,spec.half
        for north in (False,True):
            approach(m,k,north)
        # Под серединой настила Oberes Tor проходит открытый лоток. Внизу только 100 мм доски.
        strip(m,'Way',-w,w,0,d,-.10 if k=='O' else -.49,lambda x,y:y*spec.rise/d,
              under_rise=spec.rise if k=='O' else 0.)
        for s in (-1,1):
            strip(m,'Rail',*sorted([s*(w+.02),s*(w+.16)]),.265,d-.265,-.35,
                  lambda x,y:1.08+y*spec.rise/d)
    elif k=='G':
        strip(m,'Threshold',-1.55,1.55,0,5.44,-.21,lambda x,y:(EXIT_Z-GATE_Z)*y/5.44+GATE_FALL*x)
        for s in (-1,1):
            m.box('Wall','gate',*sorted([s*1.55,s*2.72]),0,5.44,-1.92,3.38-GATE_Z)
            m.box('Leaf','frame',*sorted([s*(PIVOT-HEAD),s*1.55]),.12,1.59,0,3.13-GATE_Z)
        m.box('Frame','frame',-1.55,1.55,0,5.44,3.18-GATE_Z,3.88-GATE_Z)
    else:
        from members import approaches,link
        approaches(m,'T')
        link(m)
        for i,(a,b) in enumerate([(0,L/2),(L/2,L)]):
            for x0,x1 in ((-CLEAR,0),(0,CLEAR)):
                strip(m,'Way',x0,x1,a,b,-.32,lambda x,y:deck(y,x))
        for s in (-1,1):
            bounds=[0,L/2,L] if s<0 else [0,AXES[2]-.74,AXES[2]+.74,L/2,AXES[3]-.74,AXES[3]+.74,L]
            for a,b in zip(bounds,bounds[1:]):
                if b-a>1.5:
                    strip(m,'Side',*sorted([s*CLEAR,s*HALF]),a,b,-.35,lambda x,y:deck(y,CLEAR)+.84)
        from members import refuge
        for i in (2,3):
            refuge(m,i,AXES[i])
    return m.items


if __name__=='__main__':
    import sys
    Path(sys.argv[1]).write_text(json.dumps(list(rows()),indent=2,ensure_ascii=False)+'\n')
